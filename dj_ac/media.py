"""
Файлы из media/ с перемоткой: видео просит кусок файла (заголовок Range), а стандартная раздача Django
всегда отдаёт файл с начала. Из-за этого ползунок возвращался назад, а Safari на iPhone видео без Range не играет.
"""
import re

from django.http import FileResponse, HttpResponse
from django.views.static import serve

RANGE = re.compile(r"^bytes=(\d*)-(\d*)$")


class _Part:
    """Кусок открытого файла: не больше left байт."""

    def __init__(self, file, left):
        self.file, self.left = file, left

    def read(self, size=-1):
        data = self.file.read(self.left if size < 0 else min(size, self.left))
        self.left -= len(data)
        return data

    def close(self):
        self.file.close()


def serve_media(request, path, document_root=None):
    response = serve(request, path, document_root=document_root)
    if response.status_code != 200 or not isinstance(response, FileResponse):
        return response
    response["Accept-Ranges"] = "bytes"
    asked = RANGE.match(request.headers.get("Range", "").strip())
    if request.method != "GET" or not asked or not any(asked.groups()):
        return response
    if request.headers.get("If-Range") not in (None, response.get("Last-Modified")):
        return response                      # файл с тех пор заменили: отдаём новый целиком

    size, (first, last) = int(response["Content-Length"]), asked.groups()
    if first:
        start, end = int(first), min(int(last), size - 1) if last else size - 1
        if last and int(last) < start:
            return response                  # бессмысленный заголовок по стандарту не учитывается
    else:
        start, end = max(size - int(last), 0), size - 1
    if start > end:
        response.close()
        return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})

    file = response.file_to_stream
    file.seek(start)
    part = FileResponse(_Part(file, end - start + 1), status=206, content_type=response["Content-Type"])
    part["Accept-Ranges"] = "bytes"
    part["Content-Range"] = f"bytes {start}-{end}/{size}"
    part["Content-Length"] = str(end - start + 1)
    part["Last-Modified"] = response["Last-Modified"]
    return part

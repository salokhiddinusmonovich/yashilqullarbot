"""
⚡ Быстрые ответы для сайта: публичные списки (проекты, блог, команда, цифры) собираются из базы
не чаще раза в минуту, а гостю уходят уже готовыми и сжатыми.

Вошедшие (заголовок Authorization) всегда получают свежие данные: в них есть личное (is_joined).
Правка в админке видна гостям не позже чем через две минуты: минута здесь и минута в браузере.
"""
import gzip
import re

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.utils.cache import patch_vary_headers
from django.utils.translation import get_language_from_request

PATHS = re.compile(r"^/(projects|blog|team|partners|leaderboard|stats)/$|^/projects/\d+/$|^/blog/[-\w]+/$|^/team/(groups|regional-overview)/$")
VARY = ("Accept", "Accept-Language", "Authorization", "Accept-Encoding")     # Authorization — чтобы браузер не отдал вошедшему гостевой ответ


class PublicCacheMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        seconds = getattr(settings, "PUBLIC_CACHE_SECONDS", 60)
        if not seconds or request.method != "GET" or not PATHS.match(request.path):
            return self.get_response(request)
        if "Authorization" in request.headers:
            response = self.get_response(request)
            patch_vary_headers(response, VARY)
            return response
        if request.META.get("QUERY_STRING") or "text/html" in request.headers.get("Accept", ""):
            return self.get_response(request)

        # адреса фото в ответе полные, поэтому хост и протокол — часть ключа
        key = f"public:{request.scheme}:{request.get_host()}:{get_language_from_request(request)}:{request.path}"
        saved = cache.get(key)
        if saved is None:
            response = self.get_response(request)
            if response.status_code != 200 or response.streaming:
                return response
            saved = {
                "body": response.content,
                "gzip": gzip.compress(response.content, 6),
                "type": response["Content-Type"],
                "language": response.get("Content-Language", ""),
                "age": response.get("Cache-Control") or f"public, max-age={seconds}",
            }
            cache.set(key, saved, seconds)
        return self.answer(request, saved)

    @staticmethod
    def answer(request, saved):
        packed = "gzip" in request.headers.get("Accept-Encoding", "") and len(saved["gzip"]) < len(saved["body"])
        response = HttpResponse(saved["gzip"] if packed else saved["body"], content_type=saved["type"])
        response["Content-Length"] = str(len(response.content))
        if packed:
            response["Content-Encoding"] = "gzip"
        if saved["language"]:
            response["Content-Language"] = saved["language"]
        response["Cache-Control"] = saved["age"]
        patch_vary_headers(response, VARY)
        return response

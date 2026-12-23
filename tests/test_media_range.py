"""🎬 Перемотка видео: сервер отдаёт нужный кусок файла."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"
from pathlib import Path
from django.conf import settings
settings.MEDIA_ROOT = tempfile.mkdtemp()          # до urls.py: папка читается при загрузке адресов
import django; django.setup()
settings.ALLOWED_HOSTS = ["*"]
from django.test import Client

ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)

DATA = bytes(i * 7 % 251 for i in range(300_000)); (Path(settings.MEDIA_ROOT) / "v.mp4").write_bytes(DATA)
def get(rng=None, path="/media/v.mp4", **h):
    r = Client().get(path, **({"HTTP_RANGE": rng} if rng else {}), **h); return r, (b"".join(r.streaming_content) if r.streaming else r.content)

r, b = get(); check(r.status_code == 200 and b == DATA and r["Accept-Ranges"] == "bytes", "без Range — весь файл")
when = r["Last-Modified"]
r, b = get("bytes=100000-"); check(r.status_code == 206 and b == DATA[100000:] and r["Content-Range"] == "bytes 100000-299999/300000", "перемотка на середину")
check(r["Content-Type"] == "video/mp4" and int(r["Content-Length"]) == len(b), "тип и длина верные")
r, b = get("bytes=0-1"); check(r.status_code == 206 and b == DATA[:2], "проба Safari: первые два байта")
r, b = get("bytes=5-150004"); check(b == DATA[5:150005], "кусок больше одного блока чтения")
r, b = get("bytes=-500"); check(b == DATA[-500:] and r["Content-Range"] == "bytes 299500-299999/300000", "последние 500 байт")
r, b = get("bytes=299990-999999"); check(b == DATA[299990:], "конец за границей файла")
r, b = get("bytes=300000-"); check(r.status_code == 416 and r["Content-Range"] == "bytes */300000", "начало за границей — 416")
for bad in ("bytes=-", "bytes=9-3", "bytes=0-1,5-6", "abc"): r, b = get(bad); check(r.status_code == 200 and b == DATA, f"{bad} — весь файл")
r, b = get("bytes=10-19", HTTP_IF_RANGE=when); check(r.status_code == 206, "файл не менялся — кусок")
r, b = get("bytes=10-19", HTTP_IF_RANGE="Mon, 01 Jan 2024 00:00:00 GMT"); check(r.status_code == 200, "файл заменили — целиком")
r, b = get("bytes=0-1", "/media/net.mp4"); check(r.status_code == 404, "нет файла — 404")
print(f"OK: {ok} проверок")

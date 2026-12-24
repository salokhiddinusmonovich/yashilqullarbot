"""Разовое удаление скриншотов: записи и картинки пропадают, баллы, ждущие регистрации, и чужие файлы остаются."""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"
import django; django.setup()
from django.conf import settings
import fakeredis, tgbot.services.lang as L
L._sync = r = fakeredis.FakeRedis(decode_responses=True)
from app_telegram.purge_proofs import purge
settings.MEDIA_ROOT = tempfile.mkdtemp(); M = Path(settings.MEDIA_ROOT)
for d in ("proofs", "thumbs/500/proofs", "thumbs/500/spots", "spots"):
    (M / d).mkdir(parents=True); (M / d / "a.jpg").write_bytes(b"x")
r.hset("proof:1", mapping={"status": "approved"}); r.zadd("proof:guest:5", {1: 1}); r.set("proof:seq", 1); r.hset("points:held", 5, 30); r.set("spot:1", 1)
try:
    purge(); raise SystemExit("удалили раньше переноса баллов")
except RuntimeError:
    assert r.exists("proof:1") and (M / "proofs/a.jpg").exists(); print("  ✓ баллы не перенесены — ничего не удаляем")
r.hset("proof:1", "credited", 1)
assert purge() == (3, 2) and not r.keys("proof:*") and not (M / "proofs").exists() and not (M / "thumbs/500/proofs").exists(); print("  ✓ записи и картинки удалены")
assert r.hget("points:held", 5) == "30" and r.exists("spot:1") and (M / "spots/a.jpg").exists() and (M / "thumbs/500/spots/a.jpg").exists(); print("  ✓ остальное на месте")
assert purge() == (0, 0); print("  ✓ второй запуск безвреден")
print("OK: 4 проверок")

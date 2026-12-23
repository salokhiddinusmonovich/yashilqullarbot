import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"
import django; django.setup()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, tgbot.services.lang as L
L._sync = fakeredis.FakeRedis(decode_responses=True)
from app_telegram.models import TGUser
from app_telegram.region_fix import fix_handwritten
ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)

rows = {"Toshkent shahar": "tashkent_s", "Toshkent Shahar ": "tashkent_s", "Toshkent": "tashkent_s", "Toshkent Shahri": "tashkent_s",
        "Tashkent shahar": "tashkent_s", "Samarqand": "samarkand", "Jizzax": "jizzakh", "Marg‘ilon shahar": "fargona", "Marg'ilon shahar": "fargona",
        "tashkent_v": "tashkent_v", "andijon": "andijon", "Mars": "Mars", "": "", None: None}
ids = {}
for i, reg in enumerate(rows):
    ids[reg] = TGUser.objects.create(tg_id=100 + i, fullname=f"U{i}", balance=7, region=reg).id
check(fix_handwritten() == 9, "исправлены только известные написания")
for reg, want in rows.items():
    check(TGUser.objects.get(id=ids[reg]).region == want, f"{reg!r} → {want!r}")
check(set(TGUser.objects.values_list("balance", flat=True)) == {7}, "баллы не тронуты")
old = L._sync.hgetall("region:fix:20261223")
check(len(old) == 9 and old[str(ids["Samarqand"])] == "Samarqand", "старые значения сохранены")
check(fix_handwritten() == 0 and L._sync.hgetall("region:fix:20261223") == old, "второй запуск ничего не меняет")
print(f"OK: {ok} проверок")

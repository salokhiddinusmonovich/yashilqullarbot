"""🏅 Волонтёр месяца: сумма одобренных скриншотов с 1-го числа, публичный список для сайта."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"
import django; django.setup()
from django.conf import settings; settings.ALLOWED_HOSTS = ["*"]
settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, tgbot.services.lang as L
L._sync = fakeredis.FakeRedis(decode_responses=True)
from django.test import Client
from django.utils import timezone
from app_telegram.models import TGUser
from app_telegram import proofs as PF
PF.ON = True  # скриншоты выключены в проде; проверяем код, включив на время теста

ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)

a = TGUser.objects.create(tg_id=11, fullname="Aziza", region="samarkand", phone="+998901111111")
b = TGUser.objects.create(tg_id=12, fullname="Bek", phone="+998902222222")
c = TGUser.objects.create(tg_id=13, fullname="Ciro")
r = L._sync
def add(pid, uid, pts, status, when):
    r.hset(f"proof:{pid}", mapping={"uid": uid, "tg": 0, "points": pts, "status": status, "created": int(when)})
    r.zadd("proof:all", {pid: when})
now = time.time()
month_start = timezone.make_aware(timezone.datetime.combine(timezone.localdate().replace(day=1), timezone.datetime.min.time())).timestamp()
add(1, a.id, 5, "approved", now - 60)
add(2, a.id, 5, "approved", now - 50)
add(3, b.id, 5, "approved", now - 3000)
add(4, b.id, 5, "approved", now - 2000)
add(5, b.id, 5, "new", now - 10)                 # ещё не одобрен — не считается
add(6, c.id, 5, "rejected", now - 10)            # отклонён — не считается
add(7, c.id, 50, "approved", month_start - 5)    # прошлый месяц — не считается

top = PF.month_top()
check([i["uid"] for i in top["items"]] == [b.id, a.id], "равные баллы — выше тот, кто набрал раньше; новые, отклонённые и прошлый месяц не считаются")
check(top["items"][0] == {"uid": b.id, "points": 10, "count": 2}, "баллы и число скриншотов")
resp = Client().get("/volunteers/month/", HTTP_ACCEPT_LANGUAGE="ru")
d = resp.json()
check(resp.status_code == 200 and d["month"] == timezone.localdate().strftime("%Y-%m") and [i["fullname"] for i in d["items"]] == ["Bek", "Aziza"], "публичный список для сайта")
check(d["items"][1]["region_label"] == "Самаркандская область" and "phone" not in str(d) and "tg_id" not in str(d), "регион на языке сайта, телефона и tg_id нет")
print(f"OK: {ok} проверок")

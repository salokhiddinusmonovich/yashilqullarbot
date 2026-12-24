"""🏅 Волонтёр месяца: больше всего мероприятий с 1-го числа, публичный список для сайта."""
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
from app_telegram.models import EcoProject, ProjectParticipation, TGUser
from app_telegram.dashboard import month_top

ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)

a = TGUser.objects.create(tg_id=11, fullname="Aziza", region="samarkand", phone="+998901111111")
b = TGUser.objects.create(tg_id=12, fullname="Bek", phone="+998902222222")
c = TGUser.objects.create(tg_id=13, fullname="Ciro")
first = timezone.make_aware(timezone.datetime.combine(timezone.localdate().replace(day=1), timezone.datetime.min.time()))
ev = lambda title, when: EcoProject.objects.create(title=title, date=when, location_name="x", region="samarkand")
one, two, was = ev("1", first), ev("2", first), ev("was", first - timezone.timedelta(minutes=5))
def come(u, p, status="attended"): ProjectParticipation.objects.create(user=TGUser.objects.get(pk=u.pk), project=p, status=status)
come(b, one); come(b, two); come(a, one)
come(a, two, "approved")         # записан, но не был — не считается
come(c, was)                     # прошлый месяц — не считается

top = month_top()
check([i["uid"] for i in top["items"]] == [b.id, a.id], "выше тот, кто был на большем числе; не пришедшие и прошлый месяц не считаются")
check(top["items"][0] == {"uid": b.id, "points": 20, "count": 2}, "баллы и число мероприятий")
resp = Client().get("/volunteers/month/", HTTP_ACCEPT_LANGUAGE="ru")
d = resp.json()
check(resp.status_code == 200 and d["month"] == timezone.localdate().strftime("%Y-%m") and [i["fullname"] for i in d["items"]] == ["Bek", "Aziza"], "публичный список для сайта")
check(d["items"][1]["region_label"] == "Самаркандская область" and "phone" not in str(d) and "tg_id" not in str(d), "регион на языке сайта, телефона и tg_id нет")
print(f"OK: {ok} проверок")

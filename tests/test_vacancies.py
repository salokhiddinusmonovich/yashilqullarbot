"""💼 Вакансии: отклик с сайта уходит всем основателям через бота, форма проверяется, спам режется."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"
import django; django.setup()
from django.conf import settings; settings.ALLOWED_HOSTS = ["*"]
settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
from django.core.management import call_command
from django.test import Client
call_command("migrate", run_syncdb=True, verbosity=0)
from app_telegram import telegram, vacancies as V
from app_telegram.models import TGUser
import tgbot.services.lang as L

ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)
sent = []
telegram.send_in_background = lambda msgs, on_done=None: sent.extend(msgs)
L.lang_of_sync = lambda tg: {1: "uz", 2: "ru"}.get(tg, "ru")

TGUser.objects.create(tg_id=1, fullname="F1", role=TGUser.Role.FOUNDER)
TGUser.objects.create(tg_id=2, fullname="F2", role=TGUser.Role.FOUNDER)
TGUser.objects.create(tg_id=3, fullname="Coord", role=TGUser.Role.COORDINATOR)
c = Client()
good = {"role": "mobilograph", "name": "Aziza <b>K</b>", "contact": "@aziza_k", "age": "19", "region": "samarkand",
        "about": "Telefonda montaj qilaman, 2 yil tajriba, CapCut va VN.", "link": "https://t.me/aziza_works"}
post = lambda d, ip="1.1.1.1": c.post("/vacancies/apply/", d, content_type="application/json", REMOTE_ADDR=ip)

r = post(good)
check(r.status_code == 200 and sorted(t for t, _ in sent) == [1, 2], "отклик ушёл обоим основателям, координатору нет")
uz, ru = dict(sent)[1], dict(sent)[2]
check("Mobilograf" in uz and "Мобилограф" in ru and "Samarqand viloyati" in ru, "каждому на его языке, с регионом")
check("&lt;b&gt;K&lt;/b&gt;" in ru and "<b>K</b>" not in ru and "@aziza_k" in ru, "имя экранировано, контакт как @username")
sent.clear()
check(post(good).status_code == 429 and not sent, "второй отклик за минуту с того же адреса — 429")
for field, bad in [("role", "boss"), ("name", "A"), ("contact", "hi"), ("age", "7"), ("region", "mars"), ("about", "short"), ("link", "javascript:x")]:
    r = post({**good, field: bad}, ip=f"2.2.2.{len(field)}{len(bad)}")
    assert r.status_code == 400 and r.json() == {"field": field}, (field, r.status_code, r.content)
check(not sent, "каждое плохое поле — 400 с его именем, ничего не отправлено")
check(post({**good, "contact": "+998 90 123 45 67", "age": "", "region": "", "link": ""}, ip="3.3.3.3").status_code == 200, "телефон вместо username, необязательные поля пустые")
sent.clear()
check(post({**good, "website": "http://spam"}, ip="4.4.4.4").status_code == 200 and not sent, "бот-спам с заполненным скрытым полем молча отброшен")
print(f"OK: {ok} проверок")

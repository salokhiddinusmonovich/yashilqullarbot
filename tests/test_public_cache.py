"""⚡ Готовые ответы для гостей сайта: быстро, на своём языке, и никогда не вошедшему."""
import os, sys, gzip, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"
import django; django.setup()
from datetime import timedelta
from django.conf import settings; settings.ALLOWED_HOSTS = ["*"]; settings.PUBLIC_CACHE_SECONDS = 60
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
call_command("migrate", run_syncdb=True, verbosity=0)
from API.authentication import CustomRefreshToken
from app_telegram.models import EcoProject, ProjectParticipation, TGUser

ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)

c = Client()
def get(path="/projects/", **h):
    with CaptureQueriesContext(connection, ) as q: r = c.get(path, **h)
    return r, len(q)

p = EcoProject.objects.create(title="Дерево", description="x", date=timezone.now() + timedelta(days=3), is_active=True)
u = TGUser.objects.create(tg_id=77, fullname="Ali"); ProjectParticipation.objects.create(user=u, project=p)
auth = {"HTTP_AUTHORIZATION": f"Bearer {CustomRefreshToken.for_tg_user(u).access_token}"}

r, n = get(HTTP_ACCEPT_LANGUAGE="ru"); check(r.status_code == 200 and n > 0 and r.json()[0]["title"] == "Дерево", "первый гость: ответ из базы")
r2, n = get(HTTP_ACCEPT_LANGUAGE="ru"); check(n == 0 and r2.content == r.content, "второй гость: тот же ответ, база не тронута")
r, n = get(HTTP_ACCEPT_LANGUAGE="en"); check(n > 0 and r["Content-Language"].startswith("en"), "другой язык — свой ответ")
r, _ = get(HTTP_ACCEPT_LANGUAGE="ru", HTTP_ORIGIN="https://yashilqollar.uz"); check(r["access-control-allow-origin"] == "*", "сайту с другого адреса ответ разрешён")
check("max-age=60" in r["Cache-Control"] and "Authorization" in r["Vary"], "браузер не перепутает гостя и вошедшего")
r, n = get(HTTP_ACCEPT_LANGUAGE="ru", **auth); check(n > 0 and r.json()[0]["is_joined"] is True, "вошедший видит свою запись")
check("public" not in r.get("Cache-Control", "") and "Authorization" in r["Vary"], "личный ответ не хранится как общий")
r, _ = get(HTTP_ACCEPT_LANGUAGE="ru"); check(r.json()[0]["is_joined"] is False, "после вошедшего гость не видит чужого")
p.title = "Лес"; p.save()
r, _ = get(HTTP_ACCEPT_LANGUAGE="ru"); check(r.json()[0]["title"] == "Дерево", "в течение минуты — готовый ответ")
r, _ = get(HTTP_ACCEPT_LANGUAGE="ru", **auth); check(r.json()[0]["title"] == "Лес", "вошедший видит правку сразу")
cache.clear(); r, _ = get(HTTP_ACCEPT_LANGUAGE="ru"); check(r.json()[0]["title"] == "Лес", "через минуту правку видят все")
for _ in range(30): EcoProject.objects.create(title="Tadbir", description="Bir xil matn", date=timezone.now(), is_active=True)
cache.clear(); r, _ = get(HTTP_ACCEPT_ENCODING="gzip"); plain, n = get()
check(r["Content-Encoding"] == "gzip" and json.loads(gzip.decompress(r.content)) == plain.json() and n == 0, "сжатый ответ распаковывается в тот же")
check(len(r.content) * 4 < len(plain.content) and "Content-Encoding" not in plain, "сжатый вчетверо меньше; кто не умеет — получает обычный")
r, _ = get("/projects/999999/"); check(r.status_code == 404, "ошибка не запоминается")
EcoProject.objects.create(id=999999, title="Yangi", description="x", date=timezone.now(), is_active=True)
r, _ = get("/projects/999999/"); check(r.status_code == 200, "появился — сразу открывается")
for path in ("/blog/", "/team/", "/team/groups/", "/team/regional-overview/", "/partners/", "/leaderboard/", "/stats/"):
    a, _ = get(path); b, n = get(path); check(a.status_code == b.status_code == 200 and n == 0, f"{path} — второй раз без базы")
r, n = get("/me/"); check(r.status_code in (401, 403) and "public" not in r.get("Cache-Control", ""), "личные адреса кэш не трогает")
print(f"OK: {ok} проверок")

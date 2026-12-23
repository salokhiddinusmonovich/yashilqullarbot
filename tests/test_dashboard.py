"""📊 Дашборды: личный кабинет (из чего баллы, место, что дальше, оценка мероприятия) и главная админки."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"
import django; django.setup()
from datetime import timedelta
from django.conf import settings; settings.ALLOWED_HOSTS = ["*"]
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, tgbot.services.lang as L
L._sync = r = fakeredis.FakeRedis(decode_responses=True)
import app_telegram.telegram as TG
sent = []
TG.send_in_background = lambda msgs, on_done=None: sent.extend(msgs)
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import Client
from django.utils import timezone
from API.authentication import CustomRefreshToken
from app_telegram import dashboard as D, impact, proofs as PF, referrals
from app_telegram.models import EcoProject, EventFeedback, ProjectParticipation, TGUser

ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)

now = timezone.now()
admin = TGUser.objects.create(tg_id=1, fullname="Boss", is_admin=True, region="samarkand")
a = TGUser.objects.create(tg_id=11, fullname="Aziza", region="samarkand", phone="+998901111111")
b = TGUser.objects.create(tg_id=12, fullname="Bek", region="samarkand")
c = TGUser.objects.create(tg_id=13, fullname="Ciro")
ev = lambda title, days, **k: EcoProject.objects.create(**{"title": title, "date": now + timedelta(days=days), "location_name": "x", "region": "samarkand", **k})
past, old, empty, soon, far = ev("Past", -3), ev("Old", -45), ev("Empty", -5), ev("Soon", 2, max_participants=10), ev("Far", 20, chat_link="https://t.me/x")
def come(u, p, status="attended"):
    return ProjectParticipation.objects.create(user=TGUser.objects.get(pk=u.pk), project=p, status=status)

r.set("ref:by:12", 11); r.sadd("ref:list:11", 12)
come(a, past); come(a, old); come(b, past); come(c, past, "approved"); come(b, empty, "approved")
def shot(pid, u, status, pts, days):
    ts = int(time.time() - days * 86400)
    r.hset(f"proof:{pid}", mapping={"uid": u.id, "tg": u.tg_id, "points": pts, "status": status, "created": ts, "photo": f"proofs/{pid}.jpg"})
    r.zadd("proof:all", {pid: ts}); r.zadd(f"proof:user:{u.id}", {pid: ts})
shot(1, a, "approved", 30, 1); shot(2, a, "new", 30, 3); shot(3, a, "rejected", 30, 1)
TGUser.objects.filter(pk=a.pk).update(balance=20 + 30 + referrals.BONUS + 7)          # 7 — «руками»
a.refresh_from_db(); b.refresh_from_db(); c.refresh_from_db()

d = D.user_dashboard(a)
src = {s["kind"]: s for s in d["sources"]}
friend = D._friends(a)[0][1]
check(src["event"] == {"kind": "event", "count": 2, "points": 20} and src["shot"]["points"] == 30, "баллы по мероприятиям и одобренным скриншотам")
check(sum(s["points"] for s in d["sources"]) == a.balance and src["other"]["points"] == 7 + 10 - friend, "сумма источников всегда равна балансу, остаток показан отдельно")
check(d["place"]["place"] == 1 and d["place"]["to_next"] is None and D.user_dashboard(b)["place"]["place"] == 2, "место как в рейтинге")
check(D.user_dashboard(b)["place"]["to_next"] == a.balance - b.balance + 1, "сколько баллов до следующего места")
check(D.user_dashboard(c)["place"] is None and D.user_dashboard(c)["sources"] == [], "без баллов — без места и без выдуманных источников")
check(len(d["activity"]) == 12 and d["activity"][-1]["month"] == timezone.localdate().strftime("%Y-%m"), "12 месяцев, текущий последний")
check(d["pending"] == 1 and d["level"]["left"] == 150 - a.balance and d["level"]["shots"] == -(-(150 - a.balance) // 30), "скриншот на проверке и сколько осталось до уровня")
kinds = [x["kind"] for x in d["next"]]
check(kinds == ["rate", "join", "profile", "shot", "friend"], f"следующие шаги по важности {kinds}")
check(d["next"][0]["title"] == "Past" and d["next"][1]["title"] == "Soon" and d["next"][1]["n"] == 2, "оценить последнее, записаться на ближайшее")
check([x["kind"] for x in D.user_dashboard(c)["next"]][0] == "region", "без региона — сначала указать регион")

from tgbot.services.birthdays import POINTS as GIFT
c.birth_date = (timezone.localdate() - timedelta(days=1)).replace(year=2008); c.save()
y = (timezone.localdate() - timedelta(days=1)).year
r.set(f"bday:gift:{y}:{c.id}", 1); TGUser.objects.filter(pk=c.pk).update(balance=GIFT); c.refresh_from_db()
check(D.user_dashboard(c)["sources"] == [{"kind": "birthday", "count": 1, "points": GIFT}] and "age" not in D.missing_fields(c), "подарок на день рождения виден отдельно, дата заменяет возраст")

cl = Client()
check(cl.get("/webapp/dashboard/").status_code == 401, "без входа не отдаём")
H = lambda u: {"HTTP_AUTHORIZATION": f"Bearer {CustomRefreshToken.for_user_obj(u).access_token}"}
check(cl.get("/webapp/dashboard/", **H(a)).json()["balance"] == a.balance, "GET /webapp/dashboard/")
rate = lambda u, p, n, **k: cl.post(f"/webapp/events/{p.id}/rate/", {"rating": n, **k}, content_type="application/json", **H(u))
check(rate(a, past, 9).status_code == 400, "оценка только 1–5")
check(rate(c, past, 5).json()["result"] == "not_allowed" and not EventFeedback.objects.exists(), "кто не был, оценить не может")
sent.clear()
x = rate(a, past, 2, comment="<b>плохо</b>").json()
check(x["result"] == "ok" and "rate" not in [s["kind"] for s in x["dashboard"]["next"]], "оценка сохранена, шаг пропал")
check([i for i, _ in sent] == [1] and "&lt;b&gt;" in sent[0][1], "админу пришло сообщение, текст экранирован")
check(rate(a, past, 5).json()["result"] == "not_allowed" and EventFeedback.objects.get().rating == 2, "второй раз не меняется")
check(rate(a, old, 5).json()["result"] == "not_allowed", "старые мероприятия уже не оценивают")

cache.clear()
m = D.admin_dashboard(30)
card = {x["key"]: x for x in m["cards"]}
check((card["visits"]["n"], card["visits"]["was"], card["visits"]["diff"]) == (2, 1, 1), "посещения и сравнение с прошлым периодом")
check(card["show"]["n"] == 67, "дошли 2 из 3 (мероприятие без отметок не считается)")
check(card["shots"]["n"] == 1 and card["events"]["n"] == 1 and card["active"]["n"] == 2, "скриншоты, мероприятия, активные")
todo = {x["key"]: x for x in m["todo"]}
check(todo["proofs"]["n"] == 1 and todo["proofs"]["hours"] in (71, 72), "скриншот ждёт трое суток")
check([e["title"] for e in todo["unchecked"]["events"]] == ["Empty"] and [e["title"] for e in todo["noresult"]["events"]] == ["Past"], "никого не отметили / нет итогов")
check([e["title"] for e in todo["nogroup"]["events"]] == ["Soon"] and todo["low"]["n"] == 1 and todo["badfb"]["n"] == 1 and todo["noregion"]["n"] == 1, "группа, мало записей, низкая оценка, без региона")
check([s["n"] for s in m["funnel"]["steps"]] == [4, 3, 2, 1, 0], "путь волонтёра")
check(m["top"][0]["name"] == "Aziza" and m["top"][0]["points"] == 40, "лучшие за период")
for days in D.PERIODS:
    x = D.admin_dashboard(days)
    check(sum(i["n"] for i in x["visits"]) == next(i["n"] for i in x["cards"] if i["key"] == "visits") and sum(i["n"] for i in x["signups"]) == 4, f"графики за {days} дн. сходятся с цифрами")

User.objects.create_superuser("root", "r@x.uz", "pw")
cl.login(username="root", password="pw")
for lang in ("uz", "ru", "en"):
    cl.cookies[settings.LANGUAGE_COOKIE_NAME] = lang
    html = cl.get("/admin/?days=90").content.decode()
    check("Past" in html and "dash_" not in html and "{%" not in html, f"главная админки, {lang}")
check(cl.get("/admin/?days=abc").status_code == 200, "мусор в адресе не роняет")
check("u-act" in cl.get(f"/admin/app_telegram/tguser/{a.id}/change/").content.decode(), "карточка волонтёра открывается")
check(cl.get("/admin/app_telegram/tguser/?region__isnull=True").status_code == 200, "список без региона")
check(cl.get("/admin/app_telegram/tguser/add/").status_code == 200 and cl.get("/admin/app_telegram/ecoproject/add/").status_code == 200, "формы добавления")

impact.save(past.id, by_tg=1, bags=4)
url = f"/admin/app_telegram/ecoproject/{past.id}/change/"
loc = timezone.localtime(past.date)
form = {"title": "Past", "date_0": loc.strftime("%Y-%m-%d"), "date_1": loc.strftime("%H:%M:%S"), "location_name": "x", "region": "samarkand", "is_active": "on",
        "max_participants": 100, "res_kg": "12.5", "res_bags": "4", "res_trees": "",
        "gallery_images-TOTAL_FORMS": 0, "gallery_images-INITIAL_FORMS": 0}
resp = cl.post(url, form)
check(resp.status_code == 302 and impact.get(past.id)["kg"] == 12.5 and impact.get(past.id)["bags"] == 4, "итоги мероприятия из админки, введённое в боте цело")
cache.clear()
check("noresult" not in {x["key"] for x in D.admin_dashboard(30)["todo"]}, "после итогов дело пропало из списка")

# ── вид админки: меню, свои страницы, вход, стартовая ──
from django.urls import reverse
home = cl.get("/admin/").content.decode()
P = "admin:app_telegram_projectparticipation_"
check(all(reverse(P + n) in home for n in ("report", "certificate", "proofs", "spots", "assistant")), "все свои страницы есть в меню")
check(all(cl.get(reverse(P + n)).status_code == 200 for n in ("report", "certificate", "proofs", "spots", "assistant")), "и все открываются")
check(cl.get(f"/admin/app_telegram/tguser/{c.id}/delete/").status_code == 200, "страница удаления")
helper = User.objects.create_user("helper", password="x", is_staff=True)
hc = Client(); hc.force_login(helper)
side = hc.get("/admin/").content.decode().split('id="side"')[1].split("</aside>")[0]
check("/admin/app_telegram/" not in side and "/admin/auth/" not in side, "без прав в меню нет чужих разделов")
check('id="login-form"' in Client().get("/admin/login/").content.decode(), "страница входа")
TGUser.objects.create(tg_id=77, fullname="Dono", region="Samarqand"); cache.clear()
start = Client().get("/?lang=ru")
check(start.context["stats"]["regions"] == 1 and "/api/docs/" not in start.content.decode(), "стартовая: регион, вписанный руками, не прибавляет регионов")
print(f"OK: {ok} проверок")

"""🎂 Дата рождения: разбор, возраст, шаг регистрации, профиль Mini App и сайта, приватность, безопасное добавление колонки."""
import os, sys, asyncio, json, pathlib
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"; os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"; os.environ["SHOT_ONLY"] = "0"
import django; django.setup()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, fakeredis.aioredis, tgbot.services.lang as L
srv = fakeredis.FakeServer(); L._sync = fakeredis.FakeRedis(server=srv, decode_responses=True); L._async = fakeredis.aioredis.FakeRedis(server=srv, decode_responses=True)
from django.db import connection
from django.utils import timezone
from rest_framework.test import APIRequestFactory, force_authenticate
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from API.api import ProfileView
from API.serializers import LeaderboardEntrySerializer, RegionTeamMemberSerializer
from API.webapp import MeView
from app_telegram import birth, schema
from app_telegram.models import TGUser
from tgbot.handlers import register as R, shot_only
ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)

D = date(2008, 3, 15)
check(all(birth.parse(s) == D for s in ("15.03.2008", " 15/3/2008 ", "15 03 2008", "15-03-2008", "15032008", "2008-03-15", "15.03.2008 г.", "15.03.08", "15 mart 2008", "15-mart 2008 yil", "2008-yil 15-mart", "2008 yil 15 martda", "15 марта 2008 года", "15 март 2008", "March 15, 2008", "Tug'ilgan kunim 15.03.2008")), "дату понимаем в разных видах")
check(not any(birth.parse(s) for s in ("18", "31.02.2008", "15 mart", "mart", "15.03", "901234567", "+998 90 123 45 67", "15.13.2008", "привет", "", None, "15.03.1850", f"01.01.{timezone.localdate().year + 1}")), "возраст, несуществующие и будущие даты не принимаем")
check(birth.parse("1.5.95") == date(1995, 5, 1) and birth.parse("7 may 1999") == date(1999, 5, 7), "год двумя цифрами")
check(all(birth.looks_like(s) for s in ("15 mart", "15.03", "31.02.2008")) and not any(birth.looks_like(s) for s in ("salom", "17", "+998 90 123 45 67", "mayli", "/start 15.03.2008", "")), "дату с ошибкой узнаём, обычные слова — нет")
check((birth.age_on(D, date(2026, 3, 14)), birth.age_on(D, date(2026, 3, 15))) == (17, 18), "возраст меняется ровно в день рождения")
check(birth.age_on(date(2008, 2, 29), date(2026, 2, 28)) == 17 and birth.age_on(date(2008, 2, 29), date(2026, 3, 1)) == 18, "29 февраля")

OUT = []
async def fake_send(self, chat_id, text, *a, **k): OUT.append(text)
async def fake_dl(self, fid, destination=None, **k): raise RuntimeError('нет сети')
Bot.send_message = fake_send; Bot.download_file_by_id = fake_dl
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw", parse_mode="HTML")
dp = Dispatcher(bot, storage=MemoryStorage()); R.register_register(dp)
async def no_guide(m): pass
R.send_guide = no_guide
def feed(text=None, **extra):
    OUT.clear()
    msg = {"message_id": 1, "date": 0, "chat": {"id": 50, "type": "private"}, "from": {"id": 50, "is_bot": False, "first_name": "U"}, **extra}
    if text: msg["text"] = text
    async def go():
        Dispatcher.set_current(dp); Bot.set_current(bot)
        await dp.process_update(types.Update(**{"update_id": 1, "message": msg}))
        st = dp.current_state(chat=50, user=50); return await st.get_state(), await st.get_data()
    return asyncio.run(go())
from tgbot.i18n import region_label, variants
feed(sorted(variants("btn_register"))[0]); st, _ = feed("Aziza Karimova")
check(st == "RegisterState:birth_date" and "15.03.2008" in OUT[0], "после имени бот спрашивает дату рождения с примером")
st, _ = feed("17"); check(st == "RegisterState:birth_date" and "15.03.2008" in OUT[0], "написали возраст → просим дату ещё раз")
st, data = feed("15.03.2008"); json.dumps(data)
check(st == "RegisterState:email" and data["birth_date"] == "2008-03-15", "дата принята, в Redis ложится строкой")
for answer in ("aziza@example.com", region_label("jizzakh", "uz"), "JDPU", "Yo'q"): feed(answer)
st, _ = feed(photo=[{"file_id": "f", "file_unique_id": "f", "width": 9, "height": 9}])
check(st == "RegisterState:phone", "остальные вопросы анкеты идут как раньше")
feed(contact={"phone_number": "+998901234567", "first_name": "U", "user_id": 50})
u = TGUser.objects.get(tg_id=50)
check(u.birth_date == D and u.age is None and u.current_age == birth.age_on(D), "регистрация сохранила дату, возраст считается")

old = TGUser.objects.create(tg_id=60, fullname="Eski", age=20)
check(old.birth_date is None and old.current_age == 20, "у прежних волонтёров остаётся указанный ими возраст")
f = APIRequestFactory()
def call(view, user, data=None):
    r = f.get("/") if data is None else f.patch("/", data, format="json")
    force_authenticate(r, user=user); resp = view.as_view()(r); resp.render() if hasattr(resp, "render") else None; user.refresh_from_db(); return resp
check(call(MeView, old, {"age": 21}).status_code == 200 and old.age == 21, "Mini App без поля даты работает как раньше")
r = call(MeView, old, {"birth_date": "2008-03-15", "age": 55})
check(r.status_code == 200 and old.birth_date == D and old.current_age == birth.age_on(D), "Mini App: дата важнее присланного возраста")
check(call(MeView, old, {"birth_date": "2030-01-01"}).data["errors"] == {"birth_date": "invalid"} and old.birth_date == D, "Mini App: будущая дата — ошибка, старая цела")
r = call(ProfileView, old); check(r.data["birth_date"] == "2008-03-15" and r.data["age"] == birth.age_on(D), "сайт: свой профиль с датой и возрастом")
check(call(ProfileView, old, {"birth_date": "2030-01-01"}).status_code == 400, "сайт: будущая дата — ошибка")
check(call(MeView, old, {"birth_date": ""}).status_code == 200 and old.birth_date is None, "дату можно убрать")
public = {*LeaderboardEntrySerializer(u).data, *RegionTeamMemberSerializer(u).data}
check(not public & {"birth_date", "age"}, "рейтинг и команда: ни даты, ни возраста")

from django.contrib.auth.models import User
from django.test import Client
c = Client(HTTP_HOST="localhost"); c.force_login(User.objects.create_superuser("a", "a@a.uz", "x"))
html = c.get(f"/admin/app_telegram/tguser/{u.id}/change/", follow=True).content.decode()
check('name="birth_date"' in html and 'name="age"' not in html, "админка: дата редактируется, возраст считается")
check(c.get("/admin/app_telegram/tguser/add/", follow=True).status_code == 200, "админка: форма нового пользователя открывается")

check(schema.ensure_columns() == [], "колонка есть → ничего не делаем")
with connection.cursor() as cur: cur.execute('ALTER TABLE app_telegram_tguser DROP COLUMN birth_date')
call_command("ensure_schema"); old.refresh_from_db()
check(old.fullname == "Eski" and old.age == 21 and old.birth_date is None, "старая база: колонка добавлена, данные целы")
import importlib, unittest.mock as um
with um.patch.dict(os.environ): os.environ.pop("SHOT_ONLY"); check(importlib.reload(shot_only).ON, "по умолчанию бот по-прежнему только принимает скриншоты")
print(f"OK: {ok} проверок")

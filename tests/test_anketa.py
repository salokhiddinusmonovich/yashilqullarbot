"""📝 Анкета: дата рождения и возраст, регистрация, «Дополнить профиль», профиль Mini App и сайта, приватность, добавление колонок."""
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
from app_telegram import anketa, birth, districts, schema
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

names = {"  aziza   karimova ": "Aziza Karimova", "SALOM ALIYEV": "Salom Aliyev", "Oʻktam Gʻaniyev": "Oʻktam Gʻaniyev", "O'tkir G'ulomov": "O'tkir G'ulomov", "Анна-Мария Ли": "Анна-Мария Ли",
         "123": None, "Aziza": None, "Aziza 2008": None, "a b": None, "": None, "@nick name": None}
check(all(anketa.clean_name(k) == v for k, v in names.items()), "имя: нужны имя и фамилия буквами")
phones = {"90 123-45-67": "+998901234567", "+998 (90) 123 45 67": "+998901234567", "998901234567": "+998901234567", "123": None, "мама": None}
check(all(anketa.clean_phone(k) == v for k, v in phones.items()), "телефон приводится к одному виду")
check(set(districts.DISTRICTS) == set(TGUser.Region.values) and all(len(uz) <= 100 for r in districts.DISTRICTS.values() for uz, _ in r), "районы есть для каждого региона")

from io import BytesIO
from PIL import Image
OUT, KB = [], []
async def fake_send(self, chat_id, text, *a, reply_markup=None, **k): OUT.append(text); KB.append(reply_markup)
async def fake_dl(self, fid, destination=None, **k):
    if fid == "bad": raise RuntimeError("нет сети")
    Image.new("RGB", (9, 9)).save(destination, "JPEG")
async def _nop(self, *a, **k): return True
Bot.send_message = fake_send; Bot.download_file_by_id = fake_dl; Bot.answer_callback_query = _nop
from django.conf import settings; settings.MEDIA_ROOT = __import__("tempfile").mkdtemp()
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw", parse_mode="HTML")
bot["config"] = type("Cfg", (), {"tg_bot": type("TB", (), {"admin_ids": []})})   # в бою config есть всегда; инструкция проверяет по нему админов
dp = Dispatcher(bot, storage=MemoryStorage()); R.register_register(dp)
from tgbot.i18n import OCCUPATIONS, TEXTS, region_label, t, variants
def _run(uid, **update):
    OUT.clear(); KB.clear()
    async def go():
        Dispatcher.set_current(dp); Bot.set_current(bot)
        await dp.process_update(types.Update(update_id=1, **update))
        st = dp.current_state(chat=uid, user=uid); d = await st.get_data(); json.dumps(d); return await st.get_state(), d
    return asyncio.run(go())
def feed(text=None, uid=50, **extra):
    msg = {"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"}, "from": {"id": uid, "is_bot": False, "first_name": "U", "username": f"u{uid}"}, **extra}
    if text: msg["text"] = text
    return _run(uid, message=msg)
def tap(code, uid):
    return _run(uid, callback_query={"id": "1", "chat_instance": "1", "data": code, "from": {"id": uid, "is_bot": False, "first_name": "U"},
                                     "message": {"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"}}})
def buttons(): return [b.text if hasattr(b, "text") else b["text"] for row in KB[0].keyboard for b in row]
START, BACK, SKIP, STOP = (t(k) for k in ("btn_register", "btn_back", "btn_skip", "btn_more_stop"))
PHOTO = lambda fid: {"photo": [{"file_id": fid, "file_unique_id": fid, "width": 9, "height": 9}]}
today = timezone.localdate(); adult = date(today.year - 20, 1, 1); dmy = lambda d: d.strftime("%d.%m.%Y")

feed(START); check(OUT[0].startswith("<b>1/6</b>"), "взрослому — 6 вопросов")
feed("123"); check(OUT[0] == t("reg_bad_name"), "имя «123» не принимаем")
feed("Aziza Karimova"); feed("17"); check(OUT[0] == t("reg_bad_birth"), "написали возраст → просим дату ещё раз")
feed(dmy(adult)); check(OUT[0].startswith("<b>3/6</b>") and region_label("jizzakh", "uz") in buttons(), "дальше регион")
feed("Марс"); check(OUT[0] == t("use_buttons"), "регион только кнопкой")
feed(region_label("jizzakh", "ru")); check("Zomin tumani" in buttons() and "Urgut tumani" not in buttons(), "районы только своего региона")
feed(BACK); check(OUT[0].startswith("<b>3/6</b>"), "«Назад» возвращает к прошлому вопросу")
feed(region_label("samarkand", "uz")); feed("Zomin tumani"); check(OUT[0] == t("use_buttons"), "район чужого региона не принимаем")
feed("Ургутский район"); feed(OCCUPATIONS["school"][0])
feed(contact={"phone_number": "+998900000000", "first_name": "X", "user_id": 999}); check(OUT[0] == t("reg_other_phone") and not TGUser.objects.filter(tg_id=50).exists(), "чужой номер не принимаем, до конца анкеты в базе ничего")
st, _ = feed(contact={"phone_number": "998901234567", "first_name": "U", "user_id": 50})
u = TGUser.objects.get(tg_id=50)
check((u.fullname, u.birth_date, u.region, u.district, u.occupation, u.phone, u.email, u.age, u.username) ==
      ("Aziza Karimova", adult, "samarkand", "Urgut tumani", "school", "+998901234567", None, None, "u50") and st is None, "всё сохранилось, email не нужен")
check(OUT[0] == t("reg_done") and OUT[-1] == t("more_offer"), "в конце предлагаем дополнить профиль")
feed(START); check(OUT[0] == t("reg_already"), "второй раз регистрироваться нельзя")

tap("reg:more", 50); check(t("reg_ask_education") in OUT[0] and OUT[0].startswith("<b>1/3</b>"), "«Дополнить профиль»: только то, чего не хватает")
feed("JDPU"); feed(**PHOTO("bad")); check(OUT[0] == t("reg_photo_failed"), "фото не скачалось → можно повторить")
feed(**PHOTO("ok")); st, _ = feed(SKIP); u.refresh_from_db(); check(u.education_place == "JDPU" and u.photo and not u.experience and st is None and OUT[0] == t("more_done"), "ответы сохраняются сразу, вопрос можно пропустить")
TGUser.objects.create(tg_id=52, fullname="Saytdan Kirgan", username="x")
tap("reg:finish", 52); check(OUT[0].startswith("<b>1/5</b>") and t("reg_ask_birth") in OUT[0], "вошёл через сайт → спрашиваем только недостающее")
st, _ = feed(STOP, 52); check(OUT[0] == t("reg_bad_birth"), "в обязательной части «Хватит» не работает")
for k, v in TEXTS.items():
    if k.startswith(("reg_", "more_", "login_", "btn_more", "btn_login")): assert all(v.get(l) for l in ("uz", "ru", "en")), k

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
r = call(MeView, old, {"region": "jizzakh", "district": "Zomin tumani", "occupation": "school"})
check(r.status_code == 200 and (old.district, old.occupation) == ("Zomin tumani", "school"), "Mini App: район и занятие сохраняются")
check(set(call(MeView, old, {"district": "Urgut tumani", "occupation": "king"}).data["errors"]) == {"district", "occupation"}, "Mini App: неверные значения — ошибки")
check(call(MeView, old, {"region": "navoi"}).status_code == 200 and old.district is None, "Mini App: сменил регион → район сброшен")
check(call(ProfileView, old, {"district": "Zomin tumani"}).status_code == 400 and call(ProfileView, old, {"district": "Navoiy shahri"}).data["district"] == "Navoiy shahri", "сайт: те же правила")
check(call(ProfileView, old, {"region": "jizzakh"}).status_code == 200 and old.district is None, "сайт: сменил регион → район сброшен")
from API.webapp import ProfileOptionsView
o = ProfileOptionsView.as_view()(f.get("/", {"region": "tashkent_s"}, HTTP_ACCEPT_LANGUAGE="ru")).data
check(len(o["districts"]) == 12 and ["Chilonzor tumani", "Чиланзарский район"] in o["districts"] and len(o["occupations"]) == 5, "списки районов и занятий для приложения")
check(call(MeView, old, {"birth_date": ""}).status_code == 200 and old.birth_date is None, "дату можно убрать")
public = {*LeaderboardEntrySerializer(u).data, *RegionTeamMemberSerializer(u).data}
check(not public & {"birth_date", "age", "district"}, "рейтинг и команда: ни даты, ни возраста, ни района")

from django.contrib.auth.models import User
from django.test import Client
c = Client(HTTP_HOST="localhost"); c.force_login(User.objects.create_superuser("a", "a@a.uz", "x"))
html = c.get(f"/admin/app_telegram/tguser/{u.id}/change/", follow=True).content.decode()
check('name="birth_date"' in html and 'name="age"' not in html, "админка: дата редактируется, возраст считается")
check(c.get("/admin/app_telegram/tguser/add/", follow=True).status_code == 200, "админка: форма нового пользователя открывается")

check(schema.ensure_columns() == [], "колонка есть → ничего не делаем")
with connection.cursor() as cur: [cur.execute(f'ALTER TABLE {t_} DROP COLUMN {c_}') for t_, c_, _ in schema.COLUMNS]
call_command("ensure_schema"); old.refresh_from_db()
check(old.fullname == "Eski" and old.age == 21 and old.birth_date is None, "старая база: колонки добавлены, данные целы")
import importlib, unittest.mock as um
with um.patch.dict(os.environ): os.environ.pop("SHOT_ONLY"); check(importlib.reload(shot_only).ON, "по умолчанию бот по-прежнему только принимает скриншоты")
print(f"OK: {ok} проверок")

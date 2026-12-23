"""🚶 Весь путь нового человека в обычном режиме, через настоящий диспетчер бота со всеми обработчиками и middleware."""
import os, sys, asyncio
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"; os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"; os.environ["SHOT_ONLY"] = "0"
import django; django.setup()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, fakeredis.aioredis, tgbot.services.lang as L
srv = fakeredis.FakeServer(); L._sync = fakeredis.FakeRedis(server=srv, decode_responses=True); L._async = fakeredis.aioredis.FakeRedis(server=srv, decode_responses=True)
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from app_telegram import referrals
from app_telegram.models import TGUser
from tgbot.i18n import LANG_BUTTON, OCCUPATIONS, region_label, t
from tgbot.services import subscription as S
import bot as B
ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)
OUT = []
async def fake_send(self, chat_id, text, *a, reply_markup=None, **k): OUT.append((text, reply_markup))
async def _nop(self, *a, **k): return True
# картинка с подписью (tgbot/services/cards.py) записывается так же, как текст
async def fake_photo(self, chat_id, photo, caption=None, **k): return await fake_send(self, chat_id, caption or "", **k)
Bot.send_message = fake_send; Bot.send_photo = fake_photo; Bot.edit_message_text = Bot.answer_callback_query = Bot.edit_message_reply_markup = _nop
async def member(*a, **k): return True
S.check = member
class Cfg:
    class misc: miniapp_url = "https://app.yashilqollar.uz"
    class tg_bot: admin_ids = []
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw", parse_mode="HTML"); bot["config"] = Cfg
dp = Dispatcher(bot, storage=MemoryStorage())
B.register_all_middlewares(dp, Cfg); B.register_all_filters(dp); B.register_all_handlers(dp)
def run(**u):
    OUT.clear(); Dispatcher.set_current(dp); Bot.set_current(bot)
    async def go(): await dp.process_update(types.Update(update_id=1, **u)); await asyncio.sleep(0.05)
    asyncio.run(go())
def who(uid): return {"id": uid, "is_bot": False, "first_name": "Nick", "language_code": "ru", "username": f"u{uid}"}
def say(uid, text=None, **x):
    m = {"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"}, "from": who(uid), **x}
    if text: m["text"] = text; m["entities"] = [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}] if text.startswith("/") else []
    run(message=m)
def tap(uid, data): run(callback_query={"id": "1", "chat_instance": "1", "data": data, "from": who(uid), "message": {"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"}}})
def texts(): return [x[0] for x in OUT]
def codes(): return [b.callback_data for _, kb in OUT if isinstance(kb, types.InlineKeyboardMarkup) for row in kb.inline_keyboard for b in row]
def labels(i=0): return [b if isinstance(b, str) else b["text"] for row in OUT[i][1].keyboard for b in row]

friend = TGUser.objects.create(tg_id=9, fullname="Do'st Do'stov", phone="+998901111111", region="navoi")
say(10, "/start ref_9"); check("setlang:ru" in codes(), "/start: сначала язык")
tap(10, "setlang:ru"); check(codes() == ["acc_has_website", "acc_new_user"], "есть ли аккаунт на сайте")
tap(10, "acc_new_user"); check(t("btn_register", "ru") in labels(), "кнопка «Регистрация»")
say(10, t("btn_register", "ru")); check("<b>1/6</b>" in texts()[0] and "имя и фамилию" in texts()[0], "анкета началась на русском")
say(10, "Азиза Каримова"); say(10, "15 марта 2008"); check("<b>3/6</b>" in texts()[0], "дату ловит анкета, а не ответ на рассылку")
say(10, LANG_BUTTON); check("setlang:uz" in codes(), "язык можно сменить посреди анкеты")
tap(10, "setlang:uz"); check("<b>3/6</b>" in texts()[0] and region_label("jizzakh", "uz") in labels(), "и вопрос повторяется на новом языке")
say(10, region_label("jizzakh", "uz")); say(10, "Zomin tumani"); say(10, OCCUPATIONS["school"][0])
check("<b>6/6</b>" in texts()[0] and OUT[0][1].keyboard[0][0].request_contact, "последний вопрос — телефон кнопкой")
say(10, contact={"phone_number": "+998901234567", "first_name": "U", "user_id": 10})
u = TGUser.objects.get(tg_id=10)
check((u.fullname, u.birth_date, u.region, u.district, u.occupation, u.phone, u.username) == ("Азиза Каримова", date(2008, 3, 15), "jizzakh", "Zomin tumani", "school", "+998901234567", "u10"), "всё сохранено, ник взят из Telegram")
check(texts()[0] == t("reg_done", "uz") and t("btn_events", "uz") in labels() and "reg:more" in codes(), "меню и предложение дополнить профиль")
check(referrals.stats(9)["invited"] == 1, "приглашение друга не потерялось")
say(10, "/start"); check("Азиза" in texts()[0] and t("btn_events", "uz") in labels(), "повторный /start — сразу меню")
tap(10, "reg:more"); say(10, "JDPU"); say(10, "/start"); check("Азиза" in texts()[0], "/start выходит из анкеты в любой момент")
u.refresh_from_db(); check(u.education_place == "JDPU", "отвеченное осталось")

old = TGUser.objects.create(tg_id=20, fullname="Eski Odam", phone="+998901111112", region="navoi", age=20)
L._sync.sadd("bday:asked", 20)
say(20, "1.5.2004"); old.refresh_from_db(); check(old.birth_date == date(2004, 5, 1) and t("btn_events", "uz") in labels() and "reg:more" in codes(), "ответ на рассылку: дата сохранена, меню вернулось")
say(30, "1.5.2004"); check(codes() == ["acc_has_website", "acc_new_user"] and not TGUser.objects.filter(tg_id=30).exists(), "дата от незнакомого — начинаем регистрацию")
half = TGUser.objects.create(tg_id=40, fullname="Saytdan Kirgan")
say(40, "/start"); check("reg:finish" in codes(), "вошёл через сайт, анкеты нет — просим закончить")
tap(40, "reg:finish"); check("<b>1/5</b>" in texts()[0], "только недостающие вопросы, имя уже есть")
print(f"OK: {ok} проверок")

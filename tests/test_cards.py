"""🖼 Картинки бота: рисуются на всех языках и во все сезоны, QR читается, при сбое уходит текст; старые кнопки меню работают."""
import os, sys, asyncio
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"; os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
import django; django.setup()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, fakeredis.aioredis, tgbot.services.lang as L
srv = fakeredis.FakeServer(); L._sync = fakeredis.FakeRedis(server=srv, decode_responses=True); L._async = fakeredis.aioredis.FakeRedis(server=srv, decode_responses=True)
from PIL import Image
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.utils import exceptions
from app_telegram.models import TGUser
from tgbot.i18n import LANGS, OLD_LABELS, t
from tgbot.keyboards import reply
from tgbot.services import cards as C
import zxingcpp
import bot as B
ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)

LONG, LINK = "Abdurahmonova Shahzodaxon Muhammadamin qizi", "https://t.me/yashilqollarbot?start=qr_6209973910"
ARGS = {"hello": {}, "shot": {"pts": 30}, "points": {"pts": 30, "balance": 1230}, "invite": {"bonus": 10}, "events": {}, "about": {"count": "4000+"},
        "profile": dict(name=LONG, line="Koordinator · Toshkent shahri", balance=110, attended=8, levels=("a", "b", "c")), "qr": dict(link=LINK, name=LONG)}
check(set(ARGS) == set(C.SCENES), "проверены все картинки")
for when in ("newyear", "winter", "spring", "summer", "autumn"):
    for scene, kw in ARGS.items():
        for lang in LANGS if when == "newyear" else ("ru",):
            img = Image.open(C.SCENES[scene](lang=lang, when=when, **kw)); assert img.format == "JPEG" and min(img.size) >= 960, (scene, when, lang)
    check(zxingcpp.read_barcodes(Image.open(C.qr("uz", LINK, when=when)))[0].text == LINK, f"{when}: все картинки рисуются, QR читается")
small = Image.open(C.qr("uz", LINK, when="newyear")); small.thumbnail((400, 500)); check(zxingcpp.read_barcodes(small)[0].text == LINK, "QR читается и с маленького экрана")
check([C.season(date(*d)) for d in ((2026, 12, 19), (2026, 12, 20), (2027, 1, 10), (2027, 1, 11), (2027, 3, 1), (2027, 9, 1))] == ["winter", "newyear", "newyear", "winter", "spring", "autumn"], "сезоны меняются сами, как на сайте")
check([C.points_word(n, "ru") for n in (1, 3, 5, 11, 21, 112)] == ["балл", "балла", "баллов", "баллов", "балл", "баллов"], "окончания")
for b in (-5, 0, 149, 150, 300, 99999): C.profile("ru", "—", "Волонтёр", b, 0, ("a", "b", "c"), photo="/нет/такого.jpg")
check(True, "профиль без имени, без фото и с любым балансом рисуется")

LOG, FAIL = [], []
async def send_photo(self, chat_id, photo, caption=None, reply_markup=None, **k):
    if FAIL: raise FAIL[0]
    LOG.append(("photo", photo, caption, reply_markup)); return types.Message(message_id=5, photo=[types.PhotoSize(file_id="ID", file_unique_id="ID", width=1, height=1)])
async def send_message(self, chat_id, text, *a, reply_markup=None, **k): LOG.append(("text", None, text, reply_markup))
async def get_me(self): return types.User(id=1, is_bot=True, first_name="B", username="yashilqollarbot")
Bot.send_photo, Bot.send_message, Bot.get_me = send_photo, send_message, get_me
class Cfg:
    class misc: miniapp_url = "https://app.yashilqollar.uz"
    class tg_bot: admin_ids = []
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"); bot["config"] = Cfg
def go(coro): LOG.clear(); return asyncio.run(coro)
go(C.send_to(bot, 1, "shot", "hi", lang="uz", pts=30)); check(isinstance(LOG[0][1], types.InputFile) and LOG[0][2] == "hi", "первый раз картинка загружается")
go(C.send_to(bot, 1, "shot", "hi", lang="uz", pts=30)); check(LOG[0][1] == "ID", "второй раз уходит по file_id")
go(C.send_to(bot, 1, "points", "hi", lang="uz", pts=30, balance=5)); go(C.send_to(bot, 1, "points", "hi", lang="uz", pts=30, balance=5)); check(LOG[0][1] != "ID", "личная картинка каждый раз новая")
go(C.send_to(bot, 1, "hello", "x" * 1500, "KB", lang="uz")); check([x[0] for x in LOG] == ["photo", "text"] and LOG[0][2:] == (None, None) and LOG[1][3] == "KB", "длинный текст уходит вторым сообщением, кнопки с ним")
FAIL.append(exceptions.BadRequest("no")); go(C.send_to(bot, 1, "shot", "hi", "KB", lang="uz", pts=30)); check(LOG == [("text", None, "hi", "KB")], "картинка не ушла — человек получает текст с кнопками")
FAIL[0] = exceptions.BotBlocked("x")
try: go(C.send_to(bot, 1, "shot", "hi", lang="uz", pts=30)); check(False, "")
except exceptions.BotBlocked: check(not LOG, "заблокировал бота — ошибка доходит до вызывающего")
FAIL.clear()

dp = Dispatcher(bot, storage=MemoryStorage()); B.register_all_filters(dp); B.register_all_handlers(dp)
TGUser.objects.create(tg_id=7, fullname="Aziza <b> Karimova", region="jizzakh", balance=40)
def press(text):
    Dispatcher.set_current(dp); Bot.set_current(bot)
    go(dp.process_update(types.Update(update_id=1, message={"message_id": 1, "date": 0, "chat": {"id": 7, "type": "private"}, "from": {"id": 7, "is_bot": False, "first_name": "U"}, "text": text,
       "entities": [{"type": "bot_command", "offset": 0, "length": len(text)}] if text[0] == "/" else []})))
    return LOG
for key, words in dict(btn_events="Kelgusi", btn_qr="QR-kodingiz", btn_shot="+30", btn_invite="havolani", btn_about="yashilqollar.uz", btn_view_profile="&lt;b&gt;").items():
    r = press(t(key, "uz")); check(len(r) == 1 and r[0][0] == "photo" and words in r[0][2], f"{t(key, 'ru')} → картинка с подписью")
check(press("/start")[0][0] == "photo", "/start → картинка с приветствием и меню")
for old in OLD_LABELS["btn_join"]: check("@yqadmin" in press(old)[0][2], f"старая кнопка «{old}» работает")
labels = [b.text for row in reply.hi_there(True, "ru").keyboard for b in row]
check(len(labels) == len(set(labels)) == 9 and max(len(r) for r in reply.hi_there(True, "ru").keyboard) == 2, "меню: по две кнопки в ряд, без повторов")
from tgbot.services import about_bot as A
check(all(len(x) <= 512 for x in A.DESCRIPTION.values()) and all(len(x) <= 120 for x in A.SHORT.values()), "описания бота укладываются в лимиты Telegram")
HAVE, SETS = {}, []
async def request(self, method, data=None, **k):
    kind, lang = method[5:], data["language_code"]
    if method.startswith("get"): return {"description" if kind == "Description" else "short_description": HAVE.get((kind, lang), "")}
    HAVE[kind, lang] = next(v for f, v in data.items() if f != "language_code"); SETS.append(kind); return True
Bot.request = request
asyncio.run(A.setup_descriptions(bot)); asyncio.run(A.setup_descriptions(bot)); check(len(SETS) == 6, "описания ставятся один раз, при повторном запуске не трогаем")
print(f"OK: {ok} проверок")

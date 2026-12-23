"""❓ Инструкция: каждый видит только свои разделы, тексты на трёх языках собираются, команды из них существуют."""
import os, sys, asyncio, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"; os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
os.environ["PROOF_MODERATORS"] = "salo_kh,shahlo_zarifova"
import django; django.setup()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, fakeredis.aioredis, tgbot.services.lang as L
srv = fakeredis.FakeServer(); L._sync = fakeredis.FakeRedis(server=srv, decode_responses=True); L._async = fakeredis.aioredis.FakeRedis(server=srv, decode_responses=True)
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from app_telegram.models import TGUser
from tgbot import guide_texts as G
from tgbot.handlers import help as H, shot_only
from tgbot.i18n import LANGS, current_lang, t
import bot as B
OUT = []
async def fake_send(self, chat_id, text, *a, reply_markup=None, **k): OUT.append((text, reply_markup))
async def fake_edit(self, text, *a, reply_markup=None, **k): OUT.append((text, reply_markup))
async def _nop(self, *a, **k): return True
Bot.send_message = fake_send; Bot.edit_message_text = fake_edit; Bot.answer_callback_query = _nop
class Cfg:
    class misc: miniapp_url = "https://app.yashilqollar.uz"
    class tg_bot: admin_ids = []
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"); bot["config"] = Cfg
dp = Dispatcher(bot, storage=MemoryStorage())
B.register_all_filters(dp); B.register_all_handlers(dp)
ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)
def run(**upd):
    OUT.clear(); Dispatcher.set_current(dp); Bot.set_current(bot)
    asyncio.run(dp.process_update(types.Update(update_id=1, **upd)))
def user(uid): return {"id": uid, "is_bot": False, "first_name": "U"}
def say(uid, text): run(message={"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"}, "from": user(uid), "text": text,
                                 "entities": [{"type": "bot_command", "offset": 0, "length": len(text)}] if text[0] == "/" else []})
def tap(uid, data): run(callback_query={"id": "1", "chat_instance": "1", "data": data, "from": user(uid),
                                        "message": {"message_id": 5, "date": 0, "chat": {"id": uid, "type": "private"}}})
def buttons(): return [b.callback_data for row in OUT[-1][1].inline_keyboard for b in row]
BASE = ["gd:events", "gd:points", "gd:me", "ask:start"]
TGUser.objects.create(tg_id=1, fullname="Salokh", role="Founder", username="salo_kh", is_admin=True)
TGUser.objects.create(tg_id=2, fullname="Shahlo", username="shahlo_zarifova")
TGUser.objects.create(tg_id=3, fullname="Koord", role="coordinator")
TGUser.objects.create(tg_id=4, fullname="Vol")

say(1, t("btn_guide", "ru")); check(len(OUT) == 1 and set(buttons()) == {f"gd:{s}" for s in G.SECTIONS} | {"ask:start"}, "основатель: по кнопке все разделы")
say(2, "/help"); check(buttons() == ["gd:shots"] + BASE, "модератор-волонтёр: скриншоты и общие разделы")
say(3, "/help"); check(buttons() == ["gd:staff"] + BASE, "координатор: день мероприятия")
say(4, "/help"); check(buttons() == BASE and "+10" in OUT[0][0], "волонтёр: 3 шага и только общие разделы")
tap(4, "gd:send"); check(buttons() == BASE and "/send" not in OUT[0][0], "чужой раздел по кнопке не открыть")
tap(1, "gd:shots"); check("+30" in OUT[0][0] and buttons() == ["gd:home"], "раздел открывается, есть «все разделы»")
tap(1, "gd:home"); check(len(buttons()) == len(G.SECTIONS) + 1, "«все разделы» возвращает список")
shot_only.ON = True; say(1, "/help"); check("⚠️" in OUT[0][0], "режим скриншотов: сказано, что меню у волонтёров выключено"); shot_only.ON = False

check(set(G.SECTIONS) | {"home"} == set(G.BUTTONS), "у каждого раздела есть кнопка")
known = {c for h in dp.message_handlers.handlers for f in h.filters or [] for c in getattr(f.filter, "commands", [])}
for lang in LANGS:
    current_lang.set(lang)
    texts = [H._fill(e) for e in (*G.SECTIONS.values(), *G.HOME.values())]
    check(all(len(x) < 4096 and not re.search(r"[{}]", x) for x in texts), f"{lang}: все тексты собираются и помещаются в сообщение")
    used = {c for x in texts for c in re.findall(r"(?<![\w/<])/([a-z_]+)", x)}
    check(len(used) > 15 and used <= known, f"{lang}: все команды из инструкции есть в боте {used - known or ''}")
    for x in texts:
        assert "/remindregion" not in re.sub(r"<code>.*?</code>", "", x) and "/send" not in re.sub(r"<code>.*?</code>", "", x)
        for tag in ("b", "code"): assert x.count(f"<{tag}>") == x.count(f"</{tag}>"), (lang, x[:40])
print(f"OK: {ok} проверок")

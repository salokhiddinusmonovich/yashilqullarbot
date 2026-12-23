"""📸 Режим «только скриншот»: /start и любое сообщение → просьба о скриншоте; картинка → модераторам; приглашения не теряются."""
import os, sys, asyncio, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"; os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
os.environ["SHOT_ONLY"] = "1"; os.environ["PROOF_MODERATORS"] = "salo_kh,shahlo_zarifova"
import django; django.setup()
from django.conf import settings; settings.MEDIA_ROOT = tempfile.mkdtemp()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, fakeredis.aioredis, tgbot.services.lang as L
srv = fakeredis.FakeServer(); L._sync = fakeredis.FakeRedis(server=srv, decode_responses=True); L._async = fakeredis.aioredis.FakeRedis(server=srv, decode_responses=True)
from io import BytesIO
from PIL import Image


def picture(n):
    """Разные номера — непохожие картинки (одинаковые бот считает повтором)."""
    import random
    rnd = random.Random(n)
    im = Image.new("L", (9, 8)); im.putdata([rnd.randrange(256) for _ in range(72)])
    return im.resize((300, 500), Image.NEAREST).convert("RGB")


from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from app_telegram.models import TGUser
from app_telegram import proofs as PF, referrals
from tgbot.i18n import t as PF_t
import bot as B
OUT, PHOTOS, COPIES, CARDS, KB = [], [], [], [], {}
async def fake_send(self, chat_id, text, *a, **k): OUT.append((chat_id, text)); return None
async def fake_photo(self, chat_id, photo, *a, caption=None, reply_markup=None, **k):
    if hasattr(reply_markup, "inline_keyboard"): PHOTOS.append(chat_id)      # карточка модератору
    else: OUT.append((chat_id, caption)); CARDS.append(chat_id); KB[chat_id] = reply_markup              # картинка с текстом для человека
async def fake_copy(self, chat_id, from_chat, mid, *a, **k): COPIES.append(chat_id); return None
async def fake_dl(self, fid, destination=None, **k):
    b = BytesIO(); picture(int(fid[-2:])).save(b, "PNG"); destination.write(b.getvalue()); return destination
async def _nop(self, *a, **k): return True
Bot.edit_message_caption = Bot.edit_message_reply_markup = Bot.answer_callback_query = Bot.edit_message_text = _nop
Bot.send_message = fake_send; Bot.send_photo = fake_photo; Bot.copy_message = fake_copy; Bot.download_file_by_id = fake_dl
class Cfg:
    class misc: miniapp_url = "https://app.yashilqollar.uz"
    class tg_bot: admin_ids = []
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"); bot["config"] = Cfg
dp = Dispatcher(bot, storage=MemoryStorage())
B.register_all_filters(dp); B.register_all_handlers(dp)
def _png(c):
    b = BytesIO(); Image.new('RGB', (300, 500), (c, 10, 200)).save(b, 'PNG'); return b.getvalue()
ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)
NICK = {1: "salo_kh", 2: "shahlo_zarifova", 3: "other_founder"}
def feed(uid, text=None, photo=None):
    OUT.clear(); PHOTOS.clear(); COPIES.clear(); Dispatcher.set_current(dp); Bot.set_current(bot)
    msg = {"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"},
           "from": {"id": uid, "is_bot": False, "first_name": "U", "language_code": "ru", **({"username": NICK[uid]} if uid in NICK else {})}}
    if text: msg["text"] = text; msg["entities"] = [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}] if text.startswith("/") else []
    if photo: msg["photo"] = [{"file_id": photo, "file_unique_id": photo, "width": 300, "height": 500}]
    async def go(): await dp.process_update(types.Update(**{"update_id": 1, "message": msg})); await asyncio.sleep(0.3)
    asyncio.run(go())
salo = TGUser.objects.create(tg_id=1, fullname="Salokh", role="Founder", username="salo_kh")
TGUser.objects.create(tg_id=2, fullname="Shahlo", username="shahlo_zarifova")
TGUser.objects.create(tg_id=3, fullname="Boshqa asoschi", role="Founder", username="other_founder")
vol = TGUser.objects.create(tg_id=700, fullname="Aziza", region="jizzakh")

for x in ("/start", "/menu", "Меню"):
    KB.clear(); feed(1, x); check(getattr(KB.get(1), "is_persistent", False) and len(KB[1].keyboard) >= 5, f"основатель: {x} → меню с кнопками, само не прячется")
CARDS.clear()
feed(700, "/start"); check(len(OUT) == 1 and "скриншот" in OUT[0][1] and "+30" in OUT[0][1], "/start → только просьба прислать скриншот, +30")
check(CARDS == [700], "/start → просьба с картинкой")
feed(700, "Salom"); check("скриншот" in OUT[0][1] and CARDS == [700], "любой текст → та же просьба, картинку не повторяем")
feed(700, "/profile"); check("скриншот" in OUT[0][1], "старые команды выключены")
feed(700, photo="f11"); check(sorted(PHOTOS) == [1, 2] and len(PF.all_proofs("new")) == 1, "картинка → карточка только Салоху и Шахло, другому основателю — нет")
sid = PF.all_proofs()[0]["id"]
OUT.clear(); Dispatcher.set_current(dp); Bot.set_current(bot)
asyncio.run(dp.process_update(types.Update(**{"update_id": 2, "callback_query": {"id": "1", "chat_instance": "1", "data": f"pfm:a:{sid}",
    "from": {"id": 3, "is_bot": False, "first_name": "F", "username": "other_founder"}, "message": {"message_id": 5, "date": 0, "chat": {"id": 3, "type": "private"}}}})))
vol.refresh_from_db(); check(vol.balance == 0, "другой основатель одобрить не может")
asyncio.run(dp.process_update(types.Update(**{"update_id": 3, "callback_query": {"id": "2", "chat_instance": "1", "data": f"pfm:a:{sid}",
    "from": {"id": 2, "is_bot": False, "first_name": "S", "username": "shahlo_zarifova"}, "message": {"message_id": 6, "date": 0, "chat": {"id": 2, "type": "private"}}}})))
vol.refresh_from_db(); check(vol.balance == 30, "Шахло одобрила → +30")
feed(900, "/start ref_700"); check("скриншот" in OUT[0][1] and referrals.stats(700)["invited"] == 1 and referrals.BONUS == 10, "ссылка-приглашение записана, бонус 10")
# ── незарегистрированный: те же кнопки, баллы ждут регистрации ──
import app_telegram.telegram as TGM
BG = []; TGM.send_in_background = lambda msgs, on_done=None: BG.extend(msgs)
def decide(sid, act="a", by=1):
    OUT.clear(); Dispatcher.set_current(dp); Bot.set_current(bot)
    asyncio.run(dp.process_update(types.Update(**{"update_id": 9, "callback_query": {"id": "9", "chat_instance": "1", "data": f"pfm:{act}:{sid}",
        "from": {"id": by, "is_bot": False, "first_name": "S", "username": NICK[by]}, "message": {"message_id": 6, "date": 0, "chat": {"id": by, "type": "private"}}}})))
feed(900, photo="f22"); g = PF.all_proofs("new")[0]
check(sorted(PHOTOS) == [1, 2] and not COPIES and g["uid"] == 0 and g["tg"] == 900 and "+30" in OUT[-1][1], "незарегистрированный: карточка с кнопками обоим модераторам")
check("Не зарегистрирован" in PF.card_text(g, "ru"), "в карточке видно, что человека нет в базе")
decide(g["id"]); check(OUT[-1][0] == 900 and "ждут вас" in OUT[-1][1] and PF.get(g["id"])["status"] == "approved", "одобрили → человеку: баллы ждут, на его языке")
decide(g["id"], by=2); feed(900, photo="f23"); g2 = PF.all_proofs("new")[0]; feed(900, photo="f24"); g3 = PF.all_proofs("new")[0]; decide(g3["id"], "r")
check(not PF.month_top()["items"] or all(i["uid"] for i in PF.month_top()["items"]), "в рейтинге месяца гостей нет")
nu = TGUser.objects.create(tg_id=900, fullname="Yangi"); nu.refresh_from_db()
check(nu.balance == 30 and BG == [(900, PF_t("proof_claimed", "uz", pts=30))], "зарегистрировался → +30 сразу, отклонённый не считается, сообщение пришло")
nu.fullname = "Yangi A"; nu.save(); PF.claim(nu); nu.refresh_from_db(); check(nu.balance == 30 and len(BG) == 1, "второй раз не начисляется")
decide(g2["id"]); nu.refresh_from_db(); check(nu.balance == 30, "второй скриншот того же человека — сначала переспрашиваем"); decide(g2["id"], "f"); nu.refresh_from_db(); check(nu.balance == 60 and "60" in OUT[-1][1], "присланный до регистрации, одобренный после — тоже начислен один раз")
feed(901, photo="f25"); g4 = PF.all_proofs("new")[0]; decide(g4["id"])
site = TGUser.objects.create(fullname="Sayt"); site.tg_id = 901; site.save(update_fields=["tg_id"]); site.refresh_from_db(); check(site.balance == 30, "привязал Telegram к аккаунту сайта → баллы пришли")
def old_reply(uid, ent, cap="📸 Dildora @dil_x\n(ro'yxatdan o'tmagan, ball berib bo'lmaydi)", fid="f90"):
    OUT.clear(); PHOTOS.clear(); Dispatcher.set_current(dp); Bot.set_current(bot)
    chat = {"id": uid, "type": "private"}
    async def go():
        await dp.process_update(types.Update(**{"update_id": 1, "message": {"message_id": 8, "date": 0, "chat": chat, "text": "+", "from": {"id": uid, "is_bot": False, "first_name": "S", **({"username": NICK[uid]} if uid in NICK else {})},
            "reply_to_message": {"message_id": 7, "date": 0, "chat": chat, "from": {"id": 123456, "is_bot": True, "first_name": "B"}, "caption": cap, "caption_entities": ent,
                                 "photo": [{"file_id": fid, "file_unique_id": fid, "width": 300, "height": 500}]}}})); await asyncio.sleep(0.3)
    asyncio.run(go())
before = len(PF.all_proofs())
old_reply(700, [{"type": "text_link", "offset": 3, "length": 7, "url": "tg://user?id=950"}]); check(len(PF.all_proofs()) == before, "волонтёр старые карточки оживить не может")
old_reply(1, [{"type": "text_mention", "offset": 3, "length": 7, "user": {"id": 960, "is_bot": False, "first_name": "Dildora"}}]); o = PF.all_proofs("new")[0]
check(sorted(PHOTOS) == [1, 2] and (o["tg"], o["name"], o["username"]) == (960, "Dildora", "dil_x"), "ответ на старую карточку без кнопок → новая с кнопками")
old_reply(2, [{"type": "text_link", "offset": 3, "length": 7, "url": "tg://user?id=960"}]); check(not PHOTOS and OUT[-1][0] == 2 and len(PF.all_proofs()) == before + 1, "второй модератор — дубля нет")
old_reply(1, []); check(OUT[-1][1] == PF_t("proof_old_failed", "uz"), "в подписи нет ссылки на человека — честно говорим")
decide(o["id"], "r")
feed(1, "/yakun_hammaga"); check(OUT and "скриншот" not in OUT[0][1], "Салох пользуется ботом как обычно")
for i in range(6): feed(700, photo=f"f{40 + i * 7}")
check(len(PF.all_proofs("new")) == 6 and "+30" in OUT[-1][1], "лимита нет: 6 скриншотов за день — все на проверке")
old = PF.all_proofs("new")[0]; PF._r().hset(f"proof:{old['id']}", "points", 5)
check(PF.get(old["id"])["points"] == 30, "присланный ещё по 5 и не одобренный — теперь даст 30")
zb = TGUser.objects.create(tg_id=950, fullname="Zen", username="zenbaxa", region="jizzakh")
pz = PF.create(zb, __import__("io").BytesIO(b"").getvalue() or open(__file__, "rb").read()[:0] or _png(77), "")
PF._r().hset(f"proof:{pz['id']}", mapping={"status": "approved", "points": 5}); TGUser.objects.filter(id=zb.id).update(balance=5)
PF.topup_once_20261223(); PF.topup_once_20261223(); zb.refresh_from_db()
check(zb.balance == 30 and PF.get(pz["id"])["points"] == 30 and vol.balance == 30, "@zenbaxa доплачено 25 ровно один раз, другим — нет")
# ── координаторы отмечают пришедших и в этом режиме ──
from django.utils import timezone
from app_telegram.models import EcoProject, ProjectParticipation
ev = EcoProject.objects.create(title="Plogging", region="jizzakh", date=timezone.now(), is_active=True, max_participants=50)
TGUser.objects.create(tg_id=800, fullname="Koord", role="coordinator", region="jizzakh")
came = lambda: ProjectParticipation.objects.filter(user=vol, project=ev, status="attended").count()
feed(701, "/start qr_700"); check(came() == 0 and "скриншот" in OUT[0][1], "волонтёр чужой QR не отметит, видит просьбу о скриншоте")
before = TGUser.objects.get(id=vol.id).balance
feed(800, "/start qr_700"); check(came() == 1 and TGUser.objects.get(id=vol.id).balance == before + 10, "координатор отсканировал QR → пришёл, +10")
feed(800, "/start qr_700"); check(TGUser.objects.get(id=vol.id).balance == before + 10, "второй скан баллы не повторяет")
feed(800, "/start"); check("скриншот" in OUT[0][1], "остальное у координатора как было")
def tap(uid, data):
    OUT.clear(); Dispatcher.set_current(dp); Bot.set_current(bot)
    asyncio.run(dp.process_update(types.Update(**{"update_id": 5, "callback_query": {"id": "5", "chat_instance": "1", "data": data,
        "from": {"id": uid, "is_bot": False, "first_name": "A"}, "message": {"message_id": 6, "date": 0, "chat": {"id": uid, "type": "private"}}}})))
TGUser.objects.create(tg_id=801, fullname="Admin", is_admin=True); TGUser.objects.create(tg_id=802, fullname="V2", region="jizzakh")
came2 = lambda: ProjectParticipation.objects.filter(user__tg_id=802, status="attended").count()
tap(701, f"qa:802:{ev.id}"); check(came2() == 0, "кнопка выбора мероприятия волонтёру прав не даёт")
feed(801, "/start qr_802"); tap(801, f"qa:802:{ev.id}"); check(came2() == 1, "админ: скан → выбрал мероприятие → отмечен")
print(f"OK: {ok} проверок")

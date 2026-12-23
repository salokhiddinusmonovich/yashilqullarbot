"""📸 Skrinshot → ball: бот, админы, Mini App, админка."""
import os, sys, asyncio, io, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"; os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"; os.environ["PROOF_MODERATORS"] = "a1,a2,shahlo_zarifova"; os.environ["PROOF_PER_DAY"] = "3"
import django; django.setup()
from django.conf import settings; settings.ALLOWED_HOSTS = ["*"]; settings.MEDIA_ROOT = tempfile.mkdtemp()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, fakeredis.aioredis, tgbot.services.lang as L
srv = fakeredis.FakeServer(); L._sync = fakeredis.FakeRedis(server=srv, decode_responses=True); L._async = fakeredis.aioredis.FakeRedis(server=srv, decode_responses=True)
import app_telegram.telegram as TT
BG, TASKS, OUT, PHOTOS = [], [], [], []
TT.send_in_background = lambda m, on_done=None: BG.extend(m)
TT.run_with_bot_in_background = lambda fn: TASKS.append(fn)
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.utils import timezone
from PIL import Image, ImageDraw
from rest_framework.test import APIRequestFactory, force_authenticate
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from app_telegram.models import TGUser
from app_telegram import proofs as PF
PF.POINTS = 5  # проверки ниже написаны под 5; цена в проде — 30
import app_telegram.admin as ADM; ADM.send_in_background = TT.send_in_background
from API import webapp as W
import bot as B

ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)
def shot(seed, quality=90, clock=None):
    """clock — тот же экран минутой позже: похож, но не та же картинка."""
    im = Image.new("RGB", (540, 960), (250, 250, 250)); d = ImageDraw.Draw(im)
    for i in range(12):
        x, y = (seed * 97 + i * 173) % 440, (seed * 211 + i * 307) % 860
        d.rectangle((x, y, x + 100, y + 90), fill=((seed * 53 + i * 40) % 256, i * 20, (seed * 31) % 256))
    if clock: d.rectangle((250, 900, 290, 925), fill=(0, 0, 0))
    b = io.BytesIO(); im.save(b, "JPEG", quality=quality); return b.getvalue()

FILES = {}
def ph(fid): return types.PhotoSize(file_id=fid, file_unique_id=fid, width=1, height=1)
async def send_message(self, chat_id, text, *a, reply_markup=None, **k): OUT.append((chat_id, text, reply_markup))
async def send_photo(self, chat_id, photo, caption=None, reply_markup=None, **k):
    if not (reply_markup and any(b.callback_data.startswith("pfm:") for r in reply_markup.inline_keyboard for b in r)): OUT.append((chat_id, caption, reply_markup))     # картинка с текстом для волонтёра
    else: PHOTOS.append((chat_id, photo, caption, reply_markup))
    return types.Message(message_id=5, photo=[ph("SENT")])
async def download(self, fid, destination=None, **k): destination.write(FILES[fid])
EDITS, ALERTS = [], []
async def edit_caption(self, *a, caption=None, reply_markup=None, **k): EDITS.append((caption or (a[3] if len(a) > 3 else None), reply_markup))
async def edit_kb(self, *a, reply_markup=None, **k): EDITS.append((None, reply_markup))
async def answer_cb(self, callback_query_id=None, text=None, **k): ALERTS.append(text)
Bot.send_message, Bot.send_photo, Bot.download_file_by_id = send_message, send_photo, download
async def pic_download(self, destination_file=None, **k): destination_file.write(FILES[self.file_id])
types.PhotoSize.download = pic_download
Bot.edit_message_caption, Bot.edit_message_reply_markup, Bot.answer_callback_query = edit_caption, edit_kb, answer_cb

class Cfg:
    class misc: miniapp_url = "https://app.yashilqollar.uz"
    class tg_bot: admin_ids = []
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"); bot["config"] = Cfg
dp = Dispatcher(bot, storage=MemoryStorage()); B.register_all_filters(dp); B.register_all_handlers(dp)
vol = TGUser.objects.create(tg_id=700, fullname="Aziza <b>", region="jizzakh", username="aziza")
adm = TGUser.objects.create(tg_id=701, fullname="Admin", role="Founder", username="a1")
adm2 = TGUser.objects.create(tg_id=702, fullname="Admin2", role="Founder", username="a2")
TGUser.objects.create(tg_id=703, fullname="Oddiy admin", is_admin=True)
NAMES = {700: "aziza", 701: "a1", 702: "a2"}
def feed(uid, **kw):
    """Настоящий апдейт через весь диспетчер: проверяем и порядок регистрации хендлеров."""
    who = {"id": uid, "is_bot": False, "first_name": "T", **({"username": NAMES[uid]} if uid in NAMES else {})}; msg = {"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"}}
    if "data" in kw: u = {"callback_query": {"id": "1", "from": who, "chat_instance": "1", "data": kw["data"], "message": msg}}
    else:
        if kw.get("text", "").startswith("/"): kw["entities"] = [{"type": "bot_command", "offset": 0, "length": len(kw["text"].split()[0])}]
        u = {"message": {**msg, "from": who, **kw}}
    async def go():
        Dispatcher.set_current(dp); Bot.set_current(bot)
        await dp.process_update(types.Update(**{"update_id": 1, **u})); await asyncio.sleep(0.3)
    OUT.clear(); PHOTOS.clear(); EDITS.clear(); ALERTS.clear(); asyncio.run(go())
def photo(uid, fid, data, caption=None):
    FILES[fid] = data
    feed(uid, photo=[{"file_id": fid, "file_unique_id": fid, "width": 1, "height": 1}], **({"caption": caption} if caption else {}))
def cbs(kb): return [b.callback_data for r in kb.inline_keyboard for b in r]
bal = lambda u=vol: TGUser.objects.get(id=u.id).balance

# ── волонтёр в боте: просто картинка, без кнопок ──
feed(999, text="/skrinshot"); check("ro'yxatdan" in OUT[0][1], "без регистрации — «сначала зарегистрируйтесь»")
photo(999, "z", shot(99)); check("ro'yxatdan" in OUT[0][1] and not PF.all_proofs(), "картинка без регистрации — тоже")
for text in ("/skrinshot", "/start proof"):
    feed(700, text=text); check("+5" in OUT[0][1] and not OUT[0][2], f"{text!r} → подсказка без кнопок")
photo(700, "a", shot(1), "https://instagram.com/x <i>")
check("#1" in OUT[0][1] and "+5" in OUT[0][1] and bal() == 0, "прислал картинку → сразу на проверке, баллов ещё нет")
check([x[0] for x in PHOTOS] == [701, 702], "карточка только основателям, обычному админу (is_admin) — нет")
check("&lt;b&gt;" in PHOTOS[0][2] and "&lt;i&gt;" in PHOTOS[0][2] and cbs(PHOTOS[0][3]) == ["pfm:a:1", "pfm:r:1"], "имя и подпись экранированы, кнопки ✅ / ❌")
check(PHOTOS[1][1] == "SENT", "второму основателю — по file_id, без повторной загрузки")
feed(700, document={"file_id": "p", "file_unique_id": "p", "mime_type": "application/pdf"}); check(len(PF.all_proofs()) == 1 and not PHOTOS, "PDF — не скриншот")
from tgbot.handlers.spots import SpotStates
def step(st):
    async def go(): await dp.current_state(chat=700, user=700).set_state(st)
    asyncio.run(go())
step(SpotStates.photos.state); photo(700, "s", shot(77)); step(None)
check(len(PF.all_proofs()) == 1, "фото внутри другой анкеты (📍 Iflos joy) скриншотом не становится")

# ── решает только основатель ──
for uid in (703, 700):
    feed(uid, data="pfm:a:1"); a1 = ALERTS[0]; feed(uid, data="pfm:r:1"); check("asoschi" in a1 and "asoschi" in ALERTS[0] and bal() == 0 and PF.get(1)["status"] == "new", f"{uid}: не основатель — ни одобрить, ни отклонить")
    feed(uid, text="/skrinshot"); q = OUT[0][2]; feed(uid, data="pfq"); check(not q and not PHOTOS, f"{uid}: очередь не видна и не открывается")
feed(701, text="/skrinshot"); check(cbs(OUT[0][2]) == ["pfq"], "основателю — кнопка «Проверить»")
feed(701, data="pfq"); check(cbs(PHOTOS[0][3]) == ["pfm:a:1", "pfm:r:1"], "очередь присылает карточку с кнопками")
feed(701, data="pfm:a:1"); check(bal() == 5 and PF.get(1)["status"] == "approved", "✅ → +5 в общий баланс")
check(any(x[0] == 700 and "+5" in x[1] and "<b>5</b>" in x[1] for x in OUT) and "Admin" in EDITS[0][0], "автору сообщение с балансом, в карточке — кто решил")
feed(702, data="pfm:a:1"); check(bal() == 5 and "Allaqachon" in ALERTS[0], "второй основатель — «уже решено», баллы не удвоились")
feed(702, data="pfm:r:1"); check(PF.get(1)["status"] == "approved", "одобренное уже не отклонить")

# ── исключение: @shahlo_zarifova одобряет наравне с основателями ──
sh = TGUser.objects.create(tg_id=704, fullname="Shahlo", username="old_name"); NAMES[704] = "Shahlo_Zarifova"
def fresh():
    TGUser.objects.filter(tg_id=705).delete(); return TGUser.objects.create(tg_id=705, fullname="Yangi")
new5 = fresh(); feed(704, text="/skrinshot"); check(TGUser.objects.get(id=sh.id).username == "Shahlo_Zarifova", "username обновился из Telegram")
photo(705, "sh1", shot(41)); check([x[0] for x in PHOTOS] == [701, 702, 704], "карточка основателям и ей")
sid = PF.all_proofs()[0]["id"]; feed(704, data=f"pfm:a:{sid}"); check(PF.get(sid)["status"] == "approved" and bal(new5) == 5, "она одобрила → +5")
photo(704, "sh2", shot(42)); sid = PF.all_proofs()[0]["id"]; check([x[0] for x in PHOTOS] == [701, 702], "её собственный скриншот — только основателям")
feed(704, data=f"pfm:a:{sid}"); check(PF.get(sid)["status"] == "new" and bal(sh) == 0, "свой скриншот сама не одобрит")
fake = TGUser.objects.create(tg_id=706, fullname="Fake", username="shahlo_zarifova"); feed(706, data=f"pfm:a:{sid}")
check(PF.get(sid)["status"] == "new" and bal(sh) == 0, "чужой с таким username в базе (не в Telegram) — не одобрит")
from API.serializers import ProfileSerializer
ps = ProfileSerializer(new5, data={"username": "shahlo_zarifova"}, partial=True); ps.is_valid(raise_exception=True); ps.save()
check(not TGUser.objects.get(id=new5.id).username, "username через профиль не поменять")
fake.delete()

# ── брошенная анкета: раньше бот молчал ──
async def stuck(): await dp.current_state(chat=705, user=705).set_state(SpotStates.location.state)
asyncio.run(stuck()); photo(705, "sh3", shot(43)); check(OUT and "+5" in OUT[0][1] and len(PHOTOS) == 3, "человек застрял в другой анкете — картинка всё равно принята")
import tgbot.handlers.admin_scan as AS
def boom(b): raise RuntimeError("zxing")
rq, AS.read_qr = AS.read_qr, boom; photo(703, "adm1", shot(44)); AS.read_qr = rq
check(OUT and "+5" in OUT[0][1], "админ прислал картинку, чтение QR упало — ответ всё равно есть")

# ── повтор, похожий, лимит ──
photo(700, "b", shot(1)); check("allaqachon" in OUT[0][1] and PF.left_today(vol.id) == 2, "тот же файл — не принимаем, лимит не тратится")
photo(700, "c0", shot(1, 60)); check("tasdiqlangan" in OUT[0][1] and "#1" in OUT[0][1] and not PHOTOS and PF.left_today(vol.id) == 2, "та же картинка, но пережатая — «#1 уже одобрен», карточки нет")
photo(700, "c", shot(1, clock=1)); check("TAKROR" in PHOTOS[0][2] and "#1" in PHOTOS[0][2], "тот же экран позже — карточка с громкой пометкой «повтор #1»")
pid = PF.all_proofs()[0]["id"]
feed(701, data=f"pfm:r:{pid}"); check(PF.get(pid)["status"] == "rejected" and bal() == 5 and any(x[0] == 700 and "yopildi" in x[1] for x in OUT), "❌ на повторе → закрыт, баллов нет, автору — что это повтор")
photo(700, "d", shot(5)); check("TAKROR" not in PHOTOS[0][2] and "#1 ✅" in PHOTOS[0][2], "другой скриншот — не повтор, но видно, что за #1 баллы уже есть")
photo(700, "e", shot(6)); check("Bugun 3" in OUT[0][1] and not PHOTOS, "больше 3 в день — «завтра»")

# ── Mini App ──
f = APIRequestFactory()
def call(u, data=None):
    req = f.post("/x", data, format="multipart") if data is not None else f.get("/x"); force_authenticate(req, user=u); return W.ProofsView.as_view()(req).data
new = TGUser.objects.create(tg_id=800, fullname="Madina", region="jizzakh")
up = lambda b: SimpleUploadedFile("s.png", b, "image/png")
r = call(new); check(r["left"] == 3 and r["items"] == [] and r["points"] == 5, "GET: лимит и баллы")
r = call(new, {"photo": up(shot(8))}); check(r["result"] == "ok" and r["left"] == 2 and r["items"][0]["status"] == "new", "POST: на проверке")
PHOTOS.clear(); asyncio.run(TASKS[-1](bot)); check([x[0] for x in PHOTOS] == [701, 702, 704], "из Mini App — та же карточка основателям")
check(call(new, {"photo": up(b"not image")})["result"] == "bad" and call(new, {"x": "1"})["result"] == "bad", "не картинка / без файла — bad")
check(call(new, {"photo": up(shot(8))})["result"] == "dup" and call(new)["left"] == 2, "повтор — dup")
check(all(p["id"] != r["items"][0]["id"] for p in call(vol)["items"]), "чужие скриншоты не видны")

# ── админка ──
User.objects.create_superuser("adm", "a@a.uz", "pw"); User.objects.create_user("viewer", password="pw", is_staff=True)
url = "/admin/app_telegram/projectparticipation/proofs/"; mid = r["items"][0]["id"]
cl = Client(); cl.login(username="viewer", password="pw"); check(cl.get(url).status_code == 403, "без прав — 403")
cl = Client(); cl.login(username="adm", password="pw")
html = cl.get(url).content.decode(); check("Madina" in html and f"#{mid}" in html, "админка: новые скриншоты")
r403 = cl.post(url, {"id": mid, "act": "approve"}); check(r403.status_code == 403 and bal(new) == 0 and PF.get(mid)["status"] == "new" and 'value="approve"' not in html, "не подтвердил в боте — одобрить нельзя даже суперпользователю")
feed(701, data=f"pfm:a:{mid}"); feed(701, data=f"pfm:a:{mid}"); check(bal(new) == 5, "основатель одобрил дважды → +5 один раз")
req = f.get("/x"); force_authenticate(req, user=TGUser.objects.get(id=new.id))
check(W.BootstrapView.as_view()(req).data["proofs"] == {"earned": 5, "pending": 0, "max": 5}, "bootstrap: заработано 5")
check("proofs/" in cl.get("/admin/").content.decode(), "ссылка на главной админки")
from API.api import ProfileView
req = f.patch("/x", {"role": "Founder", "fullname": "Madina M"}, format="json"); force_authenticate(req, user=TGUser.objects.get(id=new.id)); ProfileView.as_view()(req)
u = TGUser.objects.get(id=new.id); check(u.role != "Founder" and u.fullname == "Madina M", "сделать себя основателем через профиль нельзя")

# ── повторы: второй раз баллы только вторым нажатием, ошибку можно забрать ──
PF.PER_DAY = 0
last = lambda: PF.all_proofs()[0]["id"]
rv = TGUser.objects.create(tg_id=810, fullname="Rustam", balance=100)
photo(810, "r1", shot(11)); a = last(); photo(810, "r1b", shot(11, 70)); check(last() == a and "tekshiryapmiz" in OUT[0][1], "та же картинка ждёт проверки — «уже получили»")
photo(810, "r2", shot(11, clock=1)); b = last(); photo(810, "r3", shot(12)); c = last()
feed(701, data=f"pfm:a:{a}"); check(bal(rv) == 105 and cbs(EDITS[-1][1]) == [f"pfm:u:{a}"], "первый одобрен сразу, под карточкой «забрать баллы»")
for x, word in ((b, "Takror"), (c, "ball olgan")):
    feed(701, data=f"pfm:a:{x}"); check(bal(rv) == 105 and PF.get(x)["status"] == "new" and word in ALERTS[0] and f"pfm:f:{x}" in cbs(EDITS[-1][1]), f"второе одобрение переспрашиваем: {word}")
check(all(len(PF.card_text(PF.get(b), l)) < 1024 and str(a) in PF.card_text(PF.get(b), l) for l in ("uz", "ru", "en")), "подпись на трёх языках")
feed(701, data=f"pfm:f:{b}"); feed(701, data=f"pfm:f:{b}"); check(bal(rv) == 110, "«всё равно дать» → один раз")
feed(703, data=f"pfm:y:{b}"); check(bal(rv) == 110, "не модератор баллы не заберёт")
feed(701, data=f"pfm:u:{b}"); check(bal(rv) == 110 and set(cbs(EDITS[-1][1])) == {f"pfm:y:{b}", f"pfm:n:{b}"}, "«забрать» сначала переспрашивает")
feed(701, data=f"pfm:n:{b}"); check(cbs(EDITS[-1][1]) == [f"pfm:u:{b}"], "передумал — прежняя кнопка")
feed(701, data=f"pfm:y:{b}"); feed(702, data=f"pfm:y:{b}"); check(bal(rv) == 105 and PF.get(b)["status"] == "revoked", "забрали один раз, даже если нажали оба")
check([x["status"] for x in call(rv)["items"]] == ["new", "rejected", "approved"], "Mini App: забранный выглядит как отклонённый")
TGUser.objects.filter(id=rv.id).update(balance=2); feed(701, data=f"pfm:y:{a}"); check(bal(rv) == 0 and PF.get(a)["taken"] == 2, "баллы уже потратили — в минус не уходим")
g = PF.create(PF.Guest(820, "Mehmon", "mehmon"), shot(13)); PF.decide(g["id"], True, 701); PF.revoke(g["id"], 701)
gu = TGUser.objects.create(tg_id=820, fullname="Mehmon"); check(PF.claim(gu) == 0 and bal(gu) == 0, "гость: забрали до регистрации — при регистрации не начислится")
g2 = PF.create(PF.Guest(821, "Mehmon2", "mehmon2"), shot(14)); PF.decide(g2["id"], True, 701)
gu2 = TGUser.objects.create(tg_id=821, fullname="Mehmon2"); PF.claim(gu2); paid = bal(gu2); PF.revoke(g2["id"], 701); PF.revoke(g2["id"], 701); check(paid == 5 and bal(gu2) == 0, "гость: забрали после регистрации — ровно один раз")
photo(700, "st", shot(12, 60)); check("Boshqa odam" in PHOTOS[0][2] and "TAKROR" not in PHOTOS[0][2], "чужая картинка — модератор предупреждён")

# ── админка: подтверждение в боте, решения, повторы, лишние баллы ──
import re
html = cl.get(url).content.decode(); tok = re.search(r"start=adm_(\w+)", html)[1]
check(re.search(r"start=adm_(\w+)", cl.get(url).content.decode())[1] == tok, "ссылка не меняется при обновлении страницы")
feed(700, text=f"/start adm_{tok}"); check("asoschi" in OUT[0][1], "не модератор подтвердить не может")
feed(700, data=f"pfadm:{tok}"); check(PF.admin_login(tok) == "adm", "и кнопкой тоже")
feed(701, text=f"/start adm_{tok}"); check("adm" in OUT[0][1] and cbs(OUT[0][2])[0] == f"pfadm:{tok}", "модератору — вопрос с логином")
async def edit_text(self, *a, **k): EDITS.append((a[0] if a else k.get("text"), None))
Bot.edit_message_text = edit_text
feed(701, data=f"pfadm:{tok}"); check(PF.admin_login(tok) is None and PF.admin_confirmed(tok) == 701, "подтвердил, второй раз ссылка не сработает")
def run_tasks():
    OUT.clear(); EDITS.clear(); todo, TASKS[:] = TASKS[:], []
    for fn in todo: asyncio.run(fn(bot))
TASKS.clear()
ad = TGUser.objects.create(tg_id=830, fullname="Olim", balance=0)
photo(830, "o1", shot(21)); o1 = last(); photo(830, "o2", shot(22)); o2 = last(); photo(830, "o3", shot(21, clock=1)); o3 = last(); photo(830, "o4", shot(23)); o4 = last()
page = lambda st="new": cl.get(url + f"?st={st}").content.decode()
def card(h, i): return f'id="proof-{i}"' in h
h = page(); check("start=adm_" not in h and card(h, o1) and card(h, o2) and not card(h, o3) and 'value="approve_one"' in h, "очередь по людям, повтор в неё не попал")
h = page("repeats"); check(card(h, o3) and not card(h, o1) and f"#{o1}</b>" in h, "повтор на своей вкладке, рядом исходный")
cl.post(url + "?st=repeats", {"id": o3, "act": "back"}); check(card(page(), o3) and not card(page("repeats"), o3), "вернули в очередь")
cl.post(url, {"id": o1, "act": "approve_one"}); cl.post(url, {"id": o1, "act": "approve_one"})
check(bal(ad) == 5 and [PF.get(i)["status"] for i in (o1, o2, o3, o4)] == ["approved"] + ["rejected"] * 3, "одобрить один, остальные закрыть — баллы один раз")
run_tasks(); mine = [x[1] for x in OUT if x[0] == 830]; check(len(mine) == 2 and "+5" in mine[0] and f"#{o2}, #{o3}, #{o4}" in mine[1], "человеку два сообщения: одобрено и одно о закрытых")
check(EDITS and any("Tasdiqlandi" in (e[0] or "") and "Admin" in e[0] for e in EDITS), "карточки в боте показывают решение")
photo(701, "own", shot(24)); own = last(); cl.post(url, {"id": own, "act": "approve"}); check(PF.get(own)["status"] == "new", "свой скриншот и в админке не одобрить")
ex = TGUser.objects.create(tg_id=840, fullname="Extra")
photo(840, "e1", shot(31)); e1 = last(); photo(840, "e2", shot(31, clock=1)); e2 = last(); photo(840, "e3", shot(32)); e3 = last()
for i in (e1, e2, e3): PF.decide(i, True, 701)
h = page("extra"); box = lambda i: re.search(rf'name="id" value="{i}" (checked)?', h)
check(not box(e1) and box(e2)[1] and not box(e3)[1], "лишние баллы: первый остаётся, явный повтор отмечен, другой — нет")
cl.post(url + "?st=extra", {"id": [e2, e3], "act": "revoke"}); cl.post(url + "?st=extra", {"id": [e2, e3], "act": "revoke"})
run_tasks(); check(bal(ex) == 5 and not [x for x in OUT if x[0] == 840] and not card(page("extra"), e2), "забрали за отмеченные один раз, людям молча")
check(all(page(k) for k in ("approved", "rejected", "nope")), "остальные вкладки открываются")
TGUser.objects.filter(id=adm.id).update(username="boshqa"); check(cl.post(url, {"id": own, "act": "reject"}).status_code == 403, "больше не модератор — кнопки в админке не работают"); TGUser.objects.filter(id=adm.id).update(username="a1")

# ── прислали по старой цене, одобрили по новой: в записи — сколько начислили ──
op = TGUser.objects.create(tg_id=850, fullname="Old price")
photo(850, "p1", shot(51)); p1 = last(); L._sync.hset(f"proof:{p1}", "points", 1)
feed(701, data=f"pfm:a:{p1}"); check(bal(op) == 5 and PF.get(p1)["points"] == 5 and any(x[0] == 850 and "+5" in x[1] for x in OUT), "в записи и в сообщении — новая цена")
check("Admin, " in page("approved"), "в админке видно, кто решил")
PF.POINTS = 30; now = 1798050000; L._sync.delete("proof:all")
def old(pid, uid, at, **k): L._sync.hset(f"proof:{pid}", mapping={"tg": 900 + pid, "uid": uid, "points": 5, "status": "approved", "created": at - 60, "decided_at": at, "photo": "x.jpg", **k}); L._sync.zadd("proof:all", {pid: at})
old(901, op.id, now); old(902, op.id, 1798000000); old(903, 0, now, username="g")
late = TGUser.objects.create(tg_id=1804, fullname="Late", balance=5); TGUser.objects.filter(id=late.id).update(created=timezone.datetime.fromtimestamp(now + 600, tz=timezone.utc)); old(904, late.id, now, username="g", credited=1)
check(PF.fix_price_once_20261223() == (3, 1) and PF.fix_price_once_20261223() == (0, 0), "исправление срабатывает один раз")
check([PF.get(i)["points"] for i in (901, 902, 903, 904)] == [30, 5, 30, 30] and bal(op) == 5 and bal(late) == 30, "записи 30, старые 5 не тронуты, доплата только тому, кто получил 5 при регистрации")
PF.POINTS = 5

PF.ON = False; check(PF.summary(new.id) is None and call(new, {"photo": up(shot(30))})["result"] == "bad", "PROOFS=0 — выключено"); PF.ON = True
print(f"OK: {ok} проверок")

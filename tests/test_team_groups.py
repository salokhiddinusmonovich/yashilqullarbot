"""👥 Группы команды → сайт: подключение, вход и выход, фильтр фото, решение основателя, API."""
import os, sys, asyncio, io, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"; os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
import django; django.setup()
from django.conf import settings; settings.ALLOWED_HOSTS = ["*"]; settings.MEDIA_ROOT = tempfile.mkdtemp()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, fakeredis.aioredis, tgbot.services.lang as L
srv = fakeredis.FakeServer(); L._sync = fakeredis.FakeRedis(server=srv, decode_responses=True); L._async = fakeredis.aioredis.FakeRedis(server=srv, decode_responses=True)
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.test import Client
from PIL import Image
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.utils import exceptions
from app_telegram.models import TGUser, TeamMemberYashilQullar
from app_telegram import faces, team_groups as TG
import bot as B
import tgbot.services.team_sync as TS
TS.PAUSE = 0

ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)

def pic(color, size=(400, 500)):
    b = io.BytesIO(); Image.new("RGB", size, color).save(b, "PNG"); return b.getvalue()

# ── сам фильтр: без лица, мелкое, битое ──
check(faces.check(pic("white")) == "no_face", "картинка без лица — не годится")
check(faces.check(pic("white", (200, 200))) == "small" and faces.check(b"x") == "broken", "мелкая и битая — не годятся")
# дальше вердикт задаём цветом: зелёное фото «хорошее»
def fake(data):
    r, g, b = Image.open(io.BytesIO(data)).convert("RGB").getpixel((5, 5)); return "ok" if g > 200 and r < 50 else "blurry"
faces.check = fake

GID = -1001
INSIDE, OUT, PHOTOS, EDITS, ALERTS, TGPIC, BOT_ADMIN = {}, [], [], [], [], {}, {"v": True}
U = lambda i, bot=False: types.User(id=i, is_bot=bot, first_name="x")
async def get_me(self): return U(123456, True)
async def get_chat_member(self, chat_id, user_id):
    if user_id == 123456: return types.ChatMember(status="administrator" if BOT_ADMIN["v"] else "member", user=U(user_id, True))
    st = INSIDE.get(user_id)
    if st is None: raise exceptions.BadRequest("Bad Request: user not found")
    if st == "error": raise exceptions.BadRequest("Bad Request: something else")
    return types.ChatMember(status=st, user=U(user_id))
async def count(self, chat_id): return 10
async def get_chat(self, chat_id): return types.Chat(id=chat_id, type="supergroup", title="Koord <1>")
async def send_message(self, chat_id, text, *a, reply_markup=None, **k): OUT.append((chat_id, text, reply_markup))
async def send_photo(self, chat_id, photo, caption=None, reply_markup=None, **k): PHOTOS.append((chat_id, caption, reply_markup))
async def answer_cb(self, callback_query_id=None, text=None, **k): ALERTS.append(text)
async def edit_text(self, text, *a, reply_markup=None, **k): EDITS.append(text)
async def edit_kb(self, *a, reply_markup=None, **k): EDITS.append(reply_markup)
async def profile_photos(self, user_id, offset=None, limit=None):
    return types.UserProfilePhotos(total_count=1, photos=[[types.PhotoSize(file_id=f"p{user_id}", file_unique_id="x", width=1, height=1)]] if user_id in TGPIC else [])
async def download(self, fid, destination=None, **k): destination.write(TGPIC[int(fid[1:])])
for name, fn in dict(get_me=get_me, get_chat_member=get_chat_member, get_chat_member_count=count, get_chat=get_chat, send_message=send_message, send_photo=send_photo,
                     answer_callback_query=answer_cb, edit_message_text=edit_text, edit_message_reply_markup=edit_kb,
                     get_user_profile_photos=profile_photos, download_file_by_id=download).items(): setattr(Bot, name, fn)

class Cfg:
    class misc: miniapp_url = "https://app.yashilqollar.uz"
    class tg_bot: admin_ids = []
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"); bot["config"] = Cfg
dp = Dispatcher(bot, storage=MemoryStorage()); B.register_all_filters(dp); B.register_all_handlers(dp)
def user(tg, name, color=None, **kw):
    u = TGUser.objects.create(tg_id=tg, fullname=name, **kw)
    if color: u.photo.save(f"{tg}.png", ContentFile(pic(color)))
    return u
GREEN, RED = (0, 255, 0), (255, 0, 0)
user(1, "Boss", GREEN, role="Founder"); user(2, "Oddiy", is_admin=True)
aziza = user(10, "AZIZA  karimova", GREEN, region="samarkand", balance=5); bad = user(11, "Bekzod", RED, username="bek"); user(12, "Rasmsiz")
user(13, "Chet", GREEN); alt = user(14, "Malika", RED); lead = user(15, "Lead", GREEN, username="Shahlo_Z"); TeamMemberYashilQullar.objects.create(fullname="Lead", telegram_username="@shahlo_z")
TGPIC[14] = pic(GREEN); INSIDE.update({1: "creator", 10: "member", 11: "member", 12: "administrator", 14: "restricted", 15: "member"})

chat = {"id": GID, "type": "supergroup", "title": "Koord <1>"}
def go(**upd):
    async def run():
        Dispatcher.set_current(dp); Bot.set_current(bot)
        await dp.process_update(types.Update(**{"update_id": 1, **upd}))
        await asyncio.gather(*[x for x in asyncio.all_tasks() if x is not asyncio.current_task()])
    for x in (OUT, PHOTOS, EDITS, ALERTS): x.clear()
    cache.clear(); asyncio.run(run())
def moved(by, who, old, new, kind="chat_member"):
    m = lambda s: {"status": s, "user": {"id": who, "is_bot": who == 123456, "first_name": "x"}}
    go(**{kind: {"chat": chat, "from": {"id": by, "is_bot": False, "first_name": "x"}, "date": 0, "old_chat_member": m(old), "new_chat_member": m(new)}})
botm = lambda by, old, new: moved(by, 123456, old, new, "my_chat_member")
def cb(uid, data): go(callback_query={"id": "1", "from": {"id": uid, "is_bot": False, "first_name": "x"}, "chat_instance": "1", "data": data, "message": {"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"}}})
def say(uid, text): go(message={"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"}, "from": {"id": uid, "is_bot": False, "first_name": "x"}, "text": text, "entities": [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}]})
cbs = lambda kb: [b.callback_data for r in kb.inline_keyboard for b in r]
def approve_all():
    """Основатель нажал «Показать» у всех, кого раньше пропускала автопроверка."""
    ver, dec = TG.verdicts(), TG.forced()
    for u in TG._users(TG.all_members() | set(TG.roles())):
        p = TG._shown_by_robot(u, ver.get(u.tg_id))
        if p and not dec.get(u.tg_id):
            TG._r().hset("team:force", str(u.tg_id), f"show:{TG.sig(u)}" if p == u.photo.name else f"alt:{p}")

def site(key="coordinator", approve=True):
    if approve: approve_all()
    cache.clear(); r = Client().get("/team/groups/").json(); return {m["fullname"]: m for s in r["sections"] if s["key"] == key for m in s["members"]}

# ── подключение ──
INSIDE[1] = "creator"
say(1, "/jamoa"); check("birorta" in OUT[0][1], "/jamoa без групп — как подключить")
chat["title"] = "Boshqa guruh"; botm(2, "left", "member"); check(not OUT, "не основатель добавил в чужую группу — бот молчит")
chat["title"] = "Yashil Qo'llar - Andijon Koordinatorlar"; botm(2, "left", "member")
check([o[0] for o in OUT] == [1] and len(cbs(OUT[0][2])) == 5 and f"tgl:mixed:" in " ".join(cbs(OUT[0][2])), "админ-аккаунт добавил в группу Yashil Qo'llar — вопрос уходит основателю")
botm(2, "member", "left"); chat["title"] = "Koord <1>"
botm(1, "left", "member"); check(OUT[0][0] == 1 and "&lt;1&gt;" in OUT[0][1] and "admin" not in OUT[0][1] and len(cbs(OUT[0][2])) == 5, "добавил основатель — вопрос «какая команда», админ не нужен")
cb(2, f"tgl:coordinator:{GID}"); check(not TG.groups() and "asoschi" in ALERTS[0], "раздел выбирает только основатель")
BOT_ADMIN["v"] = False; cb(1, f"tgl:coordinator:{GID}")
check("ro'yxatdan o'tgan: 6" in OUT[-1][1] and "Saytda: 0" in OUT[-1][1] and cbs(OUT[-1][2]) == ["tgr"], "выбрал раздел → сверка сразу, бот обычный участник (без админа), отчёт с числами")
botm(1, "member", "administrator"); check(not OUT, "потом дали админа — повторно не спрашивает")
check(not site(approve=False), "новые фото без «Показать» основателя на сайт не выходят")
s = site(); check(set(s) == {"Aziza Karimova", "Malika"}, "на сайте только с хорошим фото; основатель и оргкоманда не дублируются")
check(set(s["Malika"]) == {"id", "fullname", "photo", "region"} and "team_groups/14_" in s["Malika"]["photo"], "плохое фото в анкете → взяли из профиля Telegram; лишних данных в API нет")
check(not site("brand_face") and len(Client().get("/team/groups/").json()["sections"]) == 3, "остальные разделы пустые, но есть")

# ── вход и выход ──
moved(13, 13, "left", "member"); check("Chet" in site(), "вступил → сразу на сайте")
moved(13, 13, "member", "left"); check("Chet" not in site(), "вышел → пропал")
svc = lambda **k: go(message={"message_id": 2, "date": 0, "chat": chat, "from": {"id": 13, "is_bot": False, "first_name": "x"}, **k})
svc(new_chat_members=[{"id": 13, "is_bot": False, "first_name": "Chet"}]); check("Chet" in site(), "бот без админа: служебное «вступил» → на сайте")
svc(left_chat_member={"id": 13, "is_bot": False, "first_name": "Chet"}); check("Chet" not in site(), "служебное «вышел» → пропал")
moved(99, 99, "left", "member"); user(99, "Keyin", GREEN); asyncio.run(TS.check_photos(bot, TG.all_members())); check("Keyin" in site(), "сначала вступил, потом зарегистрировался → появился")
INSIDE[10] = "error"; INSIDE[99] = "left"; asyncio.run(TS.sync_group(bot, GID)); check("Aziza Karimova" in site() and "Keyin" not in site(), "сверка: сбой Telegram никого не убирает, вышедшего — убирает")

# ── спорные фото ──
cb(2, "tgr"); check(not PHOTOS and not OUT, "проверять фото может только основатель")
cb(1, "tgr"); check(len(PHOTOS) == 1 and "Bekzod" in PHOTOS[0][1] and "xira" in PHOTOS[0][1] and any("Rasmsiz" in o[1] and cbs(o[2])[0] == "tgf:h:12" and "tgf:s:12" not in cbs(o[2]) for o in OUT), "карточка с причиной; без фото — только «не показывать»")
cb(2, "tgf:s:11"); check("Bekzod" not in site(), "чужой не покажет")
cb(1, "tgf:s:11"); check("Bekzod" in site(), "основатель показал с этим фото")
bad.photo.save("new.png", ContentFile(pic(RED, (410, 500)))); check("Bekzod" not in site(), "человек сменил фото — разрешение больше не действует")
say(1, "/jamoa @bek"); check(cbs(PHOTOS[0][2])[:2] == ["tgf:s:11", "tgf:h:11"] and "tgp:mobilograph:11" in cbs(PHOTOS[0][2]), "/jamoa @username — карточка, можно выбрать раздел")
cb(1, "tgf:h:10"); check("Aziza Karimova" not in site(), "скрыл → пропала")
cb(1, "tgf:s:10"); check("Aziza Karimova" in site(), "вернул")
say(1, "/jamoa"); check("<b>Koordinatorlar</b>: 2" in OUT[0][1] and "tgs" in cbs(OUT[0][2]), "/jamoa — сколько людей и кнопка обновления")
say(2, "/jamoa"); check("asoschi" in OUT[0][1], "/jamoa — только основателю")

# ── ошиблись разделом ──
say(1, "/jamoa"); check(f"tgc:{GID}" in cbs(OUT[0][2]), "/jamoa — у каждой группы кнопка ✏️")
cb(2, f"tgc:{GID}"); check(not OUT, "чужой раздел не меняет")
cb(1, f"tgc:{GID}"); check(f"tgl:brand_face:{GID}" in cbs(OUT[0][2]), "✏️ → снова вопрос «какая команда»")
cb(1, f"tgl:brand_face:{GID}"); check(TG.groups()[GID]["section"] == "brand_face" and "Aziza Karimova" in site("brand_face") and not site(), "выбрал другой раздел — люди переехали")
cb(1, f"tgl:coordinator:{GID}"); check("Aziza Karimova" in site(), "вернул обратно")

# ── миграция и отключение ──
go(message={"message_id": 1, "date": 0, "chat": chat, "from": {"id": 1, "is_bot": False, "first_name": "x"}, "migrate_to_chat_id": -2002})
check(set(TG.groups()) == {-2002} and "Aziza Karimova" in site(), "группа стала супергруппой — ничего не потерялось")
chat["id"] = -2002; botm(1, "administrator", "kicked"); check(not TG.groups() and not site() and "chiqarildim" in OUT[0][1], "бота убрали → люди пропали, основателю сообщение")
# ── служебные аккаунты и повторы ──
from types import SimpleNamespace as _N
check(all(TG.is_service(_N(fullname=f, username=u)) for f, u in [("Admin", None), ("Ali", "yqadmin"), ("Yashil Qo'llar - Admin", "x"), ("Helper", "some_bot")])
      and not TG.is_service(_N(fullname="Akmalova Zilola", username="zilola")), "«Admin», боты и аккаунт проекта — служебные")
chat["id"] = GID; botm(1, "left", "member"); cb(1, f"tgl:coordinator:{GID}")
chat["id"] = -3003; chat["title"] = "Media 2"; botm(1, "left", "member"); cb(1, f"tgl:mobilograph:-3003")
for g in (GID, -3003): TG.set_member(g, 10, True)
check("Aziza Karimova" in site() and "Aziza Karimova" not in site("mobilograph"), "человек в двух группах — на сайте один раз")
user(77, "Admin", GREEN); TG.set_member(GID, 77, True); asyncio.run(TS.check_photos(bot, [77])); check("Admin" not in site(), "аккаунт «Admin» на сайт не попадает")
noz = user(78, "Nozanin Qahramonova", GREEN, username="noz_q"); TG.set_member(GID, 78, True); asyncio.run(TS.check_photos(bot, [78]))
check("Nozanin Qahramonova" in site(), "координатор показан")
TeamMemberYashilQullar.objects.create(fullname="Qahramonova  Nozanin", telegram_username=None)
check("Nozanin Qahramonova" not in site(), "уже есть в Organization без ника — узнаём по имени, второй раз не показываем")
user(79, "Nozanin", GREEN); TG.set_member(GID, 79, True); asyncio.run(TS.check_photos(bot, [79])); check("Nozanin" in site(), "одно совпавшее имя — не повод прятать")
hid = user(6368105590, "Bexruz Egamberdiyev", GREEN); TG.set_member(GID, hid.tg_id, True); asyncio.run(TS.check_photos(bot, [hid.tg_id]))
check("Bexruz Egamberdiyev" not in site() and TG.members(GID) >= {hid.tg_id}, "скрытый основателем — не на сайте, хотя в группе")
# ── карточка сооснователя: возвращена на сайт ──
imr = TeamMemberYashilQullar.objects.create(id=24, fullname="Ergashev Imronbek", telegram_username="Imronbek_Ergashev", focus="founder")
user(80, "Imronbek Ergashev", GREEN, username="imronbek_ergashev"); TG.set_member(GID, 80, True); asyncio.run(TS.check_photos(bot, [80]))
check("Imronbek Ergashev" not in site() and TeamMemberYashilQullar.objects.filter(id=24).exists(), "он среди основателей, поэтому в группах второй раз не показан")
from app_telegram.team_return import restore
check(restore() and not restore(), "карточка возвращается один раз")
back = [m for m in Client().get("/team/").json() if m["id"] == 24]
check(len(back) == 1 and back[0]["focus"] == "founder" and "Co-founder" in back[0]["bio"] and "ergashev_imronbek" in back[0]["photo"], "снова в /team/: сооснователь с новым фото")
# ── смешанная группа: раздел у каждого свой ──
MG = -5005; chat["id"] = MG; chat["title"] = "Yashil Qo'llar - Media Team"; botm(1, "left", "member")
c1 = user(81, "Dilnoza Brand", GREEN); c2 = user(82, "Jasur Koord", GREEN, role="coordinator"); c3 = user(83, "Malika Mobi", GREEN)
INSIDE.update({81: "member", 82: "member", 83: "member"}); cb(1, f"tgl:mixed:{MG}")
asyncio.run(asyncio.sleep(0.5))
cards = [o for o in OUT if o[2] and any(x.startswith("tgp:") for x in cbs(o[2]))]
check(TG.groups()[MG]["section"] == TG.MIXED and {81, 82, 83} <= TG.members(MG), "«смешанная» — группа подключена, участники найдены")
check(len(cards) >= 3 and not ({"Dilnoza Brand", "Jasur Koord", "Malika Mobi"} & set(site()) | set(site("brand_face")) | set(site("mobilograph"))),
      "основателю карточки «кто это?», на сайте их пока нет")
check(any("Jasur" in o[1] and "Ehtimol: Koordinator" in o[1] and "tgp:coordinator:82" in cbs(o[2]) for o in cards), "подсказка по роли в базе")
cb(2, "tgp:brand_face:81"); check(81 not in TG.roles(), "не основатель роль не ставит")
cb(1, "tgp:brand_face:81"); cb(1, "tgp:coordinator:82"); cb(1, "tgp:mobilograph:83"); asyncio.run(TS.check_photos(bot, [81, 82, 83]))
check("Dilnoza Brand" in site("brand_face") and "Jasur Koord" in site() and "Malika Mobi" in site("mobilograph"), "после выбора — каждый в своём разделе")
cb(1, "tgp:hide:83"); check("Malika Mobi" not in site("mobilograph"), "«не показывать» — убран")
TG.set_member(GID, 82, True); TG.set_role(82, None); check("Jasur Koord" in site(), "без роли, но в обычной группе — раздел этой группы")
TG.set_role(82, "brand_face"); check("Jasur Koord" in site("brand_face") and "Jasur Koord" not in site(), "роль сильнее группы, человек показан один раз")
say(1, "/jamoa"); check(any("Turli odamlar" in o[1] and any(b.callback_data == "tgm" for r in o[2].inline_keyboard for b in r) for o in OUT), "/jamoa показывает смешанные группы и кнопку «указать разделы»")
solo = user(84, "Sevara Qolda", GREEN, username="sevara_q"); say(1, "/jamoa @sevara_q"); cb(1, "tgp:brand_face:84"); asyncio.run(TS.check_photos(bot, [84]))
check("Sevara Qolda" in site("brand_face"), "вручную: /jamoa @username → раздел, даже если её нет в группах бота")
# ── страница координаторов: скрытых нет и там ──
TGUser.objects.filter(tg_id__in=[hid.tg_id, noz.tg_id]).update(role="coordinator", region="samarkand")
TGUser.objects.create(fullname="Telegramsiz", role="coordinator", region="samarkand")
reg = [m["fullname"] for g in Client().get("/team/regional-overview/").json() for m in g["members"]]
check(hid.fullname not in reg and {"Nozanin Qahramonova", "Telegramsiz"} <= set(reg), "скрытого нет и среди координаторов регионов, остальные на месте")
# ── фото только после основателя + просьба прислать фото ──
TG._r().delete("team:approve:20261223")
newbie = user(85, "Nodira Yangi", GREEN); TG.set_member(GID, 85, True); asyncio.run(TS.check_photos(bot, [85]))
check("Nodira Yangi" not in site(approve=False), "новичок с хорошим фото ждёт «Показать»")
before = set(site(approve=False)); TG.approve_current_once(); check(set(site(approve=False)) >= before and "Nodira Yangi" in site(approve=False), "разовое одобрение тех, кого раньше пропускала автопроверка")
check(TG.approve_current_once() == 0, "разовое одобрение — один раз")
nophoto = user(86, "Rasmi Yoq"); TG.set_member(GID, 86, True)
say(1, "/rasm_sorash"); prev = OUT[-1]
check("Rasmi Yoq" in prev[1] and cbs(prev[2]) == ["tph:go", "tph:no"] and not [o for o in OUT if o[0] == 86], "/rasm_sorash — текст и список, никому не отправлено")
say(2, "/rasm_sorash"); check(not OUT, "чужому — молчит")
cb(1, "tph:no"); check(not [o for o in OUT if o[0] == 86] and not TG.photo_asked(86), "«Не сейчас» — никому")
cb(1, "tph:go"); check(any(o[0] == 86 for o in OUT) and TG.photo_asked(86) and not any(o[0] == 85 for o in OUT), "«Отправить» — только тем, кого нет на сайте")
async def fake_dl(self, destination_file=None, **k):
    (destination_file.write(pic(GREEN)) if hasattr(destination_file, "write") else open(destination_file, "wb").write(pic(GREEN)))
types.PhotoSize.download = fake_dl
go(message={"message_id": 3, "date": 1798000000, "chat": {"id": 86, "type": "private"}, "from": {"id": 86, "is_bot": False, "first_name": "R"},
            "photo": [{"file_id": "p86", "file_unique_id": "u86", "width": 800, "height": 800}]})
asyncio.run(asyncio.sleep(0.3))
check(TGUser.objects.get(tg_id=86).photo and not TG.photo_asked(86) and any(o[0] == 86 for o in OUT), "человек прислал фото → в профиле, спасибо")
check(any(p[0] == 1 and "Rasmi Yoq" in p[1] for p in PHOTOS) and "Rasmi Yoq" not in site(approve=False), "основателю карточка, на сайт — только после «Показать»")
# ── вручную, без аккаунта ──
say(2, "/jamoa_qosh"); check(not OUT, "/jamoa_qosh — только основатель")
say(1, "/jamoa_qosh"); check("qo'lda" in OUT[-1][1], "/jamoa_qosh — как добавить")
go(message={"message_id": 4, "date": 1798000000, "chat": {"id": 1, "type": "private"}, "from": {"id": 1, "is_bot": False, "first_name": "B"},
            "caption": "Xadicha Hamzaeva", "photo": [{"file_id": "p1", "file_unique_id": "u1", "width": 800, "height": 800}]})
check(cbs(OUT[-1][2]) == ["tgx:sec:brand_face", "tgx:sec:coordinator", "tgx:sec:mobilograph"], "фото с именем → выбор раздела")
cb(1, "tgx:sec:brand_face"); check("Xadicha Hamzaeva" in site("brand_face", approve=False), "добавлена на сайт сразу (фото прислал основатель)")
mid = TG.manual()[0].mid; cb(2, f"tgx:del:{mid}"); check(TG.manual(), "убрать — только основатель")
cb(1, f"tgx:del:{mid}"); check("Xadicha Hamzaeva" not in site("brand_face", approve=False), "убрал — пропала")
print(f"OK: {ok} проверок")

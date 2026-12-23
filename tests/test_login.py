"""🔑 Вход: ссылка с сайта через бота (и в режиме скриншотов), виджет, пароль, перебор, регистр email."""
import os, sys, asyncio, hashlib, hmac, time
from datetime import timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"; os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
os.environ["SHOT_ONLY"] = "1"; os.environ["PROOF_MODERATORS"] = "salo_kh"
import django; django.setup()
from django.conf import settings; settings.TELEGRAM_BOT_TOKEN = "123456:TEST"
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, fakeredis.aioredis, tgbot.services.lang as L
srv = fakeredis.FakeServer(); L._sync = fakeredis.FakeRedis(server=srv, decode_responses=True); L._async = fakeredis.aioredis.FakeRedis(server=srv, decode_responses=True)
from django.utils import timezone
from rest_framework.test import APIRequestFactory
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from API import api
from app_telegram.models import LoginToken, TGUser
from tgbot.i18n import t
import bot as B
ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)
OUT = []
async def fake_send(self, chat_id, text, *a, **k): OUT.append(text)
async def fake_edit(self, text, *a, **k): OUT.append(text)
async def _nop(self, *a, **k): return True
# картинка с подписью (tgbot/services/cards.py) записывается так же, как текст
async def fake_photo(self, chat_id, photo, caption=None, **k): return await fake_send(self, chat_id, caption or "", **k)
Bot.send_message = fake_send; Bot.send_photo = fake_photo; Bot.edit_message_text = fake_edit; Bot.answer_callback_query = _nop
class Cfg:
    class misc: miniapp_url = "https://app.yashilqollar.uz"
    class tg_bot: admin_ids = []
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"); bot["config"] = Cfg
dp = Dispatcher(bot, storage=MemoryStorage()); B.register_all_filters(dp); B.register_all_handlers(dp)
def run(uid, name, **u):
    OUT.clear(); Dispatcher.set_current(dp); Bot.set_current(bot)
    asyncio.run(dp.process_update(types.Update(update_id=1, **u)))
who = lambda uid, name: {"id": uid, "is_bot": False, "first_name": name}
def start(uid, arg, name="Nick"):
    run(uid, name, message={"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"}, "from": who(uid, name), "text": f"/start {arg}", "entities": [{"type": "bot_command", "offset": 0, "length": 6}]})
def tap(uid, data, name="Nick"):
    run(uid, name, callback_query={"id": "1", "chat_instance": "1", "data": data, "from": who(uid, name), "message": {"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"}}})
f = APIRequestFactory()
def post(view, data): return view.as_view()(f.post("/", data, format="json"))
def poll(tok): return api.LoginTokenStatusView.as_view()(f.get("/"), token=tok)
def token(): return post(api.CreateLoginTokenView, {}).data["token"]

u = TGUser.objects.create(tg_id=700, fullname="Aziza Karimova")
tok = token(); start(700, f"login_{tok}")
check(OUT == [t("login_ask")] and poll(tok).data["status"] == "pending", "вход с сайта работает при скриншотах, но без «Да» не пускает")
tap(700, f"login:{tok}"); r = poll(tok); u.refresh_from_db()
check(OUT == [t("login_confirmed")] and r.data["status"] == "confirmed" and r.data["user"]["id"] == u.id, "«Да, это я» → вошли")
check(u.fullname == "Aziza Karimova", "имя из анкеты не заменяется ником")
check(poll(tok).status_code == 404, "ссылка одноразовая")
tok = token(); start(700, f"login_{tok}"); tap(700, "login:no"); check(OUT == [t("login_refused")] and poll(tok).data["status"] == "pending", "«Нет» → не пускаем")
LoginToken.objects.filter(token=tok).update(created_at=timezone.now() - timedelta(minutes=16))
start(700, f"login_{tok}"); check(OUT == [t("login_expired")], "через 15 минут ссылка не действует")
tap(700, f"login:{tok}"); check(OUT == [t("login_expired")] and poll(tok).status_code == 404, "и старая кнопка тоже")
tok = token(); tap(800, f"login:{tok}", "Yangi"); check(TGUser.objects.get(tg_id=800).fullname == "Yangi", "новый человек с сайта: аккаунт создаётся")
start(700, ""); check("+30" in OUT[0], "обычный /start по-прежнему просит скриншот")
tap(700, "acc_new_user"); check(OUT == [], "остальные старые кнопки по-прежнему закрыты")

def widget(auth_date, **kw):
    d = {"id": "700", "first_name": "Nick", "auth_date": str(auth_date), **kw}
    d["hash"] = hmac.new(hashlib.sha256(b"123456:TEST").digest(), "\n".join(f"{k}={v}" for k, v in sorted(d.items())).encode(), hashlib.sha256).hexdigest()
    return post(api.TelegramLoginView, d).status_code
check(widget(int(time.time())) == 200 and widget(int(time.time()) - 90000) == 401, "виджет Telegram: данные старше суток не принимаем")
u.refresh_from_db(); check(u.fullname == "Aziza Karimova", "виджет тоже не меняет имя")

from rest_framework.test import force_authenticate
site = TGUser.objects.create(fullname="Sayt <i>Odam", email="odam@s.uz")
def link(user):
    rq = f.post("/"); force_authenticate(rq, user=user); return api.TelegramLinkView.as_view()(rq)
arg = link(site).data["deep_link"].split("start=")[1]
start(901, arg); check("Sayt &lt;i&gt;Odam" in OUT[0] and "odam@s.uz" not in OUT[0], "привязка с сайта: показываем, чей аккаунт, почту прячем")
tap(901, "tglink:no"); site.refresh_from_db(); check(site.tg_id is None, "«Нет» — не привязываем")
start(700, arg); check(OUT == [t("tglink_has_account")], "у Telegram уже есть аккаунт — подсказываем войти через Telegram")
tap(901, "tglink:" + arg[5:]); site.refresh_from_db(); check(site.tg_id == 901 and OUT == [t("link_success", name="Sayt &lt;i&gt;Odam")], "«Да» — привязан, в режиме скриншотов без меню")
tap(902, "tglink:" + arg[5:]); site.refresh_from_db(); check(site.tg_id == 901 and OUT == [t("login_expired")], "ссылка одноразовая")
check(link(site).status_code == 409, "второй раз привязывать нечего")

PW = "Yashil-2026-qol"
check(post(api.RegisterView, {"fullname": "Ali", "email": "Ali@Example.com", "password": PW}).status_code == 201 and TGUser.objects.filter(email="ali@example.com").exists(), "регистрация на сайте: email строчными")
check(post(api.RegisterView, {"fullname": "Ali", "email": "ALI@example.com", "password": PW}).status_code == 400, "тот же email другим регистром — занят")
login = lambda pw, email="ALI@example.com": post(api.PasswordLoginView, {"email": email, "password": pw}).status_code
check(login(PW) == 200, "вход: регистр email не важен")
for _ in range(10): login("wrong")
check(login(PW) == 400, "10 ошибок подряд → пауза даже с верным паролем")
L._sync.flushall(); check(login(PW) == 200, "пауза прошла → вход снова работает")
import tempfile, pathlib
from concurrent.futures import ThreadPoolExecutor
from app_telegram import certificates as C
from dj_ac.secret_key import load_or_create
kp = pathlib.Path(tempfile.mkdtemp()) / "b" / ".secret_key"
keys = set(ThreadPoolExecutor(8).map(lambda _: load_or_create(kp), range(16)))
check(len(keys) == 1 and len(keys.pop()) > 40 and oct(kp.stat().st_mode)[-3:] == "600" and len(list(kp.parent.iterdir())) == 1, "ключ входа создаётся сам, один на web и bot")
check(settings.SECRET_KEY != settings.LEGACY_SECRET_KEY and C.verify_short(5, C._legacy(5)[:10]) and C.verify_short(5, C.sign(5)[:10]) and not C.verify_short(6, C.sign(5)[:10]), "QR на выданных сертификатах открываются и после смены ключа")
real, L._sync = L._sync, None
import app_telegram.logins as LG
LG._r = lambda: (_ for _ in ()).throw(ConnectionError()); check(login(PW) == 200, "Redis недоступен → вход не ломается")
print(f"OK: {ok} проверок")

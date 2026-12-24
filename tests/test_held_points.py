"""🎁 Баллы, которые ждали регистрации: приходят один раз; картинка в личке не остаётся без ответа."""
import os, sys, asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"; os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
import django; django.setup()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, fakeredis.aioredis, tgbot.services.lang as L
srv = fakeredis.FakeServer(); L._sync = r = fakeredis.FakeRedis(server=srv, decode_responses=True); L._async = fakeredis.aioredis.FakeRedis(server=srv, decode_responses=True)
import app_telegram.telegram as TG
SENT = []; TG.send_in_background = lambda msgs, on_done=None: SENT.extend(msgs)
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from app_telegram import held_points as H
from app_telegram.models import TGUser
from tgbot.i18n import t
import bot as B
ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)
r.hset(H.KEY, 50, 60)

new = TGUser.objects.create(tg_id=50, fullname="Yangi"); new.refresh_from_db()
check(new.balance == 60 and SENT == [(50, t("held_claimed", "uz", pts=60))], "зарегистрировался → баллы и сообщение")
new.fullname = "Yangi A"; new.save(); check(H.claim(new) == 0 and TGUser.objects.get(pk=new.pk).balance == 60, "второй раз не начисляем")
r.hset(H.KEY, 70, 30); site = TGUser.objects.create(fullname="Sayt"); site.tg_id = 70; site.save(update_fields=["tg_id"]); site.refresh_from_db()
check(site.balance == 30, "привязал Telegram к аккаунту сайта → тоже пришли")

OUT = []
async def fake_send(self, chat_id, text, *a, **k): OUT.append(text)
Bot.send_message = fake_send
class Cfg:
    class misc: miniapp_url = "https://app.yashilqollar.uz"
    class tg_bot: admin_ids = []
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"); bot["config"] = Cfg
dp = Dispatcher(bot, storage=MemoryStorage()); B.register_all_filters(dp); B.register_all_handlers(dp)
Dispatcher.set_current(dp); Bot.set_current(bot)
asyncio.run(dp.process_update(types.Update(update_id=1, message={"message_id": 1, "date": 0, "chat": {"id": 50, "type": "private"}, "from": {"id": 50, "is_bot": False, "first_name": "U"},
    "photo": [{"file_id": "f", "file_unique_id": "f", "width": 9, "height": 9}]})))
check(OUT == [t("photo_unexpected", "uz")] and TGUser.objects.get(pk=new.pk).balance == 60, "картинка → короткий ответ, баллов нет")
print(f"OK: {ok} проверок")

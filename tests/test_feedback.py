"""💬 Отзывы: дата рождения не становится комментарием, старое ожидание комментария и старые звёздочки не срабатывают."""
import os, sys, asyncio, time
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"; os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
import django; django.setup()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, fakeredis.aioredis, tgbot.services.lang as L
srv = fakeredis.FakeServer(); L._sync = fakeredis.FakeRedis(server=srv, decode_responses=True); L._async = fakeredis.aioredis.FakeRedis(server=srv, decode_responses=True)
from django.utils import timezone
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from app_telegram.feedback_dates import move_dates
from app_telegram.models import EcoProject, EventFeedback, TGUser
from tgbot.handlers.feedback import FeedbackStates
from tgbot.i18n import t
from tgbot.services import subscription as S
import bot as B
ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)
OUT = []
async def fake_send(self, chat_id, text="", *a, **k): OUT.append((chat_id, text))
async def fake_edit(self, text, chat_id=None, *a, **k): OUT.append((chat_id, text))
async def fake_photo(self, chat_id, photo, caption=None, **k): OUT.append((chat_id, caption or ""))
async def _yes(*a, **k): return True
Bot.send_message = fake_send; Bot.edit_message_text = fake_edit; Bot.send_photo = fake_photo; Bot.answer_callback_query = _yes; S.check = _yes
class Cfg:
    class misc: miniapp_url = "https://app.yashilqollar.uz"
    class tg_bot: admin_ids = []
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"); bot["config"] = Cfg
dp = Dispatcher(bot, storage=MemoryStorage()); B.register_all_middlewares(dp, Cfg); B.register_all_filters(dp); B.register_all_handlers(dp)
LOOP = asyncio.new_event_loop(); asyncio.set_event_loop(LOOP)
who = {"id": 10, "is_bot": False, "first_name": "U"}; chat = {"id": 10, "type": "private"}
def run(**u):
    OUT.clear(); Dispatcher.set_current(dp); Bot.set_current(bot)
    async def go(): await dp.process_update(types.Update(update_id=1, **u)); await asyncio.sleep(0.05)
    LOOP.run_until_complete(go())
def say(text): run(message={"message_id": 1, "date": 0, "chat": chat, "from": who, "text": text})
def tap(data): run(callback_query={"id": "1", "chat_instance": "1", "data": data, "from": who, "message": {"message_id": 1, "date": 0, "chat": chat}})
def waiting(): return LOOP.run_until_complete(dp.storage.get_state(chat=10, user=10)) == FeedbackStates.waiting_for_comment.state
def hang(p, **k):
    async def go():
        await dp.storage.set_state(chat=10, user=10, state=FeedbackStates.waiting_for_comment.state)
        await dp.storage.set_data(chat=10, user=10, data={"project_id": p.id, "rating": 5, **k})
    LOOP.run_until_complete(go())
to_admin = lambda: [x[1] for x in OUT if x[0] == 1]
event = lambda days: EcoProject.objects.create(title=f"Plogging {days}", date=timezone.now() - timedelta(days=days), region="fargona")

TGUser.objects.create(tg_id=1, fullname="Admin", is_admin=True)
v = TGUser.objects.create(tg_id=10, fullname="Vali", region="fargona")
new, old = event(1), event(90)
L._sync.sadd("bday:asked", 10)

hang(old); say("26.03.2008"); v.refresh_from_db(); fb = EventFeedback.objects.get(project=old)
check(v.birth_date == date(2008, 3, 26) and (10, t("bday_saved", "uz", date="26.03.2008")) in OUT, "случай со скриншота: дата попадает в профиль")
check(fb.rating == 5 and not fb.comment and not to_admin() and not waiting(), "оценка сохранена без комментария, админам старый отзыв не приходит")

TGUser.objects.filter(id=v.id).update(birth_date=None)
tap(f"fb_rate_{new.id}_4"); check(waiting(), "свежая оценка: ждём комментарий")
say("27.03.2008"); v.refresh_from_db(); fb = EventFeedback.objects.get(project=new)
check(v.birth_date == date(2008, 3, 27) and fb.rating == 4 and not fb.comment and len(to_admin()) == 1 and "2008" not in to_admin()[0], "дата сразу после оценки: и дата в профиле, и отзыв без неё")

tap(f"fb_rate_{new.id}_5"); say("Hammasi zo'r"); fb.refresh_from_db()
check(fb.comment == "Hammasi zo'r" and len(to_admin()) == 1 and "Hammasi zo" in to_admin()[0], "обычный комментарий работает как раньше")
hang(new, rated_at=time.time() - 25 * 3600); say("Salom"); fb.refresh_from_db()
check(fb.comment != "Salom" and not waiting() and not to_admin(), "через сутки сообщение уже не комментарий")

tap(f"fb_rate_{old.id}_1"); check(not waiting() and [x[1] for x in OUT] == [t("fb_closed", "uz")], "мероприятие старше месяца оценить нельзя")

TGUser.objects.filter(id=v.id).update(birth_date=None)
EventFeedback.objects.filter(project=old).update(comment="26.03.2008"); EventFeedback.objects.filter(project=new).update(comment="Zo'r, 5 ball")
check(move_dates() == 1 and move_dates() == 0, "починка возвращает потерянную дату, второй раз ничего не делает"); v.refresh_from_db()
check(v.birth_date == date(2008, 3, 26) and EventFeedback.objects.get(project=old).comment == "" and EventFeedback.objects.get(project=new).comment == "Zo'r, 5 ball", "дата в профиле, настоящие отзывы не тронуты")
print(f"OK: {ok} проверок")

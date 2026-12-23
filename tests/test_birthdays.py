"""🎂 Дни рождения: дата в ответе при режиме скриншотов, поздравление, баллы, сообщение основателю, рассылка вопроса."""
import os, sys, asyncio
from datetime import date, datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"; os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
os.environ["SHOT_ONLY"] = "1"; os.environ["PROOF_MODERATORS"] = "salo_kh,shahlo_zarifova"
import django; django.setup()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
import fakeredis, fakeredis.aioredis, tgbot.services.lang as L
srv = fakeredis.FakeServer(); L._sync = fakeredis.FakeRedis(server=srv, decode_responses=True); L._async = fakeredis.aioredis.FakeRedis(server=srv, decode_responses=True)
from django.utils import timezone
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher.handler import CancelHandler
from aiogram.utils import exceptions
from app_telegram.models import TGUser
from tgbot.i18n import TEXTS, current_lang, t
from tgbot.middlewares.subscription import SubscriptionMiddleware
from tgbot.services import birthdays as BD, subscription as S
import bot as B
ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)
OUT, BLOCKED, SLOW = [], set(), set()
async def fake_send(self, chat_id, text, *a, reply_markup=None, **k):
    if chat_id in BLOCKED: raise exceptions.BotBlocked("Forbidden: bot was blocked by the user")
    if chat_id in SLOW: SLOW.discard(chat_id); raise exceptions.RetryAfter(0)
    OUT.append((chat_id, text, reply_markup))
async def _nop(self, *a, **k): return True
# картинка с подписью (tgbot/services/cards.py) записывается так же, как текст
async def fake_photo(self, chat_id, photo, caption=None, **k): return await fake_send(self, chat_id, caption or "", **k)
Bot.send_message = fake_send; Bot.send_photo = fake_photo; Bot.answer_callback_query = Bot.edit_message_reply_markup = _nop
_sleep = asyncio.sleep
class _A:                                           # паузы между сообщениями в тесте не нужны
    def __getattr__(self, n): return getattr(asyncio, n)
    @staticmethod
    async def sleep(s): await _sleep(0)
BD.asyncio = _A()
class Cfg:
    class misc: miniapp_url = "https://app.yashilqollar.uz"
    class tg_bot: admin_ids = []
bot = Bot(token="123456:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"); bot["config"] = Cfg
dp = Dispatcher(bot, storage=MemoryStorage()); B.register_all_filters(dp); B.register_all_handlers(dp)
NICK = {1: "salo_kh", 2: "shahlo_zarifova"}
def who(uid): return {"id": uid, "is_bot": False, "first_name": "U", **({"username": NICK[uid]} if uid in NICK else {})}
def run(**u):
    OUT.clear(); Dispatcher.set_current(dp); Bot.set_current(bot); current_lang.set("uz")
    async def go(): await dp.process_update(types.Update(update_id=1, **u)); await _sleep(0.2)
    asyncio.run(go())
def say(uid, text, chat=None):
    ent = [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}] if text.startswith("/") else []
    run(message={"message_id": 1, "date": 0, "chat": chat or {"id": uid, "type": "private"}, "from": who(uid), "text": text, "entities": ent})
def tap(uid, data):
    run(callback_query={"id": "1", "chat_instance": "1", "data": data, "from": who(uid), "message": {"message_id": 1, "date": 0, "chat": {"id": uid, "type": "private"}}})
def at(*a): return timezone.make_aware(datetime(*a))
def greet(*a): OUT.clear(); return asyncio.run(BD.greet_due(bot, at(*a)))
mk = lambda tg, name, **k: TGUser.objects.create(tg_id=tg, fullname=name, **k)

salo = mk(1, "Salokh U", username="salo_kh", role="Founder"); mk(2, "Shahlo Z", username="shahlo_zarifova")
a = mk(10, "Aziza Karimova", username="aziza", balance=5); b = mk(11, "Bek <b>Aliyev"); web = TGUser.objects.create(fullname="Sayt Odam", email="s@s.uz", birth_date=date(1990, 3, 15))

say(10, "15 mart 2008"); a.refresh_from_db()
check(a.birth_date == date(2008, 3, 15) and OUT[0][1] == t("bday_saved", "uz", date="15.03.2008"), "режим скриншотов: дата в сообщении сохраняется")
say(10, "15 mart"); check(OUT[0][1] == t("bday_bad", "uz"), "без года — просим написать с годом")
say(10, "14.03.2008"); a.refresh_from_db(); check(a.birth_date == date(2008, 3, 14), "ошибся — можно прислать ещё раз")
async def stuck(uid): await dp.current_state(chat=uid, user=uid).set_state("RegisterState:email")
asyncio.run(stuck(10)); say(10, "15.03.2008"); a.refresh_from_db(); check(a.birth_date == date(2008, 3, 15), "незаконченный шаг прежнего бота ответу не мешает")
say(10, "salom"); check("30" in OUT[0][1], "обычный текст — по-прежнему просьба о скриншоте")
say(10, "/start"); check("30" in OUT[0][1], "/start не изменился")
say(77, "15.03.2008"); check("30" in OUT[0][1] and not TGUser.objects.filter(tg_id=77).exists(), "незарегистрированному — просьба о скриншоте, никого не создаём")
say(10, "01.01.2009", chat={"id": -100, "type": "supergroup", "title": "x"}); a.refresh_from_db(); check(a.birth_date == date(2008, 3, 15), "даты в группах не трогаем")

check(greet(2027, 3, 15, 8, 0) == 0 and greet(2027, 3, 15, 22, 5) == 0, "ночью не поздравляем")
check(greet(2027, 3, 14, 10, 0) == 0 and not OUT, "накануне не поздравляем")
n = greet(2027, 3, 15, 9, 0); a.refresh_from_db(); web.refresh_from_db(); boss = [x[1] for x in OUT if x[0] == 1]
check(n == 2 and a.balance == 15 and web.balance == 10, "в день рождения +10 баллов, сайт без Telegram тоже")
check([x[1] for x in OUT if x[0] == 10] == [t("bday_greet", "uz", name="Aziza", pts=10)] and "2008" not in OUT[0][1], "имениннику поздравление")
check(len(boss) == 1 and "Aziza Karimova" in boss[0] and "@aziza" in boss[0] and "19" in boss[0] and t("bday_unreachable", "uz") in boss[0], "основателю — одно сообщение со всеми именинниками")
check(not [x for x in OUT if x[0] == 2], "другим модераторам не пишем")
check(greet(2027, 3, 15, 9, 5) == 0 and not OUT, "второй раз за день не поздравляем и баллы не дарим")
say(10, "16.03.2008"); greet(2027, 3, 16, 10, 0); a.refresh_from_db(); check(a.balance == 15, "поменял дату — второй подарок в этом году не получит")
say(10, "15.03.2008"); greet(2028, 3, 15, 10, 0); a.refresh_from_db(); check(a.balance == 25, "через год поздравляем снова")
TGUser.objects.filter(id=b.id).update(birth_date=date(2008, 2, 29)); greet(2027, 3, 1, 10, 0); b.refresh_from_db()
check(b.balance == 10 and "Bek &lt;b&gt;Aliyev" in [x[1] for x in OUT if x[0] == 1][0], "29 февраля в обычный год — 1 марта; имя экранировано")
greet(2028, 3, 1, 10, 0); b.refresh_from_db(); check(b.balance == 10, "в високосный — только 29 февраля")
TGUser.objects.filter(id=salo.id).update(birth_date=date(1999, 5, 5)); greet(2027, 5, 5, 10, 0)
check([x[0] for x in OUT] == [1] and "Salokh" in OUT[0][1], "самому основателю — поздравление, без списка")
TGUser.objects.filter(id=salo.id).update(birth_date=None)

for i in range(20, 26): mk(i, f"V {i}")
BLOCKED.add(21); SLOW.add(22); L._sync.set("lang:23", "ru")
OUT.clear(); asyncio.run(BD.offer_once(bot)); first = list(OUT); OUT.clear(); asyncio.run(BD.offer_once(bot))
total = TGUser.objects.filter(tg_id__isnull=False, birth_date=None).count()
check(total == 8 and not OUT and {x[0] for x in first} == {1} and str(total) in first[1][1] and first[1][2], "основателю один раз приходит превью с числом получателей и кнопкой")
asyncio.run(BD.ask_due(bot)); check(not OUT, "без кнопки никому ничего не уходит")
say(10, "/tugilgan_kun"); check("30" in OUT[0][1], "волонтёр рассылку вызвать не может"); tap(10, "bdall:go"); check(not L._sync.get("bday:ask:on"), "и чужое нажатие кнопки не работает")
tap(2, "bdall:go"); check(not L._sync.get("bday:ask:on"), "даже второй модератор")
tap(1, "bdall:no"); check(OUT[-1][1] == t("bday_all_later", "uz") and not L._sync.get("bday:ask:on"), "«Не сейчас» — не отправляем")
L._sync.sadd("bday:asked", 20)
say(1, "/tugilgan_kun"); check(str(total - 1) in OUT[1][1], "кому вопрос уже ушёл, второй раз не считаем")
tap(1, "bdall:go"); asks = [x for x in OUT if x[1] in [t("bday_ask", l, pts=10) for l in ("uz", "ru", "en")]]
check(sorted(x[0] for x in asks) == [1, 2, 22, 23, 24, 25], "вопрос — всем без даты по одному разу, «подождите» от Telegram не теряет человека")
check([x[1] for x in asks if x[0] == 23] == [t("bday_ask", "ru", pts=10)], "каждому на его языке")
check(OUT[-1][:2] == (1, t("bday_all_done", "uz", ok=6, fail=1)), "итог основателю")
tap(1, "bdall:go"); check(not [x for x in OUT if x[0] == 24], "повторное нажатие не дублирует")
# ── повторный вопрос ──
def again(days, hour=12): OUT.clear(); return asyncio.run(BD.ask_again(bot, T0.replace(hour=hour) + timedelta(days=days)))
T0 = timezone.localtime(); again_to = lambda: sorted(x[0] for x in OUT)
check(again(2) == 0 and again(3.5, 3) == 0, "раньше трёх дней и ночью не напоминаем")
say(25, "01.02.2005"); check(again(4) == 5 and again_to() == [1, 2, 22, 23, 24] and not L._sync.hexists("bday:again", 25), "через 3 дня — только тем, кто не ответил")
check(t("bday_again", "ru", pts=10) in [x[1] for x in OUT], "на языке человека")
check(again(5) == 0 and again(10) == 0, "потом неделю тихо"); BLOCKED.add(24)
check(again(12) == 4 and again(40) == 0 and not L._sync.hgetall("bday:again"), "ещё раз через 7 дней — и больше никогда")
# ── основатель ждёт ответа человека ──
say(2, "/kuzat @some_nick"); check(not L._sync.hgetall("bday:watch"), "/kuzat — только основателю")
TGUser.objects.filter(tg_id=23).update(username="Some_Nick")
say(1, "/kuzat @some_nick"); check(OUT[0][1] == t("bday_watch_on", "uz", u="some_nick") and len(OUT) == 1, "следим")
say(1, "/kuzat"); check("@some_nick" in OUT[0][1], "список")
say(23, "02.03.2004"); check([x[0] for x in OUT] == [23, 1] and "@SOME_NICK" in OUT[1][1] and "02.03.2004" in OUT[1][1] and OUT[0][1] == t("bday_saved", "uz", date="02.03.2004"), "написал дату → основателю большое сообщение, человеку — обычный ответ")
say(22, "02.03.2004"); check([x[0] for x in OUT] == [22], "про остальных — без отдельного сообщения")
say(1, "/kuzat @some_nick"); check(OUT[0][1] == t("bday_watch_off", "uz", u="some_nick"), "повтор команды — отмена")
say(1, "/kuzat @some_nick"); check("02.03.2004" in OUT[-1][1], "дата уже есть — показываем сразу"); say(1, "/kuzat @some_nick")
say(1, "/kuzat @nobody_here"); check(OUT[-1][1] == t("bday_watch_unknown", "uz", u="nobody_here"), "ника нет в базе — предупреждаем")
say(1, "05.05.1999"); salo.refresh_from_db(); check(salo.birth_date == date(1999, 5, 5), "модератор тоже может ответить датой")

BLOCKED.clear()
async def not_member(bot_, tg, **k): return False
S.check = not_member; mw = SubscriptionMiddleware()
def gate(text, uid):
    OUT.clear(); Bot.set_current(bot)
    m = types.Message.to_object({"message_id": 1, "date": 0, "text": text, "chat": {"id": uid, "type": "private"}, "from": who(uid)})
    async def go():
        try: await mw.on_pre_process_message(m, {}); return True
        except CancelHandler: return False
    return asyncio.run(go())
check(gate("15.03.2008", 24) and not gate("salom", 24) and not gate("15.03.2008", 10), "не подписан на канал: ответ на наш вопрос не теряем, остальное — как раньше")
for k, v in TEXTS.items():
    if k.startswith("bday_"): assert all(v.get(l) for l in ("uz", "ru", "en")), k
print(f"OK: {ok} проверок")

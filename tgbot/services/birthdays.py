"""
🎂 Дни рождения.

  • С BIRTHDAY_HOUR (9:00 по Ташкенту) до 22:00 — поздравление имениннику на его языке и +BIRTHDAY_POINTS баллов,
    основателю (BIRTHDAY_OWNER) — список, у кого сегодня праздник. Один раз в год на человека.
  • Рассылка «когда у вас день рождения?» тем, у кого даты нет: только после кнопки основателя.
    Перезапуск бота посреди рассылки её не обрывает и не дублирует.

Redis: bday:gift:<год>:<id> — подарен; bday:asked — кому отправлен вопрос; bday:ask:on — рассылка идёт;
bday:ask:ok / bday:ask:fail — счётчики; bday:offer — основателю уже предложили рассылку.
"""
import asyncio
import logging
import os
from html import escape

from aiogram import types
from aiogram.utils import exceptions
from asgiref.sync import sync_to_async
from django.db.models import F, Q
from django.utils import timezone

from tgbot.i18n import t
from .lang import _aclient, lang_of, langs_of

log = logging.getLogger(__name__)
HOUR = int(os.environ.get("BIRTHDAY_HOUR", "9"))
LAST_HOUR = 22
POINTS = int(os.environ.get("BIRTHDAY_POINTS", "10"))
OWNER = os.environ.get("BIRTHDAY_OWNER", "salo_kh").strip().lstrip("@").lower()
CHECK_EVERY = 300
_asking = asyncio.Lock()


# ─────────────────────────── люди ───────────────────────────

@sync_to_async
def owner():
    from app_telegram.models import TGUser
    return TGUser.objects.filter(Q(username__iexact=OWNER) | Q(username__iexact=f"@{OWNER}"), tg_id__isnull=False).first()


@sync_to_async
def _today_people(today):
    from app_telegram.models import TGUser
    day = Q(birth_date__month=today.month, birth_date__day=today.day)
    if (today.month, today.day) == (3, 1) and today.year % 4:       # родился 29 февраля, год не високосный
        day |= Q(birth_date__month=2, birth_date__day=29)
    return list(TGUser.objects.filter(day).order_by("id"))


@sync_to_async
def _without_date() -> list:
    from app_telegram.models import TGUser
    return list(TGUser.objects.filter(tg_id__isnull=False, birth_date__isnull=True).order_by("id").values_list("tg_id", flat=True))


@sync_to_async
def _give(uid: int):
    from app_telegram.models import TGUser
    TGUser.objects.filter(id=uid).update(balance=F("balance") + POINTS)


@sync_to_async
def save_date(tg_id: int, born) -> bool:
    from app_telegram.models import TGUser
    return bool(TGUser.objects.filter(tg_id=tg_id).update(birth_date=born))


# ─────────────────────────── ответ с датой ───────────────────────────

async def was_asked(tg_id: int) -> bool:
    try:
        return bool(await _aclient().sismember("bday:asked", tg_id))
    except Exception:
        return False


async def was_asked_and_answers(message: types.Message) -> bool:
    from app_telegram import birth
    return birth.looks_like(message.text) and await was_asked(message.from_user.id)


# ─────────────────────────── отправка ───────────────────────────

async def _send(bot, tg_id, text, **kw) -> bool:
    """True — дошло. Telegram просит подождать — ждём и повторяем."""
    for _ in range(3):
        try:
            await bot.send_message(tg_id, text, **kw)
            return True
        except exceptions.RetryAfter as e:
            await asyncio.sleep(e.timeout + 1)
        except exceptions.TelegramAPIError:
            return False                       # заблокировал бота и т.п.
    return False


async def greet_due(bot, now=None) -> int:
    from app_telegram import birth
    now = timezone.localtime(now or timezone.now())
    if not HOUR <= now.hour < LAST_HOUR:
        return 0
    today, r, boss = now.date(), _aclient(), await owner()
    people = await _today_people(today)
    langs = await langs_of([u.tg_id for u in people if u.tg_id])
    boss_lang = await lang_of(boss.tg_id) if boss else None
    lines = []
    for u in people:
        # сначала отметка, потом баллы: при сбое посередине лучше не подарить, чем дарить каждые 5 минут
        if not await r.set(f"bday:gift:{today.year}:{u.id}", 1, nx=True, ex=400 * 86400):
            continue
        await _give(u.id)
        ok = bool(u.tg_id) and await _send(bot, u.tg_id, t("bday_greet", langs.get(u.tg_id), name=escape((u.fullname or "").split(" ")[0]), pts=POINTS))
        if not boss or u.id != boss.id:
            who = f'<a href="tg://user?id={u.tg_id}">{escape(u.fullname)}</a>' if u.tg_id else escape(u.fullname)
            extra = [f"@{escape(u.username.lstrip('@'))}" if u.username else "", str(birth.age_on(u.birth_date, today)), "" if ok else t("bday_unreachable", boss_lang)]
            lines.append("• " + " · ".join(x for x in (who, *extra) if x))
        await asyncio.sleep(0.05)
    if boss:
        for i in range(0, len(lines), 25):      # сообщение Telegram — до 4096 символов
            await _send(bot, boss.tg_id, t("bday_owner", boss_lang, list="\n".join(lines[i:i + 25]), pts=POINTS))
    return len(lines)


# ─────────────────────────── рассылка вопроса ───────────────────────────

async def to_ask() -> list:
    asked = {int(x) for x in await _aclient().smembers("bday:asked")}
    return [x for x in await _without_date() if x not in asked]


async def preview(bot, boss):
    """Основателю: само сообщение, сколько человек его получит, и кнопка."""
    lang, n = await lang_of(boss.tg_id), len(await to_ask())
    if not n:
        await _send(bot, boss.tg_id, t("bday_all_none", lang))
        return
    await _send(bot, boss.tg_id, t("bday_ask", lang, pts=POINTS))
    kb = types.InlineKeyboardMarkup(row_width=1).add(
        types.InlineKeyboardButton(t("bday_all_go", lang, n=n), callback_data="bdall:go"),
        types.InlineKeyboardButton(t("bday_all_no", lang), callback_data="bdall:no"))
    await _send(bot, boss.tg_id, t("bday_all_ask", lang, n=n), reply_markup=kb)


async def approve():
    r = _aclient()
    await r.delete("bday:ask:ok", "bday:ask:fail")
    await r.set("bday:ask:on", 1)


async def ask_due(bot) -> int:
    """Продолжает одобренную рассылку, пока не закончатся люди."""
    r = _aclient()
    if _asking.locked() or not await r.get("bday:ask:on"):
        return 0
    async with _asking:
        people = await to_ask()
        langs = await langs_of(people)
        for tg in people:
            # отметка до отправки: перезапуск в этот момент не пришлёт вопрос второй раз
            if not await r.sadd("bday:asked", tg):
                continue
            ok = await _send(bot, tg, t("bday_ask", langs.get(tg), pts=POINTS))
            await r.incr("bday:ask:ok" if ok else "bday:ask:fail")
            await asyncio.sleep(0.06)
        await r.delete("bday:ask:on")
        boss = await owner()
        if boss:
            await _send(bot, boss.tg_id, t("bday_all_done", await lang_of(boss.tg_id),
                                           ok=int(await r.get("bday:ask:ok") or 0), fail=int(await r.get("bday:ask:fail") or 0)))
        return len(people)


async def offer_once(bot):
    """Один раз после выкладки показываем основателю превью — команду искать не нужно."""
    boss = await owner()
    if boss and await _aclient().set("bday:offer", 1, nx=True):
        await preview(bot, boss)


async def birthdays_loop(bot):
    await asyncio.sleep(25)
    while True:
        for step in (offer_once, ask_due, greet_due):
            try:
                await step(bot)
            except Exception:
                log.exception("birthdays: %s", step.__name__)
        await asyncio.sleep(CHECK_EVERY)

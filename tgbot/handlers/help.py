"""
❓ Инструкция: кнопка в меню, /help и после регистрации. Разделы кнопками, каждый видит только то, что ему доступно.
Тексты — tgbot/guide_texts.py. callback: gd:<раздел>, gd:home.
"""
from aiogram import types, Dispatcher
from aiogram.types import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from aiogram.utils import exceptions
from asgiref.sync import sync_to_async

from tgbot import guide_texts as G
from tgbot.i18n import t, variants, current_lang

EVENT_POINTS = 10          # начисляет ProjectParticipation.save (app_telegram/models.py)


@sync_to_async
def _user(tg_id: int):
    from app_telegram.models import TGUser
    return TGUser.objects.filter(tg_id=tg_id).first()


async def sections_for(bot, tg_id: int) -> list:
    """Разделы, которые человеку доступны. Проверки те же, что у самих функций."""
    from app_telegram import proofs
    from app_telegram.services import is_staff
    from tgbot.services import birthdays
    from .admin_panel import is_admin
    user = await _user(tg_id)
    founder = bool(user) and user.role == "Founder"
    boss = await birthdays.owner()
    out = []
    if proofs.can_moderate(user):
        out.append("shots")
    if is_staff(user):
        out.append("staff")
    if user and user.is_admin:
        out.append("mark")
    if await is_admin(bot, tg_id):
        out += ["panel", "send", "auto"]
    if founder:
        out += ["team", "year"]
    if boss and boss.tg_id == tg_id:
        out.append("bday")
    return out + ["events", "points", "me"]


class _Values(dict):
    """{shot_pts} — отсюда, {btn_events} — подпись кнопки из i18n."""

    def __missing__(self, key):
        return t(key)


def _fill(entry: dict) -> str:
    from app_telegram import proofs, referrals, spots
    from tgbot.services import birthdays, cert_delivery, digest, impact_prompt, reminders
    return entry[current_lang.get()].format_map(_Values(
        event_pts=EVENT_POINTS, shot_pts=proofs.POINTS, friend_pts=referrals.BONUS, spot_pts=spots.POINTS_ACCEPTED,
        clean_pts=spots.POINTS_CLEANED, bday_pts=birthdays.POINTS, bday_h=birthdays.HOUR, remind_h=reminders.REMIND_HOUR,
        cert_h=cert_delivery.CERT_HOUR, digest_h=digest.DIGEST_HOUR, impact_h=f"{impact_prompt.AFTER_H:g}"))


def _label(key: str) -> str:
    return G.BUTTONS[key][current_lang.get()]


def _home(sections: list) -> tuple:
    from . import shot_only
    staff = len(sections) > 3
    text = _fill(G.HOME["staff" if staff else "volunteer"])
    if staff and shot_only.ON:
        text += _fill(G.HOME["shot_only"])
    kb = InlineKeyboardMarkup(row_width=2).add(*[Btn(_label(s), callback_data=f"gd:{s}") for s in sections])
    return text, kb.row(Btn(t("ask_btn"), callback_data="ask:start"))


async def send_guide(message: types.Message, tg_id: int = None):
    text, kb = _home(await sections_for(message.bot, tg_id or message.chat.id))
    await message.answer(text, reply_markup=kb)


async def help_handler(message: types.Message):
    await send_guide(message, message.from_user.id)


async def guide_callback(call: types.CallbackQuery):
    key = call.data.split(":", 1)[1]
    sections = await sections_for(call.bot, call.from_user.id)
    await call.answer()
    if key in sections:
        text, kb = _fill(G.SECTIONS[key]), InlineKeyboardMarkup().add(Btn(_label("home"), callback_data="gd:home"))
    else:                                   # «все разделы» или право уже сняли
        text, kb = _home(sections)
    try:
        await call.message.edit_text(text, reply_markup=kb, disable_web_page_preview=True)
    except exceptions.MessageNotModified:
        pass
    except exceptions.TelegramAPIError:     # сообщение слишком старое — отвечаем новым
        await call.message.answer(text, reply_markup=kb, disable_web_page_preview=True)


def register_help(dp: Dispatcher):
    dp.register_message_handler(help_handler, commands=["help"], state="*")
    dp.register_message_handler(help_handler, text=variants("btn_guide"), state="*")
    dp.register_callback_query_handler(guide_callback, lambda c: (c.data or "").startswith("gd:"), state="*")

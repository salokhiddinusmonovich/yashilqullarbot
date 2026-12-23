import time

from aiogram import types, Dispatcher
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from asgiref.sync import sync_to_async
from app_telegram.models import Partner
from tgbot.i18n import current_lang, t, variants
from tgbot.services import cards
from tgbot.services.photo_cache import send_cached_photo, file_cache_key

_count_cache = {"value": None, "at": 0.0}


async def volunteers_count() -> str:
    """
    Реальное число волонтёров из базы (раньше было зашито «1400+»).
    Округляем вниз до десятков/сотен со знаком «+», кэш 10 минут.
    """
    if _count_cache["value"] is None or time.monotonic() - _count_cache["at"] > 600:
        from app_telegram.models import TGUser
        n = await sync_to_async(TGUser.objects.count)()
        if n >= 1000:
            text = f"{n // 100 * 100}+"
        elif n >= 100:
            text = f"{n // 10 * 10}+"
        else:
            text = str(n)
        _count_cache.update(value=text, at=time.monotonic())
    return _count_cache["value"]


def about_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t("btn_partners")), KeyboardButton(text=t("btn_join"))],
            [KeyboardButton(text=t("btn_back"))],
        ],
        resize_keyboard=True,
    )

async def about_us(message: types.Message):
    count = await volunteers_count()
    await cards.send(message, "about", t("about_text", count=count), about_kb(), lang=current_lang.get(), count=count)

async def show_partners_list(message: types.Message):
    partners = await sync_to_async(lambda: list(Partner.objects.filter(is_active=True)))()
    if not partners:
        await message.answer(t("partners_empty"))
        return

    await message.answer(t("partners_title"))
    for p in partners:
        caption = f"<b>{p.name}</b>\n"
        if p.description: caption += f"\n{p.description}\n"

        kb = InlineKeyboardMarkup(row_width=2)
        buttons = []
        if p.telegram: buttons.append(InlineKeyboardButton("Telegram", url=p.telegram))
        if p.instagram: buttons.append(InlineKeyboardButton("Instagram", url=p.instagram))
        if p.linkedin: buttons.append(InlineKeyboardButton("LinkedIn", url=p.linkedin))
        
        if buttons: kb.add(*buttons)

        if p.logo:
            try:
                await send_cached_photo(
                    message, file_cache_key(p.logo.path), lambda path=p.logo.path: open(path, 'rb'),
                    caption=caption, reply_markup=kb, parse_mode="HTML"
                )
            except Exception:
                await message.answer(caption, reply_markup=kb, parse_mode="HTML")
        else:
            await message.answer(caption, reply_markup=kb, parse_mode="HTML")

# --- РЕГИСТРАЦИЯ ---
def register_about_and_team(dp: Dispatcher):
    dp.register_message_handler(about_us, text=variants("btn_about"), state="*")
    dp.register_message_handler(show_partners_list, text=variants("btn_partners"), state="*")
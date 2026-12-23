"""
📸 Временный режим «только скриншот» (22.12.2026, по просьбе основателя).

Пока включён, в личке с ботом у людей нет ни регистрации, ни меню: на /start и на любое сообщение
бот просит прислать скриншот. Картинка идёт обычным путём скриншотов (tgbot/handlers/proofs.py):
карточка ✅ / ❌ только модераторам из PROOF_MODERATORS (@salo_kh и @shahlo_zarifova), одобрили → +30 баллов.
Кто не зарегистрирован, баллы получить не может: его картинка уходит модераторам просто для сведения.

Модераторы пользуются ботом как обычно (/yakun, /yakun_hammaga, /jamoa…). Группы не затрагиваются.
Выключить и вернуть прежний бот: SHOT_ONLY=0 в .env (или ON = False ниже).
"""
import asyncio
import logging
import os
from html import escape

from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.utils import exceptions
from asgiref.sync import sync_to_async

log = logging.getLogger(__name__)
ON = os.environ.get("SHOT_ONLY", "1") != "0"

TEXT = {
    "ask": {"uz": "📸 Storis skrinshotini shu yerga yuboring. Tasdiqlansa, <b>+30 ball</b> olasiz.",
            "ru": "📸 Пришлите сюда скриншот сторис. После проверки получите <b>+30 баллов</b>.",
            "en": "📸 Send a screenshot of your story here. Once approved, you get <b>+30 points</b>."},
    "guest": {"uz": "✅ Rahmat! Skrinshot jamoamizga yuborildi.", "ru": "✅ Спасибо! Скриншот отправлен нашей команде.",
              "en": "✅ Thanks! The screenshot was sent to our team."},
}


def _lang(user: types.User) -> str:
    code = (user.language_code or "").lower()
    return "ru" if code in ("ru", "uk", "be", "kk") else "en" if code.startswith("en") else "uz"


def _is_moderator(u: types.User | None) -> bool:
    from app_telegram import proofs
    return bool(u and u.username and u.username.lower() in proofs.MODERATORS)


async def _for_people(obj) -> bool:
    return ON and not _is_moderator(obj.from_user)


@sync_to_async
def _registered(tg: int) -> bool:
    from app_telegram.models import TGUser
    return TGUser.objects.filter(tg_id=tg).exists()


@sync_to_async
def _moderator_ids() -> list:
    from app_telegram import proofs
    return [u.tg_id for u in proofs.moderators_for()]


async def on_message(message: types.Message, state: FSMContext):
    from .proofs import photo_input
    await state.finish()
    lang = _lang(message.from_user)
    args = message.get_args() if message.is_command() else ""
    if args and args.startswith("ref_") and not await _registered(message.from_user.id):
        from app_telegram import referrals
        try:                                       # кто пригласил — запоминаем и сейчас (+10, когда друг придёт на мероприятие)
            await sync_to_async(referrals.remember)(message.from_user.id, int(args[4:]))
        except ValueError:
            pass
    is_image = bool(message.photo) or bool(message.document and (message.document.mime_type or "").startswith("image/"))
    if not is_image:
        await message.answer(TEXT["ask"][lang], reply_markup=types.ReplyKeyboardRemove())
        return
    if await _registered(message.from_user.id):
        await photo_input(message)                 # обычный путь: карточка ✅ / ❌, одобрили → +5
        return
    u = message.from_user
    name = escape(" ".join(x for x in (u.first_name, u.last_name) if x) or str(u.id))
    caption = f'📸 <a href="tg://user?id={u.id}">{name}</a>{" @" + u.username if u.username else ""}\n(ro\'yxatdan o\'tmagan, ball berib bo\'lmaydi)'
    for tg in await _moderator_ids():
        try:
            await message.bot.copy_message(tg, message.chat.id, message.message_id, caption=caption, parse_mode="HTML")
        except exceptions.TelegramAPIError:
            pass
        await asyncio.sleep(0.05)
    await message.answer(TEXT["guest"][lang], reply_markup=types.ReplyKeyboardRemove())


async def on_callback(call: types.CallbackQuery):
    """Кнопки из старых сообщений: тоже просим скриншот."""
    from html import unescape
    await call.answer(unescape(TEXT["ask"][_lang(call.from_user)].replace("<b>", "").replace("</b>", "")), show_alert=True)


def register_shot_only(dp: Dispatcher):
    """Регистрировать ПЕРВЫМ среди личных хендлеров: перехватывает всё в личке, кроме модераторов."""
    if not ON:
        return
    dp.register_message_handler(on_message, _for_people, chat_type=types.ChatType.PRIVATE, content_types=types.ContentTypes.ANY, state="*")
    dp.register_callback_query_handler(on_callback, _for_people, lambda c: c.message is not None and c.message.chat.type == "private", state="*")

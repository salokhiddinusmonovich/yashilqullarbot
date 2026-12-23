"""
📸 Временный режим «только скриншот» (22.12.2026, по просьбе основателя).

Пока включён, в личке с ботом у людей нет ни регистрации, ни меню: на /start и на любое сообщение
бот просит прислать скриншот. Картинка идёт обычным путём скриншотов (tgbot/handlers/proofs.py):
карточка ✅ / ❌ только модераторам из PROOF_MODERATORS (@salo_kh и @shahlo_zarifova), одобрили → +30 баллов.
Кто не зарегистрирован, получает баллы так же, но они ждут регистрации.

Модераторы пользуются ботом как обычно (/yakun, /yakun_hammaga, /jamoa…). Группы не затрагиваются.
Выключить и вернуть прежний бот: SHOT_ONLY=0 в .env (или ON = False ниже).
"""
import os

from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from asgiref.sync import sync_to_async

ON = os.environ.get("SHOT_ONLY", "1") != "0"

TEXT = {
    "ask": {"uz": "Yashil Qo'llar haqida storis joylang va skrinshotini shu yerga yuboring 📸\nTekshirgach, <b>+30 ball</b> olasiz.",
            "ru": "Выложите сторис о Yashil Qo'llar и пришлите скриншот сюда 📸\nПосле проверки получите <b>+30 баллов</b>.",
            "en": "Post a story about Yashil Qo'llar and send the screenshot here 📸\nOnce we check it, you get <b>+30 points</b>."},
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
def _can_scan(tg: int) -> bool:
    from app_telegram.models import TGUser
    from app_telegram.services import is_staff
    return is_staff(TGUser.objects.filter(tg_id=tg).first())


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
    if args and args.startswith("login_"):          # вход на сайт через бота работает и в этом режиме
        from .start import ask_login
        await ask_login(message, args[len("login_"):])
        return
    if args and args.startswith("link_"):
        from .link_account import ask_site_link
        await ask_site_link(message, args[len("link_"):])
        return
    if args and args.startswith("qr_") and await _can_scan(message.from_user.id):   # координатор отсканировал QR волонтёра
        from .start import user_start
        await user_start(message, state)
        return
    is_image = bool(message.photo) or bool(message.document and (message.document.mime_type or "").startswith("image/"))
    if not is_image:
        if message.is_command():               # /start — картинка с шагами, на остальные сообщения коротко, без повтора картинки
            from app_telegram import proofs
            from tgbot.services import cards
            await cards.send(message, "shot", TEXT["ask"][lang], types.ReplyKeyboardRemove(), lang=lang, pts=proofs.POINTS)
        else:
            await message.answer(TEXT["ask"][lang], reply_markup=types.ReplyKeyboardRemove())
        return
    # карточка ✅ / ❌ модераторам. Нет в базе — одобренные баллы ждут регистрации (app_telegram/proofs.py, claim)
    await photo_input(message, guest_lang=lang)


async def on_callback(call: types.CallbackQuery):
    """Кнопки из старых сообщений: тоже просим скриншот."""
    from html import unescape
    await call.answer(unescape(TEXT["ask"][_lang(call.from_user)].replace("<b>", "").replace("</b>", "")), show_alert=True)


def register_shot_only(dp: Dispatcher):
    """qa: / csp: — выбор мероприятия после скана QR; права (is_admin) проверяют сами обработчики.
    Регистрировать ПЕРВЫМ среди личных хендлеров: перехватывает всё в личке, кроме модераторов."""
    if not ON:
        return
    dp.register_message_handler(on_message, _for_people, chat_type=types.ChatType.PRIVATE, content_types=types.ContentTypes.ANY, state="*")
    dp.register_callback_query_handler(on_callback, _for_people, lambda c: c.message is not None and c.message.chat.type == "private"
                                       and not (c.data or "").startswith(("login:", "tglink:", "qa:", "csp:")), state="*")

from html import escape

from aiogram import Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from asgiref.sync import sync_to_async

from tgbot.i18n import current_lang, t
from tgbot.services.lang import lang_of
from ..keyboards import reply
from .qr_handler import process_qr_logic
from .feedback import ask_feedback
from .link_account import ask_if_registered, ask_site_link
from .language import ask_language
from ..services import cards
from .register import offer


async def ask_login(message: Message, token: str):
    """
    Вход на сайт через бота. Сначала спрашиваем: ссылку мог прислать чужой человек,
    и тогда одно нажатие «Старт» пустило бы его в аккаунт.
    """
    from app_telegram import logins
    if not await sync_to_async(logins.fresh_tokens().filter(token=token, status="pending").exists)():
        await message.answer(t("login_expired"))
        return
    kb = InlineKeyboardMarkup(row_width=1).add(
        InlineKeyboardButton(t("btn_login_yes"), callback_data=f"login:{token}"),
        InlineKeyboardButton(t("btn_login_no"), callback_data="login:no"),
    )
    await message.answer(t("login_ask"), reply_markup=kb)


async def login_decision(call: CallbackQuery):
    from app_telegram import logins
    from app_telegram.models import TGUser
    token, u = call.data[len("login:"):], call.from_user
    await call.answer()
    if token == "no":
        await call.message.edit_text(t("login_refused"))
        return

    @sync_to_async
    def confirm() -> bool:
        pending = logins.fresh_tokens().filter(token=token, status="pending")
        if not pending.exists():
            return False
        # Имя из Telegram — только новому человеку: у остальных оно из анкеты и стоит в сертификатах
        user, created = TGUser.objects.get_or_create(
            tg_id=u.id, defaults={"fullname": u.full_name, "username": u.username, "email": None})
        if not created and u.username and u.username != user.username:
            user.username = u.username
            user.save(update_fields=["username"])
        return bool(pending.update(status="confirmed", tg_id=u.id))

    await call.message.edit_text(t("login_confirmed") if await confirm() else t("login_expired"))


async def user_start(
    message: Message,
    state: FSMContext,
    lang: str = None,
    _args: str = None,
):
    from app_telegram.models import TGUser

    # _args — продолжение после «✅ Я подписался» (ссылку запомнил tgbot/middlewares/subscription.py)
    args = _args if _args is not None else message.get_args()
    if not args and _args is None:
        # подписался на канал и прислал обычный /start вместо «✅ Obuna bo'ldim» — ссылку (ref_/qr_/login_)
        # берём ту, с которой человек пришёл, иначе «Пригласи друга» терял приглашение
        from tgbot.services import subscription as sub
        args = await sub.pop_start(message.from_user.id)
        if args == "spot":
            from .spots import spot_start
            await spot_start(message, state)
            return

    await state.finish()

    # ---------------------------------------------------------
    # LOGIN VIA WEBSITE (deep-link)
    # ---------------------------------------------------------

    if args and args.startswith("login_"):

        await ask_login(message, args[len("login_"):])
        return

    if args and args.startswith("link_"):
        await ask_site_link(message, args[len("link_"):])
        return

    # ---------------------------------------------------------
    # QR CODE SCANNING VIA DEEP LINK
    # ---------------------------------------------------------

    if args and args.startswith("qr_"):

        try:
            target_id = int(
                args.replace("qr_", "")
            )

        except ValueError:

            await message.answer(
                t("qr_bad_format")
            )

            return

        # Админ — любой регион и прошедшие мероприятия
        scanner = await sync_to_async(
            TGUser.objects
            .filter(
                tg_id=message.from_user.id,
                is_admin=True
            )
            .first
        )()

        if scanner:

            from .admin_scan import admin_pick

            await admin_pick(
                message,
                target_id
            )

            return

        result_text, volunteer, project, confirmed = (
            await process_qr_logic(
                message.from_user.id,
                target_id
            )
        )

        await message.answer(result_text)

        if confirmed:

            # Уведомление — на языке волонтёра
            v_lang = await lang_of(
                volunteer.tg_id
            )

            try:

                await message.bot.send_message(
                    chat_id=volunteer.tg_id,
                    text=t(
                        "attended_notify",
                        v_lang,
                        project=escape(
                            project.title
                        ),
                        balance=volunteer.balance
                    ),
                )

            except Exception:
                pass

            try:

                await ask_feedback(
                    message.bot,
                    volunteer.tg_id,
                    project.id,
                    project.title
                )

            except Exception:
                pass

        return

    # ---------------------------------------------------------
    # STANDARD GREETING FLOW
    # ---------------------------------------------------------

    user = await sync_to_async(
        TGUser.objects
        .filter(
            tg_id=message.from_user.id
        )
        .first
    )()

    # «Пригласи друга»
    if (
        args
        and args.startswith("ref_")
        and not user
    ):

        try:

            from app_telegram import referrals

            await sync_to_async(
                referrals.remember
            )(
                message.from_user.id,
                int(args[4:])
            )

        except ValueError:
            pass

    if user:

        await cards.send(
            message,
            "hello",
            t(
                "welcome_back",
                name=escape(
                    user.fullname
                    or message.from_user.full_name
                )
            ),
            reply_markup=reply.hi_there(
                user.is_admin
            ),
            lang=current_lang.get(),
        )
        await offer(message, user)

    elif lang is None:

        # Новый человек — сначала язык
        await ask_language(message)

    else:

        await ask_if_registered(message)


def register_user(dp: Dispatcher):

    dp.register_message_handler(
        user_start,
        commands=["start", "menu"],
        state="*"
    )
    dp.register_message_handler(
        user_start,
        lambda m: (m.text or "").strip().lower() in ("menu", "menyu", "меню"),
        chat_type="private",
        state="*"
    )
    dp.register_callback_query_handler(login_decision, lambda c: (c.data or "").startswith("login:"), state="*")

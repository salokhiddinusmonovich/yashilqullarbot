"""🎁 /yakun — итоги года (картинка-сторис + кнопка «открыть историю» в Mini App)."""
from aiogram import types, Dispatcher
from asgiref.sync import sync_to_async

from tgbot.i18n import t, current_lang


@sync_to_async
def _user(tg_id: int):
    from app_telegram import wrapped
    from app_telegram.models import TGUser
    u = TGUser.objects.filter(tg_id=tg_id).first()
    return u, (wrapped.year_for(preview=wrapped.can_preview(u)) if u else None)


async def yakun_handler(message: types.Message):
    from tgbot.services.wrapped import send_one
    user, year = await _user(message.from_user.id)
    if not user or not year:
        await message.answer(t("wr_soon"))
        return
    await message.answer(t("adm_preparing"))
    await send_one(message.bot, user, year, current_lang.get() or "uz")


KEY = "wr:sent2:{y}"      # новая карточка (скрапбук), декабрь 2026


@sync_to_async
def _founder_and_count(tg_id: int):
    from app_telegram import wrapped
    from app_telegram.models import TGUser
    u = TGUser.objects.filter(tg_id=tg_id, role=TGUser.Role.FOUNDER).first()
    if not u:
        return None, 0, 0
    year = wrapped.year_for(preview=True)
    n = TGUser.objects.filter(tg_id__isnull=False, participations__status='attended', participations__project__date__year=year).distinct().count()
    return u, year, n


async def send_all_ask(message: types.Message):
    """/yakun_hammaga — основатель видит, скольким уйдёт карточка, и подтверждает кнопкой."""
    u, year, n = await _founder_and_count(message.from_user.id)
    if not u:
        return
    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton(t("wr_all_go", n=n), callback_data=f"wrall:{year}"),
                                          types.InlineKeyboardButton(t("wr_all_no"), callback_data="wrall:no"))
    await message.answer(t("wr_all_ask", n=n, y=year), reply_markup=kb)


async def send_all_go(call: types.CallbackQuery):
    import asyncio
    from tgbot.services.wrapped import send_all
    u, year, n = await _founder_and_count(call.from_user.id)
    if not u:
        await call.answer(); return
    await call.message.edit_reply_markup()
    if call.data == "wrall:no":
        await call.answer("OK"); return
    await call.answer()
    await call.message.answer(t("wr_all_started", n=n))
    chat = call.from_user.id

    async def progress(i, total):
        await call.bot.send_message(chat, f"⏳ {i} / {total}")

    async def run():
        sent = await send_all(call.bot, year, KEY.format(y=year), progress)
        await call.bot.send_message(chat, t("wr_all_done", n=sent))
    asyncio.create_task(run())


def register_wrapped(dp: Dispatcher):
    dp.register_message_handler(send_all_ask, commands=["yakun_hammaga"], state="*")
    dp.register_callback_query_handler(send_all_go, lambda c: c.data.startswith("wrall:"), state="*")
    dp.register_message_handler(yakun_handler, commands=["yakun", "wrapped", "itogi_goda"], state="*")

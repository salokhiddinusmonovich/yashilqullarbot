"""
Старые кнопки убранных разделов. Они остались в чатах у людей: отвечаем «раздел закрыт» и возвращаем меню.
«📍 Iflos joy» (сообщения о мусоре) убран в декабре 2026; записи и фото лежат в Redis (spot:*) и media/spots.
"""
from aiogram import Dispatcher, types
from aiogram.dispatcher import FSMContext

from tgbot.i18n import t, variants

STATES = [f"SpotStates:{s}" for s in ("photos", "location", "details", "note", "confirm")]
CALLBACKS = {"sphn", "sph", "spv", "spo", "spl", "spba", "spc", "spx", "spn", "spskip", "spok",
             "spd", "spnew", "spr", "spro", "sps", "spk", "spa", "sm"}


async def closed_message(message: types.Message, state: FSMContext):
    from tgbot.keyboards.reply import main_menu
    await state.finish()
    await message.answer(t("section_closed"), reply_markup=await main_menu(message.from_user.id))


async def closed_callback(call: types.CallbackQuery, state: FSMContext):
    if (await state.get_state() or "") in STATES:
        await state.finish()
    await call.answer(t("section_closed"), show_alert=True)


def register_closed(dp: Dispatcher):
    dp.register_message_handler(closed_message, commands=["iflos", "spot", "joy", "xarita", "map"], state="*")
    dp.register_message_handler(closed_message, text=variants("btn_spot"), state="*")
    dp.register_message_handler(closed_message, state=STATES, content_types=types.ContentTypes.ANY)
    dp.register_callback_query_handler(closed_callback, lambda c: (c.data or "").split(":")[0] in CALLBACKS, state="*")

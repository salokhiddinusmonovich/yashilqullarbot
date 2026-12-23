"""🎂 Человек прислал дату рождения; основатель: /tugilgan_kun — спросить дату у всех, у кого её нет."""
import asyncio

from aiogram import Dispatcher, types
from asgiref.sync import sync_to_async

from app_telegram import birth
from tgbot.i18n import t
from tgbot.services import birthdays as BD
from . import shot_only


@sync_to_async
def _registered(tg_id: int) -> bool:
    from app_telegram.models import TGUser
    return TGUser.objects.filter(tg_id=tg_id).exists()


async def _is_date(message: types.Message) -> bool:
    """В режиме скриншотов дату принимаем всегда, в обычном боте — только если сами её спросили."""
    if not birth.looks_like(message.text):
        return False
    if not await shot_only._for_people(message) and not await BD.was_asked(message.from_user.id):
        return False
    return await _registered(message.from_user.id)


async def on_date(message: types.Message):
    born = birth.parse(message.text)
    if not born:
        await message.answer(t("bday_bad"))
        return
    await BD.save_date(message.from_user.id, born)
    await message.answer(t("bday_saved", date=born.strftime("%d.%m.%Y")))


async def _boss(tg_id: int):
    boss = await BD.owner()
    return boss if boss and boss.tg_id == tg_id else None


async def _from_boss(obj) -> bool:
    return bool(await _boss(obj.from_user.id))


async def ask_all(message: types.Message):
    await BD.preview(message.bot, await _boss(message.from_user.id))


async def ask_all_decision(call: types.CallbackQuery):
    await call.answer()
    await call.message.edit_reply_markup()
    if call.data != "bdall:go":
        await call.message.answer(t("bday_all_later"))
        return
    await BD.approve()
    await call.message.answer(t("bday_all_started"))
    asyncio.create_task(BD.ask_due(call.bot))


def register_birthdays(dp: Dispatcher):
    dp.register_message_handler(ask_all, _from_boss, commands=["tugilgan_kun"], chat_type=types.ChatType.PRIVATE, state="*")
    dp.register_callback_query_handler(ask_all_decision, lambda c: (c.data or "").startswith("bdall:"), _from_boss, state="*")
    # у людей мог остаться незаконченный шаг прежнего бота — в режиме скриншотов он ответу не мешает
    dp.register_message_handler(on_date, shot_only._for_people, _is_date, chat_type=types.ChatType.PRIVATE, content_types=types.ContentTypes.TEXT, state="*")
    dp.register_message_handler(on_date, _is_date, chat_type=types.ChatType.PRIVATE, content_types=types.ContentTypes.TEXT)

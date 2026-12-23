"""🎂 Человек прислал дату рождения; основатель: /tugilgan_kun — спросить дату у всех, у кого её нет."""
import asyncio
import re

from aiogram import Dispatcher, types
from asgiref.sync import sync_to_async

from app_telegram import birth
from tgbot.i18n import t
from tgbot.services import birthdays as BD
from . import shot_only
from .link_account import ask_if_registered
from .register import _user, offer
from ..keyboards import reply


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


async def _date_from_stranger(message: types.Message) -> bool:
    return bool(birth.parse(message.text)) and not await shot_only._for_people(message) and not await _registered(message.from_user.id)


async def on_stranger_date(message: types.Message):
    """Друг переслал вопрос, а человека в базе нет: дату спросит анкета, начинаем её."""
    await ask_if_registered(message)


async def on_date(message: types.Message):
    born = birth.parse(message.text)
    if not born:
        await message.answer(t("bday_bad"))
        return
    await BD.save_date(message.from_user.id, born)
    text = t("bday_saved", date=born.strftime("%d.%m.%Y"))
    if await shot_only._for_people(message):
        await message.answer(text)
    else:
        # обычный режим: возвращаем меню (его убирал режим скриншотов) и предлагаем заполнить остальное
        await message.answer(text, reply_markup=await reply.main_menu(message.from_user.id))
        await offer(message, await _user(message.from_user.id))
    await BD.tell_if_watched(message.bot, message.from_user.id, message.from_user.username, born)


async def _boss(tg_id: int):
    boss = await BD.owner()
    return boss if boss and boss.tg_id == tg_id else None


async def _from_boss(obj) -> bool:
    return bool(await _boss(obj.from_user.id))


async def ask_all(message: types.Message):
    await BD.preview(message.bot, await _boss(message.from_user.id))


async def watch_command(message: types.Message):
    """/kuzat @ник — предупредить, когда человек напишет дату рождения; повтор — отменить."""
    name = message.get_args().strip().lstrip("@")
    if not re.fullmatch(r"\w{4,32}", name):
        await message.answer(t("bday_watch_help", list=", ".join(f"@{n}" for n in await BD.watched()) or "—"))
        return
    on, user = await BD.watch(name)
    await message.answer(t("bday_watch_on" if on else "bday_watch_off", u=name))
    if on and not user:
        await message.answer(t("bday_watch_unknown", u=name))
    elif on and user.birth_date:
        await BD.tell_if_watched(message.bot, user.tg_id, name, user.birth_date)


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
    dp.register_message_handler(watch_command, _from_boss, commands=["kuzat"], chat_type=types.ChatType.PRIVATE, state="*")
    dp.register_callback_query_handler(ask_all_decision, lambda c: (c.data or "").startswith("bdall:"), _from_boss, state="*")
    # у людей мог остаться незаконченный шаг прежнего бота — в режиме скриншотов он ответу не мешает
    dp.register_message_handler(on_date, shot_only._for_people, _is_date, chat_type=types.ChatType.PRIVATE, content_types=types.ContentTypes.TEXT, state="*")
    dp.register_message_handler(on_date, _is_date, chat_type=types.ChatType.PRIVATE, content_types=types.ContentTypes.TEXT)
    dp.register_message_handler(on_stranger_date, _date_from_stranger, chat_type=types.ChatType.PRIVATE, content_types=types.ContentTypes.TEXT)

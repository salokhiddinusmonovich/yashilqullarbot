"""
💬 Бот ждёт комментарий к отзыву, а человек пишет уже о другом: прошло больше суток (COMMENT_HOURS)
или это ответ на вопрос «когда день рождения?». Сохраняем оценку без комментария, перестаём ждать,
и сообщение идёт дальше обычным путём. Иначе «26.03.2008» становится отзывом о мероприятии трёхмесячной давности.
"""
import logging

from aiogram import Dispatcher, types
from aiogram.dispatcher.middlewares import BaseMiddleware

from tgbot.handlers.feedback import FeedbackStates, comment_expired, save_without_comment
from tgbot.services import birthdays


class FeedbackWaitMiddleware(BaseMiddleware):
    async def on_pre_process_message(self, message: types.Message, data: dict):
        if message.chat.type != types.ChatType.PRIVATE or not message.from_user:
            return
        state = Dispatcher.get_current().current_state(chat=message.chat.id, user=message.from_user.id)
        if await state.get_state() != FeedbackStates.waiting_for_comment.state:
            return
        saved = await state.get_data()
        expired = comment_expired(saved)
        if not expired and not await birthdays.was_asked_and_answers(message):
            return
        await state.finish()
        try:
            # давний отзыв админам не шлём: оценка просто остаётся в списке отзывов
            await save_without_comment(message.bot, message.from_user.id, saved, notify=not expired)
        except Exception:
            logging.getLogger(__name__).exception("feedback: оценка без комментария не сохранилась")

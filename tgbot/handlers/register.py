"""
📝 Анкета волонтёра. Два режима на одном движке:

  reg  — регистрация: только обязательное (имя, дата рождения, регион, район,
         занятие, телефон; @username берём из Telegram). Сохраняется в конце одним разом. Кто вошёл через сайт и
         уже есть в базе без телефона/региона — отвечает только на недостающее.
  more — «Дополнить профиль»: чего не хватает в профиле, каждый вопрос можно пропустить,
         каждый ответ сохраняется сразу.

Новый вопрос = функции ask/parse + строка в STEPS. Правила проверки — app_telegram/anketa.py.
Состояние лежит в Redis как JSON, поэтому все ответы — строки.
"""
import logging
from io import BytesIO

from aiogram import Dispatcher, types
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from asgiref.sync import sync_to_async
from django.core.files.base import ContentFile

from app_telegram import anketa, birth, districts
from app_telegram.models import TGUser
from tgbot.i18n import OCCUPATIONS, current_lang, region_from_text, occupation_from_text, occupation_label, t, variants
from ..keyboards import reply
from ..keyboards.known_buttons import is_menu_button_text
from .help import send_guide

logger = logging.getLogger(__name__)


class RegisterState(StatesGroup):
    answering = State()


# ─────────────────────────── вопросы ───────────────────────────

def _kb(labels=(), row_width=2, contact=None):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=row_width)
    if contact:
        kb.add(KeyboardButton(contact, request_contact=True))
    kb.add(*[KeyboardButton(x) for x in labels])
    return kb


def _district_kb(ctx):
    lang = current_lang.get()
    return _kb([districts.label(n, lang) for n in districts.names(ctx.get("region"))])


def _parse_name(m, ctx):
    return anketa.clean_name(m.text)


def _parse_birth(m, ctx):
    born = birth.parse(m.text)
    return born.isoformat() if born else None


def _parse_region(m, ctx):
    return region_from_text(m.text)


def _parse_district(m, ctx):
    return districts.from_text(ctx.get("region"), m.text)


def _parse_occupation(m, ctx):
    return occupation_from_text(m.text)


def _parse_phone(m, ctx):
    # user_id на некоторых клиентах не приходит (None) даже для своего номера — такой принимаем
    if not m.contact or m.contact.user_id not in (None, m.from_user.id):
        return None
    return anketa.clean_phone(m.contact.phone_number)


def _parse_text(limit):
    def parse(m, ctx):
        s = (m.text or "").strip()
        return s[:limit] if len(s) >= 2 else None
    return parse


def _parse_photo(m, ctx):
    return m.photo[-1].file_id if m.photo else None


# поле → (вопрос, ответ не подошёл, разбор ответа, клавиатура)
STEPS = {
    "fullname": ("reg_ask_name", "reg_bad_name", _parse_name, None),
    "birth_date": ("reg_ask_birth", "reg_bad_birth", _parse_birth, None),
    "region": ("reg_ask_region", "use_buttons", _parse_region, lambda ctx: reply.region_kb(row_width=2)),
    "district": ("reg_ask_district", "use_buttons", _parse_district, _district_kb),
    "occupation": ("reg_ask_occupation", "use_buttons", _parse_occupation, lambda ctx: _kb([occupation_label(c) for c in OCCUPATIONS])),
    "phone": ("reg_ask_phone", "phone_use_button", _parse_phone, lambda ctx: _kb(contact=t("btn_phone"))),
    "education_place": ("reg_ask_education", "reg_bad_text", _parse_text(255), None),
    "experience": ("reg_ask_experience", "reg_bad_text", _parse_text(2000), None),
    "photo": ("reg_ask_photo", "send_photo", _parse_photo, None),
}
REG = ["fullname", "birth_date", "region", "district", "occupation", "phone"]
MORE = ["birth_date", "region", "district", "occupation", "education_place", "photo", "experience"]


# ─────────────────────────── движок ───────────────────────────

def _ctx(data) -> dict:
    return {**data["known"], **data["answers"]}


def _applies(key, ctx) -> bool:
    return key != "district" or bool(ctx.get("region"))


def _current(data):
    ctx = _ctx(data)
    return next((k for k in data["order"] if k not in data["done"] and _applies(k, ctx)), None)


def missing(user, keys) -> list:
    out = [k for k in keys if not getattr(user, k)]
    if "region" in keys and user.region not in TGUser.Region.values and "region" not in out:
        out.insert(0, "region")
    return [k for k in keys if k in out]


def is_complete(user) -> bool:
    """Без телефона и региона человек не видит мероприятий — такого просим закончить регистрацию."""
    return bool(user.phone) and user.region in TGUser.Region.values


async def _start(message, state, mode, user):
    if user is None:
        order, known = REG, {}
    else:
        order = missing(user, REG if mode == "reg" else MORE)
        known = {"region": user.region if user.region in TGUser.Region.values else None}
    data = {"mode": mode, "order": order, "done": [], "answers": {}, "known": known}
    if not _current(data):
        await state.finish()
        await message.answer(t("more_nothing"))
        return
    await state.finish()
    await state.set_state(RegisterState.answering.state)
    await state.set_data(data)
    await _ask(message, data)


async def _ask(message, data, error=None):
    key, ctx = _current(data), _ctx(data)
    ask, _, _, keyboard = STEPS[key]
    kb = keyboard(ctx) if keyboard else ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.one_time_keyboard = False
    tail = [KeyboardButton(t("btn_back"))] if data["done"] or data["mode"] == "reg" else []
    if data["mode"] == "more":
        tail += [KeyboardButton(t("btn_skip")), KeyboardButton(t("btn_more_stop"))]
    if tail:
        kb.row(*tail)
    # район появится после выбора региона — считаем его сразу, чтобы «1/6» не превращалось в «4/7»
    region_ahead = "region" in data["order"] and "region" not in data["done"]
    total = sum(_applies(k, ctx) or k in data["done"] or (k == "district" and region_ahead) for k in data["order"])
    text = f"<b>{len(data['done']) + 1}/{total}</b> · {t(ask)}"
    await message.answer(error or text, reply_markup=kb)


async def repeat(message, state):
    data = await state.get_data()
    if data.get("order") and _current(data):
        await _ask(message, data)


async def answer_handler(message: types.Message, state: FSMContext):
    data = await state.get_data()
    key = _current(data) if data.get("order") else None
    if not key:                                    # состояние от старой версии анкеты
        await state.finish()
        await message.answer(t("session_expired"))
        return
    text = message.text or ""

    if text in variants("btn_back"):
        if not data["done"]:
            await state.finish()
            await message.answer(t("back_to_main"), reply_markup=await _menu(message.from_user.id))
            return
        last = data["done"].pop()
        data["answers"].pop(last, None)
        await state.set_data(data)
        await _ask(message, data)
        return

    if data["mode"] == "more" and text in variants("btn_more_stop"):
        await _finish_more(message, state)
        return

    if data["mode"] == "more" and text in variants("btn_skip"):
        data["done"].append(key)
        await _advance(message, state, data)
        return

    _, bad, parse, _ = STEPS[key]
    value = None if text.startswith("/") or is_menu_button_text(text) else parse(message, _ctx(data))
    if value is None:
        if key == "phone" and message.contact:
            bad = "reg_other_phone"
        await _ask(message, data, error=t(bad))
        return

    if data["mode"] == "more":
        error = await _save_one(message, key, value)
        if error:
            await _ask(message, data, error=t(error))
            return
    data["answers"][key] = value
    data["done"].append(key)
    await _advance(message, state, data)


async def _advance(message, state, data):
    await state.set_data(data)
    if _current(data):
        await _ask(message, data)
    elif data["mode"] == "more":
        await _finish_more(message, state)
    else:
        await _finish_reg(message, state, data)


# ─────────────────────────── сохранение ───────────────────────────

@sync_to_async
def _user(tg_id):
    return TGUser.objects.filter(tg_id=tg_id).first()


async def _menu(tg_id):
    return await reply.main_menu(tg_id) if await _user(tg_id) else reply.auth_btn()


def _value(key, value):
    return birth.parse(value) if key == "birth_date" else value


@sync_to_async
def _save_reg(tg_user, answers):
    values = {k: _value(k, v) for k, v in answers.items()}
    if tg_user.username:
        values["username"] = tg_user.username
    # двойное нажатие или вход через сайт посреди анкеты: запись уже есть → дополняем её, а не падаем
    TGUser.objects.update_or_create(tg_id=tg_user.id, defaults=values)


async def _finish_reg(message, state, data):
    await _save_reg(message.from_user, data["answers"])
    await _tell_if_watched(message, data["answers"].get("birth_date"))
    await state.finish()
    await message.answer(t("reg_done"), reply_markup=await reply.main_menu(message.from_user.id))
    await send_guide(message)
    await offer(message, await _user(message.from_user.id))


async def _save_one(message, key, value):
    """Режим «Дополнить профиль». Возвращает ключ текста ошибки или None."""
    tg_id = message.from_user.id
    if key == "photo":
        try:
            buf = BytesIO()
            await message.bot.download_file_by_id(value, buf)
        except Exception as e:
            logger.warning("[anketa] фото tg_id=%s не скачалось: %s", tg_id, e)
            return "reg_photo_failed"
        user = await _user(tg_id)
        await sync_to_async(user.photo.save)(f"user_{tg_id}.jpg", ContentFile(buf.getvalue()), save=False)
        await sync_to_async(user.save)(update_fields=["photo"])
        return None

    await sync_to_async(TGUser.objects.filter(tg_id=tg_id).update)(**{key: _value(key, value)})
    if key == "birth_date":
        await _tell_if_watched(message, value)


async def _tell_if_watched(message, born):
    from tgbot.services import birthdays
    if born:
        await birthdays.tell_if_watched(message.bot, message.from_user.id, message.from_user.username, birth.parse(born))


async def _finish_more(message, state):
    await state.finish()
    await message.answer(t("more_done"), reply_markup=await reply.main_menu(message.from_user.id))


# ─────────────────────────── входы ───────────────────────────

async def offer(message: types.Message, user):
    """Кнопка под приветствием: закончить регистрацию или дополнить профиль. Всё заполнено — молчим."""
    if not user:
        return
    if not is_complete(user):
        text, btn, code = "reg_unfinished", "btn_reg_finish", "reg:finish"
    elif {"birth_date", "district", "occupation", "photo"} & set(missing(user, MORE)):
        text, btn, code = "more_offer", "btn_more", "reg:more"
    else:
        return
    await message.answer(t(text), reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton(t(btn), callback_data=code)))


async def register_handler(message: types.Message, state: FSMContext):
    user = await _user(message.from_user.id)
    if user and is_complete(user):
        await state.finish()
        await message.answer(t("reg_already"), reply_markup=await reply.main_menu(message.from_user.id))
        return
    await _start(message, state, "reg", user)


async def more_command(message: types.Message, state: FSMContext):
    user = await _user(message.from_user.id)
    if not user:
        await message.answer(t("not_registered"))
        return
    await _start(message, state, "more" if is_complete(user) else "reg", user)


async def on_button(call: types.CallbackQuery, state: FSMContext):
    await call.answer()
    user = await _user(call.from_user.id)
    if not user:
        await call.message.answer(t("not_registered"))
        return
    await _start(call.message, state, "more" if is_complete(user) else "reg", user)


def register_register(dp: Dispatcher):
    dp.register_message_handler(register_handler, text=variants("btn_register"), state="*")
    dp.register_message_handler(more_command, commands=["anketa"], state="*")
    dp.register_callback_query_handler(on_button, lambda c: c.data in ("reg:finish", "reg:more"), state="*")
    dp.register_message_handler(answer_handler, content_types=types.ContentTypes.ANY, state=RegisterState.answering)

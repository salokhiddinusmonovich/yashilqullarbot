"""
📸 Skrinshot → ball: человек просто присылает боту картинку → основателю (роль Founder) карточка ✅ / ❌ → автору баллы.

Без кнопок и шагов. /skrinshot и t.me/<бот>?start=proof — короткая подсказка. Логика — app_telegram/proofs.py.
"""
import asyncio
import logging
import re
from html import escape
from io import BytesIO

from aiogram import types, Dispatcher
from aiogram.dispatcher import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, InputFile
from aiogram.utils import exceptions
from asgiref.sync import sync_to_async

from tgbot.i18n import current_lang, t, variants
from tgbot.services import cards
from tgbot.services.lang import lang_of, langs_of

log = logging.getLogger(__name__)


@sync_to_async
def _user(tg: int):
    from aiogram.types import User
    from app_telegram.models import TGUser
    user = TGUser.objects.filter(tg_id=tg).first()
    # username — всегда тот, что в Telegram сейчас: в базе он мог устареть, а по нему даётся право одобрять
    live = User.get_current()
    if user and live and live.id == tg and (live.username or "") != (user.username or ""):
        user.username = live.username or ""
        user.save(update_fields=["username"])
    return user


# ─────────── волонтёр ───────────

async def proof_start(message: types.Message, state: FSMContext):
    from app_telegram import proofs as PF
    await state.finish()
    user = await _user(message.from_user.id)
    if not user:
        await message.answer(t("spot_register"))
        return
    kb = None
    if PF.can_moderate(user):
        n = len(await sync_to_async(PF.all_proofs)("new"))
        if n:
            kb = InlineKeyboardMarkup().add(InlineKeyboardButton(t("proof_queue", n=n), callback_data="pfq"))
    await cards.send(message, "shot", t("proof_intro", n=PF.PER_DAY, pts=PF.POINTS), kb, lang=current_lang.get(), pts=PF.POINTS)


async def photo_input(message: types.Message, guest_lang: str = None):
    """Картинка, которую не забрал ни один обработчик выше, — это скриншот. Состояние не важно:
    человек мог бросить какую-то анкету на полпути, и раньше бот на его картинку просто молчал."""
    from app_telegram import proofs as PF
    if message.photo:
        fid = message.photo[-1].file_id
    elif message.document and (message.document.mime_type or "").startswith("image/"):
        fid = message.document.file_id
    else:
        return
    user = await _user(message.from_user.id)
    if not user and guest_lang:                   # режим скриншотов: регистрации нет, баллы подождут человека
        tg = message.from_user
        user = PF.Guest(tg.id, tg.full_name, tg.username, guest_lang)
    if not user:
        await message.answer(t("spot_register"))
        return
    buf = BytesIO()
    try:
        await message.bot.download_file_by_id(fid, destination=buf)
        p = await sync_to_async(PF.create)(user, buf.getvalue(), message.caption or "")
    except PF.Refused as e:
        await message.answer(t(f"proof_{e.code}", n=PF.PER_DAY))
        return
    except Exception:
        log.exception("proof photo")
        await message.answer(t("proof_bad"))
        return
    await message.answer(t("proof_sent", id=p["id"], pts=p["points"]))
    asyncio.create_task(notify_moderators(message.bot, p, user))


# ─────────── основатель ───────────

OLD_CARD = "(ro'yxatdan o'tmagan, ball berib bo'lmaydi)"


async def _old_card_reply(message: types.Message) -> bool:
    """Модератор отвечает на карточку без кнопок (такими 22–23.12.2026 приходили скриншоты незарегистрированных)."""
    from app_telegram import proofs as PF
    old = message.reply_to_message
    return bool(old and OLD_CARD in (old.caption or "") and (old.photo or old.document)
                and (message.from_user.username or "").lower() in PF.MODERATORS)


async def old_card(message: types.Message):
    """→ та же картинка как обычный скриншот, с кнопками. Кто прислал — из ссылки в подписи."""
    from app_telegram import proofs as PF
    old, tg, name = message.reply_to_message, None, ""
    for ent in old.caption_entities or []:
        found = re.fullmatch(r"tg://user\?id=(\d+)", ent.url or "")
        tg = ent.user.id if ent.user else int(found[1]) if found else None
        if tg:
            name = ent.get_text(old.caption)
            break
    if not tg:
        await message.answer(t("proof_old_failed"))
        return
    nick = re.search(r"@(\w+)", old.caption)
    author = await _db_user(tg) or PF.Guest(tg, name, nick[1] if nick else "", await lang_of(tg))
    buf = BytesIO()
    try:
        await message.bot.download_file_by_id(old.photo[-1].file_id if old.photo else old.document.file_id, destination=buf)
        p = await sync_to_async(PF.create)(author, buf.getvalue())
    except PF.Refused as e:
        await message.answer(t(f"proof_{e.code}", n=PF.PER_DAY))
        return
    await notify_moderators(message.bot, p, author)


@sync_to_async
def _db_user(tg: int):
    from app_telegram.models import TGUser
    return TGUser.objects.filter(tg_id=tg).first()


def mod_kb(p: dict, lang: str) -> InlineKeyboardMarkup | None:
    if p["status"] != "new":
        return None
    return InlineKeyboardMarkup(row_width=2).add(
        InlineKeyboardButton(t("proof_m_ok", lang, pts=p["points"]), callback_data=f"pfm:a:{p['id']}"),
        InlineKeyboardButton(t("spot_m_reject", lang), callback_data=f"pfm:r:{p['id']}"))


async def notify_moderators(bot, p: dict, author) -> int:
    """Скриншот с кнопками основателям. Файл загружаем один раз, дальше — по file_id."""
    from django.conf import settings
    from pathlib import Path
    from app_telegram import proofs as PF
    mods = [m for m in await sync_to_async(PF.moderators_for)() if PF.can_moderate(m, p)]
    langs = await langs_of([m.tg_id for m in mods])
    fid, sent = None, 0
    for m in mods:
        lang = langs.get(m.tg_id) or "uz"
        for _ in range(2):                    # RetryAfter — ждём и пробуем ещё раз, чтобы карточка не потерялась
            try:
                res = await bot.send_photo(m.tg_id, fid or InputFile(str(Path(settings.MEDIA_ROOT) / p["photo"])),
                                           caption=PF.card_text(p, lang, author.username or ""), reply_markup=mod_kb(p, lang))
                if getattr(res, "photo", None):
                    fid = res.photo[-1].file_id
                sent += 1
                break
            except exceptions.RetryAfter as e:
                await asyncio.sleep(e.timeout)
            except exceptions.TelegramAPIError:
                break
        await asyncio.sleep(0.05)
    return sent


async def queue_callback(call: types.CallbackQuery):
    """👑 Непроверенные, старые первыми, по 10: если карточка потерялась в чате."""
    from django.conf import settings
    from pathlib import Path
    from app_telegram import proofs as PF
    lang = await lang_of(call.from_user.id)
    if not PF.can_moderate(await _user(call.from_user.id)):
        await call.answer(t("proof_m_denied", lang), show_alert=True)
        return
    await call.answer()
    for p in (await sync_to_async(PF.all_proofs)("new"))[::-1][:10]:
        try:
            await call.bot.send_photo(call.from_user.id, InputFile(str(Path(settings.MEDIA_ROOT) / p["photo"])),
                                      caption=PF.card_text(p, lang), reply_markup=mod_kb(p, lang))
        except (exceptions.TelegramAPIError, OSError):
            log.exception("proof queue")
        await asyncio.sleep(0.05)


async def mod_callback(call: types.CallbackQuery):
    from app_telegram import proofs as PF
    parts = call.data.split(":")
    act, pid = parts[1], int(parts[2])
    me = await _user(call.from_user.id)
    lang = await lang_of(call.from_user.id)
    p = await sync_to_async(PF.get)(pid)
    if not p or not PF.can_moderate(me, p):
        await call.answer(t("proof_m_denied", lang), show_alert=True)
        return
    p, now = await sync_to_async(PF.decide)(pid, act == "a", call.from_user.id)
    st = t(f"proof_st_{p['status']}", lang)
    if not now:
        await call.answer(t("spot_m_already", lang, status=st), show_alert=True)
        try:
            await call.message.edit_reply_markup(mod_kb(p, lang))
        except exceptions.TelegramAPIError:
            pass
        return
    await call.answer(st)
    try:
        await call.message.edit_caption(PF.card_text(p, lang) + "\n\n" + t("spot_m_done", lang, status=st, who=escape(me.fullname or "—")))
    except exceptions.TelegramAPIError:
        pass
    if p["tg"]:
        try:
            lang = p.get("lang") if not p["uid"] else None
            lang = lang or await lang_of(p["tg"])
            text = await sync_to_async(PF.author_text)(p, lang)
            if p["status"] == "approved":
                author = await _db_user(p["tg"]) if p["uid"] else None
                await cards.send_to(call.bot, p["tg"], "points", text, lang=lang, pts=p["points"], balance=author.balance if author else None)
            else:
                await call.bot.send_message(p["tg"], text)
        except exceptions.TelegramAPIError:
            pass


def register_proofs_start(dp: Dispatcher):
    """t.me/<бот>?start=proof — раньше общего /start."""
    dp.register_message_handler(proof_start, lambda m: m.get_args() == "proof", commands=["start"], state="*")


def register_proofs(dp: Dispatcher):
    dp.register_message_handler(proof_start, commands=["skrinshot", "screenshot", "proof"], state="*")
    dp.register_message_handler(proof_start, text=variants("btn_shot"), state="*")
    dp.register_message_handler(old_card, _old_card_reply, content_types=types.ContentTypes.ANY, state="*")
    dp.register_callback_query_handler(queue_callback, text="pfq", state="*")
    dp.register_callback_query_handler(mod_callback, lambda c: c.data.startswith("pfm:"), state="*")


def register_proof_photo(dp: Dispatcher):
    """После всех: картинка в личке, которую никто не ждал (не анкета, не QR для админа), — скриншот на проверку."""
    from app_telegram import proofs as PF
    if PF.ON:
        dp.register_message_handler(photo_input, content_types=[types.ContentType.PHOTO, types.ContentType.DOCUMENT], state="*")

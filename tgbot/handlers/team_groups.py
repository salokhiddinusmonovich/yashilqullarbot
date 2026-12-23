"""
👥 Группы команды → раздел «Команда» на сайте. Управляет только основатель.

Добавил бота в группу → бот спрашивает в личке, какой это раздел → сверяет участников → люди на сайте.
/jamoa — что подключено, обновить, решить по спорным фото. /jamoa @username — показать или скрыть человека.
"""
import asyncio
import logging
from html import escape
from io import BytesIO
from pathlib import Path

from aiogram import Dispatcher, types
from aiogram.types import InlineKeyboardButton as Btn, InlineKeyboardMarkup, InputFile
from aiogram.utils import exceptions
from asgiref.sync import sync_to_async

from tgbot.i18n import t
from tgbot.services import team_sync as TS
from tgbot.services.lang import lang_of

log = logging.getLogger(__name__)
REVIEW = 8          # спорных фото за один раз


@sync_to_async
def _founders() -> list:
    from app_telegram.models import TGUser
    return list(TGUser.objects.filter(role=TGUser.Role.FOUNDER, tg_id__isnull=False).values_list("tg_id", flat=True))


@sync_to_async
def _founder(tg: int) -> bool:
    from app_telegram.models import TGUser
    return TGUser.objects.filter(tg_id=tg, role=TGUser.Role.FOUNDER).exists()


def _section_kb(chat_id: int, lang: str) -> InlineKeyboardMarkup:
    from app_telegram.team_groups import SECTIONS
    kb = InlineKeyboardMarkup(row_width=1)
    for s in SECTIONS:
        kb.add(Btn(t(f"team_{s}", lang), callback_data=f"tgl:{s}:{chat_id}"))
    kb.add(Btn(t("team_mixed_btn", lang), callback_data=f"tgl:mixed:{chat_id}"))
    return kb.add(Btn(t("team_none", lang), callback_data=f"tgl:none:{chat_id}"))


ROLE_BATCH = 10     # карточек «кто это?» за один раз


def _role_kb(tg_id: int, lang: str, chosen: str | None = None) -> InlineKeyboardMarkup:
    from app_telegram.team_groups import SECTIONS
    kb = InlineKeyboardMarkup(row_width=2)
    for s in SECTIONS + ("hide",):
        label = t("team_hide", lang) if s == "hide" else t(f"team_one_{s}", lang)
        kb.insert(Btn(("✅ " if s == chosen else "") + label, callback_data=f"tgp:{s}:{tg_id}"))
    return kb


async def _title_in(bot, tg_id: int) -> str:
    """Подпись человека в смешанных группах (custom title админа), если есть: хорошая подсказка роли."""
    from app_telegram import team_groups as TG
    for c, g in (await sync_to_async(TG.groups)()).items():
        if g["section"] != TG.MIXED or tg_id not in await sync_to_async(TG.members)(c):
            continue
        try:
            m = await bot.get_chat_member(c, tg_id)
            if getattr(m, "custom_title", None):
                return m.custom_title
        except exceptions.TelegramAPIError:
            pass
    return ""


async def send_role_cards(bot, tg: int, lang: str, chat_id: int | None = None):
    """Основателю — по карточке на каждого из смешанной группы без роли: кнопки разделов и «не показывать»."""
    from app_telegram import team_groups as TG
    todo = await sync_to_async(TG.needs_role)(chat_id)
    if not todo:
        await _say(bot, tg, t("team_roles_none", lang))
        return
    await _say(bot, tg, t("team_roles_intro", lang, n=len(todo)))
    for user, hint in todo[:ROLE_BATCH]:
        title = await _title_in(bot, user.tg_id)
        text = f"<b>{escape(user.fullname or '—')}</b>" + (f" @{escape(user.username)}" if user.username else "")
        if title:
            text += "\n" + t("team_role_title", lang, title=escape(title))
        elif hint:
            text += "\n" + t("team_role_hint", lang, role=t(f"team_one_{hint}", lang))
        await _say(bot, tg, text + "\n" + t("team_role_q", lang), _role_kb(user.tg_id, lang))
        await asyncio.sleep(0.05)
    if len(todo) > ROLE_BATCH:
        await _say(bot, tg, t("team_more", lang, n=len(todo) - ROLE_BATCH),
                   InlineKeyboardMarkup().add(Btn(t("team_roles_btn", lang, n=len(todo) - ROLE_BATCH), callback_data="tgm")))


async def roles_callback(call: types.CallbackQuery):
    lang = await lang_of(call.from_user.id) or "uz"
    if not await _founder(call.from_user.id):
        await call.answer(t("proof_m_denied", lang), show_alert=True)
        return
    await call.answer()
    await send_role_cards(call.bot, call.from_user.id, lang)


async def set_role(call: types.CallbackQuery):
    """Нажали раздел на карточке человека: запоминаем, кнопки остаются — можно передумать."""
    from app_telegram import team_groups as TG
    lang = await lang_of(call.from_user.id) or "uz"
    if not await _founder(call.from_user.id):
        await call.answer(t("proof_m_denied", lang), show_alert=True)
        return
    _, role, tg = call.data.split(":")
    await sync_to_async(TG.set_role)(int(tg), role)
    await call.answer(t("team_hidden", lang) if role == "hide" else t("team_role_set", lang, section=t(f"team_{role}", lang)))
    if role != "hide":
        asyncio.create_task(_then_card(call.bot, call.from_user.id, int(tg), lang))
    try:
        await call.message.edit_reply_markup(_role_kb(int(tg), lang, chosen=role))
    except exceptions.TelegramAPIError:
        pass


async def _say(bot, tg: int, text: str, kb=None):
    try:
        await bot.send_message(tg, text, reply_markup=kb)
    except exceptions.TelegramAPIError as e:
        log.warning("team message to %s: %s", tg, e)


async def bot_moved(upd: types.ChatMemberUpdated):
    """Бота добавили в группу, сделали админом или убрали."""
    from app_telegram import team_groups as TG
    if upd.chat.type not in ("group", "supergroup"):
        return
    who, lang = upd.from_user.id, await lang_of(upd.from_user.id) or "uz"
    now, title = upd.new_chat_member.status, escape(upd.chat.title or "—")
    linked = (await sync_to_async(TG.groups)()).get(upd.chat.id)
    if now in ("left", "kicked"):
        if linked:
            await sync_to_async(TG.unlink)(upd.chat.id)
            if await _founder(who):
                await _say(upd.bot, who, t("team_off", lang, title=title))
        return
    founder = await _founder(who)
    # добавил не основатель (например, админ-аккаунт проекта) — спрашиваем основателей, но только про группы Yashil Qo'llar
    if not founder and "yashil" not in (upd.chat.title or "").lower():
        return
    if linked:
        return                            # уже подключена: дали/сняли админа — ничего не меняется
    if now in ("administrator", "member", "restricted") and upd.old_chat_member.status in ("left", "kicked"):
        for tg in ([who] if founder else await _founders()):
            tl = lang if tg == who else await lang_of(tg) or "uz"
            await _say(upd.bot, tg, t("team_ask", tl, title=title), _section_kb(upd.chat.id, tl))


async def person_moved(upd: types.ChatMemberUpdated):
    """Кто-то вошёл в группу команды или вышел."""
    from app_telegram import team_groups as TG
    if upd.chat.id not in await sync_to_async(TG.groups)():
        return
    m = upd.new_chat_member
    if m.user.is_bot:
        return
    here = TS.inside(m)
    await sync_to_async(TG.set_member)(upd.chat.id, m.user.id, here)
    if here:
        asyncio.create_task(TS.check_photos(upd.bot, [m.user.id]))


async def people_service(message: types.Message):
    """Бот — обычный участник: chat_member не приходит, но приходят служебные «вступил / вышел»."""
    from app_telegram import team_groups as TG
    if message.chat.id not in await sync_to_async(TG.groups)():
        return
    if message.left_chat_member:
        if not message.left_chat_member.is_bot:
            await sync_to_async(TG.set_member)(message.chat.id, message.left_chat_member.id, False)
        return
    new = [u.id for u in message.new_chat_members or [] if not u.is_bot]
    for tg in new:
        await sync_to_async(TG.set_member)(message.chat.id, tg, True)
    if new:
        asyncio.create_task(TS.check_photos(message.bot, new))


async def group_migrated(message: types.Message):
    from app_telegram import team_groups as TG
    await sync_to_async(TG.migrate)(message.chat.id, message.migrate_to_chat_id)


async def _sync_and_tell(bot, tg: int, chat_id: int, lang: str):
    from app_telegram import team_groups as TG
    g = (await sync_to_async(TG.groups)()).get(chat_id)
    if not g:
        return
    title = escape(g["title"])
    try:
        res = await TS.sync_group(bot, chat_id)
    except Exception:
        log.exception("team sync")
        await _say(bot, tg, t("team_fail", lang, title=title))
        return
    if res is None:
        await _say(bot, tg, t("team_not_admin", lang, title=title))
        return
    shown = {u.tg_id for _, people in await sync_to_async(TG.sections)() for u, _ in people}
    ids = await sync_to_async(TG.members)(chat_id)
    wait = [u for u, _ in await sync_to_async(TG.waiting)() if u.tg_id in ids]
    kb = InlineKeyboardMarkup().add(Btn(t("team_review", lang, n=len(wait)), callback_data="tgr")) if wait else None
    await _say(bot, tg, t("team_done", lang, title=title, section=t(f"team_{g['section']}", lang), total=res["total"],
                          reg=res["registered"], site=len(ids & shown), wait=len(wait)), kb)
    if g["section"] == TG.MIXED and await sync_to_async(TG.needs_role)(chat_id):
        await send_role_cards(bot, tg, lang, chat_id)


async def pick_section(call: types.CallbackQuery):
    from app_telegram import team_groups as TG
    _, section, chat = call.data.split(":")
    chat_id, lang = int(chat), await lang_of(call.from_user.id) or "uz"
    if not await _founder(call.from_user.id):
        await call.answer(t("proof_m_denied", lang), show_alert=True)
        return
    if section == "none":
        await sync_to_async(TG.unlink)(chat_id)
        text = t("team_ignored", lang)
    else:
        try:
            title = (await call.bot.get_chat(chat_id)).title or "—"
        except exceptions.TelegramAPIError:
            await call.answer(t("team_gone", lang), show_alert=True)
            return
        await sync_to_async(TG.link)(chat_id, title, section)
        text = t("team_start", lang, title=escape(title), section=t(f"team_{section}", lang))
        asyncio.create_task(_sync_and_tell(call.bot, call.from_user.id, chat_id, lang))
    await call.answer()
    try:
        await call.message.edit_text(text)
    except exceptions.TelegramAPIError:
        pass


async def status(message: types.Message):
    from app_telegram import team_groups as TG
    from app_telegram.models import TGUser
    if not await _founder(message.from_user.id):
        await message.answer(t("proof_m_denied"))
        return
    lang, name = await lang_of(message.from_user.id) or "uz", (message.get_args() or "").strip().lstrip("@")
    if name:
        user = await sync_to_async(lambda: TGUser.objects.filter(username__iexact=name, tg_id__isnull=False).first())()
        if not user:
            await message.answer(t("team_unknown", lang))
            return
        await _card(message.bot, message.from_user.id, user, "", lang)
        return
    gs = await sync_to_async(TG.groups)()
    if not gs:
        await message.answer(t("team_howto", lang))
        return
    count = {k: len(p) for k, p in await sync_to_async(TG.sections)()}
    lines = [t("team_status", lang)]
    for s in TG.SECTIONS:
        names = ", ".join(escape(g["title"]) for g in gs.values() if g["section"] == s) or "—"
        lines.append(f"<b>{t(f'team_{s}', lang)}</b>: {count[s]}\n{names}")
    mixed = ", ".join(escape(g["title"]) for g in gs.values() if g["section"] == TG.MIXED)
    if mixed:
        lines.append(f"<b>{t('team_mixed', lang)}</b>\n{mixed}")
    wait = len(await sync_to_async(TG.waiting)())
    kb = InlineKeyboardMarkup(row_width=1).add(Btn(t("team_refresh", lang), callback_data="tgs"))
    norole = len(await sync_to_async(TG.needs_role)())
    if norole:
        kb.add(Btn(t("team_roles_btn", lang, n=norole), callback_data="tgm"))
    if wait:
        kb.add(Btn(t("team_review", lang, n=wait), callback_data="tgr"))
    for chat_id, g in gs.items():           # ошиблись разделом — нажать и выбрать заново
        kb.add(Btn(f"✏️ {g['title'][:40]}", callback_data=f"tgc:{chat_id}"))
    await message.answer("\n\n".join(lines) + "\n\n" + t("team_tip", lang), reply_markup=kb)


async def change(call: types.CallbackQuery):
    """✏️ из /jamoa: снова спросить, какая это команда."""
    from app_telegram import team_groups as TG
    lang, chat_id = await lang_of(call.from_user.id) or "uz", int(call.data.split(":")[1])
    if not await _founder(call.from_user.id):
        await call.answer(t("proof_m_denied", lang), show_alert=True)
        return
    g = (await sync_to_async(TG.groups)()).get(chat_id)
    await call.answer()
    if g:
        await _say(call.bot, call.from_user.id, t("team_ask", lang, title=escape(g["title"])), _section_kb(chat_id, lang))


async def refresh(call: types.CallbackQuery):
    from app_telegram import team_groups as TG
    lang = await lang_of(call.from_user.id) or "uz"
    if not await _founder(call.from_user.id):
        await call.answer(t("proof_m_denied", lang), show_alert=True)
        return
    await call.answer(t("team_started", lang), show_alert=True)

    async def go():
        for chat_id in await sync_to_async(TG.groups)():
            await _sync_and_tell(call.bot, call.from_user.id, chat_id, lang)
    asyncio.create_task(go())


async def _card(bot, tg: int, user, why: str, lang: str):
    """Фото человека и кнопки «показать / скрыть»."""
    from app_telegram import team_groups as TG
    text = f"<b>{escape(user.fullname or '—')}</b>" + (f" @{escape(user.username)}" if user.username else "")
    if why:
        text += "\n" + t(f"team_why_{why}", lang)
    has = bool(await sync_to_async(TG.sig)(user))
    kb = InlineKeyboardMarkup(row_width=2)
    if has:
        kb.insert(Btn(t("team_show", lang), callback_data=f"tgf:s:{user.tg_id}"))
    kb.insert(Btn(t("team_hide", lang), callback_data=f"tgf:h:{user.tg_id}"))
    from app_telegram.team_groups import SECTIONS
    chosen = (await sync_to_async(TG.roles)()).get(user.tg_id)
    for s in SECTIONS:                       # раздел на сайте — можно поменять в любой момент
        kb.insert(Btn(("✅ " if s == chosen else "") + t(f"team_{s}", lang), callback_data=f"tgp:{s}:{user.tg_id}"))
    try:
        if has:
            from PIL import Image, ImageOps
            buf = BytesIO()
            with Image.open(Path(user.photo.path)) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                im.thumbnail((1000, 1000))
                im.save(buf, "JPEG", quality=85)
            buf.seek(0)
            await bot.send_photo(tg, InputFile(buf, "photo.jpg"), caption=text, reply_markup=kb)
        else:
            await bot.send_message(tg, text, reply_markup=kb)
    except (exceptions.TelegramAPIError, OSError):
        log.exception("team card")


async def review(call: types.CallbackQuery):
    from app_telegram import team_groups as TG
    lang = await lang_of(call.from_user.id) or "uz"
    if not await _founder(call.from_user.id):
        await call.answer(t("proof_m_denied", lang), show_alert=True)
        return
    await call.answer()
    wait = await sync_to_async(TG.waiting)()
    # без фото решать нечего, поэтому сначала те, у кого оно есть
    for user, why in sorted(wait, key=lambda x: x[1] == "none")[:REVIEW]:
        await _card(call.bot, call.from_user.id, user, why, lang)
        await asyncio.sleep(0.05)
    if len(wait) > REVIEW:
        await _say(call.bot, call.from_user.id, t("team_more", lang, n=len(wait) - REVIEW),
                   InlineKeyboardMarkup().add(Btn(t("team_review", lang, n=len(wait)), callback_data="tgr")))


async def decide(call: types.CallbackQuery):
    from app_telegram import team_groups as TG
    from app_telegram.models import TGUser
    lang = await lang_of(call.from_user.id) or "uz"
    if not await _founder(call.from_user.id):
        await call.answer(t("proof_m_denied", lang), show_alert=True)
        return
    _, act, tg = call.data.split(":")
    user = await sync_to_async(lambda: TGUser.objects.filter(tg_id=int(tg)).first())()
    if not user:
        await call.answer(t("team_unknown", lang), show_alert=True)
        return
    await sync_to_async(TG.force)(user, act == "s")
    await call.answer(t("team_shown" if act == "s" else "team_hidden", lang))
    other = Btn(t("team_hide", lang), callback_data=f"tgf:h:{tg}") if act == "s" else Btn(t("team_show", lang), callback_data=f"tgf:s:{tg}")
    try:
        await call.message.edit_reply_markup(InlineKeyboardMarkup().add(other))
    except exceptions.TelegramAPIError:
        pass


async def _then_card(bot, boss: int, tg: int, lang: str):
    """Раздел выбран — проверяем фото и сразу показываем его основателю: на сайт оно выйдет только после «Показать»."""
    from app_telegram import team_groups as TG
    from app_telegram.models import TGUser
    await TS.check_photos(bot, [tg])
    user = await sync_to_async(lambda: TGUser.objects.filter(tg_id=tg).first())()
    if not user:
        return
    if await sync_to_async(TG.shown_photo)(user, (await sync_to_async(TG.verdicts)()).get(tg), (await sync_to_async(TG.forced)()).get(tg)):
        return
    await _card(bot, boss, user, "" if await sync_to_async(TG.sig)(user) else "none", lang)


# ─────────── попросить у команды новое фото ───────────

async def photo_ask_preview(message: types.Message):
    """/rasm_sorash — основателю: текст, сколько человек и кто; отправка только по кнопке."""
    from app_telegram import team_groups as TG
    lang = await lang_of(message.from_user.id) or "uz"
    if not await _founder(message.from_user.id):
        return
    people = await sync_to_async(TG.photo_targets)()
    if not people:
        await message.answer(t("team_ph_nobody", lang))
        return
    names = "\n".join(f"• {escape(u.fullname or '—')}" + (f" @{escape(u.username)}" if u.username else "") for u in people[:60])
    if len(people) > 60:
        names += "\n" + t("team_more", lang, n=len(people) - 60)
    await message.answer(t("team_ph_preview", lang, n=len(people), names=names, text=t("team_ph_ask", lang)),
                         reply_markup=InlineKeyboardMarkup(row_width=1).add(
                             Btn(t("team_ph_go", lang, n=len(people)), callback_data="tph:go"),
                             Btn(t("team_ph_no", lang), callback_data="tph:no")))


async def photo_ask_decide(call: types.CallbackQuery):
    from app_telegram import team_groups as TG
    lang = await lang_of(call.from_user.id) or "uz"
    if not await _founder(call.from_user.id):
        await call.answer(t("proof_m_denied", lang), show_alert=True)
        return
    await call.answer()
    try:
        await call.message.edit_reply_markup()
    except exceptions.TelegramAPIError:
        pass
    if call.data != "tph:go":
        await call.message.answer(t("team_ph_later", lang))
        return
    people, sent = await sync_to_async(TG.photo_targets)(), []
    for u in people:
        tl = await lang_of(u.tg_id) or "uz"
        try:
            await call.bot.send_message(u.tg_id, t("team_ph_ask", tl))
            sent.append(u.tg_id)
        except exceptions.TelegramAPIError:
            pass
        await asyncio.sleep(0.07)
    await sync_to_async(TG.mark_photo_asked)(sent)
    await call.message.answer(t("team_ph_sent", lang, n=len(sent), fail=len(people) - len(sent)))


async def _asked_for_photo(message: types.Message) -> bool:
    from app_telegram import team_groups as TG
    return await sync_to_async(TG.photo_asked)(message.from_user.id)


async def photo_answer(message: types.Message):
    """Человек из команды прислал фото по нашей просьбе: ставим в профиль, основатель решает, выйдет ли оно на сайт."""
    from django.conf import settings
    from app_telegram import team_groups as TG
    from app_telegram.models import TGUser
    user = await sync_to_async(lambda: TGUser.objects.filter(tg_id=message.from_user.id).first())()
    lang = await lang_of(message.from_user.id) or "uz"
    if not user:
        return
    name = f"users_photos/user_{user.tg_id}_{int(message.date.timestamp())}.jpg"
    dest = Path(settings.MEDIA_ROOT) / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    await message.photo[-1].download(destination_file=str(dest))
    user.photo = name
    await sync_to_async(user.save)(update_fields=["photo"])
    await sync_to_async(TG.photo_answered)(user.tg_id)
    await message.answer(t("team_ph_thanks", lang))
    await TS.check_photos(message.bot, [user.tg_id])
    for boss in await _founders():
        await _card(message.bot, boss, user, "", await lang_of(boss) or "uz")


# ─────────── добавить в команду вручную: человек без аккаунта в боте ───────────

def _manual_list_kb(people, lang):
    kb = InlineKeyboardMarkup(row_width=1)
    for m in people:
        kb.add(Btn(f"🗑 {m.fullname} · {t(f'team_{m.section}', lang)}", callback_data=f"tgx:del:{m.mid}"))
    return kb


async def manual_start(message: types.Message):
    """/jamoa_qosh — основатель присылает фото с именем в подписи, потом выбирает раздел."""
    from app_telegram import team_groups as TG
    from tgbot.services.lang import _aclient
    if not await _founder(message.from_user.id):
        return
    lang = await lang_of(message.from_user.id) or "uz"
    await _aclient().set(f"team:adding:{message.from_user.id}", "1", ex=1800)
    people = await sync_to_async(TG.manual)()
    await message.answer(t("team_man_how", lang), reply_markup=_manual_list_kb(people, lang) if people else None)


async def _adding(message: types.Message) -> bool:
    from tgbot.services.lang import _aclient
    return bool(await _aclient().get(f"team:adding:{message.from_user.id}"))


async def manual_photo(message: types.Message):
    from tgbot.services.lang import _aclient
    lang = await lang_of(message.from_user.id) or "uz"
    name = (message.caption or "").strip()
    if len(name) < 3:
        await message.answer(t("team_man_need_name", lang))
        return
    buf = BytesIO()
    await message.photo[-1].download(destination_file=buf)
    import base64, json
    await _aclient().set(f"team:adding:{message.from_user.id}",
                         json.dumps({"name": name, "img": base64.b64encode(buf.getvalue()).decode()}), ex=1800)
    from app_telegram.team_groups import SECTIONS
    kb = InlineKeyboardMarkup(row_width=1)
    for sec in SECTIONS:
        kb.add(Btn(t(f"team_{sec}", lang), callback_data=f"tgx:sec:{sec}"))
    await message.answer(t("team_man_which", lang, name=escape(name)), reply_markup=kb)


async def manual_callback(call: types.CallbackQuery):
    import base64, json
    from django.core.cache import cache
    from app_telegram import team_groups as TG
    from tgbot.services.lang import _aclient
    lang = await lang_of(call.from_user.id) or "uz"
    if not await _founder(call.from_user.id):
        await call.answer(t("proof_m_denied", lang), show_alert=True)
        return
    _, act, arg = call.data.split(":")
    if act == "del":
        await sync_to_async(TG.remove_manual)(int(arg))
        await sync_to_async(cache.delete)("team:groups")
        await call.answer(t("team_man_removed", lang))
        try:
            await call.message.edit_reply_markup(_manual_list_kb(await sync_to_async(TG.manual)(), lang))
        except exceptions.TelegramAPIError:
            pass
        return
    raw = await _aclient().get(f"team:adding:{call.from_user.id}")
    try:
        d = json.loads(raw)
    except (TypeError, ValueError):
        await call.answer(t("team_man_expired", lang), show_alert=True)
        return
    await sync_to_async(TG.add_manual)(d["name"], arg, base64.b64decode(d["img"]))
    await sync_to_async(cache.delete)("team:groups")
    await _aclient().set(f"team:adding:{call.from_user.id}", "1", ex=1800)      # можно сразу следующего
    await call.answer()
    try:
        await call.message.edit_text(t("team_man_added", lang, name=escape(d["name"]), section=t(f"team_{arg}", lang)))
    except exceptions.TelegramAPIError:
        pass


async def reask_media_once(bot):
    """Разово после обновления (23.12.2026): про группы Media Team основатель получил старый вопрос без кнопки
    «Смешанная». Спрашиваем заново — только если бот в группе, а группа ещё не подключена."""
    from app_telegram import team_groups as TG
    from tgbot.services.lang import _aclient
    if not await _aclient().set("team:reask:media:20261223", 1, nx=True):
        return
    linked = await sync_to_async(TG.groups)()
    for chat_id in (-1003908251719, -1003153649566):
        if chat_id in linked or not await TS.is_inside(bot, chat_id):
            continue
        try:
            title = escape((await bot.get_chat(chat_id)).title or "—")
        except exceptions.TelegramAPIError:
            continue
        for tg in await _founders():
            lang = await lang_of(tg) or "uz"
            await _say(bot, tg, t("team_ask", lang, title=title), _section_kb(chat_id, lang))


def register_team_groups(dp: Dispatcher):
    """До register_group_chat: тот забирает все сообщения групп."""
    dp.register_my_chat_member_handler(bot_moved)
    dp.register_chat_member_handler(person_moved)
    dp.register_message_handler(people_service, content_types=[types.ContentType.NEW_CHAT_MEMBERS, types.ContentType.LEFT_CHAT_MEMBER],
                                chat_type=[types.ChatType.GROUP, types.ChatType.SUPERGROUP], state="*")
    dp.register_message_handler(group_migrated, content_types=[types.ContentType.MIGRATE_TO_CHAT_ID], state="*")
    dp.register_message_handler(status, commands=["jamoa", "team"], chat_type=types.ChatType.PRIVATE, state="*")
    dp.register_callback_query_handler(pick_section, lambda c: c.data.startswith("tgl:"), state="*")
    dp.register_callback_query_handler(refresh, text="tgs", state="*")
    dp.register_callback_query_handler(change, lambda c: c.data.startswith("tgc:"), state="*")
    dp.register_callback_query_handler(review, text="tgr", state="*")
    dp.register_callback_query_handler(decide, lambda c: c.data.startswith("tgf:"), state="*")
    dp.register_callback_query_handler(roles_callback, text="tgm", state="*")
    dp.register_message_handler(manual_start, commands=["jamoa_qosh"], chat_type=types.ChatType.PRIVATE, state="*")
    dp.register_message_handler(manual_photo, _adding, chat_type=types.ChatType.PRIVATE, content_types=types.ContentTypes.PHOTO, state="*")
    dp.register_callback_query_handler(manual_callback, lambda c: c.data.startswith("tgx:"), state="*")
    dp.register_message_handler(photo_ask_preview, commands=["rasm_sorash"], chat_type=types.ChatType.PRIVATE, state="*")
    dp.register_callback_query_handler(photo_ask_decide, lambda c: c.data.startswith("tph:"), state="*")
    dp.register_message_handler(photo_answer, _asked_for_photo, chat_type=types.ChatType.PRIVATE, content_types=types.ContentTypes.PHOTO, state="*")
    dp.register_callback_query_handler(set_role, lambda c: c.data.startswith("tgp:"), state="*")

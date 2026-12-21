"""👥 Кто состоит в группах команды и какое у него фото. Данные — app_telegram/team_groups.py."""
import asyncio
import hashlib
import logging
from io import BytesIO
from pathlib import Path

from aiogram.utils import exceptions
from asgiref.sync import sync_to_async
from django.conf import settings
from django.utils import timezone

log = logging.getLogger(__name__)
IN = ("creator", "administrator", "member")
PAUSE = 0.05                 # ~20 запросов в секунду: лимит Telegram — 30
NIGHT = 4                    # полная сверка групп — в 4 утра
_locks: dict = {}
_global = asyncio.Semaphore(2)


def inside(m) -> bool:
    if m.status == "restricted":
        return bool(getattr(m, "is_member", True))
    return m.status in IN


async def member_status(bot, chat_id: int, tg_id: int) -> bool | None:
    """True / False — в группе или нет; None — узнать не удалось (тогда ничего не меняем)."""
    for _ in range(3):
        try:
            return inside(await bot.get_chat_member(chat_id, tg_id))
        except exceptions.RetryAfter as e:
            await asyncio.sleep(e.timeout + 1)
        except exceptions.BadRequest as e:
            text = str(e).lower()
            return False if "user not found" in text or "participant_id_invalid" in text or "member not found" in text else None
        except Exception as e:
            log.warning("getChatMember %s/%s: %s", chat_id, tg_id, e)
            return None
    return None


async def is_inside(bot, chat_id: int) -> bool:
    """Бот в группе (админ не обязателен: getChatMember работает и у обычного участника)."""
    try:
        me = await bot.get_me()
        return inside(await bot.get_chat_member(chat_id, me.id))
    except Exception as e:
        log.warning("bot status in %s: %s", chat_id, e)
        return False


@sync_to_async
def _registered(chat_id: int | None = None) -> list:
    """Кого проверять, самых вероятных первыми: кто уже был в этой группе, команда (не волонтёры), потом новые регистрации.
    Так люди появляются на сайте за секунды, а не после полного прохода по тысячам пользователей."""
    from django.db.models import Case, IntegerField, Value, When
    from app_telegram import team_groups as TG
    from app_telegram.models import TGUser
    known = TG.members(chat_id) if chat_id else set()
    qs = (TGUser.objects.filter(tg_id__isnull=False)
          .annotate(k=Case(When(tg_id__in=list(known), then=Value(0)), When(role=TGUser.Role.VOLUNTEER, then=Value(2)),
                           default=Value(1), output_field=IntegerField()))
          .order_by("k", "-id"))
    return list(qs.values_list("tg_id", flat=True))


async def _telegram_photo(bot, tg_id: int) -> str:
    """Хорошее фото из профиля Telegram (смотрим три последних) → путь в MEDIA_ROOT или ""."""
    from app_telegram import faces
    try:
        photos = (await bot.get_user_profile_photos(tg_id, limit=3)).photos
    except Exception:
        return ""                 # профиль закрыт
    for sizes in photos:
        buf = BytesIO()
        try:
            await bot.download_file_by_id(sizes[-1].file_id, destination=buf)
        except Exception:
            continue
        if await asyncio.to_thread(faces.check, buf.getvalue()) == "ok":
            rel = f"team_groups/{tg_id}_{hashlib.md5(buf.getvalue()).hexdigest()[:8]}.jpg"
            path = Path(settings.MEDIA_ROOT) / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(buf.getvalue())
            return rel
    return ""


async def check_photos(bot, tg_ids) -> int:
    """Проверить фото тех, у кого оно новое. Возвращает, скольких проверили."""
    from app_telegram import team_groups as TG
    from app_telegram.models import TGUser
    users = await sync_to_async(lambda: list(TGUser.objects.filter(tg_id__in=list(tg_ids))))()
    seen, n = await sync_to_async(TG.verdicts)(), 0
    for u in users:
        s, old = TG.sig(u), seen.get(u.tg_id)
        if old and old["sig"] == s and old["v"] != "no_cv":
            continue
        v = await asyncio.to_thread(TG.check_registration_photo, u)
        alt = "" if v in ("ok", "no_cv") else await _telegram_photo(bot, u.tg_id)
        await sync_to_async(TG.save_verdict)(u.tg_id, s, v, alt)
        n += 1
    return n


async def sync_group(bot, chat_id: int) -> dict | None:
    """Полная сверка группы. None — бота нет в группе, список не меняли."""
    from app_telegram import team_groups as TG
    async with _locks.setdefault(chat_id, asyncio.Lock()):
        if not await is_inside(bot, chat_id):
            return None
        try:
            humans = await bot.get_chat_member_count(chat_id) - 1          # минус сам бот
        except Exception:
            humans = None
        found = 0
        async with _global:                  # группы по очереди: вместе они упёрлись бы в лимит Telegram
            for tg in await _registered(chat_id):
                st = await member_status(bot, chat_id, tg)
                if st is not None:
                    await sync_to_async(TG.set_member)(chat_id, tg, st)
                if st:
                    found += 1
                    await check_photos(bot, [tg])          # сразу на сайт, не ждём конца проверки
                    if humans is not None and found >= humans:
                        break                              # все участники группы уже найдены
                await asyncio.sleep(PAUSE)
        if chat_id not in await sync_to_async(TG.groups)():
            await sync_to_async(TG.unlink)(chat_id)       # пока сверяли, группу отключили
            return None
        ids = await sync_to_async(TG.members)(chat_id)
        await check_photos(bot, ids)
        await sync_to_async(TG.mark_synced)(chat_id)
        try:
            total = max(await bot.get_chat_member_count(chat_id) - 1, len(ids))
        except Exception:
            total = len(ids)
        return {"total": total, "registered": len(ids)}


async def team_loop(bot):
    """Раз в полчаса — новые фото и новые регистрации, ночью — полная сверка групп."""
    from app_telegram import team_groups as TG
    await asyncio.sleep(90)
    last = None
    while True:
        try:
            now = timezone.localtime()
            if now.hour == NIGHT and last != now.date():
                last = now.date()
                for chat_id in await sync_to_async(TG.groups)():
                    await sync_group(bot, chat_id)
            else:
                await check_photos(bot, await sync_to_async(TG.all_members)())
        except Exception:
            log.exception("team loop")
        await asyncio.sleep(1800)

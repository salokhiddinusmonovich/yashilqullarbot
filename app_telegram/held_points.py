"""
🎁 Баллы, которые ждут регистрации: человек заработал их, когда его ещё не было в базе.

Зарегистрировался или привязал Telegram к аккаунту сайта — баллы сразу на балансе, бот пишет об этом.
Хранение — Redis db 6: points:held  hash  tg_id → сколько баллов ждёт.
"""
import logging

from django.db import transaction
from django.db.models import F

KEY = "points:held"


def _r():
    from tgbot.services.lang import _sclient
    return _sclient()


def claim(user) -> int:
    """Отдать человеку его баллы. Ровно один раз: hdel удаётся только одному из одновременных вызовов."""
    from .models import TGUser
    r = _r()
    points = int(r.hget(KEY, user.tg_id) or 0)
    if not points or not r.hdel(KEY, user.tg_id):
        return 0
    try:
        TGUser.objects.filter(id=user.id).update(balance=F("balance") + points)
    except Exception:
        r.hincrby(KEY, user.tg_id, points)         # база не ответила — баллы не теряем
        raise
    return points


def on_user_saved(sender, instance, created, update_fields=None, **kw):
    if not instance.tg_id or not (created or (update_fields and "tg_id" in update_fields)):
        return

    def run():
        from . import telegram
        from tgbot.i18n import t
        from tgbot.services.lang import lang_of_sync
        try:
            got = claim(instance)
            if got:
                telegram.send_in_background([(instance.tg_id, t("held_claimed", lang_of_sync(instance.tg_id), pts=got))])
        except Exception:
            logging.getLogger(__name__).exception("held points tg=%s", instance.tg_id)
    transaction.on_commit(run)


def move_old_once() -> int:
    """Разово: одобренные раньше баллы незарегистрированных → points:held. Убрать после первого запуска на сервере."""
    from .models import TGUser
    r, moved = _r(), 0
    for key in r.scan_iter("proof:guest:*"):
        tg = int(key.rsplit(":", 1)[1])
        for pid in r.zrange(key, 0, -1):
            rec = f"proof:{pid}"
            if r.hget(rec, "status") == "approved" and r.hsetnx(rec, "credited", 1):
                points = int(r.hget(rec, "points") or 0)
                r.hincrby(KEY, tg, points)
                moved += points
        user = TGUser.objects.filter(tg_id=tg).first()
        if user:
            claim(user)
    return moved

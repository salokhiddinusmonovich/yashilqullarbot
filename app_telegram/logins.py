"""🔑 Защита входа: сколько живёт ссылка «войти через Telegram» и сколько раз можно ошибиться в пароле."""
import hashlib
import logging
import secrets
from datetime import timedelta

from django.utils import timezone

log = logging.getLogger(__name__)

TOKEN_TTL = timedelta(minutes=15)
MAX_FAILS, FAIL_WINDOW = 10, 15 * 60


def fresh_tokens():
    from .models import LoginToken
    return LoginToken.objects.filter(created_at__gte=timezone.now() - TOKEN_TTL)


def link_token(uid: int) -> str:
    """Одноразовая ссылка «привязать Telegram» для вошедшего на сайт. Живёт столько же, сколько ссылка входа."""
    token = secrets.token_hex(16)
    _r().set(f"tglink:{token}", uid, ex=int(TOKEN_TTL.total_seconds()))
    return token


def link_uid(token: str, use: bool = False) -> int | None:
    v = _r().getdel(f"tglink:{token}") if use else _r().get(f"tglink:{token}")
    return int(v) if v else None


def _r():
    from tgbot.services.lang import _sclient
    return _sclient()


def _key(email: str) -> str:
    return "login_fail:" + hashlib.sha256((email or "").strip().lower().encode()).hexdigest()[:32]


# Счётчик общий для сайта и бота. Redis недоступен — вход не блокируем.
def blocked(email: str) -> bool:
    try:
        return int(_r().get(_key(email)) or 0) >= MAX_FAILS
    except Exception as e:
        log.warning("[login] счётчик недоступен: %s", e)
        return False


def failed(email: str):
    try:
        r, key = _r(), _key(email)
        if r.incr(key) == 1:
            r.expire(key, FAIL_WINDOW)
    except Exception as e:
        log.warning("[login] счётчик недоступен: %s", e)


def succeeded(email: str):
    try:
        _r().delete(_key(email))
    except Exception as e:
        log.warning("[login] счётчик недоступен: %s", e)

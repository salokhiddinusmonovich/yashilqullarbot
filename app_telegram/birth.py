"""
🎂 Дата рождения волонтёра: разбор ввода, проверка, возраст на сегодня.

Возраст не хранится, а считается от даты — иначе через год он врёт. У тех, кто зарегистрировался раньше,
даты нет: для них остаётся возраст, который они указали сами (TGUser.age), см. TGUser.current_age.
Много волонтёров младше 18 — дату показываем только самому человеку и в админке, в публичные ответы API не добавлять.
"""
import re
from datetime import date

from django.utils import timezone

MIN_AGE, MAX_AGE = 5, 120

_DAY_FIRST = re.compile(r"(\d{1,2})[\s./,-]+(\d{1,2})[\s./,-]+(\d{4})(?:\s*(?:г|й|y)\.?)?", re.I)
_ISO = re.compile(r"(\d{4})[./-](\d{1,2})[./-](\d{1,2})")
_SOLID = re.compile(r"(\d{2})(\d{2})(\d{4})")


def age_on(born: date, today: date | None = None) -> int:
    today = today or timezone.localdate()
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def is_valid(born: date) -> bool:
    return MIN_AGE <= age_on(born) <= MAX_AGE


def parse(text: str | None) -> date | None:
    """«15.03.2008», «15/3/2008», «15 03 2008», «15032008», «2008-03-15» → дата; непонятно или не бывает → None."""
    s = (text or "").strip()
    if m := _ISO.fullmatch(s):
        y, mo, d = m.groups()
    elif m := _DAY_FIRST.fullmatch(s) or _SOLID.fullmatch(s):
        d, mo, y = m.groups()
    else:
        return None
    try:
        born = date(int(y), int(mo), int(d))
    except ValueError:
        return None
    return born if is_valid(born) else None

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

_NUMERIC = re.compile(r"(?<!\d)(\d{1,2})[\s./,-]+(\d{1,2})[\s./,-]+(\d{4}|\d{2})(?!\d)")
_ISO = re.compile(r"(?<!\d)(\d{4})[\s./-]+(\d{1,2})[\s./-]+(\d{1,2})(?!\d)")
_SOLID = re.compile(r"(\d{2})(\d{2})(\d{4})")
_NO_YEAR = re.compile(r"\d{1,2}[./-]\d{1,2}")
# узбекский (латиница и кириллица), русский, английский
_MONTHS = [re.compile(p) for p in (
    r"yanvar\w{0,4}|январ\w{0,4}|january|jan|янв", r"fevral\w{0,4}|феврал\w{0,4}|february|feb|фев",
    r"mart\w{0,4}|март\w{0,4}|march|mar|мар", r"aprel\w{0,4}|апрел\w{0,4}|april|apr|апр",
    r"may(?:da|ning|i)?|ма[йя]|майда", r"iyun\w{0,4}|июн\w{0,4}|june|jun", r"iyul\w{0,4}|июл\w{0,4}|july|jul",
    r"avgust\w{0,4}|август\w{0,4}|august|aug|авг", r"senty?abr\w{0,4}|сентябр\w{0,4}|september|sept?|сент?",
    r"okty?abr\w{0,4}|октябр\w{0,4}|october|oct|окт", r"noyabr\w{0,4}|ноябр\w{0,4}|november|nov|ноя",
    r"dekabr\w{0,4}|декабр\w{0,4}|december|dec|дек")]
MAX_TEXT = 80                    # длиннее — это уже рассказ, а не дата


def age_on(born: date, today: date | None = None) -> int:
    today = today or timezone.localdate()
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def is_valid(born: date) -> bool:
    return MIN_AGE <= age_on(born) <= MAX_AGE


def _month(s: str) -> int | None:
    for word in re.findall(r"[^\W\d_]+", s):
        for i, pattern in enumerate(_MONTHS, 1):
            if pattern.fullmatch(word):
                return i
    return None


def _year(y: str) -> int:
    """«08» → 2008, «95» → 1995."""
    if len(y) == 4:
        return int(y)
    now = timezone.localdate().year
    return 2000 + int(y) if 2000 + int(y) <= now else 1900 + int(y)


def _parts(s: str):
    if m := _SOLID.fullmatch(s):
        d, mo, y = m.groups()
        return int(d), int(mo), int(y)
    if m := _ISO.search(s):
        y, mo, d = m.groups()
        return int(d), int(mo), int(y)
    if m := _NUMERIC.search(s):
        d, mo, y = m.groups()
        return int(d), int(mo), _year(y)
    if mo := _month(s):
        nums = re.findall(r"\d+", s)
        if len(nums) != 2 or any(len(n) > 4 or len(n) == 3 for n in nums):
            return None
        y, d = nums if len(nums[0]) == 4 else reversed(nums)      # «2008-yil 15-mart» или «15 mart 2008»
        return (int(d), mo, _year(y)) if len(d) <= 2 else None
    return None


def parse(text: str | None) -> date | None:
    """
    «15.03.2008», «15/3/08», «15032008», «2008-03-15», «15 mart 2008», «2008-yil 15-mart», «15 марта 2008 года»
    → дата; непонятно, без года или не бывает → None.
    """
    s = (text or "").strip().lower()
    if not s or len(s) > MAX_TEXT or not (parts := _parts(s)):
        return None
    d, mo, y = parts
    try:
        born = date(y, mo, d)
    except ValueError:
        return None
    return born if is_valid(born) else None


def looks_like(text: str | None) -> bool:
    """Человек, похоже, пишет дату рождения — пусть и с ошибкой или без года («15 mart», «31.02.2008»)."""
    s = (text or "").strip().lower()
    if not s or len(s) > MAX_TEXT or s.startswith("/"):
        return False
    return bool(_parts(s) or _NO_YEAR.fullmatch(s) or (_month(s) and re.search(r"\d", s)))

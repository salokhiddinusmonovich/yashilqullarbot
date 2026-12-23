"""Проверка ответов анкеты: одни правила для бота, Mini App и сайта."""
import re

_WORD = re.compile(r"[^\W\d_]+(?:['ʻʼ’‘`´-][^\W\d_]*)*\.?")


def clean_name(text: str | None) -> str | None:
    """«  aziza   karimova » → «Aziza Karimova». Нужны имя и фамилия буквами, иначе None."""
    words = (text or "").split()
    if not 2 <= len(words) <= 5 or not all(_WORD.fullmatch(w) for w in words):
        return None
    if sum(len(w.strip(".")) >= 2 for w in words) < 2:
        return None
    # регистр правим, только если человек писал целиком строчными или целиком заглавными
    if "".join(words).islower() or "".join(words).isupper():
        words = [w if w.lower() in ("qizi", "kizi", "o'g'li", "oʻgʻli", "ogli") else w[:1].upper() + w[1:].lower() for w in words]
    name = " ".join(words)
    return name if len(name) <= 100 else None


def clean_phone(text: str | None) -> str | None:
    """«90 123-45-67», «+998 (90) 123 45 67» → «+998901234567»; непохоже на телефон → None."""
    s = re.sub(r"[\s\-().]", "", text or "")
    if re.fullmatch(r"\d{9}", s):
        s = "998" + s
    return "+" + s.lstrip("+") if re.fullmatch(r"\+?\d{10,15}", s) else None

"""
👥 Разделы «Команда» на сайте собираются из групп Telegram: Brand Face, координаторы, мобилографы.

Основатель добавляет бота админом в группу и выбирает раздел (tgbot/handlers/team_groups.py). Дальше само:
вступил в группу → появился на сайте, вышел → пропал. Показываем только тех, кто зарегистрирован в боте
и у кого есть хорошее фото (app_telegram/faces.py). Основатель может показать или скрыть человека руками.

Боту нельзя получить список участников группы, поэтому проверяем по одному наших зарегистрированных
(getChatMember), а новые входы и выходы Telegram присылает сам (chat_member, нужны права админа).

Хранение — Redis db 6 (схему БД не трогаем):
  team:groups       hash  chat_id → {"title", "section", "synced"}
  team:g:<chat_id>  set   tg_id участников
  team:photo        hash  tg_id → {"sig", "v", "alt"}   v — вердикт faces.check, alt — фото из профиля Telegram
  team:force        hash  tg_id → "hide" | "show:<sig>"  решение основателя; «show» действует только для этого фото
"""
import json
import time
from pathlib import Path

from django.conf import settings

SECTIONS = ("brand_face", "coordinator", "mobilograph")


def _r():
    from tgbot.services.lang import _sclient
    return _sclient()


# ─────────── группы ───────────

def groups() -> dict:
    return {int(k): json.loads(v) for k, v in _r().hgetall("team:groups").items()}


def link(chat_id: int, title: str, section: str):
    if section not in SECTIONS:
        raise ValueError(section)
    _r().hset("team:groups", str(chat_id), json.dumps({"title": title, "section": section, "synced": 0}, ensure_ascii=False))


def unlink(chat_id: int) -> dict | None:
    g = groups().get(chat_id)
    r = _r()
    r.hdel("team:groups", str(chat_id))
    r.delete(f"team:g:{chat_id}")
    return g


def migrate(old: int, new: int):
    """Группа стала супергруппой — у неё новый id."""
    g = groups().get(old)
    if not g:
        return
    r = _r()
    r.hset("team:groups", str(new), json.dumps(g, ensure_ascii=False))
    ids = r.smembers(f"team:g:{old}")
    if ids:
        r.sadd(f"team:g:{new}", *ids)
    unlink(old)


def mark_synced(chat_id: int):
    g = groups().get(chat_id)
    if g:
        g["synced"] = int(time.time())
        _r().hset("team:groups", str(chat_id), json.dumps(g, ensure_ascii=False))


def set_member(chat_id: int, tg_id: int, inside: bool):
    (_r().sadd if inside else _r().srem)(f"team:g:{chat_id}", tg_id)


def members(chat_id: int) -> set:
    return {int(x) for x in _r().smembers(f"team:g:{chat_id}")}


def all_members() -> set:
    return set().union(*(members(c) for c in groups())) if groups() else set()


# ─────────── фото ───────────

def sig(user) -> str:
    """Отпечаток файла фото: человек сменил фото — старый вердикт больше не действует."""
    if not user.photo:
        return ""
    try:
        st = Path(user.photo.path).stat()
    except (OSError, ValueError):
        return ""
    return f"{user.photo.name}:{st.st_size}:{int(st.st_mtime)}"


def verdicts() -> dict:
    return {int(k): json.loads(v) for k, v in _r().hgetall("team:photo").items()}


def save_verdict(tg_id: int, s: str, v: str, alt: str = ""):
    _r().hset("team:photo", str(tg_id), json.dumps({"sig": s, "v": v, "alt": alt}))


def forced() -> dict:
    return {int(k): v for k, v in _r().hgetall("team:force").items()}


def force(user, show: bool):
    _r().hset("team:force", str(user.tg_id), f"show:{sig(user)}" if show else "hide")


def check_registration_photo(user) -> str:
    """Проверить фото из анкеты бота: "ok" или причина."""
    from . import faces
    if not sig(user):
        return "none"
    return faces.check(Path(user.photo.path).read_bytes())


def shown_photo(user, verdict: dict | None, decision: str | None) -> str | None:
    """Путь к фото в MEDIA_ROOT, с которым человека можно показать на сайте, или None — не показываем."""
    if decision == "hide":
        return None
    s = sig(user)
    if s and decision == f"show:{s}":
        return user.photo.name
    if not verdict or verdict["sig"] != s:
        return None                           # фото новое, ещё не проверено
    if verdict["v"] == "ok":
        return user.photo.name
    alt = verdict.get("alt")
    return alt if alt and (Path(settings.MEDIA_ROOT) / alt).exists() else None


# ─────────── сайт ───────────

def _users(ids):
    from .models import TGUser
    return list(TGUser.objects.filter(tg_id__in=ids).exclude(role=TGUser.Role.FOUNDER)
                .only("id", "tg_id", "fullname", "photo", "region", "username", "balance", "role"))


SERVICE_NAMES = {"admin", "administrator", "админ", "администратор", "yashil qo'llar", "yashil qollar"}


def is_service(u) -> bool:
    """Служебные аккаунты (админка, боты, аккаунт проекта) — не люди, на сайте их не показываем."""
    name = " ".join((u.fullname or "").replace("ʻ", "'").replace("’", "'").lower().split())
    user = (u.username or "").lstrip("@").lower()
    return name in SERVICE_NAMES or "admin" in user or user.endswith("bot") or name.startswith("yashil qo'llar")


def _name_key(name: str) -> frozenset:
    """«Qahramonova Nozanin» и «Nozanin  Qahramonova» — один человек: сравниваем набор слов без регистра и апострофов."""
    return frozenset(w.lower().replace("’", "'").replace("ʻ", "'") for w in (name or "").split())


# Скрыты с сайта по решению основателя (22.12.2026), хотя пока состоят в группах. Аккаунты, баллы и группы не трогаем.
# Вернуть человека — удалить его id отсюда.
HIDDEN = {
    7253901433,   # Akmalova Zilola
    6194133698,   # Elyoraxon Zokirjonova
    6938195486,   # Nurmatova Madinabonu
    6368105590,   # Bexruz Egamberdiyev
    6932894829,   # Sardorbek Nurillayev
}

# Карточки основателей и оргкоманды (TeamMemberYashilQullar.id), убранные с сайта по его же решению. Записи в админке целы,
# а _on_top() их по-прежнему видит, поэтому человек не вернётся на сайт и через группы. Вернуть — удалить id отсюда.
HIDDEN_CARDS = {
    24,           # Ergashev Imronbek (23.12.2026)
}


def _on_top() -> set:
    """Кто уже стоит выше, среди основателей и организационной команды: второй раз не показываем.
    Узнаём по Telegram-нику, а у кого ника в карточке нет — по имени и фамилии."""
    from .models import TeamMemberYashilQullar
    out = set()
    for nick, name in TeamMemberYashilQullar.objects.values_list("telegram_username", "fullname"):
        if nick and nick.strip():
            out.add(nick.strip().rstrip("/").split("/")[-1].lstrip("@").lower())
        if len(_name_key(name)) >= 2:
            out.add(_name_key(name))
    return out


def _is_on_top(u, top: set) -> bool:
    return bool(u.username and u.username.lstrip("@").lower() in top) or (len(_name_key(u.fullname)) >= 2 and _name_key(u.fullname) in top)


def tidy(name: str) -> str:
    """«AZIZA  karimova» → «Aziza Karimova»: на сайте имена выглядят одинаково аккуратно."""
    words = (name or "").split()
    return " ".join(w[:1].upper() + w[1:].lower() if w.isupper() or w.islower() else w for w in words)


def sections() -> list:
    """[(раздел, [(TGUser, путь к фото), …]), …] — все три раздела, даже пустые."""
    gs, ver, dec, top = groups(), verdicts(), forced(), _on_top()
    out, seen = [], set()
    for key in SECTIONS:                      # человек из нескольких групп показывается один раз, в первом разделе
        ids = set().union(*[members(c) for c, g in gs.items() if g["section"] == key]) - seen
        people = []
        for u in _users(ids):
            if _is_on_top(u, top) or is_service(u) or u.tg_id in HIDDEN:
                continue
            photo = shown_photo(u, ver.get(u.tg_id), dec.get(u.tg_id))
            if photo:
                people.append((u, photo))
                seen.add(u.tg_id)
        people.sort(key=lambda p: (-p[0].balance, p[0].fullname.lower()))
        out.append((key, people))
    return out


def waiting() -> list:
    """Участники групп, которых не показываем из-за фото и по которым основатель ещё не решил: [(TGUser, причина)]."""
    ver, dec, top = verdicts(), forced(), _on_top()
    out = []
    for u in _users(all_members()):
        v = ver.get(u.tg_id)
        if _is_on_top(u, top) or is_service(u) or u.tg_id in HIDDEN or not v or dec.get(u.tg_id) == "hide":
            continue
        if not shown_photo(u, v, dec.get(u.tg_id)) and v["sig"] == sig(u):
            out.append((u, v["v"]))
    return sorted(out, key=lambda x: x[0].fullname.lower())

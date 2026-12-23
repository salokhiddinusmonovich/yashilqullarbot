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

SECTIONS = ("brand_face", "coordinator", "mobilograph")   # порядок = старшинство: кто в нескольких, показан в первом
MIXED = "mixed"           # смешанная группа: раздел у каждого свой, основатель назначает в боте (team:role)


def _r():
    from tgbot.services.lang import _sclient
    return _sclient()


# ─────────── группы ───────────

def groups() -> dict:
    return {int(k): json.loads(v) for k, v in _r().hgetall("team:groups").items()}


def link(chat_id: int, title: str, section: str):
    if section not in SECTIONS + (MIXED,):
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


def _shown_by_robot(user, verdict) -> str | None:
    """Как было до 23.12.2026: фото выходило на сайт само, если проверка лица прошла."""
    s = sig(user)
    if not verdict or verdict["sig"] != s:
        return None
    if verdict["v"] == "ok":
        return user.photo.name
    alt = verdict.get("alt")
    return alt if alt and (Path(settings.MEDIA_ROOT) / alt).exists() else None


def approve_current_once():
    """Разово: тех, кто уже на сайте, считаем одобренными — дальше новое фото выходит только после основателя."""
    r = _r()
    if not r.set("team:approve:20261223", 1, nx=True):
        return 0
    ver, dec, n = verdicts(), forced(), 0
    for u in _users(all_members() | set(roles())):
        if dec.get(u.tg_id):
            continue
        p = _shown_by_robot(u, ver.get(u.tg_id))
        if p:
            r.hset("team:force", str(u.tg_id), f"show:{sig(u)}" if p == u.photo.name else f"alt:{p}")
            n += 1
    return n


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
    if decision and decision.startswith("alt:"):      # одобрено фото из Telegram
        alt = decision[4:]
        return alt if (Path(settings.MEDIA_ROOT) / alt).exists() else None
    return None                               # новое фото — только после того, как основатель его увидел (с 23.12.2026)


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


# ─────────── роль человека (для смешанных групп и для исправления вручную) ───────────

def roles() -> dict:
    """{tg_id: brand_face | coordinator | mobilograph | hide} — что основатель назначил человеку. Сильнее раздела группы."""
    return {int(k): v for k, v in _r().hgetall("team:role").items()}


def set_role(tg_id: int, role: str | None):
    if role in SECTIONS or role == "hide":
        _r().hset("team:role", str(tg_id), role)
    else:
        _r().hdel("team:role", str(tg_id))


def guess(user) -> str | None:
    """Подсказка, какую роль поставить: по роли в базе. Не применяется сама — только подсвечивает кнопку."""
    from .models import TGUser
    R = TGUser.Role
    if user.role in (R.COORDINATOR, R.MAIN_COORDINATOR, R.HEAD_COORDINATOR):
        return "coordinator"
    if user.role == R.MOBILOGRAPH:
        return "mobilograph"
    return None


def placement() -> dict:
    """{tg_id: раздел} — где человек стоит на сайте. Назначенная роль важнее всего; иначе раздел обычной группы
    (из нескольких — старший); кто только в смешанных группах и без роли — нигде, ждёт решения основателя."""
    gs, rl = groups(), roles()
    out = {}
    for c, g in gs.items():
        for tg in members(c):
            if rl.get(tg) == "hide":
                continue
            sec = rl.get(tg) if rl.get(tg) in SECTIONS else (g["section"] if g["section"] in SECTIONS else None)
            if sec and (tg not in out or SECTIONS.index(sec) < SECTIONS.index(out[tg])):
                out[tg] = sec
    for tg, sec in rl.items():           # добавлен вручную (/jamoa @username → раздел), даже если бот не видит его в группах
        if sec in SECTIONS and tg not in out:
            out[tg] = sec
    return out


def needs_role(chat_id: int | None = None) -> list:
    """Люди из смешанных групп без назначенной роли: [(TGUser, подсказка)]. chat_id — только эта группа."""
    gs, rl, top = groups(), roles(), _on_top()
    ids = set().union(*[members(c) for c, g in gs.items() if g["section"] == MIXED and (chat_id is None or c == chat_id)])
    ids -= set(rl)
    return [(u, guess(u)) for u in _users(ids) if not (_is_on_top(u, top) or is_service(u) or u.tg_id in HIDDEN)]


def sections() -> list:
    """[(раздел, [(TGUser, путь к фото), …]), …] — все три раздела, даже пустые."""
    ver, dec, top = verdicts(), forced(), _on_top()
    where = placement()
    out = []
    for key in SECTIONS:                      # человек из нескольких групп показывается один раз (см. placement)
        ids = {tg for tg, sec in where.items() if sec == key}
        people = []
        for u in _users(ids):
            if _is_on_top(u, top) or is_service(u) or u.tg_id in HIDDEN:
                continue
            photo = shown_photo(u, ver.get(u.tg_id), dec.get(u.tg_id))
            if photo:
                people.append((u, photo))
        people.sort(key=lambda p: (-p[0].balance, p[0].fullname.lower()))
        people += [(m, m.photo) for m in manual() if m.section == key]
        out.append((key, people))
    return out


# ─────────── добавленные вручную (без аккаунта в боте) ───────────
# Фото и имя прислал сам основатель — значит, уже одобрено.

def manual() -> list:
    from types import SimpleNamespace
    out = []
    for k, v in sorted(_r().hgetall("team:manual").items(), key=lambda kv: int(kv[0])):
        d = json.loads(v)
        if (Path(settings.MEDIA_ROOT) / d["photo"]).exists():
            out.append(SimpleNamespace(id=-int(k), mid=int(k), fullname=d["name"], region=d.get("region", ""),
                                       photo=d["photo"], section=d["section"], balance=0))
    return out


def add_manual(name: str, section: str, photo_bytes: bytes, region: str = "") -> int:
    if section not in SECTIONS:
        raise ValueError(section)
    r = _r()
    mid = int(r.incr("team:manual:seq"))
    rel = f"team_manual/{mid}.jpg"
    dest = Path(settings.MEDIA_ROOT) / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(photo_bytes)
    r.hset("team:manual", str(mid), json.dumps({"name": name.strip()[:80], "section": section, "region": region, "photo": rel}, ensure_ascii=False))
    return mid


def remove_manual(mid: int) -> bool:
    return bool(_r().hdel("team:manual", str(mid)))


def waiting() -> list:
    """Участники групп, которых не показываем из-за фото и по которым основатель ещё не решил: [(TGUser, причина)]."""
    ver, dec, top = verdicts(), forced(), _on_top()
    out = []
    where = placement()
    for u in _users(all_members()):
        if u.tg_id not in where:              # скрыт ролью или ждёт роли — фото пока не важно
            continue
        v = ver.get(u.tg_id)
        if _is_on_top(u, top) or is_service(u) or u.tg_id in HIDDEN or not v or dec.get(u.tg_id) == "hide":
            continue
        if not shown_photo(u, v, dec.get(u.tg_id)) and v["sig"] == sig(u):
            out.append((u, "" if v["v"] == "ok" else v["v"]))
    return sorted(out, key=lambda x: x[0].fullname.lower())


# ─────────── просьба прислать фото для сайта ───────────

def photo_targets() -> list:
    """Кого просить о новом фото: человек в команде (не скрыт ролью и не скрыт основателем навсегда),
    но на сайте его нет, потому что фото нет или оно не одобрено. [TGUser]"""
    ver, dec, top, rl = verdicts(), forced(), _on_top(), roles()
    out, where = [], placement()
    for u in _users(all_members() | set(rl)):
        if rl.get(u.tg_id) == "hide" or dec.get(u.tg_id) == "hide" or _is_on_top(u, top) or is_service(u) or u.tg_id in HIDDEN:
            continue                          # кого основатель убрал сам — не беспокоим
        if u.tg_id not in where:              # раздел ещё не выбран — фото тут ни при чём, просить не за что
            continue
        if shown_photo(u, ver.get(u.tg_id), dec.get(u.tg_id)):
            continue
        out.append(u)
    return sorted(out, key=lambda u: (u.fullname or "").lower())


def needs_role_ids() -> set:
    return {u.tg_id for u, _ in needs_role()}


def mark_photo_asked(ids):
    if ids:
        _r().sadd("team:photo_ask", *[str(i) for i in ids])


def photo_asked(tg_id: int) -> bool:
    return bool(_r().sismember("team:photo_ask", str(tg_id)))


def photo_answered(tg_id: int):
    _r().srem("team:photo_ask", str(tg_id))

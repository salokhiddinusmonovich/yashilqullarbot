"""
📸 Skrinshot → ball — волонтёр рассказал о проекте, прислал скриншот, основатель одобрил → баллы. ТЕСТОВЫЙ РЕЖИМ.

Поток: любая картинка, присланная боту в личку вне других анкет (tgbot/handlers/proofs.py), или выбранная в Mini App.
Никаких кнопок и видов. Карточка ✅ / ❌ приходит основателям (роль Founder) и тем, кто в PROOF_MODERATORS; обычные админы не решают,
в Django-админке список только для просмотра. Одобрил — баллы сразу в общий баланс (TGUser.balance), автору сообщение.

.env: PROOFS=0 — выключить всё (бот и Mini App), PROOF_POINTS=5 — баллы за скриншот, PROOF_PER_DAY=3 — лимит в день,
PROOF_MODERATORS=username1,username2 — кто ещё, кроме основателей, может одобрять.
Тот же файл второй раз не принимаем, похожий на уже присланный — отмечаем «⚠️».

Хранение — Redis db 6, как у spots.py (схему БД не трогаем):
  proof:seq               счётчик id
  proof:<id>              hash  tg, uid, name, points, note, photo, dhash, status, created, handled_by, decided_at
  proof:all               zset  id → время
  proof:user:<uid>        zset  id → время (мои скриншоты)
  proof:guest:<tg>        zset  id → время (прислал человек без регистрации: uid=0, баллы ждут регистрации)
  proof:sha               hash  sha256 файла → id
  proof:rl:<uid>:<дата>   сколько прислал сегодня
"""
import hashlib
import logging
import os
import time
import uuid
from html import escape
from io import BytesIO

from django.db import transaction
from django.db.models import F
from django.utils import timezone
from PIL import Image

from .spots import photo_url, save_jpeg  # noqa: F401 — фото храним так же

ON = os.environ.get("PROOFS", "1") != "0"
# 30 баллов за одобренный скриншот (решение основателя 23.12.2026). Старую переменную PROOF_POINTS из .env
# (на сервере там могло остаться 5) больше не читаем: цена задаётся только здесь.
POINTS = 30
STATUSES = ("new", "approved", "rejected")
PER_DAY = int(os.environ.get("PROOF_PER_DAY", "0"))   # 0 — без лимита (так с 22.12.2026)
# Кто получает скриншоты и одобряет их: только эти ники (с 22.12.2026 — без остальных основателей)
MODERATORS = {u.strip().lstrip("@").lower() for u in os.environ.get("PROOF_MODERATORS", "salo_kh,shahlo_zarifova").split(",") if u.strip()}
MAX_BYTES = 15 * 1024 * 1024
SIMILAR = 3           # сколько бит из 64 могут отличаться, чтобы считать картинки похожими


class Refused(Exception):
    """Скриншот не приняли: code = limit | dup | bad."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class Guest:
    """Автор скриншота, которого ещё нет в базе."""
    id = 0

    def __init__(self, tg_id: int, fullname: str, username: str = "", lang: str = "uz"):
        self.tg_id, self.fullname, self.username, self.lang = tg_id, fullname, username or "", lang


def _r():
    from tgbot.services.lang import _sclient
    return _sclient()


def _dhash(data: bytes) -> str:
    """Отпечаток картинки: переживает пережатие Telegram (sha256 — нет)."""
    with Image.open(BytesIO(data)) as im:
        px = list(im.convert("L").resize((9, 8)).getdata())
    bits = 0
    for y in range(8):
        for x in range(8):
            bits = bits << 1 | (px[y * 9 + x] > px[y * 9 + x + 1])
    return f"{bits:016x}"


def _decode(pid: int, h: dict) -> dict | None:
    if not h:
        return None
    p = {**h, "id": pid}
    for k in ("tg", "uid", "points", "created", "handled_by", "similar"):
        p[k] = int(p.get(k) or 0)
    if p.get("status") == "new":
        p["points"] = POINTS          # ещё не одобрен — по текущей цене (присланные до 23.12 по 5 тоже дадут 30)
    return p


def get(pid: int) -> dict | None:
    return _decode(pid, _r().hgetall(f"proof:{pid}"))


def _many(key: str, limit: int) -> list:
    r = _r()
    ids = [int(x) for x in r.zrevrange(key, 0, limit - 1)]
    pipe = r.pipeline()
    for pid in ids:
        pipe.hgetall(f"proof:{pid}")
    return [p for p in map(_decode, ids, pipe.execute()) if p]


def moderators_for() -> list:
    """Кто решает: только ники из PROOF_MODERATORS. Ни роль Founder, ни галочка is_admin сами по себе не дают права."""
    from django.db.models import Q
    from .models import TGUser
    who = Q(pk__in=[])
    for name in MODERATORS:
        who |= Q(username__iexact=name) | Q(username__iexact=f"@{name}")
    return list(TGUser.objects.filter(who, tg_id__isnull=False))


def can_moderate(user, p: dict | None = None) -> bool:
    """p — конкретный скриншот: свой собственный не одобряет никто (его одобряет второй модератор)."""
    if not user:
        return False
    return (user.username or "").lstrip("@").lower() in MODERATORS and not (p and p["uid"] == user.id)


def all_proofs(status: str | None = None) -> list:
    """Все скриншоты, новые первыми."""
    return [p for p in _many("proof:all", 0) if not status or p["status"] == status]


def of_user(uid: int, limit: int = 30) -> list:
    return _many(f"proof:user:{uid}", limit)


def _rl(uid: int) -> str:
    return f"proof:rl:{uid}:{timezone.localdate().isoformat()}"


def left_today(uid: int) -> int:
    if not PER_DAY:
        return 1                                   # без лимита: в Mini App кнопка всегда активна
    return max(0, PER_DAY - int(_r().get(_rl(uid)) or 0))


def create(user, data: bytes, note: str = "") -> dict:
    """Сохранить скриншот на проверку. Не подошёл — Refused(limit | dup | bad)."""
    if not data or len(data) > MAX_BYTES:
        raise Refused("bad")
    try:
        dh = _dhash(data)
    except Exception:
        raise Refused("bad")
    r = _r()
    # место в дневном лимите занимаем сразу (incr атомарный) — иначе две отправки разом обошли бы лимит
    guest = not user.id
    rl = _rl(user.id or f"g{user.tg_id}")
    n = r.incr(rl)
    r.expire(rl, 2 * 86400)
    if PER_DAY and n > PER_DAY:
        r.decr(rl)
        raise Refused("limit")
    sha = hashlib.sha256(data).hexdigest()
    pid = int(r.incr("proof:seq"))
    if not r.hsetnx("proof:sha", sha, pid):
        r.decr(rl)
        raise Refused("dup")
    try:
        photo = save_jpeg(data, f"proofs/{uuid.uuid4().hex}.jpg")
    except Exception:
        r.hdel("proof:sha", sha)
        r.decr(rl)
        raise Refused("bad")
    similar = next((p["id"] for p in all_proofs() if p.get("dhash")
                    and bin(int(p["dhash"], 16) ^ int(dh, 16)).count("1") <= SIMILAR), 0)
    now = int(time.time())
    r.hset(f"proof:{pid}", mapping={
        "tg": user.tg_id or 0, "uid": user.id, "name": user.fullname or "", "points": POINTS,
        "note": (note or "").strip()[:300], "photo": photo, "dhash": dh, "similar": similar, "status": "new", "created": now,
    })
    if guest:
        r.hset(f"proof:{pid}", mapping={"username": user.username, "lang": user.lang})
    r.zadd("proof:all", {pid: now})
    r.zadd(f"proof:guest:{user.tg_id}" if guest else f"proof:user:{user.id}", {pid: now})
    return get(pid)


def _credit(pid: int, uid: int, points: int) -> bool:
    """Баллы за скриншот гостя: ровно один раз, кто бы ни успел первым — решение или регистрация."""
    from .models import TGUser
    r = _r()
    if not r.hsetnx(f"proof:{pid}", "credited", 1):
        return False
    try:
        TGUser.objects.filter(id=uid).update(balance=F("balance") + points)
    except Exception:
        r.hdel(f"proof:{pid}", "credited")
        raise
    return True


def claim(user) -> int:
    """Человек зарегистрировался: его скриншоты становятся его, одобренные — сразу баллами. Возвращает, сколько начислено."""
    r, got = _r(), 0
    key = f"proof:guest:{user.tg_id}"
    for pid, created in r.zrange(key, 0, -1, withscores=True):
        r.hset(f"proof:{pid}", "uid", user.id)
        r.zadd(f"proof:user:{user.id}", {pid: created})
        p = get(int(pid))
        if p["status"] == "approved" and _credit(int(pid), user.id, p["points"]):
            got += p["points"]
        r.zrem(key, pid)
    return got


def on_user_saved(sender, instance, created, update_fields=None, **kw):
    """Новый человек или к аккаунту сайта привязали Telegram → отдаём ждавшие баллы."""
    if not instance.tg_id or not (created or (update_fields and "tg_id" in update_fields)):
        return

    def run():
        from . import telegram
        from tgbot.i18n import t
        from tgbot.services.lang import lang_of_sync
        try:
            got = claim(instance)
            if got:
                telegram.send_in_background([(instance.tg_id, t("proof_claimed", lang_of_sync(instance.tg_id), pts=got))])
        except Exception:
            logging.getLogger(__name__).exception("proof claim tg=%s", instance.tg_id)
    transaction.on_commit(run)


def decide(pid: int, approve: bool, by_tg: int = 0) -> tuple[dict | None, bool]:
    """Решение основателя. → (скриншот, True если решили сейчас). Решение одно: второй основатель и двойной клик баллы не удвоят."""
    from .models import TGUser
    r = _r()
    p = get(pid)
    if not p or p["status"] != "new" or not r.hsetnx(f"proof:{pid}", "decided", 1):
        return get(pid), False
    if approve and p["uid"] and not r.hexists(f"proof:{pid}", "username"):
        try:
            TGUser.objects.filter(id=p["uid"]).update(balance=F("balance") + p["points"])
        except Exception:
            r.hdel(f"proof:{pid}", "decided")     # база не ответила — решение можно принять ещё раз
            raise
    r.hset(f"proof:{pid}", mapping={"status": "approved" if approve else "rejected", "handled_by": by_tg or 0,
                                      "decided_at": int(time.time())})
    if approve and r.hexists(f"proof:{pid}", "username"):        # прислал гость: зарегистрирован уже — баллы сразу, нет — ждут
        try:
            uid = get(pid)["uid"] or TGUser.objects.filter(tg_id=p["tg"]).values_list("id", flat=True).first()
            if uid:
                _credit(pid, uid, p["points"])
                r.hset(f"proof:{pid}", "uid", uid)
        except Exception:
            r.hset(f"proof:{pid}", "status", "new")
            r.hdel(f"proof:{pid}", "decided")     # база не ответила — решение можно принять ещё раз
            raise
    return get(pid), True


def author_text(p: dict, lang: str = "uz") -> str:
    """Что написать автору после решения ."""
    from tgbot.i18n import t
    from .models import TGUser
    if p["status"] == "approved" and not p["uid"]:
        return t("proof_n_held", lang, id=p["id"], pts=p["points"])
    if p["status"] == "approved":
        bal = TGUser.objects.filter(id=p["uid"]).values_list("balance", flat=True).first() or 0
        return t("proof_n_approved", lang, id=p["id"], pts=p["points"], balance=bal)
    return t("proof_n_rejected", lang, id=p["id"])


def card_text(p: dict, lang: str = "uz", username: str = "") -> str:
    """Подпись к скриншоту для основателя."""
    from tgbot.i18n import t
    name = escape(p.get("name") or "—")
    username = username or p.get("username") or ""
    who = (f'<a href="tg://user?id={p["tg"]}">{name}</a>' if p["tg"] else name) + (f" @{escape(username)}" if username else "")
    text = t("proof_card", lang, id=p["id"], who=who, pts=p["points"])
    if not p["uid"]:
        text += "\n" + t("proof_guest", lang)
    if p.get("note"):
        text += f"\n✍️ {escape(p['note'])}"
    if p["similar"]:
        text += "\n" + t("proof_similar", lang, id=p["similar"])
    return text


def summary(uid: int) -> dict | None:
    """Для главной Mini App: сколько баллов уже получено и сколько на проверке. None — выключено, карточки нет."""
    if not ON:
        return None
    try:
        mine = of_user(uid, 200)
    except Exception:
        return {"earned": 0, "pending": 0, "max": POINTS}
    return {"earned": sum(p["points"] for p in mine if p["status"] == "approved"),
            "pending": sum(1 for p in mine if p["status"] == "new"), "max": POINTS}


def payload(p: dict) -> dict:
    return {"id": p["id"], "points": p["points"], "status": p["status"], "created": p["created"], "photo": photo_url(p["photo"], 240)}


def month_top(limit: int = 10, today=None) -> dict:
    """🏅 Волонтёр месяца: кто больше всех заработал на одобренных скриншотах с 1-го числа (по времени отправки).
    {month: "2026-12", items: [{uid, points, count}]} — лучшие первыми, при равенстве — кто раньше набрал."""
    from datetime import datetime, time as dtime
    day = today or timezone.localdate()
    start = timezone.make_aware(datetime.combine(day.replace(day=1), dtime.min)).timestamp()
    r = _r()
    ids = [int(x) for x in r.zrangebyscore("proof:all", start, "+inf")]
    pipe = r.pipeline()
    for pid in ids:
        pipe.hgetall(f"proof:{pid}")
    agg = {}
    for p in map(_decode, ids, pipe.execute()):
        if p and p["status"] == "approved" and p["uid"]:
            a = agg.setdefault(p["uid"], {"uid": p["uid"], "points": 0, "count": 0, "last": 0})
            a["points"] += p["points"]; a["count"] += 1; a["last"] = max(a["last"], p["created"])
    items = sorted(agg.values(), key=lambda a: (-a["points"], a["last"]))[:limit]
    return {"month": day.strftime("%Y-%m"), "items": [{k: a[k] for k in ("uid", "points", "count")} for a in items]}


def topup_once_20261223() -> int:
    """Разовая доплата (23.12.2026): основатель одобрил скриншот @zenbaxa по старой цене 5, пока сервер не обновился до 30.
    Доплачиваем 25 один раз (флаг в Redis), только ему и только за одно последнее одобренное по 5 (за 3 дня). Возвращает, сколько доплачено."""
    from django.db.models import F
    from .models import TGUser
    r = _r()
    if not r.set("proof:topup:20261223", 1, nx=True):
        return 0
    u = TGUser.objects.filter(username__iregex=r"^@?zenbaxa$").first()
    if not u:
        return 0
    paid = 0
    for p in of_user(u.id, 100):                  # новые первыми: доплачиваем за одно, последнее одобренное по 5
        if p["status"] == "approved" and int(r.hget(f"proof:{p['id']}", "points") or 0) == 5 and time.time() - p["created"] < 3 * 86400:
            r.hset(f"proof:{p['id']}", "points", 30)
            paid = 25
            break
    if paid:
        TGUser.objects.filter(id=u.id).update(balance=F("balance") + paid)
    import logging
    logging.getLogger(__name__).warning("proof topup 20261223: @zenbaxa +%s", paid)
    return paid


def approved_at5_today() -> list:
    """Для отчёта основателю: кто сегодня получил 5 за скриншот (присланные сегодня и одобренные). [(имя, ник, id скриншота)]"""
    from .models import TGUser
    day = timezone.localdate()
    out = []
    for p in all_proofs("approved"):
        if int(_r().hget(f"proof:{p['id']}", "points") or 0) == 5 and timezone.localtime(timezone.datetime.fromtimestamp(p["created"], tz=timezone.utc)).date() == day:
            u = TGUser.objects.filter(id=p["uid"]).first()
            out.append((p.get("name") or "", (u.username or "") if u else "", p["id"]))
    return out

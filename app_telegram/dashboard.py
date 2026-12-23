"""
📊 Данные двух дашбордов: админки (templates/admin/index.html) и личного кабинета (GET /webapp/dashboard/).

Только настоящие цифры из базы и Redis, ничего не дорисовываем. Новых колонок в базе нет.
История баллов нигде не записывается, поэтому собираем её из того, за что баллы дают: мероприятия, скриншоты,
друзья, дни рождения, грязные места. Чего так не объяснить (правки вручную, старые правила), честно показываем строкой «other»,
и сумма всегда сходится с балансом.
"""
import time
from datetime import date, datetime, timedelta

from django.core.cache import cache
from django.db.models import Avg, Count, Max, Min, Q
from django.utils import timezone

from . import impact, proofs, referrals, services, spots
from .models import EcoProject, EventFeedback, ProjectParticipation, TGUser

EVENT_POINTS = 10                         # ProjectParticipation.save()
RANK_STEPS = (150, 300)
PERIODS = (7, 30, 90, 365)
FEEDBACK_DAYS = 30                        # сколько дней после мероприятия можно оценить его в приложении
QUIET_DAYS = 90
FRIEND_10_SINCE = date(2026, 12, 22)      # до этого дня за друга давали 5
PROFILE_FIELDS = ("photo", "region", "phone", "age")


def _day(ts: int) -> datetime:
    return timezone.localtime(datetime.fromtimestamp(ts, tz=timezone.utc))


def _all_proofs() -> list:
    try:
        return proofs.all_proofs() if proofs.ON else []
    except Exception:
        return []


# ─────────────────────────── личный кабинет ───────────────────────────

def _friends(user) -> list:
    """Друзья, которые пришли: [(дата первого мероприятия, баллы)]."""
    if not user.tg_id:
        return []
    try:
        r = referrals._r()
        ids = [int(x) for x in r.smembers(f"ref:list:{user.tg_id}")]
        pipe = r.pipeline()
        for x in ids:
            pipe.exists(f"ref:done:{x}")
        ids = [x for x, done in zip(ids, pipe.execute()) if done]
    except Exception:
        return []
    first = (ProjectParticipation.objects.filter(user__tg_id__in=ids, status='attended')
             .values_list('user__tg_id').annotate(d=Min('project__date')))
    out = []
    for _, d in first:
        d = timezone.localtime(d)
        out.append((d, referrals.BONUS if d.date() >= FRIEND_10_SINCE else 5))
    return out


def _birthdays(user) -> list:
    """Подарки на день рождения (tgbot/services/birthdays.py): [(дата, баллы)]. Отметка о подарке живёт чуть больше года."""
    if not user.birth_date:
        return []
    from tgbot.services.birthdays import POINTS
    year, out = timezone.localdate().year, []
    try:
        for y in (year, year - 1):
            if referrals._r().exists(f"bday:gift:{y}:{user.id}"):
                b = user.birth_date
                d = date(y, 3, 1) if (b.month, b.day) == (2, 29) and y % 4 else b.replace(year=y)
                out.append((timezone.make_aware(datetime.combine(d, datetime.min.time())), POINTS))
    except Exception:
        return []
    return out


def ledger(user) -> list:
    """За что начислены баллы, новое сверху: [{kind, points, title, date}]."""
    rows = [{"kind": "event", "points": EVENT_POINTS, "title": title, "date": timezone.localtime(d)}
            for title, d in ProjectParticipation.objects.filter(user=user, status='attended').values_list('project__title', 'project__date')]
    try:
        mine = proofs.of_user(user.id, 0)
    except Exception:
        mine = []
    rows += [{"kind": "shot", "points": p["points"], "title": "", "date": _day(int(p.get("decided_at") or 0) or p["created"])}
             for p in mine if p["status"] == "approved"]
    rows += [{"kind": "friend", "points": pts, "title": "", "date": d} for d, pts in _friends(user)]
    rows += [{"kind": "birthday", "points": pts, "title": "", "date": d} for d, pts in _birthdays(user)]
    for s in spots.all_spots():
        if s.get("uid") == user.id:
            pts = (spots.POINTS_ACCEPTED if s.get("pts_acc") else 0) + (spots.POINTS_CLEANED if s.get("pts_clean") else 0)
            if pts:
                rows.append({"kind": "spot", "points": pts, "title": s.get("address") or "", "date": _day(s["updated"] or s["created"])})
    return sorted(rows, key=lambda x: x["date"], reverse=True)


def _place(user, regions=None) -> dict | None:
    """Место по баллам (порядок тот же, что в рейтинге). Нет баллов — нет места."""
    if not user.balance:
        return None
    qs = TGUser.objects.filter(balance__gt=0)
    if regions:
        qs = qs.filter(region__in=regions)
    above = qs.filter(Q(balance__gt=user.balance) | Q(balance=user.balance, id__lt=user.id))
    nxt = above.order_by('balance', '-id').values_list('balance', flat=True).first()
    return {"place": above.count() + 1, "total": qs.count(), "to_next": None if nxt is None else nxt - user.balance + 1}


def missing_fields(user) -> list:
    out = []
    for f in PROFILE_FIELDS:
        if not (user.current_age if f == "age" else getattr(user, f)):
            out.append(f)
    return out


def rateable(user):
    """Мероприятия, где человек был и ещё не поставил оценку (за FEEDBACK_DAYS дней), новые сверху."""
    now = timezone.now()
    return (EcoProject.objects.filter(participants__user=user, participants__status='attended',
                                      date__gte=now - timedelta(days=FEEDBACK_DAYS), date__lte=now)
            .exclude(feedbacks__user=user).distinct().order_by('-date'))


def _next_steps(user, missing) -> list:
    """Что сделать дальше, самое важное сверху. Тексты — на фронте, здесь только вид и цифры."""
    steps = []
    if "region" in missing:                      # без региона нельзя записаться ни на одно мероприятие
        steps.append({"kind": "region"})
    ev = rateable(user).first()
    if ev:
        steps.append({"kind": "rate", "event": ev.id, "title": ev.title, "date": timezone.localtime(ev.date).isoformat()})
    if user.region:
        free = services.with_counts(
            EcoProject.objects.filter(is_active=True, date__gte=timezone.now(), region__in=services.region_group(user.region))
        ).exclude(id__in=ProjectParticipation.objects.filter(user=user).values('project_id')).order_by('date')
        free = [p for p in free[:20] if p.registered < p.max_participants]
        if free:
            steps.append({"kind": "join", "event": free[0].id, "title": free[0].title, "n": len(free), "points": EVENT_POINTS,
                          "date": timezone.localtime(free[0].date).isoformat()})
    rest = [f for f in missing if f != "region"]
    if rest:
        steps.append({"kind": "profile", "fields": rest})
    if proofs.ON:
        steps.append({"kind": "shot", "points": proofs.POINTS})
    if user.tg_id:
        steps.append({"kind": "friend", "points": referrals.BONUS})
    return steps


def user_dashboard(user) -> dict:
    today = timezone.localdate()
    rows = ledger(user)
    sources = []
    for kind in ("event", "shot", "friend", "birthday", "spot"):
        part = [x for x in rows if x["kind"] == kind]
        if part:
            sources.append({"kind": kind, "count": len(part), "points": sum(x["points"] for x in part)})
    other = user.balance - sum(s["points"] for s in sources)
    if other:
        sources.append({"kind": "other", "count": None, "points": other})

    # последние 12 месяцев, текущий — последним
    months, y, m = [], today.year, today.month
    for _ in range(12):
        months.append((y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    activity = []
    for y, m in reversed(months):
        part = [x for x in rows if (x["date"].year, x["date"].month) == (y, m)]
        activity.append({"month": f"{y}-{m:02d}", "points": sum(x["points"] for x in part),
                         "events": sum(1 for x in part if x["kind"] == "event")})

    missing = missing_fields(user)
    step = next((s for s in RANK_STEPS if user.balance < s), None)
    try:
        pending = sum(1 for p in proofs.of_user(user.id, 0) if p["status"] == "new") if proofs.ON else 0
    except Exception:
        pending = 0
    up = lambda n, by: -(-n // by)               # деление с округлением вверх
    return {
        "balance": user.balance,
        "place": _place(user),
        "region_place": _place(user, services.region_group(user.region)) if user.region else None,
        "month": {"points": activity[-1]["points"], "events": activity[-1]["events"]},
        "sources": sources,
        "activity": activity,
        "ledger": [{**x, "date": x["date"].isoformat()} for x in rows[:12]],
        "ledger_total": len(rows),
        "pending": pending,
        "level": {"next_at": step, "left": step - user.balance, "events": up(step - user.balance, EVENT_POINTS),
                  "shots": up(step - user.balance, proofs.POINTS) if proofs.ON else None} if step else None,
        "profile": {"done": len(PROFILE_FIELDS) - len(missing), "total": len(PROFILE_FIELDS), "missing": missing},
        "next": _next_steps(user, missing),
    }


def save_feedback(user, project, rating: int, comment: str = "") -> bool:
    """Оценка мероприятия из приложения или с сайта. Админам — то же сообщение, что и при оценке в боте. True — оценка новая."""
    from html import escape

    from tgbot.i18n import t
    from tgbot.services.lang import langs_of_sync
    from .telegram import send_in_background
    comment = (comment or "").strip()[:1000]
    _, created = EventFeedback.objects.get_or_create(user=user, project=project, defaults={"rating": rating, "comment": comment})
    if not created:
        return False
    ids = list(TGUser.objects.filter(is_admin=True, tg_id__isnull=False).values_list("tg_id", flat=True))
    langs = langs_of_sync(ids)
    if ids:
        send_in_background([(i, t("adm_new_feedback", langs.get(i), name=escape(user.fullname or "—"),
                                  uname=f"@{escape(user.username)}" if user.username else "—", project=escape(project.title),
                                  stars="⭐" * rating, rating=rating,
                                  comment=escape(comment) if comment else t("fb_no_comment", langs.get(i)))) for i in ids])
    return True


# ─────────────────────────── админка ───────────────────────────

def _show_rate(start: date, end: date) -> int | None:
    """Сколько записавшихся дошло, %. Только мероприятия, где отмечали людей и прошли сутки на отметку задним числом."""
    ids = list(EcoProject.objects.filter(is_active=True, date__date__gte=start, date__date__lte=end,
                                         date__lt=timezone.now() - services.NOSHOW_GRACE, participants__status='attended')
               .values_list('id', flat=True).distinct())
    c = ProjectParticipation.objects.filter(project_id__in=ids).aggregate(
        came=Count('id', filter=Q(status='attended')), all=Count('id', filter=~Q(status='rejected')))
    return round(100 * c["came"] / c["all"]) if c["all"] else None


def _numbers(start: date, end: date, shots: list) -> dict:
    visits = ProjectParticipation.objects.filter(status='attended', project__date__date__gte=start, project__date__date__lte=end)
    mine = [p for p in shots if start <= _day(p["created"]).date() <= end]
    ok = [p for p in mine if p["status"] == "approved"]
    active = set(visits.values_list('user_id', flat=True)) | {p["uid"] for p in mine if p["uid"]}
    return {
        "new": TGUser.objects.filter(created__date__gte=start, created__date__lte=end).count(),
        "active": len(active),
        "events": visits.values('project_id').distinct().count(),
        "visits": visits.count(),
        "show": _show_rate(start, end),
        "shots": len(ok),
    }


def _buckets(start: date, end: date) -> list:
    """Столбики графика: дни, недели или месяцы. [(с, по)] — вместе покрывают весь период."""
    n = (end - start).days + 1
    if n <= 31:
        return [(start + timedelta(days=i),) * 2 for i in range(n)]
    out = []
    if n <= 100:
        b = end
        while b >= start:
            out.append((max(start, b - timedelta(days=6)), b))
            b -= timedelta(days=7)
        return out[::-1]
    a = start
    while a <= end:
        nxt = (a.replace(day=1) + timedelta(days=32)).replace(day=1)
        out.append((a, min(end, nxt - timedelta(days=1))))
        a = nxt
    return out


def _chart(per_day: dict, buckets: list) -> list:
    rows = [{"a": a, "b": b, "n": sum(n for d, n in per_day.items() if a <= d <= b)} for a, b in buckets]
    top = max([x["n"] for x in rows] + [1])
    peak = next((x for x in rows if x["n"] == top), None)          # над самым высоким столбиком подписываем число
    for x in rows:
        x["peak"] = x is peak
        x["h"] = round(100 * x["n"] / top)
        x["tip"] = f"{x['a']:%d.%m}" if x["a"] == x["b"] else f"{x['a']:%d.%m}–{x['b']:%d.%m}"
    return rows


def _todo(shots: list) -> list:
    """Что ждёт действий, самое срочное сверху: [{key, n, hours?, events?}] (ссылки — в admin.py)."""
    now = timezone.now()
    out = []
    new = [p for p in shots if p["status"] == "new"]
    if new:
        out.append({"key": "proofs", "n": len(new), "hours": int((time.time() - min(p["created"] for p in new)) // 3600)})

    events = lambda ps: [{"id": p.id, "title": p.title, "date": timezone.localtime(p.date)} for p in ps]
    upcoming = list(services.with_counts(EcoProject.objects.filter(is_active=True, date__gte=now)).order_by('date'))
    past = list(services.with_counts(EcoProject.objects.filter(is_active=True, date__lt=now - timedelta(hours=6), date__gte=now - timedelta(days=30))).order_by('-date'))
    results = impact.many([p.id for p in past])
    for key, ps in (
        ("nogroup", [p for p in upcoming if not p.chat_link]),
        ("low", [p for p in upcoming if p.date < now + timedelta(days=3) and p.max_participants and p.registered < 0.3 * p.max_participants]),
        ("unchecked", [p for p in past if p.registered and not p.attended]),
        ("noresult", [p for p in past if p.attended and not impact.has_numbers(results.get(p.id, {}))]),
    ):
        if ps:
            out.append({"key": key, "n": len(ps), "events": events(ps[:3])})
    bad = EventFeedback.objects.filter(rating__lte=3, created_at__gte=now - timedelta(days=30)).count()
    if bad:
        out.append({"key": "badfb", "n": bad})
    noregion = TGUser.objects.filter(region__isnull=True).count()
    if noregion:
        out.append({"key": "noregion", "n": noregion})
    return out


def _funnel() -> dict:
    """Путь волонтёра за всё время + сколько тех, кто приходил, но пропал."""
    per_user = list(ProjectParticipation.objects.values('user_id').annotate(
        came=Count('id', filter=Q(status='attended')),
        last=Max('project__date', filter=Q(status='attended'))))
    total = TGUser.objects.count()
    steps = [("all", total), ("signed", len(per_user))] + [(f"came{n}", sum(1 for x in per_user if x["came"] >= n)) for n in (1, 2, 5)]
    edge = timezone.now() - timedelta(days=QUIET_DAYS)
    return {
        "steps": [{"key": k, "n": n, "pct": round(100 * n / total) if total else 0} for k, n in steps],
        "quiet": sum(1 for x in per_user if x["last"] and x["last"] < edge),
    }


def _regions(start: date, end: date) -> list:
    people = {r["region"]: r for r in TGUser.objects.exclude(region__isnull=True).exclude(region='').values('region').annotate(
        n=Count('id'), new=Count('id', filter=Q(created__date__gte=start, created__date__lte=end)))}
    came = {r["project__region"]: r for r in ProjectParticipation.objects.filter(status='attended', project__date__lt=timezone.now())
            .values('project__region').annotate(
                last=Max('project__date'),
                visits=Count('id', filter=Q(project__date__date__gte=start, project__date__date__lte=end)),
                events=Count('project_id', distinct=True, filter=Q(project__date__date__gte=start, project__date__date__lte=end)))}
    out = []
    for code, name in TGUser.Region.choices:
        p, c = people.get(code, {}), came.get(code, {})
        last = c.get("last") and timezone.localtime(c["last"]).date()
        out.append({"code": code, "name": name, "people": p.get("n", 0), "new": p.get("new", 0), "events": c.get("events", 0),
                    "visits": c.get("visits", 0), "last": last, "quiet": bool(p) and (not last or (timezone.localdate() - last).days > 60)})
    return sorted(out, key=lambda r: (-r["people"], r["name"]))


def _top_people(start: date, end: date, shots: list, limit=6) -> list:
    """Кто больше всех сделал за период: мероприятия + одобренные скриншоты, в баллах."""
    agg = {}
    for uid, n in (ProjectParticipation.objects.filter(status='attended', project__date__date__gte=start, project__date__date__lte=end)
                   .values_list('user_id').annotate(n=Count('id'))):
        agg[uid] = {"events": n, "shots": 0, "points": n * EVENT_POINTS}
    for p in shots:
        if p["status"] == "approved" and p["uid"] and start <= _day(p["created"]).date() <= end:
            a = agg.setdefault(p["uid"], {"events": 0, "shots": 0, "points": 0})
            a["shots"] += 1
            a["points"] += p["points"]
    names = dict(TGUser.objects.filter(id__in=list(agg)).values_list('id', 'fullname'))
    rows = [{"id": uid, "name": names[uid], **a} for uid, a in agg.items() if uid in names]
    return sorted(rows, key=lambda x: (-x["points"], x["name"]))[:limit]


def admin_dashboard(days: int = 30) -> dict:
    """Всё для главной страницы админки за последние days дней и сравнение с такими же днями до них. Кэш 60 сек."""
    days = days if days in PERIODS else 30
    key = f"yq_admin_dashboard3:{days}"
    data = cache.get(key)
    if data:
        return data
    end = timezone.localdate()
    start = end - timedelta(days=days - 1)
    shots = _all_proofs()
    now_n, was = _numbers(start, end, shots), _numbers(start - timedelta(days=days), start - timedelta(days=1), shots)
    cards = []
    for k in ("new", "active", "events", "visits", "show", "shots"):
        a, b = now_n[k], was[k]
        cards.append({"key": k, "n": a, "was": b, "pct": k == "show", "diff": None if a is None or b is None else a - b})

    signups, visits = {}, {}
    for d in TGUser.objects.filter(created__date__gte=start).values_list('created', flat=True):
        d = timezone.localtime(d).date()
        signups[d] = signups.get(d, 0) + 1
    for d, n in (ProjectParticipation.objects.filter(status='attended', project__date__date__gte=start, project__date__date__lte=end)
                 .values_list('project__date').annotate(n=Count('id'))):
        d = timezone.localtime(d).date()
        visits[d] = visits.get(d, 0) + n
    buckets = _buckets(start, end)
    fb = EventFeedback.objects.filter(created_at__date__gte=start).aggregate(avg=Avg('rating'), n=Count('id'))
    data = {
        "days": days, "start": start, "end": end,
        "users": TGUser.objects.count(),
        "cards": cards,
        "signups": _chart(signups, buckets), "visits": _chart(visits, buckets),
        "todo": _todo(shots),
        "funnel": _funnel(),
        "regions": _regions(start, end),
        "top": _top_people(start, end, shots),
        "feedback": {"avg": round(fb["avg"], 1) if fb["n"] else None, "n": fb["n"]},
    }
    cache.set(key, data, 60)
    return data

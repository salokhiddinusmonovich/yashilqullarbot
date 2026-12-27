"""
Сообщения о мусорных местах: раздел убран в декабре 2026 из бота, админки, Mini App и API.
Записи (Redis, spot:*) и фото (media/spots) не удалены, а начисленные за них баллы остались у людей.
Здесь только чтение этих баллов, чтобы история в личном кабинете сходилась с балансом (dashboard.ledger).
"""
POINTS_ACCEPTED, POINTS_CLEANED = 5, 10


def awards(user_id: int) -> list:
    """[(unix-время, баллы)] — что человек получил за свои сообщения."""
    from tgbot.services.lang import _sclient
    try:
        r = _sclient()
        pipe = r.pipeline()
        for sid in r.zrevrange("spot:all", 0, -1):
            pipe.hmget(f"spot:{sid}", "uid", "pts_acc", "pts_clean", "updated", "created")
        rows = pipe.execute()
    except Exception:
        return []
    out = []
    for uid, accepted, cleaned, updated, created in rows:
        pts = (POINTS_ACCEPTED if accepted else 0) + (POINTS_CLEANED if cleaned else 0)
        if pts and int(uid or 0) == user_id:
            out.append((int(updated or 0) or int(created or 0), pts))
    return out

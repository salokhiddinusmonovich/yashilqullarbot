"""
Разовая починка (27.12.2026): дата рождения, присланная в ответ на вопрос бота, попадала в комментарий к старому отзыву.
Переносим её в профиль, если там пусто, и убираем из комментария. Повторный запуск ничего не меняет.
"""
from datetime import datetime, timezone

from . import birth
from .models import EventFeedback, TGUser

ASKED_FROM = datetime(2026, 12, 23, tzinfo=timezone.utc)      # раньше бот дату рождения не спрашивал


def move_dates() -> int:
    """Возвращает, скольким людям вернули дату."""
    n = 0
    for fb in EventFeedback.objects.filter(created_at__gte=ASKED_FROM).exclude(comment__isnull=True).exclude(comment=""):
        born = birth.parse(fb.comment)
        if not born:
            continue
        n += TGUser.objects.filter(id=fb.user_id, birth_date__isnull=True).update(birth_date=born)
        EventFeedback.objects.filter(id=fb.id).update(comment="")
    return n

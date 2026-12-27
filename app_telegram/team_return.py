"""Разово: Ergashev Imronbek снова на сайте как сооснователь, с новым фото (salokh, 27.12.2026).
Карточка та же (id 24), новую не создаём. Второй запуск ничего не меняет."""
from pathlib import Path

from django.core.files import File

CARD_ID = 24
PHOTO = Path(__file__).resolve().parent / "team_seed" / "ergashev_imronbek_2026-12-27.jpg"
TITLE = "• Co-founder"          # сайт сам переводит должность на язык страницы
KNOWN = ("co-founder", "со-основатель", "сооснователь", "hammuassis")


def restore() -> bool:
    from .models import TeamMemberYashilQullar
    m = TeamMemberYashilQullar.objects.filter(id=CARD_ID, fullname__icontains="imronbek").first()
    if not m:
        raise RuntimeError(f"карточка {CARD_ID} (Imronbek) не найдена")
    if m.photo and PHOTO.stem in m.photo.name:
        return False
    m.focus = "founder"
    for field in ("bio_uz", "bio_ru", "bio_en"):
        bio = getattr(m, field) or ""
        if not any(k in bio.lower() for k in KNOWN):
            setattr(m, field, TITLE)
    with PHOTO.open("rb") as f:
        m.photo.save(PHOTO.name, File(f), save=False)
    m.save()
    return True

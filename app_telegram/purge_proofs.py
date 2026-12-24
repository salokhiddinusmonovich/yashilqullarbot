"""Разово: присланные скриншоты и записи о них удаляются с сервера (salokh, 24.12.2026). Баллы на балансах и points:held не трогаем."""
import shutil
from pathlib import Path

from django.conf import settings


def purge() -> tuple[int, int]:
    """→ (сколько записей удалили из Redis, сколько картинок). Файлы — последними: пропали картинки, значит и записей уже нет."""
    from tgbot.services.lang import _sclient
    r = _sclient()
    for key in r.scan_iter("proof:guest:*"):
        for pid in r.zrange(key, 0, -1):
            if r.hget(f"proof:{pid}", "status") == "approved" and not r.hexists(f"proof:{pid}", "credited"):
                raise RuntimeError(f"proof {pid}: баллы ещё не перенесены, ничего не удаляем")
    keys = list(r.scan_iter("proof:*", count=1000))
    for i in range(0, len(keys), 500):
        r.delete(*keys[i:i + 500])
    media = Path(settings.MEDIA_ROOT)
    files = 0
    for folder in [*media.glob("thumbs/*/proofs"), media / "proofs"]:
        if folder.is_dir():
            files += sum(1 for f in folder.iterdir() if f.is_file())
            shutil.rmtree(folder)
    return len(keys), files

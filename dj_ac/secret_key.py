"""Ключ подписи входа, когда DJANGO_SECRET_KEY не задан в .env: создаётся сам один раз и лежит только на сервере."""
import os
import secrets
import tempfile
from pathlib import Path


def load_or_create(path: Path) -> str:
    """web и bot стартуют одновременно: файл появляется сразу целиком, второй берёт ключ первого."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent)          # права 600
        try:
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_urlsafe(50))
            try:
                os.link(tmp, path)
            except FileExistsError:
                pass
        finally:
            os.unlink(tmp)
    return path.read_text().strip()

"""🎵 Фоновая музыка поста. Схему базы не меняем: файл лежит в media/blog/music/<id поста>.<расширение>,
поле в админке — дополнительное поле формы, а API отдаёт ссылку, если файл есть."""
import os

from django.core.files.storage import default_storage

DIR = "blog/music"
EXT = (".mp3", ".m4a", ".aac", ".ogg", ".wav")


def _find(article_id) -> str | None:
    for e in EXT:
        p = f"{DIR}/{article_id}{e}"
        if default_storage.exists(p):
            return p
    return None


def url(article) -> str | None:
    p = article.pk and _find(article.pk)
    return default_storage.url(p) if p else None


def remove(article) -> None:
    while (p := _find(article.pk)):
        default_storage.delete(p)


def save(article, upload) -> str:
    ext = os.path.splitext(upload.name)[1].lower()
    if ext not in EXT:
        raise ValueError(ext)
    remove(article)
    return default_storage.save(f"{DIR}/{article.pk}{ext}", upload)

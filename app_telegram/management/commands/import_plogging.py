"""
Фотоотчёты и новости из канала @yashilqollar и чатов плоггингов → блог сайта.

    docker compose exec web python manage.py import_plogging            # добавить
    docker compose exec web python manage.py import_plogging --dry-run  # только показать
    docker compose exec web python manage.py import_plogging --undo     # убрать добавленные этой командой
    docker compose exec web python manage.py import_plogging --refresh yangi-yil-2026-12-20 plogging-2026-08-09   # заменить фото этих постов на те, что лежат рядом

Тексты и фото лежат рядом: app_telegram/blog_seed/. Повторный запуск безопасен: пост с таким slug
уже есть → не трогаем (правки из админки не затираются). Схему БД не меняет.
"""
import json
from datetime import datetime, time
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from app_telegram.models import Article, ArticleImage, Tag
from app_telegram.thumbs import thumb_url

SEED = Path(__file__).resolve().parents[2] / "blog_seed"
TAGS = {
    "plogging": ("Plogging", "Плоггинг", "Plogging"),
    "news": ("Yangiliklar", "Новости", "News"),
    "team": ("Jamoa", "Команда", "Team"),
    "eco": ("Eko-tadbirlar", "Эко-мероприятия", "Eco events"),
}
LANGS = ("uz", "ru", "en")


class Command(BaseCommand):
    help = "Фотоотчёты о плоггингах из канала в блог (повторный запуск безопасен)"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="ничего не менять, только показать")
        parser.add_argument("--refresh", nargs="+", metavar="SLUG", help="заменить фото этих постов на фото из blog_seed (тексты не трогает)")
        parser.add_argument("--undo", action="store_true", help="удалить посты, добавленные этой командой")
        parser.add_argument("--pending", action="store_true",
                            help="при старте сервера: дописать фото и видео в посты из blog_seed/refresh.json, если эта версия ещё не применена")

    def handle(self, *args, dry_run=False, undo=False, refresh=None, pending=False, **options):
        posts = json.loads((SEED / "posts.json").read_text(encoding="utf-8"))
        if pending:
            return self.pending(posts, dry_run)
        if undo:
            return self.undo(posts, dry_run)
        if refresh:
            for slug in refresh:
                self.refresh(posts, slug, dry_run)
            return
        have = set(Article.objects.filter(slug__in=[p["slug"] for p in posts]).values_list("slug", flat=True))
        added = photos = 0
        for p in posts:
            if p["slug"] in have:
                self.stdout.write(f"  = {p['date']} {p['title_uz']} (уже есть)")
                continue
            self.stdout.write(f"  + {p['date']} {p['title_uz']} ({len(p['photos'])} фото)")
            added += 1
            photos += len(p["photos"])
            if not dry_run:
                self.create(p)
        self.stdout.write(self.style.SUCCESS(f"{'Будет добавлено' if dry_run else 'Добавлено'}: {added} постов, {photos} фото"))

    @transaction.atomic
    def create(self, p):
        texts = {f"{f}_{lang}": p[f"{f}_{lang}"] for f in ("title", "content") for lang in LANGS}
        a = Article(slug=p["slug"], read_time_minutes=1, **texts)
        cover, *rest = p["photos"]
        with open(SEED / "photos" / cover, "rb") as f:
            a.cover_image.save(cover, File(f), save=False)
        if p.get("video"):
            with open(SEED / "videos" / p["video"], "rb") as f:
                a.video.save(p["video"], File(f), save=False)
        a.save()
        a.tags.add(self.tag(p["tag"]))
        for n, name in enumerate(rest, 1):
            with open(SEED / "photos" / name, "rb") as f:
                ArticleImage(article=a, order=n).image.save(name, File(f), save=True)
        for img in [a.cover_image, *(g.image for g in a.gallery_images.all())]:
            thumb_url(img)      # уменьшенные копии сразу, чтобы первый посетитель не ждал
        # created_at = auto_now_add, поэтому дату мероприятия ставим отдельным запросом
        day = datetime.combine(datetime.strptime(p["date"], "%Y-%m-%d"), time(12))
        Article.objects.filter(pk=a.pk).update(created_at=timezone.make_aware(day))

    def pending(self, posts, dry_run):
        """Автодеплой зовёт это после каждого обновления: применяет refresh.json один раз (отметка в MEDIA_ROOT)."""
        spec = json.loads((SEED / "refresh.json").read_text(encoding="utf-8")) if (SEED / "refresh.json").exists() else {}
        mark = Path(settings.MEDIA_ROOT) / "blog" / ".seed_refresh"
        if not spec or (mark.exists() and mark.read_text().strip() == spec["version"]):
            return
        for slug in spec["slugs"]:
            if Article.objects.filter(slug=slug).exists():
                self.append(posts, slug, dry_run)
        if not dry_run:
            mark.parent.mkdir(parents=True, exist_ok=True)
            mark.write_text(spec["version"])

    def append(self, posts, slug, dry_run):
        """Мягкое обновление: дописать в галерею фото из blog_seed, которых на сайте ещё нет, и поставить видео,
        если его нет. Что добавили или поменяли в админке — не трогаем."""
        from django.db.models import Max
        p = next((p for p in posts if p["slug"] == slug), None)
        a = Article.objects.filter(slug=slug).first()
        if not p or not a:
            return
        have = {Path(n).name for n in [a.cover_image.name, *a.gallery_images.values_list("image", flat=True)] if n}
        new = [n for n in p["photos"] if n not in have and Path(n).stem not in {Path(h).stem.split("_")[0] for h in have}]
        add_video = bool(p.get("video")) and not a.video
        self.stdout.write(f"{slug}: +{len(new)} фото{', видео' if add_video else ''}")
        if dry_run:
            return
        order = a.gallery_images.aggregate(m=Max("order"))["m"] or 0
        for name in new:
            order += 1
            with open(SEED / "photos" / name, "rb") as f:
                img = ArticleImage(article=a, order=order)
                img.image.save(name, File(f), save=True)
            thumb_url(img.image)
        if add_video:
            with open(SEED / "videos" / p["video"], "rb") as f:
                a.video.save(p["video"], File(f), save=False)
            a.save(update_fields=["video"])

    def refresh(self, posts, slug, dry_run):
        p = next((p for p in posts if p["slug"] == slug), None)
        a = Article.objects.filter(slug=slug).first()
        if not p or not a:
            raise CommandError(f"Поста {slug} нет " + ("на сайте" if p else "в blog_seed"))
        old = [a.cover_image.name, *a.gallery_images.values_list("image", flat=True)]
        have = {Path(n).name for n in old}
        gone, new = have - set(p["photos"]), [n for n in p["photos"] if n not in have]
        self.stdout.write(f"{slug}: было {len(old)}, станет {len(p['photos'])} (уходит {len(gone)}, новых {len(new)})")
        if p.get("video") and Path(a.video.name or "").name != p["video"] and not dry_run:
            old_video = a.video.name
            with open(SEED / "videos" / p["video"], "rb") as f:
                a.video.save(p["video"], File(f), save=False)
            a.save(update_fields=["video"])
            if old_video:
                a.video.storage.delete(old_video)
            self.stdout.write(f"{slug}: видео {p['video']}")
        if dry_run or not (gone or new):
            return
        cover, *rest = p["photos"]
        with transaction.atomic():
            a.gallery_images.all().delete()
            with open(SEED / "photos" / cover, "rb") as f:
                a.cover_image.save(cover, File(f), save=False)
            a.save(update_fields=["cover_image"])
            for n, name in enumerate(rest, 1):
                with open(SEED / "photos" / name, "rb") as f:
                    ArticleImage(article=a, order=n).image.save(name, File(f), save=True)
        for name in old:                 # старые файлы и их уменьшенные копии — только когда новые уже на месте
            a.cover_image.storage.delete(name)
            for thumb in (Path(settings.MEDIA_ROOT) / "thumbs").glob(f"*/{Path(name).with_suffix('.jpg')}"):
                thumb.unlink()
        for img in [a.cover_image, *(g.image for g in a.gallery_images.all())]:
            thumb_url(img)
        self.stdout.write(self.style.SUCCESS("Готово"))

    def tag(self, slug):
        tag = Tag.objects.filter(slug=slug).first()
        if not tag:
            tag = Tag.objects.create(slug=slug, **{f"name_{lang}": n for lang, n in zip(LANGS, TAGS[slug])})
        return tag

    def undo(self, posts, dry_run):
        n = 0
        for a in Article.objects.filter(slug__in=[p["slug"] for p in posts]):
            self.stdout.write(f"  - {a.slug}")
            n += 1
            if dry_run:
                continue
            files = [a.cover_image, a.video, *(g.image for g in a.gallery_images.all())]
            a.delete()
            for f in files:
                if f:
                    f.storage.delete(f.name)
        self.stdout.write(self.style.SUCCESS(f"{'Будет удалено' if dry_run else 'Удалено'}: {n}"))

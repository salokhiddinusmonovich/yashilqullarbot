"""📰 Блог: импорт фотоотчётов, API без лайков и комментариев, админка."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"
import django; django.setup()
from io import StringIO
from pathlib import Path
from django.conf import settings; settings.ALLOWED_HOSTS = ["*"]; settings.MEDIA_ROOT = tempfile.mkdtemp()
from django.contrib.auth.models import User
from django.core.files import File
from django.core.management import call_command
from django.test import Client
from django.utils import timezone
call_command("migrate", run_syncdb=True, verbosity=0)
from app_telegram.models import Article, ArticleImage, Comment, EcoProject, Tag, TGUser

ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)
def run(*a):
    o = StringIO(); call_command("import_plogging", *a, stdout=o); return o.getvalue()

mine = Article.objects.create(title="Eski maqola", slug="eski", content="x")
run("--dry-run"); check(Article.objects.count() == 1, "--dry-run ничего не меняет")
import json, app_telegram; seed = json.loads((Path(app_telegram.__file__).parent / "blog_seed/posts.json").read_text())
run(); n = Article.objects.count() - 1
check(n == len(seed) and ArticleImage.objects.count() + n == sum(len(p["photos"]) for p in seed), f"{n} постов, все фото на месте")
vid = [x for x in Article.objects.all() if x.video]; check(len(vid) == sum("video" in p for p in seed) and Path(vid[0].video.path).exists(), "видео прикреплены")
a = Article.objects.get(slug="plogging-2026-03-29")
check(timezone.localtime(a.created_at).date().isoformat() == "2026-03-29", "дата поста = дата мероприятия")
check(a.title_uz and a.title_ru and a.title_en and a.content_ru, "тексты на трёх языках")
check(Path(a.cover_image.path).exists() and all(Path(g.image.path).exists() for g in a.gallery_images.all()), "файлы фото на месте")
Article.objects.filter(pk=a.pk).update(title_ru="Моя правка"); run()
check(Article.objects.count() == n + 1 and Article.objects.get(pk=a.pk).title_ru == "Моя правка", "повторный запуск: без дублей, правки целы")
# ── --pending при деплое: дописывает новые фото и видео один раз, ничего из админки не трогает ──
b = Article.objects.get(slug="plogging-2026-03-15"); b.gallery_images.filter(image__contains="-tg").delete(); b.video.delete(save=True)
mine_img = ArticleImage.objects.create(article=b, order=500, image="blog/gallery/admin-added.webp")
before = b.gallery_images.count(); out = run("--pending"); b.refresh_from_db()
want = len([x for x in next(p for p in seed if p["slug"] == b.slug)["photos"] if "-tg" in x])
check(b.gallery_images.count() == before + want and b.video and ArticleImage.objects.filter(pk=mine_img.pk).exists(), f"--pending: +{want} фото и видео, фото из админки на месте")
run("--pending"); check(b.gallery_images.count() == before + want, "второй --pending ничего не повторяет")

c = Client(HTTP_ACCEPT_LANGUAGE="ru")
rows = c.get("/blog/").json(); row = next(r for r in rows if r["slug"] == a.slug)
check(row["photos_count"] == 8 and row["title"] == "Моя правка" and rows[0]["created_at"] >= rows[-1]["created_at"], "список: число фото, язык, новые сверху")
check("/thumbs/800/" in row["cover_image"] and all(r["photos_count"] for r in rows if r["slug"] != "eski"), "обложка в списке — лёгкая копия")
det = c.get(f"/blog/{a.slug}/").json(); check("/thumbs/800/" in det["gallery_images"][0]["thumb"] and det["gallery_images"][0]["image"].endswith(".webp"), "в посте оригинал и лёгкая копия")
u = TGUser.objects.create(tg_id=1, fullname="A"); Comment.objects.create(article=a, user=u, text="eski izoh")
ev = EcoProject.objects.create(title="Plogging", region="tashkent_s", date=timezone.now(), location_name="x"); pr = c.get("/projects/").json()[0]
check(len(det["gallery_images"]) == 7 and not {k for d in (row, det, pr) for k in d if "like" in k or "comment" in k}, "в ответах нет лайков и комментариев")
urls = [f"/blog/{a.slug}/like/", f"/blog/{a.slug}/comment/", "/comment/1/like/", "/comment/1/edit/", "/comment/1/delete/", f"/projects/{ev.id}/like/", f"/projects/{ev.id}/comment/", "/project-comment/1/like/"]
check(all(c.post(x).status_code == 404 for x in urls), "адреса лайков и комментариев закрыты")

User.objects.create_superuser("boss", "b@b.uz", "x"); c.login(username="boss", password="x")
html = c.get("/admin/").content.decode()
check("app_telegram/comment/" not in html and "app_telegram/article/" in html and "<h3>Мероприятия</h3>" in html, "меню админки: разделы, без комментариев")
check(c.get("/admin/app_telegram/comment/").status_code == 404, "страницы комментариев в админке нет")
lst = c.get("/admin/app_telegram/article/"); frm = c.get(f"/admin/app_telegram/article/{a.id}/change/").content.decode()
check(lst.status_code == 200 and "thumbs/400/blog/covers" in lst.content.decode() and "likes_count" not in frm and 'name="title_ru"' in frm, "блог в админке: обложки, языки, без лайков")
check("likes_count" not in c.get(f"/admin/app_telegram/ecoproject/{ev.id}/change/").content.decode(), "у мероприятия тоже нет лайков")
# 🎵 музыка поста из админки
from django.core.files.uploadedfile import SimpleUploadedFile
check(c.get(f"/blog/{a.slug}/").json()["music"] is None and "music_clear" in frm, "без музыки: в API null, в админке поле есть")
from app_telegram import blog_music
blog_music.save(a, SimpleUploadedFile("song.m4a", b"\x00" * 100, "audio/mp4"))
mu = c.get(f"/blog/{a.slug}/").json()["music"]; frm2 = c.get(f"/admin/app_telegram/article/{a.id}/change/").content.decode()
check(mu and mu.endswith(f"/blog/music/{a.id}.m4a") and "<audio" in frm2, "песня сохранена → API отдаёт ссылку, в админке плеер")
blog_music.save(a, SimpleUploadedFile("new.mp3", b"\x00" * 10)); check(c.get(f"/blog/{a.slug}/").json()["music"].endswith(f"{a.id}.mp3"), "новая песня заменяет старую")
blog_music.remove(a); check(c.get(f"/blog/{a.slug}/").json()["music"] is None, "убрали — песни нет")
# --refresh: пост собран из других фото -> остаются только те, что лежат рядом; тексты и дата целы
ny = Article.objects.get(slug="yangi-yil-2026-12-20"); want = next(p for p in seed if p["slug"] == ny.slug)["photos"]
extra = ArticleImage.objects.create(article=ny, order=99); extra.image.save("yangi-yil-2026-12-20-n57.webp", File(open(Path(ny.cover_image.path), "rb"))); gone = Path(extra.image.path)
ny.title_ru = "Своё"; ny.save(); when, n_all = ny.created_at, Article.objects.count()
run("--refresh", ny.slug); ny.refresh_from_db()
now_ = [ny.cover_image, *(g.image for g in ny.gallery_images.all())]
check([Path(x.name).stem.split("_")[0] for x in now_] == [Path(n).stem for n in want] and not gone.exists() and all(Path(x.path).exists() for x in now_), "--refresh: в посте ровно новые фото, старых файлов нет")
check((ny.title_ru, ny.created_at, Article.objects.count()) == ("Своё", when, n_all), "--refresh не трогает тексты, дату и другие посты")
f = [Path(a.cover_image.path)] + [Path(g.image.path) for g in a.gallery_images.all()] + [Path(x.video.path) for x in vid]; run("--undo")
check(list(Article.objects.all()) == [mine] and not any(p.exists() for p in f), "--undo убирает только импортированное, вместе с файлами")
print(f"OK: {ok} проверок")

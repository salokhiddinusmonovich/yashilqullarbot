import os, sys, io, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"
import django; django.setup()
from django.conf import settings; settings.ALLOWED_HOSTS = ["*"]; settings.MEDIA_ROOT = tempfile.mkdtemp()
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
from pathlib import Path
from datetime import datetime
from django.utils import timezone
from django.test import Client
from django.contrib.auth.models import User
from PIL import Image
from app_telegram import certificates as C
from app_telegram.models import TGUser, EcoProject, ProjectParticipation as PP
C.CUSTOM = Path(settings.MEDIA_ROOT) / "certificates"; C.DESIGNS = C.CUSTOM / "designs"
from datetime import date
BORDER, C.NEW_FROM = C.NEW_FROM, date(2026, 1, 1)      # почти весь сценарий — про новый вид; граница проверяется отдельно
ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)
def png(color):
    b = io.BytesIO(); Image.new("RGB", (1754, 1240), color).save(b, "PNG"); b.seek(0); b.name = "x.png"; return b
tz = timezone.get_current_timezone()
def ev(title, m): return EcoProject.objects.create(title=title, region="tashkent_s", date=datetime(2026, m, 10, 10, tzinfo=tz), is_active=True, location_name="x")
u = TGUser.objects.create(tg_id=1, fullname="aziza rahimova")
aut, summ, win, nav = ev("Kuzgi plogging", 10), ev("Yozgi subbotnik", 7), ev("Qishki aksiya", 1), ev("Navro'z bayrami", 3)

# старый единственный шаблон переносится в «Kuz»
C.CUSTOM.mkdir(parents=True); Image.new("RGB", (1754, 1240), (200, 0, 0)).save(C.CUSTOM / "template.png")
(C.CUSTOM / "layout.json").write_text('{"name_y": 640}')
ds = {d["slug"]: d for d in C.designs()}
check((C.DESIGNS / "kuz" / "template.png").exists() and not C.has_template("kuz") and C.layout("kuz")["name_y"] == 552, "старый осенний PNG сохранён, но новый дизайн его заменил")
check(list(ds)[:4] == ["kuz", "qish", "bahor", "yoz"] and all(ds[k]["ready"] for k in ("kuz", "qish", "bahor", "yoz")) and not ds["qish"]["custom_png"], "4 сезона, у всех есть встроенный дизайн")
check(C.template_path("qish").name == "qish.png" and C.layout("qish")["name_color"] == "#0F3A38" and C.layout("qish")["body_show"], "❄️ Qish без PNG → встроенный зимний (свои цвета, абзац)")
(C.DESIGNS / "bahor").mkdir(parents=True, exist_ok=True); (C.DESIGNS / "bahor" / "layout.json").write_text('{"name_y": 111}')
check(C.layout("bahor")["name_y"] == 552, "старые координаты из админки не ломают новый встроенный дизайн")
C.save_layout({"name_y": 660}, "bahor"); check(C.layout("bahor")["name_y"] == 660, "правки для нового встроенного — применяются")
C.delete_design("bahor")

check(C.design_for(aut) == "kuz" and C.design_for(summ) == "yoz" and C.design_for(win) == "qish" and C.design_for(nav) == "bahor", "каждый сезон — свой встроенный дизайн")
C.save_template(png((255, 220, 0)), "yoz")
check(C.design_for(summ) == "yoz" and C.design_for(aut) == "kuz", "загрузили ☀️ Yoz → июльское мероприятие летнее, октябрьское осталось осенним")
pp = PP.objects.create(user=u, project=summ, status="attended")
check(C.render_for(pp).getpixel((10, 10)) == (255, 220, 0), "летний сертификат рисуется на летнем фоне")
pa = PP.objects.create(user=u, project=aut, status="attended")
check(C.render_for(pa).size == (3508, 2480) and C.render_for(pa).getpixel((2200, 60)) == (59, 36, 21), "осенний — на новом осеннем, 300 dpi")

# граница: последние мероприятия и все будущие — новый вид, более ранние — прежний
C.NEW_FROM = BORDER
def at(y, m, d, h=10): return EcoProject.objects.create(title="Plogging", region="tashkent_s", date=datetime(y, m, d, h, tzinfo=tz), is_active=True, location_name="x")
check([C.design_for(at(*x)) for x in ((2026, 9, 27, 9), (2026, 11, 4, 17), (2026, 11, 13, 23), (2026, 11, 14, 14), (2027, 4, 1))]
      == ["eski-kuz", "eski-kuz", "eski-kuz", "kuz", "bahor"], "до 14.11.2026 прежний вид, с этого дня новый")
old = PP.objects.create(user=u, project=at(2026, 9, 27, 9), status="attended")
check(C.render_for(old).getpixel((10, 10)) == (200, 0, 0) and C.layout("eski-kuz")["name_y"] == 640, "прежний вид берёт картинку и координаты, загруженные тогда в админке")
old = PP.objects.create(user=u, project=at(2026, 8, 9, 9), status="attended")
check(C.template_path("eski-yoz").parent.name == "old" and C.render_for(old).size == (1754, 1240) and C.layout("eski-yoz")["name_color"] == "#2F7D4F", "без своей картинки — прежний встроенный дизайн")
C.NEW_FROM = date(2026, 1, 1)

# новый встроенный дизайн: имя, оранжевая точка, QR
YOU = (255, 106, 61)
def you(im):      # где оранжевая точка на ладони
    im = im.crop((2140, 480, 3500, 2150)); w = im.width
    px = [i for i, p in enumerate(im.getdata()) if max(abs(p[0] - YOU[0]), abs(p[1] - YOU[1]), abs(p[2] - YOU[2])) < 3]
    return (sum(i % w for i in px) // len(px) // 8, sum(i // w for i in px) // len(px) // 8) if px else None
def cert(name="Aziza Rahimova", event="Plogging", person=7, slug="qish"):
    return C.render(name, "20.12.2026", "YQ-000001", slug=slug, event_title=event, person=person)
a = you(cert())
check(a and a == you(cert(name="Muhammadaziz Khabibullayev", event="Boshqa tadbir")), "оранжевая точка у человека всегда на одном месте")
check(a != you(cert(person=8)), "у другого человека — на другом")
paper = (246, 241, 231)
def clean(im):    # поля слева и полоса у ладони должны остаться пустыми
    return all(im.getpixel((x, y)) == paper for x in (60, 120, 170, 2070, 2110) for y in range(900, 2400, 4))
LONG = "Butunjahon atrof-muhitni muhofaza qilish kuniga bag'ishlangan Toshkent viloyati bo'ylab katta plogging marafoni " * 2
for nm in ("Oy", "Abdulhamidxoʻja Abdurahmonqulovxoʻjayev Muhammadsolihbek oʻgʻli", "Асалхўжа Ғуломжонова", "X" * 60):
    for evn in ("Plogging", LONG, "Y" * 150, (LONG * 2)[:255]):
        im = cert(nm, evn)
        assert clean(im), (nm, evn[:20])
        assert all(im.getpixel((x, y)) == paper for x in range(190, 2000, 7) for y in range(1916, 1940, 3)), evn[:20]   # текст не доходит до подписей
check(True, "длинные имена, кириллица и длинные названия не вылезают за поля")
check(C._name_font("O’ktam G‘ulom") == "s_name" and C._name_font("Ўктам") == "s_name_cyr", "кириллице — свой шрифт, без пустых квадратов")
check(C._plain("🚀 Toshkent | Plogging ♻️ 👨‍👩‍👧 №3") == "Toshkent | Plogging №3"
      and cert(event="🚀 Plogging").tobytes() == cert(event="Plogging").tobytes(), "эмодзи из названия не печатаются пустыми квадратами")
import zxingcpp
vu = C.verify_url(pa.id)
check(any(r.text == vu for r in zxingcpp.read_barcodes(C.render_for(pa).resize((1754, 1240)))), "QR читается и ведёт на проверку")
check(b"/MediaBox [ 0 0 84" in C.to_pdf(cert()) and len(C.to_pdf(cert())) < 3_000_000, "PDF — лист A4, меньше 3 МБ")

slug = C.create_design("Navro'z", "🌷")
C.save_template(png((0, 150, 0)), slug); C.save_meta(slug, months=[], events=[nav.id])
check(C.design_for(nav) == slug and C.design_for(aut) == "kuz", "особый дизайн «Navro'z» — только для своего мероприятия")
C.save_layout({"event_show": True, "event_y": 300, "event_size": 40}, slug)
img_off = C.render("Aziza", "01.01.2026", "YQ-1", slug="kuz", event_title="Navro'z bayrami")
img_on = C.render("Aziza", "01.01.2026", "YQ-1", slug=slug, event_title="Navro'z bayrami")
dark = lambda im: sum(1 for x in range(300, 830, 3) for y in range(270, 310, 3) if sum(im.getpixel((x, y))) < 200)
check(dark(img_on) > 20, "название мероприятия пишется, когда включено")

# админка
User.objects.create_superuser("adm", "a@a.uz", "pw"); c = Client(); c.login(username="adm", password="pw")
url = "/admin/app_telegram/projectparticipation/certificate/"
r = c.get(url + "?d=yoz"); html = r.content.decode()
check(r.status_code == 200 and "Yoz" in html and "Navro" in html and "cert-img" in html, "страница: вкладки сезонов и своих дизайнов")
check(c.get(url + "?d=yoz&preview=1&name_y=500").status_code == 200, "предпросмотр по дизайну")
c.post(url, {"d": "qish", "act": "save", "template": png((0, 0, 255)), "months": ["12", "1", "2"], "name_y": "620", "event_show": ""})
check(C.design_for(win) == "qish" and C.layout("qish")["name_y"] == 620, "загрузка ❄️ Qish через админку → январское мероприятие зимнее")
c.post(url, {"d": "yoz", "act": "save", "months": ["6", "7"], "events": ""})
check(C.meta("yoz")["months"] == [6, 7], "месяцы сезона меняются")
r = c.post(url, {"act": "new", "name": "Kitob kuni", "emoji": "📚"})
check(r.status_code == 302 and "kitob-kuni" in r["Location"], "➕ новый дизайн")
c.post(url, {"d": "qish", "act": "reset"}); check(C.design_for(win) == "qish" and C.template_path("qish").name == "qish.png", "↩ сброс ❄️ Qish → снова встроенный зимний")
c.post(url, {"d": slug, "act": "reset"}); check(slug not in [d["slug"] for d in C.designs()], "🗑 свой дизайн удалён")

# 🖨 сертификат на любое имя
check("cert-make" in c.get(url + "?d=bahor").content.decode(), "блок «🖨 Istalgan ism bilan sertifikat» на странице")
r = c.get(url, {"d": "bahor", "make": "1", "name": "aziza rahimova", "event": "Daraxt ekish", "date": "2026-10-20", "fmt": "pdf"})
check(r.status_code == 200 and r["Content-Type"] == "application/pdf" and r.content[:4] == b"%PDF"
      and "sertifikat_Aziza_Rahimova.pdf" in r["Content-Disposition"], "PDF на введённое имя (имя → «Aziza Rahimova»)")
r = c.get(url, {"d": "qish", "make": "1", "name": "Jasur Tursunov", "fmt": "jpg"})
check(r.status_code == 200 and r["Content-Type"] == "image/jpeg" and r.content[:2] == b"\xff\xd8", "JPG, дата по умолчанию — сегодня")
seen = {}
orig_render = C.render
def spy(name, date_text, number, lay=None, slug=None, event_title="", verify_url=""):
    seen.update(name=name, date=date_text, slug=slug, qr=(lay or {}).get("qr_show"), event=event_title)
    return orig_render(name, date_text, number, lay, slug=slug, event_title=event_title, verify_url=verify_url)
C.render = spy
c.get(url, {"d": "kuz", "make": "1", "name": "Dilnoza Karimova", "event": "Plogging", "date": "2026-10-20"})
C.render = orig_render
check(seen == {"name": "Dilnoza Karimova", "date": "20.10.2026", "slug": "kuz", "qr": False, "event": "Plogging"},
      "выбранный дизайн, дата 20.10.2026, мероприятие; без QR-проверки")
r = c.get(url, {"d": "kuz", "make": "1", "name": "   "})
check(r.status_code == 302, "пустое имя → назад с ошибкой, файл не отдаём")
check(c.get(url, {"d": "kuz", "preview": "1", "name": "Bekzod Aliyev"}).status_code == 200, "предпросмотр с введённым именем")
print(f"OK: {ok} проверок")

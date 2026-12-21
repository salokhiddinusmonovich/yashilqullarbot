"""🎁 Сторис-карточка «Мой 2026» — новый вид, в духе Spotify Wrapped.
Фото с мероприятий человека, огромная цифра, «тип волонтёра» как личный титул, минимум табличек.
Без Django: на вход готовые цифры и картинки, на выход Image 1080×1920."""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H = 1080, 1920
ASSETS = Path(__file__).parent / "cert_assets"
LIME, INK, CREAM, DEEP = (200, 241, 105), (10, 26, 18), (250, 247, 236), (13, 46, 31)

# личный титул: по числу мероприятий и серии месяцев
TYPES = [  # (условие, uz, ru, en)
    (lambda s: s["events"] >= 10, "Ko'cha qahramoni", "Герой улиц", "Street hero"),
    (lambda s: s["streak"] >= 3, "To'xtovsiz", "Без остановки", "Unstoppable"),
    (lambda s: s["events"] >= 5, "Sodiq safdosh", "Верный соратник", "Loyal teammate"),
    (lambda s: s["events"] >= 2, "Yashil kuch", "Зелёная сила", "Green force"),
    (lambda s: s["events"] == 1, "Ilk qadam", "Первый шаг", "First step"),
    (lambda s: True, "Kelajak volontyori", "Волонтёр будущего", "Future volunteer"),
]
L = {
    "my": {"uz": "MENING {y}-YILIM", "ru": "МОЙ {y} ГОД", "en": "MY {y}"},
    "iam": {"uz": "Men —", "ru": "Я —", "en": "I am a"},
    "events": {"uz": "tadbirda qatnashdim", "ru": "мероприятий с моим участием", "en": "events I joined"},
    "events0": {"uz": "volontyor biz bilan", "ru": "волонтёров с нами", "en": "volunteers with us"},
    "kg": {"uz": "kg chiqindi", "ru": "кг мусора", "en": "kg of litter"},
    "months": {"uz": "oy faol", "ru": "мес. активности", "en": "active months"},
    "top": {"uz": "hududimda", "ru": "в моём регионе", "en": "in my region"},
    "join": {"uz": "Sen ham qo'shil", "ru": "Присоединяйся", "en": "Join us"},
}
YEAR_FALLBACK = 2026


def t(k, lang, **kw):
    return L[k].get(lang, L[k]["uz"]).format(**kw)


def kind(s, lang) -> str:
    i = {"uz": 1, "ru": 2, "en": 3}.get(lang, 1)
    return next(row[i] for row in TYPES if row[0](s))


def f(w: int, size: int):
    font = ImageFont.truetype(str(ASSETS / "fonts" / "Montserrat.ttf"), size)
    font.set_variation_by_axes([w])
    return font


def serif(size: int):
    font = ImageFont.truetype(str(ASSETS / "fonts" / "PlayfairDisplay-Italic.ttf"), size)
    font.set_variation_by_axes([700])
    return font


def fit(d, text, w, size, max_w, maker=None):
    maker = maker or (lambda s: f(w, s))
    while size > 24 and d.textlength(text, font=maker(size)) > max_w:
        size -= 4
    return maker(size)


def cover(im: Image.Image, w: int, h: int, y_bias=0.4) -> Image.Image:
    return ImageOps.fit(im.convert("RGB"), (w, h), Image.LANCZOS, centering=(0.5, y_bias))


def num(v) -> str:
    return f"{round(v):,}".replace(",", " ")


def logo(size: int) -> Image.Image:
    im = Image.open(ASSETS / "logo.jpg").convert("RGB")
    im = ImageOps.fit(im, (size, size))
    m = Image.new("L", (size, size), 0); ImageDraw.Draw(m).ellipse((0, 0, size, size), fill=255)
    out = Image.new("RGBA", (size, size)); out.paste(im, (0, 0), m)
    return out


def gradient(w, h, stops):
    """Вертикальный градиент прозрачности: stops = [(y 0..1, alpha 0..255)] цвета DEEP."""
    col = Image.new("L", (1, 256))
    for y in range(256):
        p = y / 255
        for (a, va), (b, vb) in zip(stops, stops[1:]):
            if a <= p <= b:
                col.putpixel((0, y), int(va + (vb - va) * (p - a) / max(1e-6, b - a)))
    mask = col.resize((w, h), Image.BILINEAR)
    layer = Image.new("RGBA", (w, h), (*DEEP, 255)); layer.putalpha(mask)
    return layer


def stats_line(s, lang) -> list:
    out = []
    sh = s.get("share") or {}
    if sh.get("kg"):
        out.append((num(sh["kg"]), t("kg", lang)))
    if len(s.get("months") or []) >= 2:
        out.append((str(len(s["months"])), t("months", lang)))
    if s.get("top_pct") and (s.get("region_total") or 0) >= 5:
        out.append((f"TOP {s['top_pct']}%", t("top", lang)))
    return out[:2]


def header(img, d, lang, year, light=True):
    img.alpha_composite(logo(84), (72, 78))
    d.text((176, 120), "Yashil Qo'llar", font=f(800, 40), fill=CREAM if light else INK, anchor="lm")
    d.text((W - 72, 120), "@yashilqollarbot", font=f(600, 30), fill=(*(CREAM if light else INK), 200), anchor="rm")


# ── вариант A: фото на весь экран, огромная цифра снизу ──
def photo(s, lang, photos):
    img = Image.new("RGBA", (W, H), (*DEEP, 255))
    if photos:
        img.paste(cover(photos[0], W, int(H * .72), .35), (0, 0))
    img.alpha_composite(gradient(W, H, [(0, 150), (.18, 40), (.42, 70), (.66, 255), (1, 255)]))
    d = ImageDraw.Draw(img)
    header(img, d, lang, s["year"])
    y = 980
    d.text((72, y), t("my", lang, y=s["year"]), font=f(800, 40), fill=LIME)
    big = str(s["events"]) if s["events"] else num(s["community"]["volunteers"])
    d.text((60, y + 30), big, font=f(900, 420 if len(big) <= 2 else 260), fill=CREAM)
    d.text((72, y + 470), t("events" if s["events"] else "events0", lang), font=f(700, 48), fill=CREAM)
    # титул — салатовая плашка
    title = kind(s, lang)
    tf = fit(d, title, 900, 84, W - 220)
    tw = d.textlength(title, font=tf)
    d.text((72, y + 572), t("iam", lang), font=f(600, 40), fill=(*CREAM, 200))
    d.rounded_rectangle((60, y + 630, 60 + tw + 64, y + 630 + 118), radius=28, fill=LIME)
    d.text((92, y + 689), title, font=tf, fill=INK, anchor="lm")
    x = 72
    for v, lbl in stats_line(s, lang):
        d.text((x, 1800), v, font=f(900, 54), fill=LIME, anchor="ls")
        x2 = x + d.textlength(v, font=f(900, 54)) + 14
        d.text((x2, 1800), lbl, font=f(600, 30), fill=(*CREAM, 210), anchor="ls")
        x = x2 + d.textlength(lbl, font=f(600, 30)) + 48
    d.text((72, 1868), s["name"], font=fit(d, s["name"], 700, 34, W - 144), fill=(*CREAM, 170), anchor="ls")
    return img.convert("RGB")


# ── вариант B: постер на салатовом фоне, фото в круге, жирная типографика ──
def poster(s, lang, photos):
    img = Image.new("RGBA", (W, H), (*LIME, 255))
    d = ImageDraw.Draw(img)
    header(img, d, lang, s["year"], light=False)
    d.text((60, 190), str(s["year"]), font=f(900, 330), fill=INK)
    if photos:
        r = 520
        ph = cover(photos[0], r, r, .4); m = Image.new("L", (r, r), 0); ImageDraw.Draw(m).ellipse((0, 0, r, r), fill=255)
        ring = Image.new("RGBA", (r + 28, r + 28)); ImageDraw.Draw(ring).ellipse((0, 0, r + 27, r + 27), fill=INK)
        img.alpha_composite(ring, (W - r - 60, 560)); img.paste(ph, (W - r - 46, 574), m)
    big = str(s["events"]) if s["events"] else num(s["community"]["volunteers"])
    d.text((60, 600), big, font=f(900, 360 if len(big) <= 2 else 220), fill=INK)
    lbl = t("events" if s["events"] else "events0", lang)
    words, line, lines = lbl.split(), "", []
    for w_ in words:
        if d.textlength((line + " " + w_).strip(), font=f(800, 56)) > 440:
            lines.append(line); line = w_
        else:
            line = (line + " " + w_).strip()
    lines.append(line)
    for k, ln in enumerate(lines):
        d.text((68, 1010 + k * 64), ln, font=f(800, 56), fill=INK)
    d.text((68, 1290), t("iam", lang), font=f(700, 48), fill=INK)
    title = kind(s, lang)
    d.rectangle((0, 1370, W, 1580), fill=INK)
    d.text((W // 2, 1475), title.upper(), font=fit(d, title.upper(), 900, 120, W - 120), fill=LIME, anchor="mm")
    x = 68
    for v, l2 in stats_line(s, lang):
        d.text((x, 1650), v, font=f(900, 80), fill=INK)
        d.text((x, 1750), l2, font=f(700, 32), fill=INK)
        x += 480
    d.text((W - 68, 1868), s["name"], font=fit(d, s["name"], 700, 34, 600), fill=INK, anchor="rs")
    return img.convert("RGB")


# ── вариант C: тёмный, три полароида вразброс, титул курсивом ──
def polaroid(s, lang, photos):
    img = Image.new("RGBA", (W, H), (*DEEP, 255))
    glow = Image.new("RGBA", (W, H)); ImageDraw.Draw(glow).ellipse((200, 150, 1300, 1150), fill=(*LIME, 60))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(160)))
    d = ImageDraw.Draw(img)
    header(img, d, lang, s["year"])
    spots = [(120, 300, -9), (520, 260, 7), (300, 620, -2)]
    for k, im in enumerate((photos or [])[:3]):
        x, y, a = spots[k]
        pw, ph = 460, 520
        card = Image.new("RGBA", (pw + 40, ph + 120), (*CREAM, 255))
        card.paste(cover(im, pw, ph, .4), (20, 20))
        sh = Image.new("RGBA", (card.width + 80, card.height + 80)); ImageDraw.Draw(sh).rectangle((40, 50, card.width + 40, card.height + 50), fill=(0, 0, 0, 120))
        sh = sh.filter(ImageFilter.GaussianBlur(18)).rotate(a, expand=True, resample=Image.BICUBIC)
        rc = card.rotate(a, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(sh, (x - 40, y - 30)); img.alpha_composite(rc, (x, y))
    d = ImageDraw.Draw(img)
    y = 1330
    big = str(s["events"]) if s["events"] else num(s["community"]["volunteers"])
    d.text((72, y), big, font=f(900, 240), fill=LIME)
    bw = d.textlength(big, font=f(900, 240))
    lbl = t("events" if s["events"] else "events0", lang)
    d.text((72 + bw + 30, y + 70), t("my", lang, y=s["year"]), font=f(800, 34), fill=(*CREAM, 190))
    d.text((72 + bw + 30, y + 120), lbl, font=fit(d, lbl, 700, 44, W - bw - 180), fill=CREAM)
    title = kind(s, lang)
    d.text((72, y + 300), f"{t('iam', lang)} {title}", font=fit(d, f"{t('iam', lang)} {title}", 0, 96, W - 144, serif), fill=CREAM)
    d.text((72, 1868), s["name"], font=fit(d, s["name"], 700, 34, W - 144), fill=LIME, anchor="ls")
    return img.convert("RGB")


VARIANTS = {"photo": photo, "poster": poster, "polaroid": polaroid}


def render(s: dict, lang: str = "uz", photos: list | None = None, variant: str = "photo") -> Image.Image:
    return VARIANTS.get(variant, photo)(s, lang, photos or [])


# ═══════════ второй заход: не плитки, а коллаж и «микстейп» ═══════════
import random

CORAL, PAPER, PINK = (255, 112, 84), (244, 238, 224), (255, 182, 193)
L.update({
    "top": {"uz": "Mening tadbirlarim", "ru": "Мои мероприятия", "en": "My events"},
    "times": {"uz": "TADBIR", "ru": "МЕРОПРИЯТИЙ", "en": "EVENTS"},
    "was": {"uz": "Bu yil men", "ru": "В этом году я", "en": "This year I was"},
})


def grain(img, amount=18):
    n = Image.effect_noise(img.size, 64).point(lambda v: 128 + (v - 128) * amount // 64)
    layer = Image.merge("RGBA", (n, n, n, Image.new("L", img.size, 26)))
    img.alpha_composite(layer)


def torn(im, w, h, seed, tilt):
    """Фото «вырвано» из журнала: рваные края, белая кайма, скотч сверху, тень."""
    rnd = random.Random(seed)
    pad = 22
    card = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    pts, step = [], 18
    for x in range(0, w + pad * 2 + 1, step): pts.append((x, rnd.randint(0, 10)))
    for y in range(0, h + pad * 2 + 1, step): pts.append((w + pad * 2 - rnd.randint(0, 10), y))
    for x in range(w + pad * 2, -1, -step): pts.append((x, h + pad * 2 - rnd.randint(0, 10)))
    for y in range(h + pad * 2, -1, -step): pts.append((rnd.randint(0, 10), y))
    m = Image.new("L", card.size, 0); ImageDraw.Draw(m).polygon(pts, fill=255)
    base = Image.new("RGBA", card.size, (255, 255, 255, 255)); base.paste(cover(im, w, h, .4), (pad, pad))
    card.paste(base, (0, 0), m)
    tape = Image.new("RGBA", (190, 54), (255, 250, 220, 150))
    card.alpha_composite(tape.rotate(rnd.uniform(-8, 8), expand=True, resample=Image.BICUBIC), (card.width // 2 - 100, -6))
    sh = Image.new("RGBA", (card.width + 60, card.height + 60)); sh.paste((0, 0, 0, 90), (30, 40), m)
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    out = Image.new("RGBA", sh.size); out.alpha_composite(sh); out.alpha_composite(card, (30, 30))
    return out.rotate(tilt, expand=True, resample=Image.BICUBIC)


def sticker(text_top, text_big, d_size, fill, ink, tilt):
    s = d_size
    im = Image.new("RGBA", (s, s)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, s - 1, s - 1), fill=fill)
    d.ellipse((14, 14, s - 15, s - 15), outline=(*ink, 255), width=4)
    d.text((s // 2, s // 2 - 10), text_big, font=fit(d, text_big, 900, int(s * .42), s - 70), fill=ink, anchor="mm")
    d.text((s // 2, s // 2 + s * .26), text_top, font=fit(d, text_top, 800, 34, s - 90), fill=ink, anchor="mm")
    return im.rotate(tilt, expand=True, resample=Image.BICUBIC)


def scribble_underline(d, x0, x1, y, color, width=10):
    pts = [(x0 + (x1 - x0) * k / 20, y + math.sin(k * .9) * 6) for k in range(21)]
    d.line(pts, fill=color, width=width, joint="curve")


def outline_text(d, xy, text, font, color, width=4):
    d.text(xy, text, font=font, fill=(*PAPER, 255), stroke_width=width, stroke_fill=color)


# ── D: скрапбук — бумага, вырванные фото на скотче, стикер, подпись от руки ──
def scrapbook(s, lang, photos):
    img = Image.new("RGBA", (W, H), (*PAPER, 255))
    d = ImageDraw.Draw(img)
    outline_text(d, (34, 150), str(s["year"]), f(900, 330), (*DEEP, 255), 4)
    img.alpha_composite(logo(70), (72, 90)); d.text((160, 125), "Yashil Qo'llar", font=f(800, 36), fill=INK, anchor="lm")
    spots = [(60, 330, 620, 470, -6), (450, 640, 560, 420, 5), (90, 960, 520, 380, -3)]
    for k, im in enumerate((photos or [])[:3]):
        x, y, w, h, a = spots[k]
        img.alpha_composite(torn(im, w, h, k + 7, a), (x, y))
    big = str(s["events"]) if s["events"] else num(s["community"]["volunteers"])
    img.alpha_composite(sticker(t("times", lang) if s["events"] else t("events0", lang).upper(), big, 330, LIME, INK, 12), (690, 330))
    d = ImageDraw.Draw(img)
    d.text((72, 1430), t("was", lang), font=serif(64), fill=INK)
    title = kind(s, lang)
    tf = fit(d, title, 900, 130, W - 144)
    d.text((66, 1520), title, font=tf, fill=DEEP)
    tw = d.textlength(title, font=tf)
    scribble_underline(d, 70, 70 + tw, 1520 + tf.size + 18, CORAL, 12)
    titles = [x for x in (s.get("titles") or [])][-3:]
    y = 1720
    for k, tt in enumerate(reversed(titles)):
        tt = " ".join(tt.replace("|", "·").split())[:34]
        d.text((72, y), f"{k + 1}", font=f(900, 40), fill=CORAL)
        d.text((120, y + 4), tt, font=f(700, 34), fill=INK)
        y += 52
    d.text((W - 72, 1880), s["name"], font=fit(d, s["name"], 700, 30, 520), fill=(*INK, 160), anchor="rs")
    grain(img)
    return img.convert("RGB")


# ── E: микстейп — цветные блоки, огромный титул во всю ширину, «топ» как в Wrapped ──
def mixtape(s, lang, photos):
    img = Image.new("RGBA", (W, H), (*DEEP, 255))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 1180, W, H), fill=LIME)
    # волна-разделитель
    d.polygon([(0, 1180)] + [(x, 1180 + math.sin(x / 70) * 22) for x in range(0, W + 1, 10)] + [(W, 1180), (W, 1140), (0, 1140)], fill=DEEP)
    img.alpha_composite(logo(70), (72, 80)); d.text((160, 115), "Yashil Qo'llar", font=f(800, 36), fill=CREAM, anchor="lm")
    d.text((W - 72, 115), str(s["year"]), font=f(900, 44), fill=LIME, anchor="rm")
    d.text((72, 230), t("was", lang), font=serif(70), fill=CREAM)
    words = kind(s, lang).upper().split()
    y = 330
    for w_ in words:
        ft = fit(d, w_, 900, 300, W - 130)
        d.text((60, y), w_, font=ft, fill=LIME)
        y += int(ft.size * .92)
    if photos:
        r = 360
        ph = cover(photos[0], r, r, .4); m = Image.new("L", (r, r), 0); ImageDraw.Draw(m).ellipse((0, 0, r, r), fill=255)
        ring = Image.new("RGBA", (r + 30, r + 30)); ImageDraw.Draw(ring).ellipse((0, 0, r + 29, r + 29), fill=CORAL)
        img.alpha_composite(ring.rotate(0), (W - r - 70, 890)); img.paste(ph, (W - r - 55, 905), m)
    big = str(s["events"]) if s["events"] else num(s["community"]["volunteers"])
    d.text((66, 800), big, font=f(900, 260), fill=CREAM)
    d.text((76, 1110), t("times", lang) if s["events"] else t("events0", lang).upper(), font=f(800, 44), fill=CREAM, anchor="ls")
    d.text((72, 1270), t("top", lang).upper(), font=f(800, 36), fill=DEEP)
    y = 1340
    ph2 = (photos or [])[1:4] or (photos or [])[:1]
    titles = [x for x in (s.get("titles") or [])][-3:][::-1] or ["Yashil Qo'llar"]
    for k, tt in enumerate(titles[:3]):
        d.text((72, y + 40), str(k + 1), font=f(900, 70), fill=DEEP, anchor="lm")
        if ph2:
            th = cover(ph2[k % len(ph2)], 96, 96, .4); mm = Image.new("L", (96, 96), 0); ImageDraw.Draw(mm).rounded_rectangle((0, 0, 95, 95), 18, fill=255)
            img.paste(th, (140, y - 8), mm)
        tt = " ".join(tt.replace("|", "·").split())
        d.text((262, y + 40), tt[:30], font=fit(d, tt[:30], 800, 42, W - 340), fill=INK, anchor="lm")
        y += 130
    d.text((72, 1868), s["name"], font=fit(d, s["name"], 800, 32, 560), fill=DEEP, anchor="ls")
    d.text((W - 72, 1868), "@yashilqollarbot", font=f(700, 30), fill=DEEP, anchor="rs")
    grain(img, 14)
    return img.convert("RGB")


VARIANTS.update({"scrapbook": scrapbook, "mixtape": mixtape})

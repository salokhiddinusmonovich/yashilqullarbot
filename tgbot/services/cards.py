"""
🖼 Картинки бота в стиле сайта: ладонь из точек, снег, ели, гирлянда.

Фон — готовый файл tgbot/assets/cards/<сцена>-<сезон>.webp (собраны из деталей сайта, см. _generate/README.md),
слова и числа поверх него пишет Pillow. Сезон меняется сам: новый год (20.12–10.01), зима, весна, лето, осень.

    await cards.send(message, "invite", caption, lang=lang, bonus=10)      # картинка с подписью
Не получилось нарисовать или отправить картинку — уходит обычный текст: человек без ответа не остаётся.
Общие картинки загружаются в Telegram один раз (photo_cache), личные (профиль) рисуются каждый раз.
"""
import asyncio
import hashlib
import logging
from datetime import date
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from aiogram.types import InputFile
from aiogram.utils import exceptions
from PIL import Image, ImageDraw, ImageFont, ImageOps

from app_telegram.season import get_season
from . import photo_cache

log = logging.getLogger(__name__)
DIR = Path(__file__).resolve().parents[1] / "assets" / "cards"
VERSION = 1                    # поменяли фоны или расположение — увеличить, иначе Telegram отдаст старую картинку
CAPTION_MAX = 1024
# цвета сайта: --yq-* в src/tailwind.css
INK, MUTED, LEAF, TEAL, ACCENT = "#141414", "#57554d", "#1f6b46", "#0f8280", "#cf4018"
CREAM, LIME, SOFT, LINE = "#efeade", "#93cc1c", "#a9ada3", "#c9c3b3"
LEVELS = (0, 150, 300)         # как tgbot/i18n.py rank_label

SLOGAN = {"uz": "barqaror kelajak sari\nkichik qadamlar", "ru": "маленькие шаги\nк устойчивому будущему",
          "en": "small steps toward\na sustainable future"}
WORDS = {
    "invite": {"uz": "Do'stingizni olib keling", "ru": "Приведите друга", "en": "Bring a friend"},
    "invite_sub": {"uz": "do'stingiz birinchi marta\ntadbirga kelganda", "ru": "когда друг впервые придёт\nна мероприятие", "en": "when they come\nto their first event"},
    "events": {"uz": "Tadbirlar", "ru": "Мероприятия", "en": "Events"},
    "about": {"uz": "volontyor butun O'zbekistonda", "ru": "волонтёров по всему Узбекистану", "en": "volunteers across Uzbekistan"},
    "qr": {"uz": "Tadbirda koordinatorga ko'rsating", "ru": "Покажите координатору на мероприятии", "en": "Show it to the coordinator at the event"},
    "next": {"uz": "«{level}» darajasigacha yana {n}", "ru": "до уровня «{level}» ещё {n}", "en": "{n} more to reach “{level}”"},
    "top": {"uz": "eng yuqori daraja", "ru": "самый высокий уровень", "en": "the highest level"},
}


def season(d: date | None = None) -> str:
    d = d or date.today()
    if (d.month == 12 and d.day >= 20) or (d.month == 1 and d.day <= 10):      # как isFestiveSeason на сайте
        return "newyear"
    return get_season(d)


def _ru(n: int, one: str, few: str, many: str) -> str:
    if 11 <= n % 100 <= 14:
        return many
    return one if n % 10 == 1 else few if 2 <= n % 10 <= 4 else many


def points_word(n: int, lang: str) -> str:
    if lang == "ru":
        return _ru(n, "балл", "балла", "баллов")
    return "ball" if lang == "uz" else "point" if n == 1 else "points"


def events_word(n: int, lang: str) -> str:
    if lang == "ru":
        return _ru(n, "мероприятие", "мероприятия", "мероприятий")
    return "ta tadbir" if lang == "uz" else "event" if n == 1 else "events"


# ─────────────────────────── рисование ───────────────────────────

@lru_cache(maxsize=64)
def _font(size: int, weight: int = 700):
    return ImageFont.truetype(str(DIR / "fonts" / f"Onest-{weight}.ttf"), size)


def _canvas(scene: str, when: str | None = None):
    img = Image.open(DIR / f"{scene}-{when or season()}.webp").convert("RGB")
    return img, ImageDraw.Draw(img)


def _fit(text: str, size: int, weight: int, width: int, least: int = 24):
    """Самый крупный кегль, при котором строка помещается. Не помещается и мелким — обрезаем."""
    while size > least and _font(size, weight).getlength(text) > width:
        size -= 2
    font = _font(size, weight)
    if font.getlength(text) > width:
        while text and font.getlength(text + "…") > width:
            text = text[:-1]
        text = text.rstrip() + "…"
    return text, font


def _text(d, xy, text, size, fill, weight=700, width=None, anchor="ls", gap=1.28):
    """Текст по базовой линии. Перенос строк — только явный \\n."""
    x, y = xy
    for line in text.split("\n"):
        line, font = _fit(line, size, weight, width) if width else (line, _font(size, weight))
        d.text((x, y), line, font=font, fill=fill, anchor=anchor)
        y += round(size * gap)
    return y


def _out(img) -> BytesIO:
    buf = BytesIO()
    img.save(buf, "JPEG", quality=90)
    buf.seek(0)
    buf.name = "yashil-qollar.jpg"
    return buf


def hello(lang, when=None):
    img, d = _canvas("hello", when)
    _text(d, (84, 610), SLOGAN[lang], 46, TEAL, width=600)
    return _out(img)


def invite(lang, bonus, when=None):
    img, d = _canvas("invite", when)
    text, font = _fit(WORDS["invite"][lang], 100, 800, 1120)
    d.text((76, 215), text, font=font, fill=INK, anchor="ls")
    d.text((76 + font.getlength(text) + 6, 215), ".", font=font, fill=ACCENT, anchor="ls")
    _text(d, (80, 330), f"+{bonus} {points_word(bonus, lang)}", 60, LEAF, 800, width=380)
    _text(d, (80, 392), WORDS["invite_sub"][lang], 36, MUTED, 500, width=430)
    return _out(img)


def events(lang, when=None):
    img, d = _canvas("events", when)
    text, font = _fit(WORDS["events"][lang], 118, 800, 1080)
    d.text((76, 205), text, font=font, fill=INK, anchor="ls")
    d.text((76 + font.getlength(text) + 6, 205), ".", font=font, fill=ACCENT, anchor="ls")
    return _out(img)


def about(lang, count, when=None):
    img, d = _canvas("about", when)
    _text(d, (72, 250), count, 170, LEAF, 800, width=800)
    _text(d, (80, 325), WORDS["about"][lang], 44, INK, width=800)
    return _out(img)


def _avatar(photo: str | None, name: str, size: int):
    mask = Image.new("L", (size * 2, size * 2), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 2 - 1, size * 2 - 1), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    try:
        face = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
        face = ImageOps.fit(face, (size, size), Image.LANCZOS, centering=(0.5, 0.35))
    except Exception:                    # фото нет или файл потерялся — первые буквы имени
        face = Image.new("RGB", (size, size), LEAF)
        letters = "".join(w[0] for w in name.split()[:2] if w[0].isalpha()).upper()
        ImageDraw.Draw(face).text((size / 2, size / 2), letters, font=_font(round(size * .4)), fill="#ffffff", anchor="mm")
    return face, mask


def profile(lang, name, line, balance, attended, levels, photo=None, when=None):
    """levels — названия трёх уровней по порядку. Точки показывают путь до следующего."""
    img, d = _canvas("profile", when)
    face, mask = _avatar(photo, name, 190)
    d.ellipse((74, 114, 276, 316), fill="#fffdf8")
    img.paste(face, (80, 120), mask)
    words = name.split()
    rows = [name] if _font(58).getlength(name) <= 650 or len(words) < 2 else [words[0], " ".join(words[1:])]
    y = 200 if len(rows) == 1 else 180
    for row in rows:
        _text(d, (310, y), row, 58, INK, 800, width=650)
        y += 66
    _text(d, (312, y - 10), line, 32, MUTED, 500, width=650)

    _text(d, (72, 560), str(balance), 220, LEAF, 800, width=700)
    x = 72 + min(700, _font(220, 800).getlength(str(balance))) + 28
    _text(d, (x, 490), points_word(balance, lang), 50, INK)
    _text(d, (x, 556), f"{attended} {events_word(attended, lang)}", 40, MUTED, 500)

    i = max(k for k, need in enumerate(LEVELS) if max(balance, 0) >= need)
    _text(d, (80, 660), levels[i], 40, INK, width=330)
    if i + 1 < len(LEVELS):
        done = max(0, balance - LEVELS[i]) / (LEVELS[i + 1] - LEVELS[i])
        note = WORDS["next"][lang].format(level=levels[i + 1], n=LEVELS[i + 1] - balance)
    else:
        done, note = 1, WORDS["top"][lang]
    n, full = 30, round(done * 30)
    for k in range(n):
        cx = 92 + k * 26
        d.ellipse((cx - 9, 694, cx + 9, 712), fill=LEAF if k < full else LINE)
    _text(d, (80, 764), note, 32, MUTED, 500, width=800)
    return _out(img)


def qr(lang, link, name="", when=None):
    import qrcode
    img, d = _canvas("qr", when)
    code = qrcode.QRCode(box_size=1, border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    code.add_data(link)
    code.make(fit=True)
    pic = code.make_image(fill_color="black", back_color="white").convert("L")
    side = 540 // pic.width * pic.width                      # целое число пикселей на клетку: края чёткие
    pic = ImageOps.colorize(pic.resize((side, side), Image.NEAREST), "#0f3a38", "#ffffff")
    img.paste(pic, (540 - side // 2, 690 - side // 2))
    if name:
        text, font = _fit(name, 54, 800, 820)
        d.text((540, 1095), text, font=font, fill=INK, anchor="ms")
    text, font = _fit(WORDS["qr"][lang], 34, 500, 860)
    d.text((540, 1152), text, font=font, fill=MUTED, anchor="ms")
    return _out(img)


SCENES = {f.__name__: f for f in (hello, invite, events, about, profile, qr)}
PERSONAL = {"profile"}                             # меняются с каждым баллом — file_id не запоминаем


# ─────────────────────────── отправка ───────────────────────────

def _key(scene, kw) -> str:
    return f"card:{VERSION}:{scene}:{season()}:" + hashlib.md5(repr(sorted(kw.items())).encode()).hexdigest()[:16]


async def send_to(bot, chat_id: int, scene: str, caption: str, reply_markup=None, **kw):
    """Картинка с подписью. Ошибки «заблокировал бота» и т.п. пробрасываем: их считает вызывающий."""
    key, sent = None if scene in PERSONAL else _key(scene, kw), None
    fits = len(caption) <= CAPTION_MAX
    args = dict(caption=caption if fits else None, reply_markup=reply_markup if fits else None)
    known = key and photo_cache.get(key)
    if known:
        try:
            sent = await bot.send_photo(chat_id, known, **args)
        except exceptions.BadRequest:                        # file_id протух — нарисуем заново
            known = None
    if not known:
        try:
            pic = await asyncio.to_thread(SCENES[scene], **kw)
            sent = await bot.send_photo(chat_id, InputFile(pic, filename="yashil-qollar.jpg"), **args)
            if key and getattr(sent, "photo", None):
                photo_cache.put(key, sent.photo[-1].file_id)
        except (exceptions.Unauthorized, exceptions.RetryAfter):
            raise
        except Exception:
            log.exception("card %s", scene)
            fits = False
    if not fits:
        sent = await bot.send_message(chat_id, caption, reply_markup=reply_markup, disable_web_page_preview=True)
    return sent


async def send(message, scene: str, caption: str, reply_markup=None, **kw):
    return await send_to(message.bot, message.chat.id, scene, caption, reply_markup, **kw)

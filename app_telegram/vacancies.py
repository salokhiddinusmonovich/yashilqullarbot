"""
💼 Вакансии сайта: отклик с формы /vacancies уходит через бота всем, у кого роль Founder.
В базе ничего не храним (схему не меняем): сообщение в Telegram и есть заявка.
"""
import html
import re

from django.core.cache import cache

ROLES = ("brand_face", "coordinator", "mobilograph", "smm", "designer", "other")
ROLE_NAMES = {
    "uz": {"brand_face": "Brand Face", "coordinator": "Hududiy koordinator", "mobilograph": "Mobilograf", "smm": "SMM va kontent",
           "designer": "Dizayner", "other": "Boshqa yo'nalish"},
    "ru": {"brand_face": "Brand Face", "coordinator": "Региональный координатор", "mobilograph": "Мобилограф", "smm": "SMM и контент",
           "designer": "Дизайнер", "other": "Другое направление"},
    "en": {"brand_face": "Brand Face", "coordinator": "Regional coordinator", "mobilograph": "Mobilographer", "smm": "SMM and content",
           "designer": "Designer", "other": "Something else"},
}
LABELS = {
    "uz": ("💼 Saytdan yangi ariza", "Yo'nalish", "Ism", "Aloqa", "Yosh", "Hudud", "O'zi haqida", "Portfolio"),
    "ru": ("💼 Новый отклик с сайта", "Направление", "Имя", "Связь", "Возраст", "Регион", "О себе", "Портфолио"),
    "en": ("💼 New application from the website", "Role", "Name", "Contact", "Age", "Region", "About", "Portfolio"),
}
PER_MINUTE, PER_HOUR = 1, 5


class Invalid(Exception):
    def __init__(self, field):
        super().__init__(field)
        self.field = field


def clean(data: dict) -> dict:
    """Проверка формы. Ошибка — Invalid(имя_поля), чтобы сайт подсветил нужное поле."""
    from .models import TGUser
    s = lambda k, n: re.sub(r"\s+", " ", str(data.get(k) or "")).strip()[:n]
    out = {"role": s("role", 20), "name": s("name", 80), "contact": s("contact", 64), "region": s("region", 20),
           "about": str(data.get("about") or "").strip()[:1500], "link": s("link", 200), "age": s("age", 3)}
    if out["role"] not in ROLES:
        raise Invalid("role")
    if len(out["name"]) < 2:
        raise Invalid("name")
    if not re.fullmatch(r"@?[A-Za-z0-9_]{4,32}|\+?[\d\s()-]{7,20}", out["contact"]):
        raise Invalid("contact")
    if out["age"] and not (out["age"].isdigit() and 12 <= int(out["age"]) <= 70):
        raise Invalid("age")
    if out["region"] and out["region"] not in TGUser.Region.values:
        raise Invalid("region")
    if len(out["about"]) < 20:
        raise Invalid("about")
    if out["link"] and not re.match(r"https?://\S+$", out["link"]):
        raise Invalid("link")
    return out


def allowed(ip: str) -> bool:
    """Не чаще раза в минуту и пяти раз в час с одного адреса."""
    if not cache.add(f"vac:m:{ip}", 1, 60 // PER_MINUTE):
        return False
    key = f"vac:h:{ip}"
    cache.add(key, 0, 3600)
    try:
        return cache.incr(key) <= PER_HOUR
    except ValueError:
        return True


def text_for(a: dict, lang: str) -> str:
    from .models import TGUser
    L, R = LABELS.get(lang, LABELS["ru"]), ROLE_NAMES.get(lang, ROLE_NAMES["ru"])
    e = html.escape
    contact = a["contact"]
    if re.fullmatch(r"@?[A-Za-z0-9_]{4,32}", contact):
        contact = f"@{contact.lstrip('@')}"
    rows = [f"<b>{L[0]}</b>", "", f"{L[1]}: <b>{e(R[a['role']])}</b>", f"{L[2]}: {e(a['name'])}", f"{L[3]}: {e(contact)}"]
    if a["age"]:
        rows.append(f"{L[4]}: {e(a['age'])}")
    if a["region"]:
        rows.append(f"{L[5]}: {e(TGUser.Region(a['region']).label)}")
    rows += ["", f"{L[6]}:", e(a["about"])]
    if a["link"]:
        rows += ["", f"{L[7]}: {e(a['link'])}"]
    return "\n".join(rows)


def founders() -> list[int]:
    from .models import TGUser
    return list(TGUser.objects.filter(role=TGUser.Role.FOUNDER, tg_id__isnull=False).values_list("tg_id", flat=True))


def send(a: dict) -> int:
    """Всем основателям, каждому на его языке бота. Возвращает, скольким отправлено."""
    from tgbot.services.lang import lang_of_sync
    from .telegram import send_in_background
    ids = founders()
    send_in_background([(i, text_for(a, lang_of_sync(i))) for i in ids])
    return len(ids)

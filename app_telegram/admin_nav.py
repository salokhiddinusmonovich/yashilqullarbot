"""
Меню админки (templates/admin/yq_nav.html): разделы, свои страницы (скриншоты, отчёт, сертификаты…) и счётчики «ждёт проверки».
Показываем только то, на что у человека есть права: модели берём из списка самой Django.
"""
from django.core.cache import cache
from django.urls import reverse

from .i18n import trn

# раздел → пункты: имя модели или (адрес, подпись, иконка, счётчик)
PAGE = "admin:app_telegram_projectparticipation_"
MENU = (
    ("grp_events", ("EcoProject", "ProjectParticipation", (PAGE + "report", "nav_report", "report", ""),
                    (PAGE + "certificate", "nav_cert", "cert", ""), "EventFeedback")),
    ("grp_check", ((PAGE + "proofs", "nav_proofs", "shot", "proofs"), (PAGE + "spots", "nav_spots", "pin", "spots"))),
    ("grp_people", ("TGUser", "TeamMemberYashilQullar")),
    ("grp_site", ("Article", "Tag", "Partner", (PAGE + "assistant", "nav_ai", "chat", ""))),
)
ICONS = {"EcoProject": "calendar", "ProjectParticipation": "check", "EventFeedback": "star", "TGUser": "people",
         "TeamMemberYashilQullar": "team", "Article": "post", "Tag": "tag", "Partner": "heart"}
TABS = ("home", "calendar", "shot", "people")          # нижняя панель на телефоне


def counters() -> dict:
    """Сколько скриншотов и мест ждут решения. Кэш минуту: меню есть на каждой странице."""
    n = cache.get("yq_nav_counters")
    if n is None:
        from . import proofs, spots
        n = {}
        for key, read in (("proofs", lambda: len(proofs.all_proofs("new"))), ("spots", lambda: spots.counts().get("new", 0))):
            try:
                n[key] = read()
            except Exception:                            # Redis не ответил: меню важнее счётчика
                n[key] = 0
        cache.set("yq_nav_counters", n, 60)
    return n


def build(request, app_list) -> dict:
    models = {m["object_name"]: m for app in app_list for m in app["models"] if m.get("admin_url")}
    pages = "ProjectParticipation" in models
    n = counters() if pages else {}
    used, groups = set(), []

    def model(name):
        used.add(name)
        m = models[name]
        return {"title": str(m["name"]), "url": m["admin_url"], "icon": ICONS.get(name, "gear"), "n": 0}

    for key, items in MENU:
        rows = []
        for x in items:
            if isinstance(x, str):
                if x in models:
                    rows.append(model(x))
            elif pages:
                url, title, icon, counter = x
                rows.append({"title": trn(title), "url": reverse(url), "icon": icon, "n": n.get(counter, 0)})
        if rows:
            groups.append({"title": trn(key), "rows": rows})
    service = [model(name) for name in models if name not in used]
    home = {"title": trn("nav_home"), "url": reverse("admin:index"), "icon": "home", "n": 0}

    # подсвечиваем самый точный адрес: «Отчёт» лежит внутри адреса «Участников»
    every = [home] + [r for g in groups for r in g["rows"]] + service
    here = [r for r in every if (request.path == r["url"] if r is home else request.path.startswith(r["url"]))]
    if here:
        max(here, key=lambda r: len(r["url"]))["on"] = True
    tabs = {r["icon"]: r for r in every if r["icon"] in TABS}
    return {
        "home": home, "groups": groups, "service": service, "service_open": any(r.get("on") for r in service),
        "tabs": [tabs[t] | ({"title": trn("grp_people")} if t == "people" else {}) for t in TABS if t in tabs],
        "search": models["TGUser"]["admin_url"] if "TGUser" in models else "",
    }

"""
Меню админки (templates/admin/yq_nav.html): разделы, свои страницы (отчёт, сертификаты…).
Показываем только то, на что у человека есть права: модели берём из списка самой Django.
"""
from django.urls import reverse

from .i18n import trn

# раздел → пункты: имя модели или (адрес, подпись, иконка)
PAGE = "admin:app_telegram_projectparticipation_"
MENU = (
    ("grp_events", ("EcoProject", "ProjectParticipation", (PAGE + "report", "nav_report", "report"),
                    (PAGE + "certificate", "nav_cert", "cert"), "EventFeedback")),
    ("grp_people", ("TGUser", "TeamMemberYashilQullar")),
    ("grp_site", ("Article", "Tag", "Partner", (PAGE + "assistant", "nav_ai", "chat"))),
)
ICONS = {"EcoProject": "calendar", "ProjectParticipation": "check", "EventFeedback": "star", "TGUser": "people",
         "TeamMemberYashilQullar": "team", "Article": "post", "Tag": "tag", "Partner": "heart"}
TABS = ("home", "calendar", "check", "people")          # нижняя панель на телефоне


def build(request, app_list) -> dict:
    models = {m["object_name"]: m for app in app_list for m in app["models"] if m.get("admin_url")}
    pages = "ProjectParticipation" in models
    used, groups = set(), []

    def model(name):
        used.add(name)
        m = models[name]
        return {"title": str(m["name"]), "url": m["admin_url"], "icon": ICONS.get(name, "gear")}

    for key, items in MENU:
        rows = []
        for x in items:
            if isinstance(x, str):
                if x in models:
                    rows.append(model(x))
            elif pages:
                url, title, icon = x
                rows.append({"title": trn(title), "url": reverse(url), "icon": icon})
        if rows:
            groups.append({"title": trn(key), "rows": rows})
    service = [model(name) for name in models if name not in used]
    home = {"title": trn("nav_home"), "url": reverse("admin:index"), "icon": "home"}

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

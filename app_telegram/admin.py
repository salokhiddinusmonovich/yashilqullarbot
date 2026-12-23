import asyncio
import logging
from datetime import datetime, timedelta
from html import escape
from pathlib import Path

from aiogram import Bot
from asgiref.sync import async_to_sync
from django.conf import settings
from django import forms
from django.contrib import admin, messages
from django.contrib.admin.helpers import ActionForm
from django.db.models import Count, Q
from django.utils import timezone
from django.utils.html import format_html
from import_export import resources
from import_export.admin import ExportMixin
from import_export.fields import Field
from modeltranslation.admin import TranslationAdmin

from tgbot.i18n import t as bot_t, role_label
from tgbot.services.lang import lang_of_sync, langs_of_sync
from .i18n import tr, trn
from .telegram import send_in_background
from .thumbs import thumb_rel_url
from .models import (
    TGUser, TeamMemberYashilQullar, ProjectParticipation, ProjectNotification,
    EcoProject, EcoProjectImage, Partner,
    Article, Tag, LoginToken, EventFeedback, ArticleImage,
)

logger = logging.getLogger(__name__)

# Токен один на весь проект — из settings.py (тот же BOT_TOKEN из .env,
# что и у самого бота), иначе после перевыпуска токена уведомления
# отсюда молча падали бы с 401.
BOT_TOKEN = settings.TELEGRAM_BOT_TOKEN

# Гифка к поздравлению с ролью — необязательна: нет файла → просто текст.
ROLE_PROMOTION_GIF = Path(__file__).resolve().parent.parent / "tgbot" / "assets" / "role_promotion.gif"


# ─────────────────────────── отправка в Telegram ───────────────────────────

async def send_role_promotion_notification(user_id, text):
    # Без try/except: ошибка должна долететь до save_model(), чтобы админ
    # увидел РЕАЛЬНУЮ причину ("бот заблокирован" и т.п.), а не ложное "✅".
    bot = Bot(token=BOT_TOKEN)
    try:
        if ROLE_PROMOTION_GIF.exists():
            with open(ROLE_PROMOTION_GIF, 'rb') as gif:
                await bot.send_animation(user_id, gif, caption=text, parse_mode="HTML")
        else:
            await bot.send_message(user_id, text, parse_mode="HTML")
    finally:
        await (await bot.get_session()).close()


def _badge(text, color, bg=None):
    return format_html(
        '<span class="yq-badge" style="--c:{};--bg:{}">{}</span>', color, bg or f"{color}1f", text,
    )


# ─────────────────────────── участники ───────────────────────────

class ParticipationResource(resources.ModelResource):
    username = Field(attribute='user__username', column_name='Telegram Username')
    fullname = Field(attribute='user__fullname', column_name='F.I.SH (Имя)')
    phone = Field(attribute='user__phone', column_name='Telefon')
    experience = Field(attribute='user__experience', column_name='Tajribasi (Опыт)')
    photo_url = Field(column_name='Rasm (Ссылка на фото)')
    project_name = Field(attribute='project__title', column_name='Loyiha nomi')

    class Meta:
        model = ProjectParticipation
        fields = ('username', 'fullname', 'phone', 'experience', 'photo_url', 'project_name', 'status')
        export_order = fields

    def get_queryset(self):
        return super().get_queryset().select_related('user', 'project')

    def dehydrate_photo_url(self, obj):
        if obj.user and obj.user.photo:
            server_url = "http://173.249.19.32:8000"
            return f"{server_url}{obj.user.photo.url}"
        return "—"


STATUS_COLORS = {'pending': '#b7791f', 'approved': '#2e6b8a', 'attended': '#1f6b46', 'rejected': '#b4532a'}


class MoveActionForm(ActionForm):
    """Поле рядом с выпадающим списком действий — для «перенести на другое мероприятие»."""
    target_project = forms.ModelChoiceField(
        queryset=EcoProject.objects.order_by('-date'), required=False, label=tr('move_target'),
    )


@admin.register(ProjectParticipation)
class ProjectParticipationAdmin(ExportMixin, admin.ModelAdmin):
    resource_class = ParticipationResource
    action_form = MoveActionForm
    # кнопка «📋 Отчёт: кто пришёл» над списком (рядом с «Экспорт»)
    change_list_template = "admin/app_telegram/projectparticipation/change_list.html"

    def get_urls(self):
        from django.urls import path
        return [
            path('report/', self.admin_site.admin_view(self.report_view), name='app_telegram_projectparticipation_report'),
            path('certificate/', self.admin_site.admin_view(self.certificate_view), name='app_telegram_projectparticipation_certificate'),
            path('assistant/', self.admin_site.admin_view(self.assistant_view), name='app_telegram_projectparticipation_assistant'),
            path('spots/', self.admin_site.admin_view(self.spots_view), name='app_telegram_projectparticipation_spots'),
            path('proofs/', self.admin_site.admin_view(self.proofs_view), name='app_telegram_projectparticipation_proofs'),
        ] + super().get_urls()

    def certificate_view(self, request):
        """🎓 Дизайны сертификатов: сезоны (🍂❄️🌸☀️) и свои; PNG из Canva, месяцы, координаты, живой предпросмотр."""
        from django.core.exceptions import PermissionDenied
        from django.http import HttpResponse, HttpResponseRedirect
        from django.template.response import TemplateResponse
        from . import certificates as C

        if not request.user.is_superuser and not self.has_change_permission(request):
            raise PermissionDenied
        all_designs = C.designs()
        slugs = [d["slug"] for d in all_designs]
        slug = request.GET.get("d") or request.POST.get("d") or C.FALLBACK
        if slug not in slugs:
            slug = C.FALLBACK
        here = f"{request.path}?d={slug}"
        lay = C.layout(slug)

        if request.GET.get("preview"):
            q = dict(lay)
            for k, v in C.DEFAULT_LAYOUT.items():
                if k in request.GET:
                    try:
                        q[k] = (request.GET[k] in ("1", "true", "on")) if isinstance(v, bool) else type(v)(request.GET[k])
                    except ValueError:
                        pass
            name = C.display_name(request.GET.get("name", "")) if request.GET.get("name", "").strip() else "Muhammadaziz Khabibullayev"
            img = C.render(name, timezone.localdate().strftime("%d.%m.%Y"), "YQ-001043", q,
                           slug=slug, event_title=request.GET.get("event", "").strip() or "Daraxt ekish — Yunusobod")
            return HttpResponse(C.to_jpg(img, max_w=1200), content_type="image/jpeg")

        if request.GET.get("make"):
            # 🖨 сертификат на любое имя (вручную): без QR — у такого сертификата нет записи об участии для проверки
            name = C.display_name(request.GET.get("name", ""))
            if name == "—":
                self.message_user(request, trn("cert_make_noname"), messages.ERROR)
                return HttpResponseRedirect(here)
            raw_date = request.GET.get("date", "").strip()
            try:
                date_text = datetime.strptime(raw_date, "%Y-%m-%d").strftime("%d.%m.%Y") if raw_date else timezone.localdate().strftime("%d.%m.%Y")
            except ValueError:
                date_text = raw_date
            q = dict(lay, qr_show=False)
            img = C.render(name, date_text, request.GET.get("number", "").strip(), q, slug=slug,
                           event_title=request.GET.get("event", "").strip())
            import re as _re
            base = _re.sub(r"[^\w\-]+", "_", name, flags=_re.UNICODE).strip("_")[:40] or "sertifikat"
            if request.GET.get("fmt") == "jpg":
                resp = HttpResponse(C.to_jpg(img, quality=92), content_type="image/jpeg")
                resp["Content-Disposition"] = f'attachment; filename="sertifikat_{base}.jpg"'
            else:
                resp = HttpResponse(C.to_pdf(img), content_type="application/pdf")
                resp["Content-Disposition"] = f'attachment; filename="sertifikat_{base}.pdf"'
            return resp

        if request.method == "POST":
            act = request.POST.get("act")
            if act == "announce":
                self._announce_past(request)
                return HttpResponseRedirect(here)
            if act == "new":
                new = C.create_design(request.POST.get("name", "").strip(), request.POST.get("emoji", "").strip() or "🎨")
                return HttpResponseRedirect(f"{request.path}?d={new}")
            if act == "reset":
                C.delete_design(slug)
                self.message_user(request, trn("cert_reset_done"))
                return HttpResponseRedirect(request.path if slug not in C.SEASONS else here)
            f = request.FILES.get("template")
            if f:
                try:
                    C.save_template(f, slug)
                except Exception:
                    self.message_user(request, trn("cert_bad_file"), messages.ERROR)
                    return HttpResponseRedirect(here)
            data = {k: request.POST.get(k) for k in C.DEFAULT_LAYOUT
                    if not isinstance(C.DEFAULT_LAYOUT[k], bool) and request.POST.get(k) not in (None, "")}
            data["show_number"] = bool(request.POST.get("show_number"))
            data["event_show"] = bool(request.POST.get("event_show"))
            data["body_show"] = bool(request.POST.get("body_show"))
            try:
                C.save_layout(data, slug)
            except ValueError:
                pass
            import re as _re
            events = [int(x) for x in _re.findall(r"\d+", request.POST.get("events", ""))]
            C.save_meta(slug, months=request.POST.getlist("months"), events=events)
            self.message_user(request, trn("cert_saved"))
            return HttpResponseRedirect(here)

        labels = {"x": trn("cert_x"), "y": trn("cert_y"), "size": trn("cert_size"), "color": trn("cert_color"), "max_w": trn("cert_maxw")}
        groups = []
        labels.update({"line": trn("cert_line"), "lines": trn("cert_lines"), "text": trn("cert_body_text")})
        for title, prefix in ((trn("cert_name"), "name_"), (trn("cert_date"), "date_"), (trn("cert_number"), "number_"),
                              (trn("cert_body"), "body_"), (trn("cert_event"), "event_")):
            fs = [(k, labels.get(k.split("_", 1)[1], k), lay[k],
                   "color" if k.endswith("color") else "textarea" if isinstance(v, str) else "number")
                  for k, v in C.DEFAULT_LAYOUT.items() if k.startswith(prefix) and not isinstance(v, bool)]
            groups.append((title, prefix, fs))
        cur = next(d for d in all_designs if d["slug"] == slug)
        month_names = ["Yan", "Fev", "Mar", "Apr", "May", "Iyn", "Iyl", "Avg", "Sen", "Okt", "Noy", "Dek"]
        ctx = {
            **self.admin_site.each_context(request), "title": trn("cert_title"), "opts": self.model._meta,
            "designs": all_designs, "cur": cur, "slug": slug, "groups": groups,
            "show_number": lay.get("show_number"), "event_show": lay.get("event_show"), "body_show": lay.get("body_show"),
            "months": [(i + 1, n, (i + 1) in cur.get("months", [])) for i, n in enumerate(month_names)],
            "events_text": ", ".join(str(x) for x in cur.get("events", [])),
            "recent_events": list(EcoProject.objects.order_by('-date').values('id', 'title', 'date')[:12]),
        }
        return TemplateResponse(request, "admin/yq_certificate.html", ctx)

    def spots_view(self, request):
        """📍 Iflos joylar: карта + список сообщений волонтёров, смена статуса (автору — сообщение и баллы)."""
        from django.core.exceptions import PermissionDenied
        from django.http import HttpResponseRedirect
        from django.template.response import TemplateResponse
        from django.utils.translation import get_language
        from tgbot.i18n import t as bt, region_label
        from . import spots as SP

        if not self.has_view_permission(request):
            raise PermissionDenied
        lang = (get_language() or "ru")[:2]
        lang = lang if lang in ("uz", "ru", "en") else "ru"
        if request.method == "POST":
            if not self.has_change_permission(request):
                raise PermissionDenied
            sid, act = int(request.POST.get("id") or 0), request.POST.get("act")
            s = SP.get(sid)
            if s:
                event, pts = None, 0
                if act == "event":
                    event, pts = SP.create_event(sid)
                elif act in ("accepted", "rejected", "duplicate", "cleaned"):
                    s, pts = SP.set_status(sid, act, reason="other" if act == "rejected" else "")
                s = SP.get(sid)
                if s.get("tg"):
                    send_in_background([(s["tg"], SP.author_text(s, pts, "", event, langs_of_sync([s["tg"]]).get(s["tg"]) or "uz"))])
                self.message_user(request, trn("spots_done"))
                if event:
                    return HttpResponseRedirect(f"../../ecoproject/{event.id}/change/")
            return HttpResponseRedirect(request.get_full_path())

        st = request.GET.get("st", "new")
        reg = request.GET.get("region", "")
        items = SP.all_spots()
        counts = {k: sum(1 for x in items if x["status"] == k) for k in SP.STATUSES}
        if st in SP.STATUSES:
            items = [x for x in items if x["status"] == st]
        if reg:
            items = [x for x in items if x.get("region") == reg]
        rows = []
        for x in items[:200]:
            from datetime import datetime, timezone as dt_tz
            rows.append({**x, "pics": [{"s": SP.photo_url(p, 400), "f": SP.photo_url(p)} for p in x["photos"]],
                         "after_pics": [{"s": SP.photo_url(p, 200), "f": SP.photo_url(p)} for p in x["after"]],
                         "region_label": region_label(x["region"], lang) if x.get("region") else "—",
                         "status_label": bt(f"spot_st_{x['status']}", lang), "size_label": bt(f"spot_size_{x['size']}", lang),
                         "kind_label": bt(f"spot_kind_{x['kind']}", lang), "access_label": bt(f"spot_acc_{x['access']}", lang),
                         "date": timezone.localtime(datetime.fromtimestamp(x["created"], tz=dt_tz.utc)), "maps": SP.maps_links(x["lat"], x["lon"])})
        import json as _json
        ctx = {
            **self.admin_site.each_context(request), "title": trn("spots_title"), "opts": self.model._meta,
            "rows": rows, "st": st, "region": reg, "total": sum(counts.values()),
            "tabs": [(k, bt(f"spot_st_{k}", lang), counts[k]) for k in SP.STATUSES],
            "regions": [(c, region_label(c, lang)) for c in TGUser.Region.values],
            "acts": [(k, bt(f"spot_st_{k}", lang)) for k in ("accepted", "cleaned", "rejected", "duplicate")],
            "event_label": bt("spot_m_event", lang),
            "points": _json.dumps([{"id": r["id"], "lat": r["lat"], "lon": r["lon"], "st": r["status"], "t": r["status_label"],
                                    "img": r["pics"][0]["s"] if r["pics"] else ""} for r in rows]),
        }
        return TemplateResponse(request, "admin/yq_spots.html", ctx)

    def proofs_view(self, request):
        """📸 Скриншоты волонтёров по людям. Решают только модераторы скриншотов: вход в админку не говорит, кто это в Telegram,
        поэтому сначала человек один раз за сеанс подтверждает в боте «это я» (proofs.admin_token)."""
        from datetime import datetime, timezone as dt_tz
        from django.core.exceptions import PermissionDenied
        from django.http import HttpResponseRedirect
        from django.template.response import TemplateResponse
        from django.utils.translation import get_language
        from tgbot.i18n import t as bt
        from . import proofs as PF

        if not self.has_view_permission(request):
            raise PermissionDenied
        lang = (get_language() or "ru")[:2]
        lang = lang if lang in ("uz", "ru", "en") else "ru"
        ses = request.session
        tg = PF.admin_confirmed(ses.get("proof_token", ""))
        if tg:
            ses["proof_mod"] = tg
            del ses["proof_token"]
        me = TGUser.objects.filter(tg_id=ses["proof_mod"]).first() if ses.get("proof_mod") else None
        me = me if PF.can_moderate(me) else None
        if request.method == "POST":
            if not me or not self.has_change_permission(request):
                raise PermissionDenied
            ses["proof_note"] = self._proofs_act(request, me)
            return HttpResponseRedirect(request.get_full_path())

        link = ""
        if not me and self.has_change_permission(request):
            ses["proof_token"] = PF.admin_token(request.user.get_username(), ses.get("proof_token", ""))
            link = f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}?start=adm_{ses['proof_token']}"
        groups = PF.people(PF.all_proofs())
        nick = dict(TGUser.objects.filter(tg_id__in=[g[0]["tg"] for g in groups if g[0]["tg"]]).values_list("tg_id", "username"))

        who = dict(TGUser.objects.filter(tg_id__in={p["revoked_by"] or p["handled_by"] for g in groups for p in g} - {0}).values_list("tg_id", "fullname"))

        def row(p):
            at = int(p.get("decided_at") or 0)
            return {**p, "by": who.get(p["revoked_by"] or p["handled_by"], ""),
                    "decided": timezone.localtime(datetime.fromtimestamp(at, tz=dt_tz.utc)) if at else None, "small": PF.photo_url(p["photo"], 500), "full": PF.photo_url(p["photo"]),
                    "date": timezone.localtime(datetime.fromtimestamp(p["created"], tz=dt_tz.utc)),
                    "label": trn("proofs_closed") if p["closed"] else bt(f"proof_st_{p['status']}", lang),
                    "can": bool(me) and PF.can_moderate(me, p)}

        # что показать на каждой вкладке: свои скриншоты вкладки и, для сравнения, уже одобренные того же человека
        pick = {
            "new": lambda g: [p for p in g if p["status"] == "new" and not p["repeat"]],
            "repeats": lambda g: [p for p in g if p["status"] == "new" and p["repeat"]],
            "extra": lambda g: [p for p in g if p["status"] == "approved"][1:],
            "approved": lambda g: [p for p in g if p["status"] == "approved"],
            "rejected": lambda g: [p for p in g if p["status"] in ("rejected", "revoked")],
        }
        st = request.GET.get("st")
        st = st if st in pick else "new"
        out = []
        for g in groups:
            items = pick[st](g)
            if not items:
                continue
            paid = [p for p in g if p["status"] == "approved"]
            if st == "repeats":
                first = {p["repeat"]["id"]: p["repeat"] for p in items}
            elif st == "extra":
                first = {paid[0]["id"]: paid[0]}
            else:
                first = {}
            p = g[0]
            out.append({"name": p.get("name") or p["tg"], "tg": p["tg"], "nick": (nick.get(p["tg"]) or p.get("username") or "").lstrip("@"),
                        "first": [row(x) for x in first.values()], "items_": [row(x) for x in items], "paid": paid if st == "new" else [],
                        "ids": ", ".join(f"#{x['id']}" for x in paid), "wide": len(items) + len(first) > 1})
        out.sort(key=lambda g: not g["wide"])            # сначала те, у кого несколько скриншотов
        return TemplateResponse(request, "admin/yq_proofs.html", {
            **self.admin_site.each_context(request), "title": trn("proofs_title"), "opts": self.model._meta, "st": st,
            "groups": out[:100], "link": link, "me": me, "note": ses.pop("proof_note", ""), "points": PF.POINTS,
            "tabs": [(k, trn(f"proofs_tab_{k}"), sum(len(f(g)) for g in groups)) for k, f in pick.items()],
        })

    def _proofs_act(self, request, me) -> str:
        """Кнопки страницы скриншотов. → что получилось, одной строкой."""
        from tgbot.handlers.proofs import after_admin
        from . import proofs as PF
        from .telegram import run_with_bot_in_background
        act, by = request.POST.get("act"), me.tg_id
        ids = [int(x) for x in request.POST.getlist("id") if x.isdigit()]
        found = [p for p in map(PF.get, ids) if p and PF.can_moderate(me, p)]
        done, closed, late = [], [], []

        def put(result, to):
            p, now = result
            (to if now else late).append(p)
            return now

        if act == "back":
            for p in found:
                PF.keep(p["id"])
            return trn("proofs_note_back", ids=", ".join(f"#{p['id']}" for p in found))
        for p in found:
            if act in ("approve", "approve_one"):
                if put(PF.decide(p["id"], True, by), done) and act == "approve_one":
                    for q in PF.of_person(p["uid"], p["tg"]):
                        if q["status"] == "new" and q["id"] != p["id"]:
                            put(PF.decide(q["id"], False, by, closed=True), closed)
            elif act == "reject":
                put(PF.decide(p["id"], False, by), done)
            elif act == "close":
                put(PF.decide(p["id"], False, by, closed=True), closed)
            elif act == "revoke":
                put(PF.revoke(p["id"], by), done)
        if done or closed:
            run_with_bot_in_background(lambda bot: after_admin(bot, done, closed))
        names = lambda items: ", ".join(f"#{p['id']}" for p in items)
        parts = [trn(f"proofs_note_{'approve' if act == 'approve_one' else act}", ids=names(done))] if done else []
        parts += [trn("proofs_note_close", ids=names(closed))] if closed else []
        parts += [trn("proofs_note_late", ids=names(late))] if late else []
        return " ".join(parts)

    def assistant_view(self, request):
        """🤖 Что знает ИИ-помощник: свои заметки (media/assistant/extra.txt) + то, что берётся из базы."""
        from django.core.exceptions import PermissionDenied
        from django.http import HttpResponseRedirect
        from django.template.response import TemplateResponse
        from tgbot.services import ai

        if not request.user.is_superuser and not self.has_change_permission(request):
            raise PermissionDenied
        path = ai.extra_path()
        if request.method == "POST":
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text((request.POST.get("extra") or "").strip()[:6000], encoding="utf-8")
            self.message_user(request, trn("ai_saved"))
            return HttpResponseRedirect(request.path)
        try:
            extra = path.read_text(encoding="utf-8")
        except OSError:
            extra = ""
        ctx = {**self.admin_site.each_context(request), "title": trn("ai_title"), "opts": self.model._meta,
               "extra": extra, "info": ai._project_info_sync(), "enabled": ai.enabled()}
        return TemplateResponse(request, "admin/yq_assistant.html", ctx)

    def _announce_past(self, request):
        from tgbot.services.lang import _sclient
        try:
            if not _sclient().set("cert:announced", 1, nx=True):
                self.message_user(request, trn("cert_announce_already"), messages.WARNING)
                return
        except Exception:
            pass
        rows = (ProjectParticipation.objects.filter(status='attended', user__tg_id__isnull=False)
                .values_list('user__tg_id').annotate(n=Count('id')))
        rows = list(rows)
        langs = langs_of_sync([tg for tg, _ in rows])
        send_in_background([(tg, bot_t("cert_past", langs.get(tg), n=n)) for tg, n in rows])
        self.message_user(request, trn("cert_announce_done", n=len(rows)))


    def report_view(self, request):
        """Отчёт «кто пришёл»: период + регион → таблица на странице и Excel (app_telegram/reports.py)."""
        from django.core.exceptions import PermissionDenied
        from django.http import HttpResponse
        from django.template.response import TemplateResponse
        from django.utils.dateparse import parse_date
        from django.utils.translation import get_language
        from tgbot.i18n import t as bt
        from . import reports

        if not self.has_view_permission(request):
            raise PermissionDenied
        lang = (get_language() or "ru")[:2]
        lang = lang if lang in ("uz", "ru", "en") else "ru"
        g = request.GET
        period = g.get("period", "today")
        region = g.get("region", "all")
        if region not in reports.REGION_CHOICES:
            region = "all"
        if period == "custom":
            d_from = parse_date(g.get("from") or "")
            d_to = parse_date(g.get("to") or "") or d_from
            d_from = d_from or d_to
            if d_from and d_to and d_from > d_to:
                d_from, d_to = d_to, d_from
        else:
            period = period if period in reports.PERIODS else "today"
            d_from, d_to = reports.period_range(period)
        regions = reports.region_codes(region)
        parts = reports.attendance(d_from, d_to, regions)
        events = reports.event_summary(d_from, d_to, regions)
        ptxt = reports.period_text(d_from, d_to, lang)
        rtxt = reports.region_choice_label(region, lang)

        if g.get("download"):
            title = f"{bt('rep_sheet_people', lang)} · {ptxt} · {rtxt}"
            buf = reports.build_xlsx(parts, events, lang, title, reports.no_shows(d_from, d_to, regions))
            resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            resp["Content-Disposition"] = f'attachment; filename="{reports.filename(d_from, d_to, region)}"'
            return resp

        q = request.GET.copy(); q["download"] = "1"
        ctx = {
            **self.admin_site.each_context(request),
            "title": trn("rep_title"), "opts": self.model._meta,
            "periods": [(p, bt(f"rep_p_{p}", lang)) for p in reports.PERIODS],
            "regions": [(r, reports.region_choice_label(r, lang)) for r in reports.REGION_CHOICES],
            "period": period, "region": region,
            "d_from": d_from.isoformat() if d_from else "", "d_to": d_to.isoformat() if d_to else "",
            "ptxt": ptxt, "rtxt": rtxt,
            "parts": parts[:100], "more": max(0, len(parts) - 100),
            "n_checkins": len(parts), "n_people": len({pp.user_id for pp in parts}),
            "events": events, "n_events": sum(1 for e in events if e.attended),
            "headers": bt("rep_people_headers", lang), "eheaders": bt("rep_event_headers", lang),
            "download_qs": q.urlencode(),
        }
        return TemplateResponse(request, "admin/yq_report.html", ctx)

    list_display = ('display_face', 'get_fullname', 'get_project_title', 'colored_status', 'applied_at')
    # регион волонтёра — чтобы быстро найти «самаркандцев на ташкентском мероприятии»
    list_filter = (('project', admin.RelatedOnlyFieldListFilter), 'status', 'user__region', 'applied_at')
    search_fields = ('user__fullname', 'user__username', 'user__phone', 'project__title')
    autocomplete_fields = ['user', 'project']
    actions = ['make_attended_with_msg', 'make_rejected', 'move_to_project']

    # СКОРОСТЬ: раньше 500 строк на страницу и без select_related —
    # это ~1000 отдельных SQL-запросов (юзер + проект на каждую строку)
    # и 500 фото за раз. Теперь 1 запрос и 100 строк.
    list_select_related = ('user', 'project')
    list_per_page = 100
    show_full_result_count = False
    ordering = ('-applied_at',)

    @admin.display(description=tr('f_status'), ordering='status')
    def colored_status(self, obj):
        return _badge(obj.get_status_display(), STATUS_COLORS.get(obj.status, '#6e6a63'))

    @admin.display(description=tr('project'), ordering='project__title')
    def get_project_title(self, obj):
        return obj.project.title

    @admin.display(description=tr('col_face'))
    def display_face(self, obj):
        if obj.user and obj.user.photo:
            try:
                return format_html(
                    '<img src="{}" width="44" height="44" loading="lazy" class="yq-avatar"/>', obj.user.photo.url
                )
            except Exception:
                pass
        initial = (obj.user.fullname or "?")[:1].upper() if obj.user else "?"
        return format_html('<span class="yq-avatar yq-avatar--empty">{}</span>', initial)

    @admin.display(description=tr('f_fullname'), ordering='user__fullname')
    def get_fullname(self, obj):
        return obj.user.fullname

    @admin.action(description=tr('act_attended'))
    def make_attended_with_msg(self, request, queryset):
        to_notify, already = [], 0
        for obj in queryset.select_related('user', 'project'):
            if obj.status == 'attended':
                already += 1
                continue
            obj.status = 'attended'
            obj.save()  # +10 баллов внутри ProjectParticipation.save()
            if obj.user.tg_id:
                to_notify.append(obj)

        langs = langs_of_sync([o.user.tg_id for o in to_notify])
        msgs = []
        for obj in to_notify:
            obj.user.refresh_from_db(fields=['balance'])
            lang = langs.get(obj.user.tg_id)
            msgs.append((obj.user.tg_id, bot_t(
                "attended_notify", lang, project=escape(obj.project.title), balance=obj.user.balance,
            )))
        if msgs:
            send_in_background(msgs)

        self.message_user(request, trn("msg_attended", n=len(to_notify)))
        if already:
            self.message_user(request, trn("msg_already", n=already), messages.WARNING)

    @admin.action(description=tr('act_move'))
    def move_to_project(self, request, queryset):
        from . import services
        target = None
        tid = request.POST.get('target_project')
        if tid:
            target = EcoProject.objects.filter(pk=tid).first()
        if not target:
            self.message_user(request, trn("msg_pick_target"), messages.ERROR)
            return
        moved = services.move_participations(queryset, target)
        attended = [u for u, was_attended in moved if was_attended and u.tg_id]
        langs = langs_of_sync([u.tg_id for u in attended])
        msgs = []
        for u in attended:
            u.refresh_from_db(fields=['balance'])
            msgs.append((u.tg_id, bot_t("attended_moved", langs.get(u.tg_id), project=escape(target.title), balance=u.balance)))
        if msgs:
            send_in_background(msgs)
        self.message_user(request, trn("msg_moved", n=len(moved), title=target.title))

    @admin.action(description=tr('act_rejected'))
    def make_rejected(self, request, queryset):
        n = 0
        for obj in queryset.select_related('user'):
            obj.status = 'rejected'
            obj.save()
            n += 1
        self.message_user(request, trn("msg_rejected", n=n))


# ─────────────────────────── пользователи ───────────────────────────

ROLE_COLORS = {
    'volunteer': '#6e6a63', 'coordinator': '#2e6b8a', 'main_coordinator': '#34558b',
    'head_coordinator': '#6b4a86', 'mobilograph': '#b4532a', 'organizer': '#2f7d6b',
    'it': '#9b3b5c', 'Founder': '#a87412',
}


@admin.register(TGUser)
class TGUserAdmin(admin.ModelAdmin):
    change_form_template = "admin/app_telegram/tguser/change_form.html"
    list_display = ('fullname', 'colored_role', 'region_badge', 'phone', 'visits', 'balance', 'created', 'is_admin')
    list_filter = ('region', 'occupation', 'role', 'auth_provider', 'is_admin')
    search_fields = ('fullname', 'username', 'email', 'phone', 'tg_id', 'district')
    list_editable = ('is_admin',)
    list_per_page = 50
    show_full_result_count = False
    exclude = ('age',)                      # возраст считается от даты рождения
    readonly_fields = ('current_age',)
    fieldsets = (
        (tr('fs_person'), {'fields': ('fullname', 'photo', 'birth_date', 'current_age', 'region', 'district', 'occupation', 'education_place', 'experience', 'bio')}),
        (tr('fs_contacts'), {'fields': ('phone', 'username', 'email', 'tg_id')}),
        (tr('fs_volunteer'), {'fields': ('role', 'balance')}),
        (tr('fs_access'), {'fields': ('is_admin', 'is_tester', 'auth_provider', 'password')}),
    )

    @admin.display(description=tr('f_age'))
    def current_age(self, obj):
        return obj.current_age or '—'

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_visits=Count('participations', filter=Q(participations__status='attended')))

    @admin.display(description=tr('col_visits'), ordering='_visits')
    def visits(self, obj):
        return obj._visits

    def render_change_form(self, request, context, *args, obj=None, **kwargs):
        """Над формой — чем человек занимается: баллы по источникам, место, последние начисления."""
        if obj:
            from . import dashboard
            d = dashboard.user_dashboard(obj)
            context["yq_user"] = {
                "balance": obj.balance, "place": d["place"], "month": d["month"], "pending": d["pending"],
                "sources": [{**s, "title": trn(f"src_{s['kind']}")} for s in d["sources"]],
                "ledger": [{**x, "title": x["title"] or trn(f"src_{x['kind']}"), "date": datetime.fromisoformat(x["date"])} for x in d["ledger"][:8]],
            }
        return super().render_change_form(request, context, *args, obj=obj, **kwargs)

    @admin.display(description=tr('f_role'), ordering='role')
    def colored_role(self, obj):
        color = ROLE_COLORS.get(obj.role, '#6e6a63')
        return format_html('<span class="yq-badge" style="--c:{}">{}</span>', color, obj.get_role_display())

    @admin.display(description=tr('f_region'), ordering='region')
    def region_badge(self, obj):
        if not obj.region:
            return format_html('<span style="color:var(--body-quiet-color)">—</span>')
        return _badge(obj.get_region_display(), '#1f6b46')

    # Уведомление юзеру, когда админ меняет ему роль из карточки
    # (на его языке). На демоцию в волонтёры — не шлём.
    def save_model(self, request, obj, form, change):
        old_role = None
        if change and obj.pk:
            old_role = TGUser.objects.filter(pk=obj.pk).values_list('role', flat=True).first()

        super().save_model(request, obj, form, change)

        if change and obj.tg_id and old_role and old_role != obj.role and obj.role != TGUser.Role.VOLUNTEER:
            lang = lang_of_sync(obj.tg_id)
            text = bot_t("role_promo", lang, role=role_label(obj.role, lang))
            try:
                async_to_sync(send_role_promotion_notification)(obj.tg_id, text)
                self.message_user(request, trn("msg_role_sent", name=obj.fullname))
            except Exception as e:
                self.message_user(request, trn("msg_role_failed", e=e), messages.WARNING)


# ─────────────────────────── мероприятия ───────────────────────────

class EcoProjectImageInline(admin.TabularInline):
    model = EcoProjectImage
    extra = 1


class EcoProjectForm(forms.ModelForm):
    """Форма мероприятия + его итоги (хранятся в app_telegram/impact.py, без новых колонок в базе)."""
    res_kg = forms.FloatField(required=False, min_value=0, max_value=1_000_000, label=tr('f_res_kg'))
    res_bags = forms.IntegerField(required=False, min_value=0, max_value=1_000_000, label=tr('f_res_bags'))
    res_trees = forms.IntegerField(required=False, min_value=0, max_value=1_000_000, label=tr('f_res_trees'))

    class Meta:
        model = EcoProject
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            from . import impact
            res = impact.get(self.instance.pk)
            for k in impact.KINDS:
                self.initial[f"res_{k}"] = res.get(k) or None


@admin.register(EcoProject)
class EcoProjectAdmin(admin.ModelAdmin):
    form = EcoProjectForm
    search_fields = ('title',)
    list_display = ('title', 'date', 'region', 'location_name', 'registered', 'attended', 'has_group', 'is_active')
    list_filter = ('is_active', 'region', 'date')
    list_editable = ('is_active',)
    inlines = [EcoProjectImageInline]
    actions = ['remind_local_users', 'send_certificates_now', 'download_certificates_zip']
    ordering = ('-date',)
    exclude = ('likes_count',)     # лайков больше нет, колонка осталась в базе

    def get_fieldsets(self, request, obj=None):
        names = [f for f in self.get_fields(request, obj) if not f.startswith("res_")]
        when = [f for f in ("date", "region", "location_name", "max_participants", "chat_link", "is_active") if f in names]
        return [(tr('fs_about'), {"fields": [f for f in names if f not in when]}), (tr('fs_when'), {"fields": when}),
                (tr('res_title'), {"fields": (("res_kg", "res_bags", "res_trees"),), "description": tr('res_hint')})]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        from . import impact
        # только то, что поменяли в форме: пустое поле, которого не касались, итоги из бота не сотрёт
        res = {k: form.cleaned_data.get(f"res_{k}") or 0 for k in impact.KINDS if f"res_{k}" in form.changed_data}
        if res:
            impact.save(obj.pk, **res)

    def get_queryset(self, request):
        # счётчики одним запросом, а не count() на каждую строку
        return super().get_queryset(request).annotate(
            _registered=Count('participants', filter=~Q(participants__status='rejected')),
            _attended=Count('participants', filter=Q(participants__status='attended')),
        )

    @admin.display(description=tr('col_registered'), ordering='_registered')
    def registered(self, obj):
        return f"{obj._registered} / {obj.max_participants}"

    @admin.display(description=tr('col_attended'), ordering='_attended')
    def attended(self, obj):
        return _badge(obj._attended, '#1f6b46') if obj._attended else "0"

    @admin.display(description=tr('col_group'), boolean=True)
    def has_group(self, obj):
        # без ссылки на группу волонтёры не узнают, где ждать сертификат
        return bool(obj.chat_link)

    @admin.action(description=tr('act_zip_certs'))
    def download_certificates_zip(self, request, queryset):
        """📦 ZIP: папка на каждое мероприятие («2026-09-27 Plogging»), внутри PDF всех пришедших."""
        import re
        import zipfile
        from io import BytesIO
        from django.http import HttpResponse
        from . import certificates as C
        buf = BytesIO()
        n = 0
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for project in queryset.order_by('date'):
                folder = f"{timezone.localtime(project.date):%Y-%m-%d} " + re.sub(r'[\\/:*?"<>|]+', "_", project.title)[:60]
                for pp in ProjectParticipation.objects.filter(project=project, status='attended').select_related('user', 'project'):
                    z.writestr(f"{folder}/{C.display_name(pp.user.fullname)} ({C.number_of(pp)}).pdf", C.to_pdf(C.render_for(pp)))
                    n += 1
        if not n:
            self.message_user(request, trn("msg_zip_empty"), messages.WARNING)
            return None
        resp = HttpResponse(buf.getvalue(), content_type="application/zip")
        resp["Content-Disposition"] = f'attachment; filename="sertifikatlar_{timezone.localdate():%Y-%m-%d}.zip"'
        return resp

    @admin.action(description=tr('act_send_certs'))
    def send_certificates_now(self, request, queryset):
        from . import certificates as C
        from .telegram import send_documents_in_background
        pps = list(ProjectParticipation.objects.filter(project__in=queryset, status='attended', user__tg_id__isnull=False)
                   .values_list('id', 'user__tg_id', 'project__title', 'project_id'))
        langs = langs_of_sync([tg for _, tg, _, _ in pps])

        def build():
            out = []
            for pid, tg, title, _ in pps:
                pp = C.attended(pid)
                if pp:
                    out.append((tg, C.to_pdf(C.render_for(pp)), C.filename(pp),
                                bot_t("cert_caption", langs.get(tg), title=escape(title), number=C.number_of(pp))))
            return out

        def mark(delivered):
            from tgbot.services.lang import _sclient
            try:
                for _, tg, _, project_id in pps:
                    if tg in delivered:
                        _sclient().sadd(f"cert:sent:{project_id}", tg)
            except Exception:
                pass
        send_documents_in_background(build, on_done=mark)
        self.message_user(request, trn("msg_certs_sending", n=len(pps)))

    @admin.action(description=tr('act_remind'))
    def remind_local_users(self, request, queryset):
        tashkent_group = ['tashkent_v', 'tashkent_s']

        for project in queryset:
            region = getattr(project, 'region', 'tashkent_s')
            target_regions = tashkent_group if region in tashkent_group else [region]

            registered_ids = ProjectParticipation.objects.filter(project=project).values_list('user_id', flat=True)
            notified_ids = ProjectNotification.objects.filter(project=project).values_list('user_id', flat=True)
            users = list(
                TGUser.objects.filter(region__in=target_regions, tg_id__isnull=False)
                .exclude(id__in=registered_ids).exclude(id__in=notified_ids)
                .only('id', 'tg_id', 'fullname')
            )
            langs = langs_of_sync([u.tg_id for u in users])
            msgs = [
                (u.tg_id, bot_t("new_event_invite", langs.get(u.tg_id),
                                name=escape(u.fullname or ""), title=escape(project.title)))
                for u in users
            ]
            by_tg = {u.tg_id: u.id for u in users}

            def mark_notified(delivered, project_id=project.id, by_tg=by_tg):
                ProjectNotification.objects.bulk_create(
                    [ProjectNotification(project_id=project_id, user_id=by_tg[i]) for i in delivered],
                    ignore_conflicts=True,
                )

            if msgs:
                send_in_background(msgs, on_done=mark_notified)
            self.message_user(request, trn("msg_remind", title=project.title, n=len(msgs)))


@admin.register(TeamMemberYashilQullar)
class TeamMemberAdmin(admin.ModelAdmin):
    list_display = ('display_photo', 'fullname', 'focus', 'telegram_username')
    list_filter = ('focus',)
    search_fields = ('fullname', 'telegram_username')

    @admin.display(description=tr('f_photo'))
    def display_photo(self, obj):
        if obj.photo:
            return format_html('<img src="{}" width="44" height="44" loading="lazy" class="yq-avatar"/>', obj.photo.url)
        return "—"


@admin.register(EventFeedback)
class EventFeedbackAdmin(admin.ModelAdmin):
    list_display = ['user', 'project', 'stars', 'comment', 'created_at']
    list_filter = ['rating', ('project', admin.RelatedOnlyFieldListFilter)]
    readonly_fields = ['user', 'project', 'rating', 'comment', 'created_at']
    list_select_related = ('user', 'project')
    show_full_result_count = False

    @admin.display(description=tr('f_rating'), ordering='rating')
    def stars(self, obj):
        return f"{obj.rating} / 5"


def _thumb(image, w=72, h=54):
    """Маленькая картинка в списке: берём уменьшенную копию, а не оригинал."""
    if not image:
        return "—"
    return format_html('<img src="{}" width="{}" height="{}" loading="lazy" class="yq-thumb" alt="">',
                       thumb_rel_url(image.name, 400), w, h)


class ArticleImageInline(admin.TabularInline):
    model = ArticleImage
    extra = 1
    fields = ('preview', 'image', 'order')
    readonly_fields = ('preview',)

    @admin.display(description=tr('f_preview'))
    def preview(self, obj):
        return _thumb(obj.image, 120, 90)


class ArticleForm(forms.ModelForm):
    """Обычная форма поста + поле музыки (файл хранится отдельно, без новой колонки в базе)."""
    music = forms.FileField(required=False, label="🎵 Musiqa / Музыка",
                            help_text="mp3 / m4a. Post ochilganda fonda o'ynaydi. · Играет фоном, когда открывают пост.")
    music_clear = forms.BooleanField(required=False, label="Musiqani o'chirish / Убрать музыку")

    class Meta:
        model = Article
        fields = '__all__'

    def clean_music(self):
        f = self.cleaned_data.get("music")
        from . import blog_music
        if f and not f.name.lower().endswith(blog_music.EXT):
            raise forms.ValidationError("mp3, m4a, aac, ogg, wav")
        if f and f.size > 15 * 1024 * 1024:
            raise forms.ValidationError("≤ 15 MB")
        return f


@admin.register(Article)
class ArticleAdmin(TranslationAdmin):
    form = ArticleForm
    list_display = ['cover', 'title', 'photos', 'created_at', 'is_featured']
    list_display_links = ['cover', 'title']
    list_filter = ['tags']
    search_fields = ['title', 'slug']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    prepopulated_fields = {'slug': ('title',)}
    inlines = [ArticleImageInline]
    autocomplete_fields = ['author']
    exclude = ['likes_count']      # лайков в блоге больше нет, колонка осталась в базе

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_photos=Count('gallery_images'))

    def get_fieldsets(self, request, obj=None):
        fs = super().get_fieldsets(request, obj)
        main = [f for f in fs[0][1]["fields"] if f not in ("music", "music_clear")]
        return [(fs[0][0], {**fs[0][1], "fields": main}), *fs[1:],
                ("🎵 Musiqa / Музыка", {"fields": ("current_music", "music", "music_clear")})]

    def get_readonly_fields(self, request, obj=None):
        return (*super().get_readonly_fields(request, obj), "current_music")

    @admin.display(description="Hozir / Сейчас")
    def current_music(self, obj):
        from . import blog_music
        u = obj and blog_music.url(obj)
        return format_html('<audio controls preload="none" src="{}"></audio>', u) if u else "—"

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        from . import blog_music
        if form.cleaned_data.get("music_clear"):
            blog_music.remove(obj)
        if form.cleaned_data.get("music"):
            blog_music.save(obj, form.cleaned_data["music"])

    @admin.display(description="")
    def cover(self, obj):
        return _thumb(obj.cover_image)

    @admin.display(description=tr('col_photos'), ordering='_photos')
    def photos(self, obj):
        return obj._photos + bool(obj.cover_image)


@admin.register(Tag)
class TagAdmin(TranslationAdmin):
    list_display = ('name', 'slug')


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active')
    list_editable = ('is_active',)


@admin.register(ProjectNotification)
class ProjectNotificationAdmin(admin.ModelAdmin):
    list_display = ('project', 'user', 'sent_at')
    list_select_related = ('project', 'user')
    list_filter = (('project', admin.RelatedOnlyFieldListFilter),)
    raw_id_fields = ('project', 'user')
    show_full_result_count = False


@admin.register(LoginToken)
class LoginTokenAdmin(admin.ModelAdmin):
    list_display = ('token', 'status', 'tg_id', 'created_at')
    show_full_result_count = False


# ─────────────────────────── дашборд на главной админки ───────────────────────────

def dashboard_context(days=30):
    """Главная страница админки: цифры — app_telegram/dashboard.py, здесь ближайшие мероприятия, последние записи и ссылки."""
    from . import dashboard
    from django.urls import reverse
    data = dashboard.admin_dashboard(days)
    now = timezone.now()
    upcoming = list(
        EcoProject.objects.filter(is_active=True, date__gte=now - timedelta(hours=12))
        .annotate(registered=Count('participants', filter=~Q(participants__status='rejected')))
        .order_by('date')[:6]
    )
    for p in upcoming:
        p.fill = min(100, round(100 * p.registered / p.max_participants)) if p.max_participants else 0
    events = reverse('admin:app_telegram_ecoproject_changelist')
    links = {
        "proofs": reverse('admin:app_telegram_projectparticipation_proofs'),
        "badfb": reverse('admin:app_telegram_eventfeedback_changelist'),
        "noregion": reverse('admin:app_telegram_tguser_changelist') + "?region__isnull=True",
    }
    todo = []
    for x in data["todo"]:
        if x["key"] == "proofs":
            hint = trn("dash_todo_wait_h", n=x["hours"]) if x["hours"] < 48 else trn("dash_todo_wait_d", n=x["hours"] // 24)
        else:
            hint = trn(f"dash_todo_{x['key']}_hint")
        todo.append({**x, "url": links.get(x["key"], events), "title": trn(f"dash_todo_{x['key']}"), "hint": hint})
    return {
        "yq": data, "yq_todo": todo, "yq_upcoming": upcoming,
        "yq_periods": [(d, trn(f"dash_p{d}")) for d in dashboard.PERIODS],
        "yq_cards": [{**c, "title": trn(f"dash_k_{c['key']}"), "hint": trn(f"dash_k_{c['key']}_hint")} for c in data["cards"]],
        "yq_funnel": [{**s, "title": trn(f"dash_f_{s['key']}")} for s in data["funnel"]["steps"]],
        "yq_map": {r["code"]: [r["name"], r["people"]] for r in data["regions"]},
        "yq_newyear": (timezone.localdate() + timedelta(days=31)).year,
        "yq_fresh": next((c["n"] for c in data["cards"] if c["key"] == "new"), 0),
        "yq_recent": list(ProjectParticipation.objects.select_related('user', 'project').order_by('-applied_at')[:6]),
    }


_original_index = admin.site.index


def _index_with_dashboard(request, extra_context=None):
    try:
        days = int(request.GET.get("days", 30))
    except ValueError:
        days = 30
    extra_context = {**(extra_context or {}), **dashboard_context(days)}
    return _original_index(request, extra_context)


# Меню: вместо одного длинного списка моделей — четыре понятных раздела (боковая панель и главная).
MENU = (
    ("grp_events", ("EcoProject", "ProjectParticipation", "EventFeedback")),
    ("grp_people", ("TGUser", "TeamMemberYashilQullar")),
    ("grp_site", ("Article", "Tag", "Partner")),
)
_original_app_list = admin.site.get_app_list


def _grouped_app_list(request, app_label=None):
    apps = _original_app_list(request, app_label)
    if app_label:
        return apps
    left = {m["object_name"]: (app, m) for app in apps for m in app["models"]}
    groups = []
    for key, names in MENU + (("grp_service", None),):
        found = [left.pop(n) for n in (names or list(left)) if n in left]
        if found:
            groups.append({**found[0][0], "name": trn(key), "app_label": f"yq-{key[4:]}", "models": [m for _, m in found]})
    return groups


_original_each_context = admin.site.each_context


def _each_context_with_nav(request):
    from . import admin_nav
    ctx = _original_each_context(request)
    if ctx.get("has_permission"):
        ctx["yq_nav"] = admin_nav.build(request, ctx["available_apps"])
    return ctx


admin.site.enable_nav_sidebar = False          # своё меню: templates/admin/yq_nav.html
admin.site.each_context = _each_context_with_nav
admin.site.get_app_list = _grouped_app_list
admin.site.index = _index_with_dashboard
admin.site.site_header = "Yashil Qo'llar"
admin.site.site_title = "Yashil Qo'llar"
admin.site.index_title = tr('dash_sub')

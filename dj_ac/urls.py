from django.conf import settings
from django.contrib import admin
from django.core.cache import cache
from django.shortcuts import render
from django.urls import path, include, re_path
from django.utils import translation
from django.views.static import serve
from dj_ac.media import serve_media
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

HOME_TEXTS = {
    "uz": {
        "slogan": "barqaror kelajak sari kichik qadamlar",
        "lead": "Yashil Qo'llar yoshlarni ekologik tadbirlarga birlashtiradi. Botda tadbirga yoziling, "
                "QR-kodingizni ko'rsating va sertifikat oling.",
        "btn_bot": "Botni ochish", "btn_site": "Asosiy sayt", "team": "Jamoa uchun kirish",
        "st_users": "volontyor", "st_events": "tadbir", "st_regions": "hudud",
    },
    "ru": {
        "slogan": "маленькие шаги к устойчивому будущему",
        "lead": "Yashil Qo'llar объединяет молодёжь вокруг экологических мероприятий. Запишитесь в боте, "
                "покажите QR-код на месте и получите сертификат.",
        "btn_bot": "Открыть бота", "btn_site": "Основной сайт", "team": "Вход для команды",
        "st_users": "волонтёры", "st_events": "мероприятия", "st_regions": "регионы",
    },
    "en": {
        "slogan": "small steps toward a sustainable future",
        "lead": "Yashil Qo'llar brings young people together around eco events. Sign up in the bot, "
                "show your QR code on site and get a certificate.",
        "btn_bot": "Open the bot", "btn_site": "Main website", "team": "Team sign-in",
        "st_users": "volunteers", "st_events": "events", "st_regions": "regions",
    },
}


def _home_stats():
    stats = cache.get("yq_home_stats")
    if stats is None:
        from django.db.models import Count
        from app_telegram.models import TGUser, EcoProject, ProjectParticipation
        stats = {
            "users": TGUser.objects.count(),
            "events": EcoProject.objects.count(),
            "checkins": ProjectParticipation.objects.filter(status="attended").count(),
            "regions": TGUser.objects.filter(region__in=TGUser.Region.values)   # у части людей регион вписан руками
                       .values("region").annotate(n=Count("id")).count(),
        }
        cache.set("yq_home_stats", stats, 300)
    return stats


def home_view(request):
    lang = request.GET.get("lang") or (translation.get_language() or "ru")[:2]
    if lang not in HOME_TEXTS:
        lang = "ru"
    response = render(request, "home.html", {
        "lang": lang,
        "langs": (("uz", "Oʻz"), ("ru", "Рус"), ("en", "Eng")),
        "tx": HOME_TEXTS[lang],
        "stats": _home_stats(),
        "bot_username": settings.TELEGRAM_BOT_USERNAME,
    })
    if "lang" in request.GET:
        # запоминаем выбор — админка откроется на том же языке
        response.set_cookie(settings.LANGUAGE_COOKIE_NAME, lang, max_age=365 * 24 * 3600)
    return response


from app_telegram.views_cert import certificate_file, certificate_verify, cv_file, wrapped_image

urlpatterns = [
    # 🎓 сертификат участника: /c/<id>-<подпись>.pdf|jpg
    path('c/<int:pid>-<str:sig>.<str:ext>', certificate_file, name='certificate-file'),
    path('c/cv/<int:uid>-<str:sig>.pdf', cv_file, name='cv-file'),
    path('c/v/<int:pid>-<str:sig>', certificate_verify, name='certificate-verify'),
    path('c/w/<int:uid>-<int:year>-<str:sig>.jpg', wrapped_image, name='wrapped-image'),
    path('admin/', admin.site.urls),
    path('i18n/', include('django.conf.urls.i18n')),  # переключатель языка в админке
    path('', home_view),
    path('', include('API.urls')),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]
urlpatterns += [
    re_path(r'^media/(?P<path>.*)$', serve_media, {'document_root': settings.MEDIA_ROOT}),
    re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.STATIC_ROOT}),
]

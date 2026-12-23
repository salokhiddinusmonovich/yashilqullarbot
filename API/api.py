import hashlib
import hmac
import time
from django.conf import settings
from rest_framework import status, views, generics
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from django.db.models import Case, When, Value, IntegerField, Count, Exists, OuterRef, BooleanField, Q
from app_telegram.models import TGUser, Article, TeamMemberYashilQullar
from .serializers import ProfileSerializer, ArticleListSerializer, ArticleDetailSerializer, TeamMemberSerializer
from rest_framework import viewsets
from app_telegram.models import EcoProject, ProjectParticipation, Partner
from app_telegram import logins
from app_telegram.team_groups import HIDDEN, HIDDEN_CARDS
from .serializers import EcoProjectSerializer, RegionTeamMemberSerializer, PartnerSerializer, LeaderboardEntrySerializer
from .authentication import CustomRefreshToken, TGUserJWTAuthentication

class TelegramLoginView(views.APIView):
    """
    POST /api/auth/login/
    Body: Telegram widget data { id, first_name, last_name?, username?, photo_url?, auth_date, hash }
    Returns: { access, refresh, user }
    """
    permission_classes = [AllowAny]

    def post(self, request):
        data = {k: v[0] if isinstance(v, list) else v for k, v in request.data.items()} # mutable copy

        # 1. Extract hash before building check string
        hash_val = data.pop('hash', None)
        if not hash_val:
            return Response({"error": "Missing hash"}, status=status.HTTP_400_BAD_REQUEST)

        tg_id = data.get('id')
        if not tg_id:
            return Response({"error": "Missing id"}, status=status.HTTP_400_BAD_REQUEST)

        # 2. Verify Telegram hash
        data_check_string = "\n".join(
            [f"{k}={v}" for k, v in sorted(data.items())]
        )
        secret_key = hashlib.sha256(
            settings.TELEGRAM_BOT_TOKEN.encode()
        ).digest()
        expected_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()

        try:
            fresh = time.time() - int(data.get('auth_date', 0)) < 24 * 3600
        except ValueError:
            fresh = False
        if not fresh or not hmac.compare_digest(str(hash_val), expected_hash):
            return Response(
                {"error": "Invalid hash — Telegram verification failed"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # 3. Get or create TGUser
        fullname = data.get('first_name', '')
        last_name = data.get('last_name', '')
        if last_name:
            fullname = f"{fullname} {last_name}"

        tg_user, created = TGUser.objects.get_or_create(
            tg_id=int(tg_id),
            defaults={
                'fullname': fullname,
                'username': data.get('username', ''),
                # ВАЖНО: None, а не '' — email теперь unique=True.
                # Telegram-виджет никогда не присылает email, так что
                # '' у двух разных юзеров подряд = мгновенный
                # UniqueViolation при следующей же регистрации через бота.
                # None безопасен: unique допускает сколько угодно NULL.
                'email': None,
                'phone': None,
            }
        )

        # Имя не трогаем: оно из анкеты и стоит в сертификатах
        if not created and data.get('username'):
            tg_user.username = data.get('username')
            tg_user.save(update_fields=['username'])

        # 4. Generate JWT — we use tg_id as the token subject
        #    We create tokens manually without Django User
        refresh = CustomRefreshToken.for_tg_user(tg_user)

        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": ProfileSerializer(tg_user).data,
        }, status=status.HTTP_200_OK)


class LogoutView(views.APIView):
    """
    POST /api/auth/logout/
    Body: { refresh }
    Blacklists the refresh token.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"error": "Refresh token required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        try:
            token = CustomRefreshToken(refresh_token)
            token.blacklist()
            return Response(
                {"detail": "Successfully logged out"},
                status=status.HTTP_200_OK
            )
        except TokenError:
            return Response(
                {"error": "Invalid or expired token"},
                status=status.HTTP_400_BAD_REQUEST
            )


class ProfileView(generics.RetrieveUpdateAPIView):
    """
    GET   /api/auth/me/   — get current user profile
    PATCH /api/auth/me/   — update current user profile
    Requires: Authorization: Bearer <access_token>
    """
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [TGUserJWTAuthentication]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_object(self):
        # request.user is now the TGUser instance (set by TGUserJWTAuthentication)
        return self.request.user
    

class TeamListView(generics.ListAPIView):
    """
    GET /api/team/
    Возвращает список всех волонтеров команды Yashil Qo'llar.
    Фронтенд должен сгруппировать их по полю 'focus' (founder, digital, media, organization).
    """
    # Сортируем по ID или можешь добавить поле order в модель позже
    queryset = TeamMemberYashilQullar.objects.exclude(id__in=HIDDEN_CARDS).order_by('id')
    serializer_class = TeamMemberSerializer
    permission_classes = [AllowAny]


class TeamGroupsView(views.APIView):
    """
    GET /team/groups/ — Brand Face, координаторы, мобилографы из групп Telegram
    (app_telegram/team_groups.py). Только публичное: имя, фото, регион.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        from django.core.cache import cache
        from app_telegram import team_groups as TG
        from app_telegram.thumbs import thumb_rel_url
        data = cache.get('team:groups')
        if data is None:
            try:
                data = [{
                    'key': key,
                    'members': [{'id': u.id, 'fullname': TG.tidy(u.fullname), 'photo': thumb_rel_url(photo, 600),
                                 'region': u.region or ''} for u, photo in people],
                } for key, people in TG.sections()]
            except Exception:
                import logging
                logging.getLogger(__name__).exception('team groups')
                data = [{'key': key, 'members': []} for key in TG.SECTIONS]      # Redis недоступен — страница всё равно откроется
            else:
                cache.set('team:groups', data, 60)
        return Response({'sections': [
            {**s, 'members': [{**m, 'photo': request.build_absolute_uri(m['photo'])} for m in s['members']]} for s in data]})


class ArticleViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    authentication_classes = [TGUserJWTAuthentication]  # НОВОЕ
    lookup_field = 'slug'

    def get_queryset(self):
        # автор, теги и число фото — без отдельного запроса на каждую статью в списке
        qs = Article.objects.select_related('author').prefetch_related('tags')
        if self.action == 'retrieve':
            qs = qs.prefetch_related('gallery_images')
        else:
            qs = qs.annotate(gallery_count=Count('gallery_images', distinct=True))
        return qs.order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ArticleDetailSerializer
        return ArticleListSerializer


import uuid
from app_telegram.models import LoginToken

class CreateLoginTokenView(views.APIView):
    """
    POST /login/token/
    Создаёт одноразовый токен и deep-link на бота.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        token = uuid.uuid4().hex
        LoginToken.objects.create(token=token)
        bot_username = settings.TELEGRAM_BOT_USERNAME
        return Response({
            "token": token,
            "deep_link": f"https://t.me/{bot_username}?start=login_{token}",
        })


class TelegramLinkView(views.APIView):
    """
    POST /me/telegram-link/ → { deep_link } — привязать Telegram к аккаунту сайта.
    Ник руками не спрашиваем: его можно написать чужой, а по нику даются права (PROOF_MODERATORS).
    Человек открывает ссылку, подтверждает в боте — tg_id и ник приходят от самого Telegram.
    409 — уже привязан. Готово — GET /me/ вернёт tg_id.
    """
    permission_classes = [IsAuthenticated]
    authentication_classes = [TGUserJWTAuthentication]

    def post(self, request):
        if request.user.tg_id:
            return Response({"error": "already_linked"}, status=status.HTTP_409_CONFLICT)
        token = logins.link_token(request.user.pk)
        return Response({"deep_link": f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}?start=link_{token}"})


class LoginTokenStatusView(views.APIView):
    """
    GET /login/token/<token>/
    Фронт поллит этот эндпоинт, пока не увидит status: confirmed.
    """
    permission_classes = [AllowAny]

    def get(self, request, token):
        try:
            lt = logins.fresh_tokens().get(token=token)
        except LoginToken.DoesNotExist:
            return Response({"status": "expired"}, status=status.HTTP_404_NOT_FOUND)

        if lt.status == 'confirmed' and lt.tg_id:
            tg_user = get_object_or_404(TGUser, tg_id=lt.tg_id)
            refresh = CustomRefreshToken.for_tg_user(tg_user)
            lt.delete()  # одноразовый — использовали, удалили
            return Response({
                "status": "confirmed",
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": ProfileSerializer(tg_user).data,
            })

        return Response({"status": lt.status})


"""
2) ДОБАВИТЬ эти вьюхи (после LogoutView, например).
"""
from .serializers import RegisterSerializer, PasswordLoginSerializer
 
 
class RegisterView(views.APIView):
    """
    POST /register/
    Body: { fullname, email, password }
    Регистрация международного юзера БЕЗ Telegram-бота.
    """
    permission_classes = [AllowAny]
 
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
 
        refresh = CustomRefreshToken.for_user_obj(user)
        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": ProfileSerializer(user).data,
        }, status=status.HTTP_201_CREATED)
 
 
class PasswordLoginView(views.APIView):
    """
    POST /login/password/
    Body: { email, password }
    """
    permission_classes = [AllowAny]
 
    def post(self, request):
        serializer = PasswordLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
 
        refresh = CustomRefreshToken.for_user_obj(user)
        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": ProfileSerializer(user).data,
        }, status=status.HTTP_200_OK)
 
 
class GoogleLoginView(views.APIView):
    """
    POST /login/google/
    Body: { id_token }   — id_token берётся на фронте из Google Identity Services
    (google.accounts.id.initialize / One Tap / кнопка "Sign in with Google").
 
    Требует: pip install google-auth
    Требует: settings.GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")
    (получить Client ID в Google Cloud Console → APIs & Services → Credentials
    → OAuth 2.0 Client IDs → Web application, добавить домен фронта в
    Authorized JavaScript origins).
    """
    permission_classes = [AllowAny]
 
    def post(self, request):
        token = request.data.get("id_token")
        if not token:
            return Response({"error": "Missing id_token"}, status=status.HTTP_400_BAD_REQUEST)
 
        from google.oauth2 import id_token as google_id_token
        from google.auth.transport import requests as google_requests
 
        try:
            idinfo = google_id_token.verify_oauth2_token(
                token, google_requests.Request(), settings.GOOGLE_CLIENT_ID
            )
        except ValueError:
            return Response({"error": "Invalid Google token"}, status=status.HTTP_401_UNAUTHORIZED)
 
        email = (idinfo.get("email") or "").lower()
        if not email:
            return Response({"error": "Google account has no email"}, status=status.HTTP_400_BAD_REQUEST)
 
        fullname = idinfo.get("name", "")
        user = TGUser.objects.filter(email__iexact=email).first()
        created = user is None
        if created:
            user, created = TGUser.objects.get_or_create(
                email=email,
                defaults={"fullname": fullname, "auth_provider": TGUser.AuthProvider.GOOGLE},
            )
 
        refresh = CustomRefreshToken.for_user_obj(user)
        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": ProfileSerializer(user).data,
            "created": created,
        }, status=status.HTTP_200_OK)
 

class EcoProjectViewSet(viewsets.ReadOnlyModelViewSet):
    """
    GET /projects/ — список активных эко-проектов/плоггингов
    GET /projects/<id>/ — один проект с полной галереей
    title/description отдаются на языке из Accept-Language автоматически.
    """
    serializer_class = EcoProjectSerializer
    permission_classes = [AllowAny]
    authentication_classes = [TGUserJWTAuthentication]

    def get_queryset(self):
        # Считаем participants_count и проверяем is_joined
        # одним annotate() на весь список — раньше это было
        # 4 отдельных запроса НА КАЖДЫЙ проект в списке.
        # gallery_images нужен и в list, и в retrieve — EcoProjectSerializer
        # (в отличие от Article) один и тот же для обоих экшенов, поэтому
        # prefetch не может быть условным на self.action == 'retrieve'.
        qs = EcoProject.objects.filter(is_active=True).prefetch_related('gallery_images')

        qs = qs.annotate(
            participants_count_annotated=Count(
                'participants',
                filter=Q(participants__status__in=['approved', 'attended']),
                distinct=True,
            ),
        )

        user = self.request.user
        if getattr(user, 'is_authenticated', False):
            qs = qs.annotate(
                is_joined_annotated=Exists(ProjectParticipation.objects.filter(project=OuterRef('pk'), user=user)),
            )
        else:
            qs = qs.annotate(
                is_joined_annotated=Value(False, output_field=BooleanField()),
            )

        return qs.order_by('date')
 
 
class JoinProjectView(views.APIView):
    """
    POST /projects/<id>/join/
    Записывает текущего юзера в участники проекта (статус 'pending').
    """
    permission_classes = [IsAuthenticated]
    authentication_classes = [TGUserJWTAuthentication]
 
    def post(self, request, pk):
        project = get_object_or_404(EcoProject, pk=pk)
        from app_telegram.services import noshow_block
        if not ProjectParticipation.objects.filter(user=request.user, project=project).exists() and noshow_block(request.user, project):
            return Response({"result": "noshow", "detail": "Siz oldingi tadbirga yozilib kelmadingiz — keyingi 2 ta tadbirga yozila olmaysiz."},
                            status=status.HTTP_403_FORBIDDEN)
        participation, created = ProjectParticipation.objects.get_or_create(
            user=request.user, project=project
        )
        return Response({
            "status": participation.status,
            "created": created,
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class RegionTeamView(generics.ListAPIView):
    serializer_class = RegionTeamMemberSerializer
    permission_classes = [AllowAny]
 
    def get_queryset(self):
        region = self.kwargs.get('region')
        return TGUser.objects.filter(
            region=region,
            role__in=['coordinator', 'mobilograph', 'organizer', 'Founder'],
        ).order_by('role')
 

class RegionTeamView(generics.ListAPIView):
    serializer_class = RegionTeamMemberSerializer
    permission_classes = [AllowAny]
 
    def get_queryset(self):
        region_param = self.kwargs.get('region')
        regions = [r.strip() for r in region_param.split(',') if r.strip()]
 
        role_rank = Case(
            When(role='main_coordinator', then=0),
            When(role='coordinator', then=1),
            When(role='mobilograph', then=2),
            default=3,
            output_field=IntegerField(),
        )
 
        return TGUser.objects.filter(
            region__in=regions,
            role__in=['main_coordinator', 'coordinator', 'mobilograph'],
            # Founder, organizer, head_coordinator — сознательно НЕ показываются
            # на главной странице (карта регионов), хотя как роли в системе
            # они по-прежнему существуют.
        ).exclude(tg_id__in=HIDDEN).annotate(role_rank=role_rank).order_by('role_rank', 'fullname')

class PublicProfileView(generics.RetrieveAPIView):
    """
    GET /users/<id>/profile/
    Единая точка для любого профиля — автора статьи, комментатора,
    участника региональной команды.
    """
    queryset = TGUser.objects.all()
    serializer_class = RegionTeamMemberSerializer  # та же форма данных, что и у RegionTeamView
    permission_classes = [AllowAny]


class VacancyApplyView(views.APIView):
    """
    POST /vacancies/apply/ — отклик с сайта. Не храним: бот сразу пересылает его всем основателям.
    Ошибка формы — 400 {"field": имя_поля}; слишком часто — 429.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        from app_telegram import vacancies as V
        if (request.data.get("website") or "").strip():              # скрытое поле: его заполняют только боты
            return Response({"ok": True})
        try:
            a = V.clean(request.data)
        except V.Invalid as e:
            return Response({"field": e.field}, status=400)
        ip = (request.META.get("HTTP_X_FORWARDED_FOR") or request.META.get("REMOTE_ADDR") or "").split(",")[0].strip()
        if not V.allowed(ip):
            return Response({"error": "too_often"}, status=429)
        V.send(a)
        return Response({"ok": True})


class PartnerListView(generics.ListAPIView):
    """
    GET /partners/
    Реальные партнёры из админки (Partner.is_active=True), вместо
    захардкоженного массива на фронте — добавить/убрать партнёра
    теперь можно прямо в Django admin, без правки кода.
    """
    queryset = Partner.objects.filter(is_active=True)
    serializer_class = PartnerSerializer
    permission_classes = [AllowAny]


class LeaderboardView(generics.ListAPIView):
    """
    GET /leaderboard/
    Топ юзеров по эко-баллам (balance). Публичный — виден всем,
    даже неавторизованным.
    """
    queryset = TGUser.objects.filter(balance__gt=0).order_by('-balance')[:100]
    serializer_class = LeaderboardEntrySerializer
    permission_classes = [AllowAny]


class RegionalTeamOverviewView(views.APIView):
    """
    GET /team/regional-overview/
    Возвращает ВСЕ регионы разом, каждый со своим списком команды.
    Founder намеренно исключён везде — он уже показан отдельным блоком
    "Founders" выше на странице Team, дублировать не нужно.
    Ташкент — особый случай: город+область объединены в одну группу,
    и там показываются ТОЛЬКО coordinator и mobilograph (без organizer/
    main_coordinator), по твоей просьбе.
    """
    permission_classes = [AllowAny]
 
    def get(self, request):
        role_rank = Case(
            When(role='main_coordinator', then=0),
            When(role='coordinator', then=1),
            When(role='organizer', then=2),
            When(role='mobilograph', then=3),
            default=4,
            output_field=IntegerField(),
        )

        TASHKENT_CODES = ['tashkent_s', 'tashkent_v']

        # РАНЬШЕ: до 2 запросов НА КАЖДЫЙ регион (.exists() + сама выборка) —
        # это ~28 запросов на один GET. ТЕПЕРЬ: один запрос на всех членов
        # команды сразу, группировка по регионам делается в Python. Порядок
        # role_rank/fullname не зависит от региона, поэтому глобальная
        # сортировка ниже даёт тот же относительный порядок внутри каждой
        # группы, что и раньше при поре-гионных запросах.
        all_members = list(
            TGUser.objects.filter(
                Q(region__in=TASHKENT_CODES, role__in=['coordinator', 'mobilograph']) |
                (~Q(region__in=TASHKENT_CODES) & Q(role__in=['main_coordinator', 'coordinator', 'organizer', 'mobilograph']))
            ).exclude(tg_id__in=HIDDEN).annotate(role_rank=role_rank).order_by('role_rank', 'fullname')
        )

        buckets = {}
        for member in all_members:
            key = 'tashkent_combined' if member.region in TASHKENT_CODES else member.region
            buckets.setdefault(key, []).append(member)

        results = []

        tashkent_members = buckets.get('tashkent_combined')
        if tashkent_members:
            results.append({
                'region': 'tashkent_combined',
                'region_display': 'Tashkent',
                'members': RegionTeamMemberSerializer(tashkent_members, many=True, context={'request': request}).data,
            })

        for code, display in TGUser.Region.choices:
            if code in TASHKENT_CODES:
                continue
            members = buckets.get(code)
            if members:
                results.append({
                    'region': code,
                    'region_display': display,
                    'members': RegionTeamMemberSerializer(members, many=True, context={'request': request}).data,
                })

        # Регионы с бОльшим числом людей — выше (Самарканд, судя по твоим
        # данным, там больше всего координаторов — окажется одним из первых
        # естественным образом, без хардкода "Самарканд первым").
        results.sort(key=lambda r: -len(r['members']))

        return Response(results)
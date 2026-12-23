from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from app_telegram.models import (
    TGUser, Article, Tag, TeamMemberYashilQullar, ArticleImage, EcoProject, EcoProjectImage,
    ProjectParticipation, Partner,
)
from app_telegram import birth, districts, logins
from app_telegram.thumbs import thumb_url


class ProfileSerializer(serializers.ModelSerializer):
    # Добавляем кастомные поля для профиля, которые нужны на фронтенде
    rank = serializers.ReadOnlyField() # Берет из @property в модели
    projects_count = serializers.SerializerMethodField() # Считаем проекты

    class Meta:
        model = TGUser
        # ВАЖНО: Мы НЕ добавляем сюда никакие "trees", только то, что есть в модели
        fields = [
           "id", 'tg_id', 'fullname', 'username', 'photo', 'region', 
            'balance', 'rank', 'projects_count', 
            'birth_date', 'district', 'occupation', 'age', 'email', 'phone', 'education_place', 'experience', 'role'
        ]
        # Запрещаем юзеру самому себе накручивать баланс, ранг и роль через PATCH (роль Founder одобряет баллы);
        # username берём только из Telegram: по нему даётся право одобрять (PROOF_MODERATORS)
        read_only_fields = ['tg_id', 'username', 'balance', 'rank', 'projects_count', 'role']

    def validate_birth_date(self, value):
        if value and not birth.is_valid(value):
            raise serializers.ValidationError("Invalid date of birth.")
        return value

    def to_representation(self, obj):
        data = super().to_representation(obj)
        data['age'] = obj.current_age
        return data

    def get_projects_count(self, obj):
        # Подсчитываем количество проектов, где статус 'attended' (Келди)
        return obj.participations.filter(status='attended').count()

    # НОВОЕ: пустая строка "" — не то же самое, что "оставить как есть",
    # но и сохранять её напрямую нельзя — email unique=True, а Postgres
    # НЕ считает "" эквивалентом NULL для проверки уникальности. Как только
    # два разных юзера через форму профиля сохраняют пустой email — второй
    # ловит IntegrityError (duplicate key ... email=() already exists).
    # Приводим "" к None — та же логика, что уже используется в
    # TelegramLoginView/GoogleLoginView для этой же причины.
    def validate_email(self, value):
        if not value:
            return None
        if TGUser.objects.filter(email__iexact=value).exclude(pk=getattr(self.instance, 'pk', None)).exists():
            raise serializers.ValidationError("This email is already taken.")
        return value.lower()

    def validate(self, attrs):
        # район должен быть из выбранного региона; сменили регион — прежний район сбрасываем
        region = attrs.get('region', getattr(self.instance, 'region', None))
        if attrs.get('district') and attrs['district'] not in districts.names(region):
            raise serializers.ValidationError({'district': "Unknown district for this region."})
        if 'region' in attrs and 'district' not in attrs and getattr(self.instance, 'district', None) not in districts.names(region):
            attrs['district'] = None
        return attrs


def _thumb(serializer, field):
    url = thumb_url(field)
    request = serializer.context.get('request')
    return request.build_absolute_uri(url) if url and request else url


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name', 'slug']


class ArticleListSerializer(serializers.ModelSerializer):
    tags = TagSerializer(many=True, read_only=True)
    has_video = serializers.SerializerMethodField()
    photos_count = serializers.SerializerMethodField()
    author_name = serializers.SerializerMethodField()
    author_role = serializers.SerializerMethodField()
    author_photo = serializers.SerializerMethodField()
    author_id = serializers.IntegerField(source='author.id', read_only=True, allow_null=True)

    class Meta:
        model = Article
        fields = ['id', 'title', 'slug', 'cover_image', 'tags', 'read_time_minutes',
          'photos_count', 'created_at', 'is_featured', 'author_name', 'author_role', 'author_photo', 'has_video', 'author_id']

    def to_representation(self, obj):
        # в ленте хватает уменьшенной копии: оригинал с телефона весит мегабайты
        data = super().to_representation(obj)
        data['cover_image'] = _thumb(self, obj.cover_image)
        return data

    def get_photos_count(self, obj):
        # обложка + галерея; число галереи приходит из annotate() в ArticleViewSet
        n = getattr(obj, 'gallery_count', None)
        return (obj.gallery_images.count() if n is None else n) + bool(obj.cover_image)

    def get_has_video(self, obj):
        return bool((obj.video and obj.video.name) or (obj.video_url and obj.video_url.strip()))

    def get_author_name(self, obj):
        return obj.author.fullname if obj.author else None

    def get_author_role(self, obj):
        if obj.author:
            return obj.author.get_role_display()
        return None

    def get_author_photo(self, obj):
        if obj.author and obj.author.photo:
            request = self.context.get('request')
            url = obj.author.photo.url
            return request.build_absolute_uri(url) if request else url
        return None
    


class ArticleImageSerializer(serializers.ModelSerializer):
    thumb = serializers.SerializerMethodField()

    class Meta:
        model = ArticleImage
        fields = ['id', 'image', 'thumb']

    def get_thumb(self, obj):
        return _thumb(self, obj.image)


class ArticleDetailSerializer(serializers.ModelSerializer):
    tags = TagSerializer(many=True, read_only=True)
    gallery_images = ArticleImageSerializer(many=True, read_only=True)
    cover_thumb = serializers.SerializerMethodField()
    author_name = serializers.SerializerMethodField()
    author_role = serializers.SerializerMethodField()
    author_photo = serializers.SerializerMethodField()
    author_id = serializers.IntegerField(source='author.id', read_only=True, allow_null=True)
    music = serializers.SerializerMethodField()

    class Meta:
        model = Article
        fields = ['id', 'title', 'slug', 'cover_image', 'cover_thumb', 'content', 'tags',
          'read_time_minutes', 'created_at',
          'video', 'video_url', 'gallery_images',
          'author_name', 'author_role', 'author_photo', 'author_id', 'music']

    def get_music(self, obj):
        from app_telegram import blog_music
        u = blog_music.url(obj)
        request = self.context.get('request')
        return request.build_absolute_uri(u) if (u and request) else u

    def get_cover_thumb(self, obj):
        return _thumb(self, obj.cover_image)

    def get_author_name(self, obj):
        return obj.author.fullname if obj.author else None

    def get_author_role(self, obj):
        if obj.author:
            return obj.author.get_role_display()
        return None

    def get_author_photo(self, obj):
        if obj.author and obj.author.photo:
            request = self.context.get('request')
            url = obj.author.photo.url
            return request.build_absolute_uri(url) if request else url
        return None



class TeamMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeamMemberYashilQullar
        fields = ['id', 'fullname', 'photo', 'telegram_username', 'instagram', 'github', 'linkedin', 'bio', 'focus']


class RegisterSerializer(serializers.ModelSerializer):
    """
    POST /register/
    Body: { fullname, email, password }
    """
    password = serializers.CharField(write_only=True, min_length=8)
 
    class Meta:
        model = TGUser
        fields = ['fullname', 'email', 'password']
 
    def validate_email(self, value):
        value = value.lower()
        existing = TGUser.objects.filter(email__iexact=value).first()
        if existing:
            if existing.tg_id:
                # Уже зарегистрирован через Telegram-бота — это не "email занят",
                # это конкретная и полезная подсказка, что делать дальше.
                raise serializers.ValidationError(
                    "This email is already registered via our Telegram bot. "
                    "Please sign in using Telegram instead of creating a new account."
                )
            raise serializers.ValidationError(
                "An account with this email already exists. Try signing in instead."
            )
        return value
 
    def validate_password(self, value):
        # Использует стандартные Django-валидаторы из AUTH_PASSWORD_VALIDATORS
        # в settings.py (длина, похожесть на данные юзера, распространённость и т.д.)
        validate_password(value)
        return value
 
    def create(self, validated_data):
        raw_password = validated_data.pop('password')
        user = TGUser(
            fullname=validated_data['fullname'],
            email=validated_data['email'],
            auth_provider=TGUser.AuthProvider.EMAIL,
        )
        user.set_password(raw_password)
        user.save()
        return user
 
 
class PasswordLoginSerializer(serializers.Serializer):
    """
    POST /login/password/
    Body: { email, password }
    """
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
 
    def validate(self, attrs):
        if logins.blocked(attrs['email']):
            raise serializers.ValidationError("Too many failed attempts. Please try again in 15 minutes.")
        # сначала точное совпадение: в старых записях могли остаться адреса, отличающиеся только регистром
        same = TGUser.objects.filter(email__iexact=attrs['email'])
        user = same.filter(email=attrs['email']).first() or same.first()
        if not user:
            logins.failed(attrs['email'])
            raise serializers.ValidationError("Invalid email or password.")
 
        if not user.password:
            # Аккаунт создан через Telegram-бота — там пароль никогда не
            # спрашивается и не сохраняется (password=NULL). "Invalid email
            # or password" тут вводит в заблуждение — пароля там в принципе
            # никогда не было. Говорим честно, что делать дальше.
            raise serializers.ValidationError(
                "This account was created via our Telegram bot and has no password. "
                "Please use \"Continue with Telegram\" below instead."
            )
 
        if not user.check_password(attrs['password']):
            logins.failed(attrs['email'])
            raise serializers.ValidationError("Invalid email or password.")
 
        logins.succeeded(attrs['email'])
        attrs['user'] = user
        return attrs


class EcoProjectImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = EcoProjectImage
        fields = ['id', 'image']


class EcoProjectImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = EcoProjectImage
        fields = ['id', 'image']
 
 
class EcoProjectSerializer(serializers.ModelSerializer):
    """
    GET /projects/ и /projects/<id>/
    Теперь ведёт себя как пост с галереей.
    title/description/location_name переводятся modeltranslation-ом по Accept-Language.
    """
    gallery_images = EcoProjectImageSerializer(many=True, read_only=True)
    region_display = serializers.CharField(source='get_region_display', read_only=True)
    participants_count = serializers.SerializerMethodField()
    is_joined = serializers.SerializerMethodField()
 
    class Meta:
        model = EcoProject
        fields = [
            'id', 'title', 'description', 'date', 'location_name', 'photo',
            'gallery_images', 'is_active', 'max_participants', 'participants_count',
            'region', 'region_display', 'is_joined', 'chat_link',
        ]
 
    def get_participants_count(self, obj):
        annotated = getattr(obj, 'participants_count_annotated', None)
        if annotated is not None:
            return annotated
        return obj.participants.filter(status__in=['approved', 'attended']).count()

    def get_is_joined(self, obj):
        annotated = getattr(obj, 'is_joined_annotated', None)
        if annotated is not None:
            return annotated
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if not request or not user or not getattr(user, 'is_authenticated', False):
            return False
        return obj.participants.filter(user=user).exists()


class RegionTeamMemberSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    region_display = serializers.CharField(source='get_region_display', read_only=True)
 
    class Meta:
        model = TGUser
        fields = [
            'id', 'fullname', 'photo', 'role', 'role_display',
            'region_display', 'balance',
            'username', 'experience',
        ]

class PartnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Partner
        fields = ['id', 'name', 'description', 'logo', 'instagram', 'telegram', 'linkedin']


class LeaderboardEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = TGUser
        fields = ['tg_id', 'fullname', 'photo', 'balance', 'rank', 'region']
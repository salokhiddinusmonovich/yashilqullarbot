"""
Переводы бота: узбекский (по умолчанию), русский, английский.

    from tgbot.i18n import t, variants
    t("btn_profile")                 # на языке текущего юзера (ставит I18nMiddleware)
    t("attended_notify", lang="ru", project=..., balance=...)   # явно — для уведомлений другим людям
    variants("btn_profile")          # все 3 варианта текста — для фильтров кнопок

Добавляешь новый текст — добавь все три языка. Если какого-то языка нет,
t() вернёт узбекский вариант.
"""
from contextvars import ContextVar

LANGS = ("uz", "ru", "en")
DEFAULT_LANG = "uz"
LANG_NAMES = {"uz": "🇺🇿 O'zbekcha", "ru": "🇷🇺 Русский", "en": "🇬🇧 English"}

# Одна кнопка на все языки — чтобы её можно было найти, даже если
# случайно выбрал непонятный язык.
LANG_BUTTON = "🌐 Til · Язык · Language"

current_lang: ContextVar[str] = ContextVar("current_lang", default=DEFAULT_LANG)


def t(key: str, lang: str = None, **kwargs):
    lang = lang or current_lang.get()
    entry = TEXTS[key]
    value = entry.get(lang) or entry[DEFAULT_LANG]
    if kwargs and isinstance(value, str):
        return value.format(**kwargs)
    return value


# Прежние подписи кнопок: у людей на экране остаётся старая клавиатура, её нажатия должны работать.
OLD_LABELS = {
    "btn_join": ("🚀 Loyihaga qo‘shilish", "🚀 Присоединиться", "🚀 Join the team"),
}


def variants(key: str) -> list:
    return list(dict.fromkeys([TEXTS[key][lang] for lang in LANGS] + list(OLD_LABELS.get(key, ()))))


def lang_from_telegram(language_code: str | None) -> str:
    code = (language_code or "").lower()[:2]
    return code if code in LANGS else DEFAULT_LANG


# ─────────────────────────── справочники ───────────────────────────

REGIONS = {
    "karakalpakstan": ("Qoraqalpogʻiston Respublikasi", "Республика Каракалпакстан", "Republic of Karakalpakstan"),
    "andijon": ("Andijon viloyati", "Андижанская область", "Andijan Region"),
    "bukhara": ("Buxoro viloyati", "Бухарская область", "Bukhara Region"),
    "fargona": ("Fargʻona viloyati", "Ферганская область", "Fergana Region"),
    "jizzakh": ("Jizzax viloyati", "Джизакская область", "Jizzakh Region"),
    "khorezm": ("Xorazm viloyati", "Хорезмская область", "Khorezm Region"),
    "namangan": ("Namangan viloyati", "Наманганская область", "Namangan Region"),
    "navoi": ("Navoiy viloyati", "Навоийская область", "Navoi Region"),
    "qashqadaryo": ("Qashqadaryo viloyati", "Кашкадарьинская область", "Kashkadarya Region"),
    "samarkand": ("Samarqand viloyati", "Самаркандская область", "Samarkand Region"),
    "sirdaryo": ("Sirdaryo viloyati", "Сырдарьинская область", "Syrdarya Region"),
    "surkhandaryo": ("Surxondaryo viloyati", "Сурхандарьинская область", "Surkhandarya Region"),
    "tashkent_v": ("Toshkent viloyati", "Ташкентская область", "Tashkent Region"),
    "tashkent_s": ("Toshkent shahri", "город Ташкент", "Tashkent City"),
}

OCCUPATIONS = {
    "school": ("🎒 Maktab o'quvchisi", "🎒 Школьник", "🎒 School student"),
    "college": ("📘 Kollej yoki litsey", "📘 Колледж или лицей", "📘 College or lyceum"),
    "university": ("🎓 Talaba", "🎓 Студент", "🎓 University student"),
    "work": ("💼 Ishlayman", "💼 Работаю", "💼 Working"),
    "other": ("🙂 Boshqa", "🙂 Другое", "🙂 Other"),
}

ROLES = {
    "volunteer": ("Volontyor", "Волонтёр", "Volunteer"),
    "coordinator": ("Koordinator", "Координатор", "Coordinator"),
    "main_coordinator": ("Bosh koordinator", "Главный координатор", "Main Coordinator"),
    "head_coordinator": ("Koordinatorlar rahbari", "Руководитель координаторов", "Head of Coordinators"),
    "mobilograph": ("Mobilograf", "Мобилограф", "Mobilographer"),
    "it": ("IT mutaxassis", "IT-специалист", "IT Specialist"),
    "organizer": ("Tashkilotchi", "Организатор", "Organizer"),
    "Founder": ("Asoschi", "Основатель", "Founder"),
}

STATUSES = {
    "approved": ("📝 Yozilgan", "📝 Записан", "📝 Registered"),
    "attended": ("✅ Kelgan", "✅ Пришёл", "✅ Attended"),
    "rejected": ("❌ Rad etilgan", "❌ Отклонён", "❌ Rejected"),
    "pending": ("⏳ Kutilmoqda", "⏳ Ожидает", "⏳ Pending"),
}

PROVIDERS = {
    "telegram": ("Telegram bot", "Telegram-бот", "Telegram bot"),
    "email": ("Sayt (email)", "Сайт (email)", "Website (email)"),
    "google": ("Google", "Google", "Google"),
}


def _pick(table: dict, code, lang):
    row = table.get(code)
    if not row:
        return code or "—"
    return row[LANGS.index(lang or current_lang.get())]


def region_label(code, lang=None):
    return _pick(REGIONS, code, lang) if code else t("not_set", lang)


def occupation_label(code, lang=None):
    return _pick(OCCUPATIONS, code, lang)


def occupation_from_text(text: str):
    text = (text or "").strip()
    return next((code for code, labels in OCCUPATIONS.items() if text in labels), None)


def role_label(code, lang=None):
    return _pick(ROLES, code, lang)


def status_label(code, lang=None):
    return _pick(STATUSES, code, lang)


def provider_label(code, lang=None):
    return _pick(PROVIDERS, code, lang)


def region_from_text(text: str):
    """Код региона по тексту кнопки на ЛЮБОМ из языков."""
    text = (text or "").strip()
    for code, labels in REGIONS.items():
        if text in labels:
            return code
    return None


def rank_label(balance: int, lang=None):
    if balance < 150:
        return t("rank_1", lang)
    if balance < 300:
        return t("rank_2", lang)
    return t("rank_3", lang)


# ─────────────────────────── тексты ───────────────────────────

TEXTS = {
    # ── кнопки главного меню ──
    "btn_about": {"uz": "🌟 Biz haqimizda", "ru": "🌟 О нас", "en": "🌟 About us"},
    "btn_join": {"uz": "💬 Bizga yozish", "ru": "💬 Написать нам", "en": "💬 Contact us"},
    "btn_shot": {"uz": "📸 Storis uchun ball", "ru": "📸 Баллы за сторис", "en": "📸 Points for a story"},
    "btn_qr": {"uz": "🌿 Mening QR-kodim", "ru": "🌿 Мой QR-код", "en": "🌿 My QR code"},
    "btn_guide": {"uz": "❓ Qo'llanma", "ru": "❓ Инструкция", "en": "❓ How it works"},
    "btn_profile": {"uz": "👤 Mening profilim", "ru": "👤 Мой профиль", "en": "👤 My profile"},
    "btn_events": {"uz": "🌱 Tadbirlar", "ru": "🌱 Мероприятия", "en": "🌱 Events"},
    "btn_admin": {"uz": "🛠 Admin panel", "ru": "🛠 Админ-панель", "en": "🛠 Admin panel"},
    "btn_back": {"uz": "⬅️ Orqaga", "ru": "⬅️ Назад", "en": "⬅️ Back"},
    "btn_register": {"uz": "📝 Ro‘yxatdan o‘tish", "ru": "📝 Регистрация", "en": "📝 Sign up"},
    "btn_phone": {"uz": "📱 Raqamni yuborish", "ru": "📱 Отправить номер", "en": "📱 Share my number"},
    "btn_partners": {"uz": "🤝 Hamkorlarimiz", "ru": "🤝 Наши партнёры", "en": "🤝 Our partners"},
    "btn_upcoming": {"uz": "📅 Kelgusi tadbirlar", "ru": "📅 Предстоящие", "en": "📅 Upcoming events"},
    "btn_past": {"uz": "📜 O'tgan tadbirlar", "ru": "📜 Прошедшие", "en": "📜 Past events"},
    "btn_event_register": {"uz": "✅ Ro'yxatdan o'tish", "ru": "✅ Записаться", "en": "✅ Register"},
    "btn_view_profile": {"uz": "📄 Profilni ko'rish", "ru": "📄 Посмотреть профиль", "en": "📄 View profile"},
    "btn_change_photo": {"uz": "📸 Rasmni yangilash", "ru": "📸 Обновить фото", "en": "📸 Update photo"},
    "btn_change_name": {"uz": "✍️ Ismni o'zgartirish", "ru": "✍️ Изменить имя", "en": "✍️ Change name"},
    "btn_change_region": {"uz": "📍 Hududni o'zgartirish", "ru": "📍 Изменить регион", "en": "📍 Change region"},
    "btn_shop": {"uz": "🛍️ Eko-Shop", "ru": "🛍️ Эко-магазин", "en": "🛍️ Eco Shop"},
    "btn_skip": {"uz": "⏭ O'tkazib yuborish", "ru": "⏭ Пропустить", "en": "⏭ Skip"},

    "btn_open_app": {"uz": "📱 Ilovani ochish", "ru": "📱 Открыть приложение", "en": "📱 Open the app"},
    "btn_open_event_app": {"uz": "📱 Ilovada ko'rish", "ru": "📱 Открыть в приложении", "en": "📱 View in the app"},
    "app_intro": {
        "uz": "<b>Yashil Qo'llar ilovasi</b>\n\nTadbirlar, QR-kod, ballar, reyting va profilingiz bitta joyda.",
        "ru": "<b>Приложение Yashil Qo'llar</b>\n\nМероприятия, QR-код, баллы, рейтинг и ваш профиль в одном месте.",
        "en": "<b>Yashil Qo'llar app</b>\n\nEvents, your QR code, points, the leaderboard and your profile in one place.",
    },

    # ── общее ──
    "lang_choose": {
        "uz": "🌐 Tilni tanlang · Выберите язык · Choose your language",
        "ru": "🌐 Tilni tanlang · Выберите язык · Choose your language",
        "en": "🌐 Tilni tanlang · Выберите язык · Choose your language",
    },
    "lang_saved": {"uz": "✅ Til: o'zbekcha", "ru": "✅ Язык: русский", "en": "✅ Language: English"},
    "main_menu": {"uz": "Asosiy menyu 👇", "ru": "Главное меню 👇", "en": "Main menu 👇"},
    "back_to_main": {"uz": "Asosiy menyu 👇", "ru": "Главное меню 👇", "en": "Main menu 👇"},
    "error_retry": {
        "uz": "Nimadir xato ketdi. Yana bir marta urinib ko'ring.",
        "ru": "Что-то пошло не так. Попробуйте ещё раз.",
        "en": "Something went wrong. Please try again.",
    },
    "not_registered": {"uz": "Avval ro'yxatdan o'ting: /start", "ru": "Сначала зарегистрируйтесь: /start", "en": "Please sign up first: /start"},
    "use_buttons": {"uz": "Pastdagi tugmalardan birini tanlang 👇", "ru": "Выберите ответ кнопкой ниже 👇", "en": "Pick one of the buttons below 👇"},
    "send_photo": {"uz": "Bu yerga rasm kerak. Rasm yuboring 📸", "ru": "Здесь нужно фото. Пришлите картинку 📸", "en": "A photo is needed here. Send a picture 📸"},
    "phone_use_button": {
        "uz": "Iltimos, pastdagi tugma orqali telefon raqamingizni yuboring 👇",
        "ru": "Пожалуйста, отправьте номер кнопкой ниже 👇",
        "en": "Please share your number using the button below 👇",
    },
    "ask_phone": {
        "uz": "📱 Telefon raqamingizni yuboring — pastdagi tugmani bosing 👇",
        "ru": "📱 Отправьте номер телефона — нажмите кнопку ниже 👇",
        "en": "📱 Share your phone number — tap the button below 👇",
    },
    "ask_region": {
        "uz": "📍 Qaysi hududdansiz? Tadbirlar hudud bo'yicha ko'rsatiladi 👇",
        "ru": "📍 Из какого вы региона? Мероприятия показываются по региону 👇",
        "en": "📍 Which region are you from? Events are shown by region 👇",
    },
    "not_set": {"uz": "⚠️ Kiritilmagan", "ru": "⚠️ Не указан", "en": "⚠️ Not set"},
    "no_access": {"uz": "⛔️ Ruxsat yo'q", "ru": "⛔️ Нет доступа", "en": "⛔️ No access"},
    "rank_1": {"uz": "🌱 Nihol", "ru": "🌱 Росток", "en": "🌱 Sprout"},
    "rank_2": {"uz": "🌳 Daraxt", "ru": "🌳 Дерево", "en": "🌳 Tree"},
    "rank_3": {"uz": "🛡 Tabiat himoyachisi", "ru": "🛡 Защитник природы", "en": "🛡 Nature Guardian"},

    # ── /start ──
    "welcome_back": {
        "uz": "Salom, <b>{name}</b>!\nNima qilamiz? Pastdan tanlang 👇",
        "ru": "Привет, <b>{name}</b>!\nЧто делаем? Выберите ниже 👇",
        "en": "Hi, <b>{name}</b>!\nWhat would you like to do? Pick below 👇",
    },
    # ── 🎂 дни рождения (tgbot/services/birthdays.py) ──
    "bday_ask": {
        "uz": "🎂 Salom! Tug'ilgan kuningiz qachon?\n\nShu yerga yozib yuboring, masalan: <code>15.03.2008</code>\nO'sha kuni bot sizni tabriklaydi va <b>{pts} ball</b> sovg'a qiladi 🎁\n\n<i>Sanani faqat jamoamiz ko'radi.</i>",
        "ru": "🎂 Привет! Когда у вас день рождения?\n\nНапишите дату прямо сюда, например: <code>15.03.2008</code>\nВ этот день бот поздравит вас и подарит <b>{pts} баллов</b> 🎁\n\n<i>Дату видит только наша команда.</i>",
        "en": "🎂 Hi! When is your birthday?\n\nJust write the date here as day.month.year, e.g. <code>15.03.2008</code>\nOn that day the bot will congratulate you and give you <b>{pts} points</b> 🎁\n\n<i>Only our team can see the date.</i>",
    },
    "bday_saved": {
        "uz": "✅ Rahmat, yozib oldik: <b>{date}</b>.\nXato bo'lsa, sanani qaytadan yuboring.",
        "ru": "✅ Спасибо, записали: <b>{date}</b>.\nЕсли ошиблись, просто пришлите дату ещё раз.",
        "en": "✅ Thanks, saved: <b>{date}</b>.\nIf that's wrong, just send the date again.",
    },
    "bday_bad": {
        "uz": "Sanani tushunmadim. Kun.oy.yil tartibida, yili bilan yozing, masalan: <code>15.03.2008</code>",
        "ru": "Не получилось понять дату. Напишите день.месяц.год, вместе с годом, например: <code>15.03.2008</code>",
        "en": "I couldn't read that date. Use day.month.year, including the year, e.g. <code>15.03.2008</code>",
    },
    "bday_greet": {
        "uz": "🎉 <b>{name}, tug'ilgan kuningiz bilan!</b>\n\nSog'lik, omad va yam-yashil kunlar tilaymiz 🌿\nYashil Qo'llar jamoasidan sovg'a: <b>+{pts} ball</b> 🎁",
        "ru": "🎉 <b>{name}, с днём рождения!</b>\n\nЗдоровья, удачи и зелёных дней 🌿\nПодарок от команды Yashil Qo'llar: <b>+{pts} баллов</b> 🎁",
        "en": "🎉 <b>Happy birthday, {name}!</b>\n\nWe wish you health, luck and green days 🌿\nA gift from the Yashil Qo'llar team: <b>+{pts} points</b> 🎁",
    },
    "bday_owner": {
        "uz": "🎂 <b>Bugun tug'ilgan kun:</b>\n{list}\n\nBot tabrikladi va {pts} balldan sovg'a qildi. Siz ham tabriklab qo'ying!",
        "ru": "🎂 <b>Сегодня день рождения:</b>\n{list}\n\nБот поздравил и подарил по {pts} баллов. Поздравьте и вы!",
        "en": "🎂 <b>Birthday today:</b>\n{list}\n\nThe bot congratulated them and gave {pts} points each. Say hi too!",
    },
    "bday_unreachable": {"uz": "bot yoza olmadi", "ru": "бот не смог написать", "en": "the bot couldn't message them"},
    "bday_all_ask": {
        "uz": "👆 Volontyorlarga shunday xabar boradi (har kimga o'z tilida).\nTug'ilgan kuni yozilmaganlar: <b>{n}</b>. Yuboramizmi?",
        "ru": "👆 Так выглядит сообщение для волонтёров (каждому на его языке).\nБез даты рождения: <b>{n}</b>. Отправляем?",
        "en": "👆 This is the message volunteers will get (each in their own language).\nWithout a birth date: <b>{n}</b>. Send it?",
    },
    "bday_all_none": {"uz": "Hamma tug'ilgan kunini yozgan yoki so'ralgan ✅", "ru": "Все уже написали дату или получили вопрос ✅", "en": "Everyone has given a date or been asked ✅"},
    "bday_all_go": {"uz": "✅ Yuborish ({n})", "ru": "✅ Отправить ({n})", "en": "✅ Send ({n})"},
    "bday_all_no": {"uz": "❌ Hozir emas", "ru": "❌ Не сейчас", "en": "❌ Not now"},
    "bday_all_started": {"uz": "🚀 Yuborish boshlandi. Tugagach yozaman.", "ru": "🚀 Рассылка началась. Напишу, когда закончу.", "en": "🚀 Sending. I'll write when it's done."},
    "bday_all_later": {"uz": "Yuborilmadi. Istalgan payt: /tugilgan_kun", "ru": "Не отправлено. Вернуться к этому: /tugilgan_kun", "en": "Not sent. Come back any time: /tugilgan_kun"},
    "bday_all_done": {"uz": "✅ Yetkazildi: <b>{ok}</b>. Botni bloklagan: {fail}.", "ru": "✅ Доставлено: <b>{ok}</b>. Не дошло (заблокировали бота): {fail}.", "en": "✅ Delivered: <b>{ok}</b>. Not delivered (blocked the bot): {fail}."},
    "login_ask": {
        "uz": "🔐 Kimdir saytga <b>sizning nomingizdan</b> kirmoqchi.\n\nBu siz bo'lsangiz va saytni hozir o'zingiz ochgan bo'lsangiz, tasdiqlang. Havolani boshqa odam yuborgan bo'lsa, «Yo'q» ni bosing.",
        "ru": "🔐 Кто-то входит на сайт <b>под вашим именем</b>.\n\nЕсли это вы и сайт открыли сами, подтвердите. Если ссылку прислал кто-то другой, нажмите «Нет».",
        "en": "🔐 Someone is signing in to the website <b>as you</b>.\n\nIf it's you and you opened the site yourself, confirm. If someone sent you this link, tap “No”.",
    },
    "btn_login_yes": {"uz": "✅ Ha, bu men", "ru": "✅ Да, это я", "en": "✅ Yes, it's me"},
    "btn_login_no": {"uz": "❌ Yo'q", "ru": "❌ Нет", "en": "❌ No"},
    "tglink_ask": {
        "uz": "🔗 Bu Telegramni saytdagi hisobga bog'laymizmi?\n\n👤 <b>{name}</b>\n📧 {email}\n\nBu sizning hisobingiz bo'lmasa, «Yo'q» ni bosing.",
        "ru": "🔗 Привязать этот Telegram к аккаунту на сайте?\n\n👤 <b>{name}</b>\n📧 {email}\n\nЕсли это не ваш аккаунт, нажмите «Нет».",
        "en": "🔗 Link this Telegram to a website account?\n\n👤 <b>{name}</b>\n📧 {email}\n\nIf this isn't your account, tap “No”.",
    },
    "tglink_has_account": {
        "uz": "Bu Telegramda allaqachon hisobingiz bor. Saytga «Telegram orqali kirish» tugmasi bilan kiring: ballar va tadbirlar o'sha yerda.",
        "ru": "У этого Telegram уже есть аккаунт. Войдите на сайт кнопкой «Войти через Telegram»: ваши баллы и мероприятия там.",
        "en": "This Telegram already has an account. Sign in to the website with “Log in with Telegram”: your points and events are there.",
    },
    "login_refused": {"uz": "Kirish bekor qilindi.", "ru": "Вход отменён.", "en": "Sign-in cancelled."},
    "password_blocked": {
        "uz": "❌ Juda ko'p noto'g'ri urinish. 15 daqiqadan keyin qayta urinib ko'ring yoki boshqa usulni tanlang 👇",
        "ru": "❌ Слишком много неверных попыток. Попробуйте через 15 минут или выберите другой способ 👇",
        "en": "❌ Too many wrong attempts. Try again in 15 minutes or choose another way 👇",
    },
    "login_confirmed": {
        "uz": "✅ <b>Kirish tasdiqlandi!</b>\n\nSayt ochiq turgan oynaga qayting — siz allaqachon hisobingizdasiz.",
        "ru": "✅ <b>Вход подтверждён!</b>\n\nВернитесь на вкладку с сайтом — вы уже в аккаунте.",
        "en": "✅ <b>Login confirmed!</b>\n\nGo back to the website tab — you're already signed in.",
    },
    "login_expired": {
        "uz": "⚠️ Kirish havolasi eskirgan yoki allaqachon ishlatilgan.\nSaytga qaytib, qaytadan kirib ko'ring.",
        "ru": "⚠️ Ссылка для входа устарела или уже использована.\nВернитесь на сайт и попробуйте войти ещё раз.",
        "en": "⚠️ This login link has expired or was already used.\nGo back to the website and try again.",
    },
    "qr_bad_format": {"uz": "❌ QR-kod noto'g'ri.", "ru": "❌ Неверный QR-код.", "en": "❌ Invalid QR code."},

    # ── привязка аккаунта с сайта ──
    "ask_has_site_account": {
        "uz": "Salom! Biz Yashil Qo'llar: shaharlarni birga tozalaymiz va daraxt ekamiz.\n\nyashilqollar.uz saytida hisobingiz bormi?",
        "ru": "Привет! Мы Yashil Qo'llar: вместе убираем города и сажаем деревья.\n\nУ вас уже есть аккаунт на сайте yashilqollar.uz?",
        "en": "Hi! We are Yashil Qo'llar: we clean up cities and plant trees together.\n\nDo you already have an account on yashilqollar.uz?",
    },
    "btn_has_site": {
        "uz": "✅ Ha, saytda ro'yxatdan o'tganman",
        "ru": "✅ Да, я зарегистрирован на сайте",
        "en": "✅ Yes, I have a website account",
    },
    "btn_first_time": {"uz": "🆕 Yo'q, birinchi marta", "ru": "🆕 Нет, я здесь впервые", "en": "🆕 No, I'm new here"},
    "new_user_welcome": {
        "uz": "Tanishganimizdan xursandmiz, <b>{name}</b>!\n\nRo'yxatdan o'tish bir daqiqa oladi. Pastdagi tugmani bosing 👇",
        "ru": "Рады знакомству, <b>{name}</b>!\n\nРегистрация займёт минуту. Нажмите кнопку ниже 👇",
        "en": "Nice to meet you, <b>{name}</b>!\n\nSigning up takes a minute. Tap the button below 👇",
    },
    "ask_site_email": {
        "uz": "Saytda ro'yxatdan o'tgan email manzilingizni yozing 👇",
        "ru": "Напишите email, с которым вы зарегистрированы на сайте 👇",
        "en": "Type the email you used on the website 👇",
    },
    "email_not_found": {
        "uz": "❌ Bunday email bilan hisob topilmadi.\n\nEmailni tekshirib qayta yozing yoki yangi ro'yxatdan o'ting 👇",
        "ru": "❌ Аккаунт с таким email не найден.\n\nПроверьте email и напишите снова или зарегистрируйтесь заново 👇",
        "en": "❌ No account found with this email.\n\nCheck it and type again, or sign up as a new user 👇",
    },
    "btn_new_signup": {"uz": "🆕 Yangi ro'yxatdan o'tish", "ru": "🆕 Зарегистрироваться заново", "en": "🆕 Sign up as new"},
    "already_linked_self": {
        "uz": "✅ Bu hisob allaqachon sizning Telegramingizga bog'langan.",
        "ru": "✅ Этот аккаунт уже привязан к вашему Telegram.",
        "en": "✅ This account is already linked to your Telegram.",
    },
    "linked_other_tg": {
        "uz": "⚠️ Bu email boshqa Telegram akkauntga bog'langan.\nAgar bu sizning hisobingiz bo'lsa, admin bilan bog'laning.",
        "ru": "⚠️ Этот email привязан к другому Telegram-аккаунту.\nЕсли это ваш аккаунт — напишите администратору.",
        "en": "⚠️ This email is linked to another Telegram account.\nIf it's yours, please contact an admin.",
    },
    "account_found": {
        "uz": "🔎 Saytda hisob topildi: <b>{name}</b> ({email})\n\n"
              "Qayta ro'yxatdan o'tish shart emas — shu hisobni Telegramga bog'laymiz. "
              "Bu sizning hisobingiz ekanini tasdiqlang 👇",
        "ru": "🔎 Найден аккаунт на сайте: <b>{name}</b> ({email})\n\n"
              "Заново регистрироваться не нужно — просто привяжем этот аккаунт к Telegram. "
              "Подтвердите, что это ваш аккаунт 👇",
        "en": "🔎 Found your website account: <b>{name}</b> ({email})\n\n"
              "No need to sign up again — we'll link this account to Telegram. "
              "Confirm it's yours 👇",
    },
    "btn_login_password": {"uz": "🔑 Parol bilan kirish", "ru": "🔑 Войти по паролю", "en": "🔑 Log in with password"},
    "btn_email_code": {
        "uz": "📧 Emailga kod yuborish (parolni unutdim)",
        "ru": "📧 Код на email (забыл пароль)",
        "en": "📧 Email me a code (forgot password)",
    },
    "btn_admin_confirm": {"uz": "🙋 Admin orqali tasdiqlash", "ru": "🙋 Подтвердить через админа", "en": "🙋 Confirm via admin"},
    "btn_other_email": {"uz": "✏️ Boshqa email kiritish", "ru": "✏️ Ввести другой email", "en": "✏️ Use another email"},
    "session_expired": {
        "uz": "Sessiya tugadi. /start ni bosing.",
        "ru": "Сессия истекла. Нажмите /start.",
        "en": "Session expired. Press /start.",
    },
    "ask_password": {
        "uz": "🔑 Saytdagi parolingizni yozing 👇",
        "ru": "🔑 Введите пароль от сайта 👇",
        "en": "🔑 Type your website password 👇",
    },
    "btn_forgot_password": {
        "uz": "📧 Parolni unutdim — emailga kod",
        "ru": "📧 Забыл пароль — код на email",
        "en": "📧 Forgot password — email me a code",
    },
    "admin_request_sent": {
        "uz": "🙋 So'rovingiz adminlarga yuborildi. Tasdiqlashlari bilan sizga xabar keladi.",
        "ru": "🙋 Запрос отправлен администраторам. Как только подтвердят — придёт сообщение.",
        "en": "🙋 Your request was sent to the admins. You'll get a message once they confirm.",
    },
    "ask_email_again": {"uz": "Email manzilingizni yozing 👇", "ru": "Напишите ваш email 👇", "en": "Type your email 👇"},
    "wrong_password": {
        "uz": "❌ Parol noto'g'ri. Qayta yozing yoki boshqa usulni tanlang 👇",
        "ru": "❌ Неверный пароль. Попробуйте снова или выберите другой способ 👇",
        "en": "❌ Wrong password. Try again or choose another way 👇",
    },
    "code_email_subject": {
        "uz": "Yashil Qo'llar — tasdiqlash kodi",
        "ru": "Yashil Qo'llar — код подтверждения",
        "en": "Yashil Qo'llar — verification code",
    },
    "code_email_body": {
        "uz": "Sizning tasdiqlash kodingiz: {code}\n\nKodni @YashilQollar botiga yuboring. Kod 10 daqiqa amal qiladi.\n"
              "Agar siz so'ramagan bo'lsangiz — bu xatni e'tiborsiz qoldiring.",
        "ru": "Ваш код подтверждения: {code}\n\nОтправьте его боту @YashilQollar. Код действует 10 минут.\n"
              "Если вы его не запрашивали — просто проигнорируйте это письмо.",
        "en": "Your verification code: {code}\n\nSend it to the @YashilQollar bot. The code is valid for 10 minutes.\n"
              "If you didn't request it, just ignore this email.",
    },
    "code_wait": {
        "uz": "⏳ Kod yaqinda yuborildi. Qayta yuborish uchun {sec} soniya kuting.",
        "ru": "⏳ Код уже отправлен. Повторно можно через {sec} сек.",
        "en": "⏳ A code was just sent. You can resend in {sec} s.",
    },
    "email_send_failed": {
        "uz": "⚠️ Emailga xat yuborib bo'lmadi. Admin orqali tasdiqlashingiz mumkin 👇",
        "ru": "⚠️ Не удалось отправить письмо. Можно подтвердить через админа 👇",
        "en": "⚠️ Couldn't send the email. You can confirm via an admin instead 👇",
    },
    "code_sent": {
        "uz": "📧 <b>{email}</b> manziliga 6 xonali kod yubordik.\nKodni shu yerga yozing 👇\n\n<i>Xat kelmasa — «Spam» papkasini tekshiring.</i>",
        "ru": "📧 Мы отправили 6-значный код на <b>{email}</b>.\nНапишите его сюда 👇\n\n<i>Не пришло? Проверьте папку «Спам».</i>",
        "en": "📧 We sent a 6-digit code to <b>{email}</b>.\nType it here 👇\n\n<i>Nothing arrived? Check your Spam folder.</i>",
    },
    "btn_resend": {"uz": "🔁 Qayta yuborish", "ru": "🔁 Отправить ещё раз", "en": "🔁 Resend"},
    "code_expired": {
        "uz": "⌛ Kod eskirgan. «🔁 Qayta yuborish» tugmasini bosing.",
        "ru": "⌛ Код истёк. Нажмите «🔁 Отправить ещё раз».",
        "en": "⌛ The code has expired. Tap «🔁 Resend».",
    },
    "code_too_many": {
        "uz": "❌ Juda ko'p noto'g'ri urinish. «🔁 Qayta yuborish» bilan yangi kod oling.",
        "ru": "❌ Слишком много неверных попыток. Запросите новый код кнопкой «🔁 Отправить ещё раз».",
        "en": "❌ Too many wrong attempts. Get a new code with «🔁 Resend».",
    },
    "code_wrong": {
        "uz": "❌ Kod noto'g'ri. Qolgan urinishlar: {left}",
        "ru": "❌ Неверный код. Осталось попыток: {left}",
        "en": "❌ Wrong code. Attempts left: {left}",
    },
    "adm_link_request": {
        "uz": "🙋 <b>Hisobni bog'lash so'rovi</b>\n\nTelegram: {tg} ({uname}, <code>{tg_id}</code>)\n"
              "Saytdagi hisob: <b>{email}</b>\n\nBu shu odamning hisobi ekaniga ishonchingiz komilmi?",
        "ru": "🙋 <b>Запрос на привязку аккаунта</b>\n\nTelegram: {tg} ({uname}, <code>{tg_id}</code>)\n"
              "Аккаунт на сайте: <b>{email}</b>\n\nВы уверены, что это аккаунт этого человека?",
        "en": "🙋 <b>Account link request</b>\n\nTelegram: {tg} ({uname}, <code>{tg_id}</code>)\n"
              "Website account: <b>{email}</b>\n\nAre you sure this account belongs to this person?",
    },
    "no_username": {"uz": "username yo'q", "ru": "без username", "en": "no username"},
    "btn_link_yes": {"uz": "✅ Bog'lash", "ru": "✅ Привязать", "en": "✅ Link"},
    "btn_link_no": {"uz": "❌ Rad etish", "ru": "❌ Отклонить", "en": "❌ Decline"},
    "adm_link_declined_mark": {"uz": "❌ <b>Rad etildi</b>", "ru": "❌ <b>Отклонено</b>", "en": "❌ <b>Declined</b>"},
    "link_declined_user": {
        "uz": "❌ Hisobni bog'lash so'rovi rad etildi. Admin bilan bog'laning.",
        "ru": "❌ Запрос на привязку отклонён. Свяжитесь с администратором.",
        "en": "❌ Your link request was declined. Please contact an admin.",
    },
    "adm_link_done_mark": {
        "uz": "✅ <b>Bog'landi</b> ({admin})",
        "ru": "✅ <b>Привязано</b> ({admin})",
        "en": "✅ <b>Linked</b> ({admin})",
    },
    "linked_short": {"uz": "Bog'landi", "ru": "Привязано", "en": "Linked"},
    "link_approved_user": {
        "uz": "✅ Admin tasdiqladi! Hisobingiz ({email}) Telegramga bog'landi.\nDavom etish uchun /start ni bosing.",
        "ru": "✅ Админ подтвердил! Ваш аккаунт ({email}) привязан к Telegram.\nНажмите /start, чтобы продолжить.",
        "en": "✅ An admin approved it! Your account ({email}) is now linked to Telegram.\nPress /start to continue.",
    },
    "err_account_not_found": {"uz": "❌ Hisob topilmadi.", "ru": "❌ Аккаунт не найден.", "en": "❌ Account not found."},
    "err_account_other_tg": {
        "uz": "⚠️ Bu hisob allaqachon boshqa Telegram akkauntga bog'langan.",
        "ru": "⚠️ Этот аккаунт уже привязан к другому Telegram.",
        "en": "⚠️ This account is already linked to another Telegram account.",
    },
    "err_tg_other_account": {
        "uz": "⚠️ Bu Telegram akkaunt boshqa hisobga bog'langan. Admin bilan bog'laning.",
        "ru": "⚠️ Этот Telegram уже привязан к другому аккаунту. Свяжитесь с админом.",
        "en": "⚠️ This Telegram account is linked to a different profile. Please contact an admin.",
    },
    "link_success": {
        "uz": "✅ Xush kelibsiz, <b>{name}</b>! Hisobingiz Telegram bilan bog'landi.",
        "ru": "✅ Добро пожаловать, <b>{name}</b>! Аккаунт привязан к Telegram.",
        "en": "✅ Welcome, <b>{name}</b>! Your account is now linked to Telegram.",
    },
    "profile_ready": {"uz": "🎉 Profilingiz tayyor!", "ru": "🎉 Профиль готов!", "en": "🎉 Your profile is ready!"},

    # ── регистрация ──
    # номер вопроса («2/6») добавляет сама анкета — tgbot/handlers/register.py
    "reg_ask_name": {
        "uz": "✍️ Ism va familiyangizni yozing, masalan: <code>Aziza Karimova</code>\n<i>Sertifikatda shunday yoziladi.</i>",
        "ru": "✍️ Напишите имя и фамилию, например: <code>Азиза Каримова</code>\n<i>Так они будут в сертификате.</i>",
        "en": "✍️ Enter your first and last name, e.g. <code>Aziza Karimova</code>\n<i>This is how they'll appear on your certificate.</i>",
    },
    "reg_bad_name": {
        "uz": "Ism va familiyani harflar bilan yozing, masalan: <code>Aziza Karimova</code>",
        "ru": "Напишите имя и фамилию буквами, например: <code>Азиза Каримова</code>",
        "en": "Please write your first and last name in letters, e.g. <code>Aziza Karimova</code>",
    },
    "reg_ask_birth": {
        "uz": "🎂 Tug'ilgan kuningizni yozing, masalan: <code>15.03.2008</code>\n<i>Uni faqat jamoamiz ko'radi.</i>",
        "ru": "🎂 Напишите дату рождения, например: <code>15.03.2008</code>\n<i>Её видит только наша команда.</i>",
        "en": "🎂 Enter your date of birth as day.month.year, e.g. <code>15.03.2008</code>\n<i>Only our team can see it.</i>",
    },
    "reg_bad_birth": {
        "uz": "Sanani tushunmadim. Kun.oy.yil tartibida yozing, masalan: <code>15.03.2008</code>",
        "ru": "Не получилось понять дату. Напишите день.месяц.год, например: <code>15.03.2008</code>",
        "en": "I couldn't read that date. Use day.month.year, e.g. <code>15.03.2008</code>",
    },
    "reg_ask_district": {
        "uz": "🏘 Qaysi tuman yoki shahardansiz? Tugmani tanlang 👇",
        "ru": "🏘 Из какого вы района или города? Выберите кнопкой 👇",
        "en": "🏘 Which district or city are you from? Pick one below 👇",
    },
    "reg_ask_occupation": {
        "uz": "🎒 Hozir nima bilan shug'ullanasiz? 👇",
        "ru": "🎒 Чем вы сейчас занимаетесь? 👇",
        "en": "🎒 What do you do at the moment? 👇",
    },
    "reg_bad_text": {
        "uz": "Iltimos, javobni matn bilan yozing.",
        "ru": "Пожалуйста, ответьте текстом.",
        "en": "Please answer with text.",
    },
    "reg_photo_failed": {
        "uz": "Rasm yuklanmadi. Yana bir marta yuboring yoki o'tkazib yuboring.",
        "ru": "Фото не загрузилось. Отправьте ещё раз или пропустите.",
        "en": "The photo didn't upload. Send it again or skip.",
    },
    "reg_unfinished": {
        "uz": "📝 Ro'yxatdan o'tish oxirigacha yetmagan: tadbirlarni ko'rish uchun yana bir necha savol qoldi.",
        "ru": "📝 Регистрация не закончена: осталось несколько вопросов, чтобы видеть мероприятия.",
        "en": "📝 Your sign-up isn't finished: a few more questions and you'll see the events.",
    },
    "btn_reg_finish": {"uz": "📝 Davom etish", "ru": "📝 Закончить регистрацию", "en": "📝 Finish sign-up"},
    "more_offer": {
        "uz": "✨ Profilingizni to'ldirsangiz, sizga yaqin tadbirlarga taklif qilamiz. Istalgan savolni o'tkazib yuborish mumkin.",
        "ru": "✨ Дополните профиль, и мы сможем звать вас на мероприятия рядом. Любой вопрос можно пропустить.",
        "en": "✨ Complete your profile so we can invite you to events nearby. You can skip any question.",
    },
    "btn_more": {"uz": "✨ Profilni to'ldirish", "ru": "✨ Дополнить профиль", "en": "✨ Complete my profile"},
    "btn_more_stop": {"uz": "✅ Yetarli", "ru": "✅ Хватит", "en": "✅ That's enough"},
    "more_done": {"uz": "✅ Rahmat, profilingiz saqlandi!", "ru": "✅ Спасибо, профиль сохранён!", "en": "✅ Thanks, your profile is saved!"},
    "more_nothing": {"uz": "✅ Profilingiz to'liq.", "ru": "✅ Профиль уже заполнен.", "en": "✅ Your profile is already complete."},
    "reg_ask_region": {
        "uz": "📍 Qaysi hududdansiz? Pastdagi tugmalardan tanlang 👇",
        "ru": "📍 Из какого вы региона? Выберите кнопкой ниже 👇",
        "en": "📍 Which region are you from? Pick one below 👇",
    },
    "reg_ask_education": {
        "uz": "🎓 O‘qish joyingizni kiriting 👇",
        "ru": "🎓 Где вы учитесь? 👇",
        "en": "🎓 Where do you study? 👇",
    },
    "reg_ask_experience": {
        "uz": "Avval volontyorlik qilganmisiz? Qayerda va nima qilganingizni yozing 👇",
        "ru": "Вы уже были волонтёром? Напишите, где и что делали 👇",
        "en": "Have you volunteered before? Tell us where and what you did 👇",
    },
    "reg_ask_photo": {"uz": "📸 Profil uchun rasmingizni yuboring", "ru": "📸 Пришлите фото для профиля", "en": "📸 Send a photo for your profile"},
    "reg_ask_phone": {
        "uz": "📱 Telefon raqamingiz kerak. Pastdagi tugmani bosing 👇",
        "ru": "📱 Нужен ваш номер телефона. Нажмите кнопку ниже 👇",
        "en": "📱 We need your phone number. Tap the button below 👇",
    },
    "reg_other_phone": {
        "uz": "Bu boshqa odamning raqamiga o'xshaydi. O'z raqamingizni pastdagi tugma bilan yuboring 👇",
        "ru": "Похоже, это чужой номер. Отправьте свой кнопкой ниже 👇",
        "en": "That looks like someone else's number. Share your own with the button below 👇",
    },
    "reg_already": {
        "uz": "Siz allaqachon ro'yxatdan o'tgansiz ✅",
        "ru": "Вы уже зарегистрированы ✅",
        "en": "You're already registered ✅",
    },
    "reg_done": {
        "uz": "✅ Tayyor, endi siz Yashil Qo'llar volontyorisiz!",
        "ru": "✅ Готово, теперь вы волонтёр Yashil Qo'llar!",
        "en": "✅ Done, you're now a Yashil Qo'llar volunteer!",
    },

    # ── о нас / контакты / магазин ──
    "about_text": {
        "uz": "<b>Yashil Qo'llar</b> O'zbekiston yoshlarining ekologik jamoasi. Dam olish kunlari chiqindi yig'amiz va daraxt ekamiz. Biz <b>{count}</b> kishimiz.\n\nBirinchi marta kelish uchun tajriba shart emas.\n\n🌐 yashilqollar.uz\n📢 @yashilqollar",
        "ru": "<b>Yashil Qo'llar</b> это экологическая команда молодёжи Узбекистана. По выходным убираем мусор и сажаем деревья. Нас <b>{count}</b>.\n\nЧтобы прийти впервые, опыт не нужен.\n\n🌐 yashilqollar.uz\n📢 @yashilqollar",
        "en": "<b>Yashil Qo'llar</b> is an environmental team of young people in Uzbekistan. On weekends we pick up litter and plant trees. There are <b>{count}</b> of us.\n\nNo experience needed to come for the first time.\n\n🌐 yashilqollar.uz\n📢 @yashilqollar",
    },
    "partners_empty": {"uz": "Hozircha hamkorlar ro'yxati bo'sh.", "ru": "Список партнёров пока пуст.", "en": "No partners yet."},
    "partners_title": {"uz": "<b>Hamkorlarimiz</b>", "ru": "<b>Наши партнёры</b>", "en": "<b>Our partners</b>"},
    "join_text": {
        "uz": "<b>Bizga yozing</b>\n\nSavol, taklif yoki jamoaga qo'shilish: @yqadmin\nHamkorlik: @abdulboriyw",
        "ru": "<b>Напишите нам</b>\n\nВопрос, идея или хотите в команду: @yqadmin\nПартнёрство: @abdulboriyw",
        "en": "<b>Contact us</b>\n\nQuestions, ideas or joining the team: @yqadmin\nPartnerships: @abdulboriyw",
    },
    "shop_soon": {"uz": "<b>🙃 Sahifa tayyorlanmoqda</b>", "ru": "<b>🙃 Раздел в разработке</b>", "en": "<b>🙃 Coming soon</b>"},

    # ── мероприятия ──
    "events_title": {
        "uz": "<b>Kelgusi tadbirlar</b>: bularga yozilish mumkin.\n<b>O'tgan tadbirlar</b>: qayerda bo'lganimizni ko'ring.",
        "ru": "<b>Предстоящие</b>: сюда можно записаться.\n<b>Прошедшие</b>: посмотрите, где мы уже были.",
        "en": "<b>Upcoming</b>: events you can sign up for.\n<b>Past</b>: see where we've been.",
    },
    "events_none": {
        "uz": "Hududingizda hozircha tadbir yo'q. Yangisi chiqsa, bot sizga yozadi.",
        "ru": "В вашем регионе пока нет мероприятий. Появится новое, бот вам напишет.",
        "en": "No events in your region yet. When there's a new one, the bot will message you.",
    },
    "events_no_region": {
        "uz": "📍 Tadbirlar hudud bo'yicha ko'rsatiladi, lekin sizda hudud tanlanmagan.\n"
              "<b>👤 Mening profilim → 📍 Hududni o'zgartirish</b>",
        "ru": "📍 Мероприятия показываются по региону, а у вас он не выбран.\n"
              "<b>👤 Мой профиль → 📍 Изменить регион</b>",
        "en": "📍 Events are shown by region, but you haven't picked one.\n"
              "<b>👤 My profile → 📍 Change region</b>",
    },
    "event_seats": {"uz": "👥 <b>Joylar:</b> {count}/{max}", "ru": "👥 <b>Места:</b> {count}/{max}", "en": "👥 <b>Spots:</b> {count}/{max}"},
    "event_already": {"uz": "✅ <b>Siz yozilgansiz</b>", "ru": "✅ <b>Вы записаны</b>", "en": "✅ <b>You're signed up</b>"},
    "event_full": {
        "uz": "<b>Joy qolmadi.</b> Navbatga yozilishingiz mumkin: joy bo'shasa, sizga o'tadi.",
        "ru": "<b>Мест не осталось.</b> Можно встать в очередь: освободится место, оно станет вашим.",
        "en": "<b>No spots left.</b> You can join the waitlist: if a spot frees up, it's yours.",
    },
    # 📢 обязательная подписка на канал (tgbot/middlewares/subscription.py)
    "sub_gate": {
        "uz": "Salom! Bu <b>Yashil Qo'llar</b> boti.\n\nBoshlash uchun kanalimizga obuna bo'ling: tadbirlar va yangiliklar o'sha yerda chiqadi. Keyin <b>«✅ Obuna bo'ldim»</b> ni bosing.",
        "ru": "Привет! Это бот <b>Yashil Qo'llar</b>.\n\nДля начала подпишитесь на наш канал: там выходят мероприятия и новости. Потом нажмите <b>«✅ Я подписался»</b>.",
        "en": "Hi! This is the <b>Yashil Qo'llar</b> bot.\n\nFirst, join our channel: that's where events and news come out. Then tap <b>«✅ I've joined»</b>.",
    },
    "sub_btn_join": {"uz": "📢 Kanalga obuna bo'lish", "ru": "📢 Подписаться на канал", "en": "📢 Join the channel"},
    "sub_btn_check": {"uz": "✅ Obuna bo'ldim", "ru": "✅ Я подписался", "en": "✅ I've joined"},
    "sub_need": {
        "uz": "📢 Avval kanalimizga obuna bo'ling",
        "ru": "📢 Сначала подпишитесь на наш канал",
        "en": "📢 Please join our channel first",
    },
    "sub_not_yet": {
        "uz": "Hali obunani ko'rmayapmiz. Kanalni oching, «Obuna bo'lish»ni bosing va shu yerga qayting.",
        "ru": "Пока не видим подписку. Откройте канал, нажмите «Подписаться» и вернитесь сюда.",
        "en": "We don't see you in the channel yet. Open it, press «Join» and come back here.",
    },
    "sub_ok": {"uz": "✅ Rahmat! Xush kelibsiz", "ru": "✅ Спасибо! Добро пожаловать", "en": "✅ Thanks! Welcome"},
    # ⛔ записался и не пришёл → следующие 2 мероприятия нельзя (app_telegram/services.py, noshow_block)
    "event_noshow": {
        "uz": "<b>Siz o'tgan tadbirga yozilib, kelmagansiz.</b>\nShu sababli keyingi 2 ta tadbirga yozilib bo'lmaydi, undan keyin yana mumkin.\n\nKelolmasangiz, oldindan xabar bering: joyingiz boshqaga nasib qiladi.",
        "ru": "<b>Вы записались на прошлое мероприятие и не пришли.</b>\nПоэтому на 2 следующих записаться нельзя, потом снова можно.\n\nЕсли не получается прийти, предупредите заранее: место достанется другому.",
        "en": "<b>You signed up for the last event and didn't come.</b>\nSo you can't join the next 2 events. After that you can again.\n\nIf you can't make it, tell us in advance so someone else gets the spot.",
    },
    "event_subscribe_first": {
        "uz": "Yozilish uchun kanalimizga obuna bo'ling va tugmani qayta bosing.",
        "ru": "Чтобы записаться, подпишитесь на наш канал и нажмите кнопку ещё раз.",
        "en": "To sign up, join our channel and tap the button again.",
    },
    "btn_join_channel": {"uz": "📢 Kanalga a'zo bo'lish", "ru": "📢 Подписаться на канал", "en": "📢 Join the channel"},
    "event_already_applied": {"uz": "Siz bu tadbirga yozilgansiz ✅", "ru": "Вы уже записаны на это мероприятие ✅", "en": "You're already signed up for this event ✅"},
    "event_gone": {"uz": "Bu tadbir endi yo'q.", "ru": "Этого мероприятия больше нет.", "en": "This event is no longer available."},
    "event_other_region": {
        "uz": "Bu tadbir boshqa hududda. Faqat o'z hududingizdagi tadbirlarga yozilish mumkin.",
        "ru": "Это мероприятие в другом регионе. Записаться можно только в своём.",
        "en": "This event is in another region. You can only sign up in your own.",
    },
    "event_no_seats": {"uz": "Joy qolmadi.", "ru": "Мест не осталось.", "en": "No spots left."},
    "event_accepted": {
        "uz": "✅ <b>«{title}» tadbiriga yozildingiz</b>\n\nTadbirda <b>🌿 Mening QR-kodim</b> ni ochib, koordinatorga ko'rsating.\nKelolmasangiz, eslatmadagi tugma bilan xabar bering.",
        "ru": "✅ <b>Вы записаны на «{title}»</b>\n\nНа месте откройте <b>🌿 Мой QR-код</b> и покажите координатору.\nЕсли не сможете прийти, предупредите кнопкой в напоминании.",
        "en": "✅ <b>You're signed up for «{title}»</b>\n\nAt the event open <b>🌿 My QR code</b> and show it to the coordinator.\nIf you can't come, let us know with the button in the reminder.",
    },
    "event_accepted_chat": {"uz": "\n\n👥 Tadbir guruhi: {link}", "ru": "\n\n👥 Группа мероприятия: {link}", "en": "\n\n👥 Event group: {link}"},
    "past_empty": {"uz": "O'tgan tadbirlar hozircha yo'q.", "ru": "Прошедших мероприятий пока нет.", "en": "No past events yet."},

    # ── отзывы ──
    "fb_ask": {
        "uz": "<b>{title}</b> sizga qanday o'tdi? 1 dan 5 gacha baholang:",
        "ru": "Как прошло мероприятие <b>{title}</b>? Поставьте оценку от 1 до 5:",
        "en": "How was <b>{title}</b>? Rate it from 1 to 5:",
    },
    "fb_ask_comment": {
        "uz": "Rahmat, bahoyingiz: {rating}⭐\n\nNimani yaxshilashimiz kerak? Bitta xabarda yozing.\nYozgingiz kelmasa, pastdagi tugmani bosing 👇",
        "ru": "Спасибо, ваша оценка: {rating}⭐\n\nЧто нам стоит улучшить? Напишите одним сообщением.\nНе хочется писать, нажмите кнопку ниже 👇",
        "en": "Thanks, your rating: {rating}⭐\n\nWhat should we improve? Write it in one message.\nDon't feel like writing? Tap the button below 👇",
    },
    "fb_thanks_nocomment": {
        "uz": "✅ Bahoingiz uchun rahmat!\n\nKerakli tugmani yana bir marta bosing 👇",
        "ru": "✅ Спасибо за оценку!\n\nНажмите нужную кнопку ещё раз 👇",
        "en": "✅ Thanks for rating!\n\nTap the button you wanted once more 👇",
    },
    "fb_thanks": {"uz": "✅ Rahmat! Fikringizni albatta o'qiymiz.", "ru": "✅ Спасибо! Мы обязательно прочитаем.", "en": "✅ Thank you! We'll read it for sure."},
    "fb_thanks_short": {"uz": "✅ Bahoingiz uchun rahmat!", "ru": "✅ Спасибо за оценку!", "en": "✅ Thanks for rating!"},
    "fb_no_comment": {"uz": "(izohsiz)", "ru": "(без комментария)", "en": "(no comment)"},
    "adm_new_feedback": {
        "uz": "📩 <b>Yangi fikr-mulohaza!</b>\n\n👤 <b>Kim:</b> {name} ({uname})\n🚀 <b>Tadbir:</b> {project}\n{stars} <b>({rating}/5)</b>\n\n💬 <i>{comment}</i>",
        "ru": "📩 <b>Новый отзыв!</b>\n\n👤 <b>Кто:</b> {name} ({uname})\n🚀 <b>Мероприятие:</b> {project}\n{stars} <b>({rating}/5)</b>\n\n💬 <i>{comment}</i>",
        "en": "📩 <b>New feedback!</b>\n\n👤 <b>Who:</b> {name} ({uname})\n🚀 <b>Event:</b> {project}\n{stars} <b>({rating}/5)</b>\n\n💬 <i>{comment}</i>",
    },

    # ── профиль ──
    "profile_menu_title": {"uz": "Profilingiz 👇", "ru": "Ваш профиль 👇", "en": "Your profile 👇"},
    "profile_card": {
        "uz": "<b>{name}</b>\n{role} · {region}\n\nBallar: <b>{balance}</b>\nDaraja: {rank}\nTadbirlar: <b>{events}</b>\nTelefon: {phone}\n\n",
        "ru": "<b>{name}</b>\n{role} · {region}\n\nБаллы: <b>{balance}</b>\nУровень: {rank}\nМероприятия: <b>{events}</b>\nТелефон: {phone}\n\n",
        "en": "<b>{name}</b>\n{role} · {region}\n\nPoints: <b>{balance}</b>\nLevel: {rank}\nEvents: <b>{events}</b>\nPhone: {phone}\n\n",
    },
    "profile_region_warning": {
        "uz": "❗ Hudud tanlanmagan, shuning uchun tadbirlar ko'rinmaydi. <b>«📍 Hududni o'zgartirish»</b> ni bosing.\n\n",
        "ru": "❗ Регион не выбран, поэтому мероприятия не видны. Нажмите <b>«📍 Изменить регион»</b>.\n\n",
        "en": "❗ No region is set, so you can't see events. Tap <b>«📍 Change region»</b>.\n\n",
    },
    "profile_events": {"uz": "<b>Qayerda bo'lgansiz</b>\n{list}", "ru": "<b>Где вы были</b>\n{list}", "en": "<b>Where you've been</b>\n{list}"},
    "profile_no_events": {
        "uz": "Hozircha hech qayerda. Birinchi tadbiringizni «🌱 Tadbirlar» bo'limidan tanlang.",
        "ru": "Пока нигде. Выберите первое мероприятие в разделе «🌱 Мероприятия».",
        "en": "Nowhere yet. Pick your first event in «🌱 Events».",
    },
    "ask_new_name": {
        "uz": "Yangi ism va familiyangizni yozing. Sertifikatda shunday chiqadi.",
        "ru": "Напишите новое имя и фамилию. Так они будут в сертификате.",
        "en": "Write your new first and last name. This is how they'll appear on certificates.",
    },
    "name_saved": {"uz": "✅ Saqlandi: <b>{name}</b>", "ru": "✅ Сохранено: <b>{name}</b>", "en": "✅ Saved: <b>{name}</b>"},
    "ask_new_photo": {"uz": "📸 Profil uchun yangi rasm yuboring", "ru": "📸 Пришлите новое фото для профиля", "en": "📸 Send a new profile photo"},
    "photo_saved": {"uz": "✅ Yangi rasm saqlandi", "ru": "✅ Новое фото сохранено", "en": "✅ New photo saved"},
    "ask_new_region": {"uz": "📍 Hududingizni tanlang", "ru": "📍 Выберите свой регион", "en": "📍 Pick your region"},
    "region_saved": {"uz": "✅ Saqlandi: <b>{region}</b>", "ru": "✅ Сохранено: <b>{region}</b>", "en": "✅ Saved: <b>{region}</b>"},

    # ── QR ──
    "qr_caption": {
        "uz": "<b>Sizning QR-kodingiz</b>\n\nTadbirda koordinatorga ko'rsating: u skaner qilgach, sizga 10 ball tushadi.",
        "ru": "<b>Ваш QR-код</b>\n\nПокажите его координатору на мероприятии: он отсканирует, и вам придут 10 баллов.",
        "en": "<b>Your QR code</b>\n\nShow it to the coordinator at the event: once it's scanned, you get 10 points.",
    },
    "qr_no_rights": {
        "uz": "QR-kodni faqat koordinatorlar skaner qiladi.",
        "ru": "Сканировать QR-коды могут только координаторы.",
        "en": "Only coordinators can scan QR codes.",
    },
    "qr_user_not_found": {"uz": "Bunday volontyor topilmadi.", "ru": "Такого волонтёра нет в базе.", "en": "This volunteer wasn't found."},
    "qr_wrong_region": {'uz': "⛔️ <b>{name}</b> — {pregion}dan. «{project}» esa {eregion} tadbiri.\nBoshqa hudud odamini belgilab bo'lmaydi — bu xato. Agar u ko'chib o'tgan bo'lsa, avval profilidagi hududni o'zgartiring.", 'ru': '⛔️ <b>{name}</b> — из региона {pregion}, а «{project}» — мероприятие региона {eregion}.\nОтмечать человека из другого региона нельзя — это ошибка. Если он переехал, сначала смените регион в его профиле.', 'en': "⛔️ <b>{name}</b> is from {pregion}, but «{project}» is a {eregion} event.\nYou can't mark someone from another region — it's a mistake. If they moved, change the region in their profile first."},
    "qr_wrong_region_short": {'uz': "⛔️ Bu odam {pregion}dan, tadbir esa {eregion}da. Boshqa hudud — belgilab bo'lmaydi.", 'ru': '⛔️ Человек из региона {pregion}, а мероприятие — {eregion}. Другой регион — отметить нельзя.', 'en': "⛔️ This person is from {pregion}, the event is in {eregion}. Another region — can't mark."},
    "qr_no_project": {
        "uz": "{region}: hozir faol tadbir yo'q.",
        "ru": "{region}: сейчас нет активных мероприятий.",
        "en": "{region}: there are no active events right now.",
    },
    "qr_already": {
        "uz": "<b>{name}</b> «{project}» tadbirida allaqachon belgilangan.",
        "ru": "<b>{name}</b> уже отмечен(а) на «{project}».",
        "en": "<b>{name}</b> is already checked in for «{project}».",
    },
    "qr_success": {
        "uz": "✅ <b>{name}</b> keldi\n\nTadbir: {project}{note}\nBalans: <b>{balance}</b>\nBelgiladi: {scanner} ({role})",
        "ru": "✅ <b>{name}</b> на месте\n\nМероприятие: {project}{note}\nБаланс: <b>{balance}</b>\nОтметил(а): {scanner} ({role})",
        "en": "✅ <b>{name}</b> is here\n\nEvent: {project}{note}\nBalance: <b>{balance}</b>\nChecked in by: {scanner} ({role})",
    },
    "qr_auto_added": {
        "uz": "\n<i>Yozilmagan edi, bot o'zi qo'shdi.</i>",
        "ru": "\n<i>Записи не было, бот добавил сам.</i>",
        "en": "\n<i>Wasn't signed up, so the bot added them.</i>",
    },
    "attended_moved": {
        "uz": "✏️ <b>Tuzatish:</b> siz <b>«{project}»</b> tadbirida qatnashgansiz — skanerda xato bilan boshqa tadbir tanlangan edi. Ballaringiz joyida: <b>{balance} ball</b>.",
        "ru": "✏️ <b>Исправление:</b> вы участвовали в <b>«{project}»</b> — при сканировании по ошибке было выбрано другое мероприятие. Баллы на месте: <b>{balance}</b>.",
        "en": "✏️ <b>Correction:</b> you took part in <b>«{project}»</b> — a different event was selected by mistake when scanning. Your points are safe: <b>{balance}</b>.",
    },
    "attended_notify": {
        "uz": "<b>Kelganingiz uchun rahmat!</b>\n«{project}»: +10 ball. Balansingiz: <b>{balance}</b>.\n\nSertifikat ertaga ertalab shu yerga keladi.",
        "ru": "<b>Спасибо, что пришли!</b>\n«{project}»: +10 баллов. Ваш баланс: <b>{balance}</b>.\n\nСертификат придёт сюда завтра утром.",
        "en": "<b>Thank you for coming!</b>\n«{project}»: +10 points. Your balance: <b>{balance}</b>.\n\nYour certificate will arrive here tomorrow morning.",
    },

    # ── уведомления из админки сайта ──
    "role_promo": {
        "uz": "<b>Tabriklaymiz!</b> Endi siz jamoadasiz: <b>{role}</b>.\n\nQR-kodni qanday skaner qilish va yana nimalar mumkinligi: /help",
        "ru": "<b>Поздравляем!</b> Теперь вы в команде: <b>{role}</b>.\n\nКак сканировать QR-коды и что ещё вам доступно: /help",
        "en": "<b>Congratulations!</b> You're on the team now: <b>{role}</b>.\n\nHow to scan QR codes and what else you can do: /help",
    },
    "new_event_invite": {
        "uz": "Salom, {name}! Yangi tadbir: <b>{title}</b>\n\nYozilish: «🌱 Tadbirlar» → «📅 Kelgusi tadbirlar» → «✅ Ro'yxatdan o'tish».",
        "ru": "Привет, {name}! Новое мероприятие: <b>{title}</b>\n\nЗаписаться: «🌱 Мероприятия» → «📅 Предстоящие» → «✅ Записаться».",
        "en": "Hi, {name}! New event: <b>{title}</b>\n\nTo sign up: «🌱 Events» → «📅 Upcoming events» → «✅ Register».",
    },
    "remind_region": {
        "uz": "Salom! Botda hududingiz tanlanmagan, shuning uchun yaqin tadbirlarni ko'rmayapsiz.\n\n«👤 Mening profilim» → «📍 Hududni o'zgartirish» ni bosing va ro'yxatdan tanlang.",
        "ru": "Привет! В боте не выбран ваш регион, поэтому вы не видите мероприятия рядом.\n\nНажмите «👤 Мой профиль» → «📍 Изменить регион» и выберите из списка.",
        "en": "Hi! Your region isn't set in the bot, so you can't see events near you.\n\nTap «👤 My profile» → «📍 Change region» and pick it from the list.",
    },

    # ── админ-панель в боте ──
    "adm_menu": {
        "uz": "<b>Admin panel</b>\n\n<b>Tadbirlar</b>: qatnashchilar, Excel, odam qo'shish, xabar\n<b>Qidirish</b>: odamni topish, rol yoki adminlik berish\n<b>Kelganlar hisoboti</b>: davr va hudud bo'yicha\n<b>Buyruq</b>: yozing yoki ayting, masalan «bugun toshkent excel»\n<b>Excel</b>: barcha foydalanuvchilar\n<b>Rassilka</b>: hammaga qanday yozish",
        "ru": "<b>Админ-панель</b>\n\n<b>Мероприятия</b>: участники, Excel, добавить человека, написать всем\n<b>Поиск</b>: найти человека, дать роль или админку\n<b>Отчёт</b>: кто пришёл, по дням и регионам\n<b>Команда</b>: напишите или скажите, например «сегодня ташкент excel»\n<b>Excel</b>: все пользователи\n<b>Рассылка</b>: как написать всем",
        "en": "<b>Admin panel</b>\n\n<b>Events</b>: participants, Excel, add a person, message everyone\n<b>Search</b>: find a person, give a role or admin rights\n<b>Attendance report</b>: who came, by period and region\n<b>Command</b>: type or say it, e.g. «today tashkent excel»\n<b>Excel</b>: all users\n<b>Broadcast</b>: how to message everyone",
    },
    "adm_btn_report": {"uz": "📋 Kelganlar hisoboti", "ru": "📋 Отчёт: кто пришёл", "en": "📋 Attendance report"},
    "rep_pick_period": {"uz": "📋 <b>Kelganlar hisoboti</b>\n\n1/2 · Qaysi davr?", "ru": "📋 <b>Отчёт: кто пришёл</b>\n\n1/2 · За какой период?",
                        "en": "📋 <b>Attendance report</b>\n\n1/2 · Which period?"},
    "rep_pick_region": {"uz": "📋 <b>Kelganlar hisoboti</b> · {period}\n\n2/2 · Qaysi hudud? (tadbir o'tgan hudud)",
                        "ru": "📋 <b>Отчёт: кто пришёл</b> · {period}\n\n2/2 · Какой регион? (где прошло мероприятие)",
                        "en": "📋 <b>Attendance report</b> · {period}\n\n2/2 · Which region? (where the event took place)"},
    "rep_p_today": {"uz": "📅 Bugun", "ru": "📅 Сегодня", "en": "📅 Today"},
    "rep_p_yesterday": {"uz": "⏪ Kecha", "ru": "⏪ Вчера", "en": "⏪ Yesterday"},
    "rep_p_week": {"uz": "🗓 Oxirgi 7 kun", "ru": "🗓 Последние 7 дней", "en": "🗓 Last 7 days"},
    "rep_p_month": {"uz": "📆 Shu oy", "ru": "📆 Этот месяц", "en": "📆 This month"},
    "rep_p_all": {"uz": "♾ Butun vaqt", "ru": "♾ За всё время", "en": "♾ All time"},
    "rep_all_regions": {"uz": "🌍 Barcha hududlar", "ru": "🌍 Все регионы", "en": "🌍 All regions"},
    "rep_tashkent": {"uz": "Toshkent (shahar + viloyat)", "ru": "Ташкент (город + область)", "en": "Tashkent (city + region)"},
    "rep_caption": {
        "uz": "📋 <b>Kelganlar</b>: {n} ta qatnashuv · {people} kishi · {events} ta tadbir\n📅 {period}\n📍 {region}\n\n{lines}",
        "ru": "📋 <b>Пришли</b>: {n} отметок · {people} чел. · {events} мероприятий\n📅 {period}\n📍 {region}\n\n{lines}",
        "en": "📋 <b>Attended</b>: {n} check-ins · {people} people · {events} events\n📅 {period}\n📍 {region}\n\n{lines}",
    },
    "rep_empty": {"uz": "🤷 Bu davrda va hududda hech kim belgilanmagan.\n📅 {period} · 📍 {region}",
                  "ru": "🤷 За этот период в этом регионе никто не отмечен.\n📅 {period} · 📍 {region}",
                  "en": "🤷 Nobody was checked in for this period and region.\n📅 {period} · 📍 {region}"},
    "rep_btn_text": {"uz": "💬 Ro'yxatni chatda ko'rsatish", "ru": "💬 Показать список в чате", "en": "💬 Show the list in chat"},
    "rep_btn_again": {"uz": "🔁 Boshqa hisobot", "ru": "🔁 Другой отчёт", "en": "🔁 Another report"},
    "rep_list_title": {"uz": "📋 <b>Kelganlar</b> · {period} · {region} — {n}", "ru": "📋 <b>Пришли</b> · {period} · {region} — {n}",
                       "en": "📋 <b>Attended</b> · {period} · {region} — {n}"},
    "rep_sheet_people": {"uz": "Kelganlar", "ru": "Пришли", "en": "Attended"},
    "rep_sheet_events": {"uz": "Tadbirlar", "ru": "Мероприятия", "en": "Events"},
    "rep_total": {"uz": "JAMI", "ru": "ИТОГО", "en": "TOTAL"},
    "rep_people_headers": {
        "uz": ["№", "F.I.Sh", "Telefon", "Telegram", "Email", "Yosh", "O'qish joyi", "Volontyor hududi", "Tadbir", "Tadbir hududi", "Tadbir sanasi", "Ball"],
        "ru": ["№", "ФИО", "Телефон", "Telegram", "Email", "Возраст", "Место учёбы", "Регион волонтёра", "Мероприятие", "Регион мероприятия", "Дата", "Баллы"],
        "en": ["#", "Full name", "Phone", "Telegram", "Email", "Age", "Education", "Volunteer region", "Event", "Event region", "Date", "Points"],
    },
    "rep_event_headers": {
        "uz": ["№", "Tadbir", "Hudud", "Sana", "Yozilgan", "Kelgan", "%"],
        "ru": ["№", "Мероприятие", "Регион", "Дата", "Записались", "Пришли", "%"],
        "en": ["#", "Event", "Region", "Date", "Registered", "Attended", "%"],
    },
    "ask_btn": {"uz": "🤖 Savol berish", "ru": "🤖 Задать вопрос", "en": "🤖 Ask a question"},
    "ask_exit_btn": {"uz": "⬅️ Chiqish", "ru": "⬅️ Выйти", "en": "⬅️ Exit"},
    "ask_intro": {
        "uz": "🤖 <b>Savolingizni yozing yoki ovozli xabar yuboring</b> 🎤 — bot, sayt, ilova, tadbirlar, ballar, sertifikat haqida. O'zbekcha, ruscha — farqi yo'q.\n💡 Umuman olganda, botga istalgan paytda savol yozsangiz ham javob beraman.\nChiqish — «⬅️ Chiqish».",
        "ru": "🤖 <b>Напишите вопрос или отправьте голосовое</b> 🎤 — про бота, сайт, приложение, мероприятия, баллы, сертификаты. На узбекском или русском — неважно.\n💡 Вообще, можно просто написать боту вопрос в любой момент — я отвечу.\nВыйти — «⬅️ Выйти».",
        "en": "🤖 <b>Type a question or send a voice message</b> 🎤 — about the bot, website, app, events, points, certificates. Uzbek, Russian or English.\n💡 In fact, you can message the bot a question at any time — I'll answer.\nTo leave — «⬅️ Exit».",
    },
    "ask_bye": {"uz": "👌 Yana savol bo'lsa — «❓ Qo'llanma» → «🤖 Savol berish» yoki /ask.",
                "ru": "👌 Будут вопросы — «❓ Инструкция» → «🤖 Задать вопрос» или /ask.",
                "en": "👌 More questions? «❓ How it works» → «🤖 Ask a question» or /ask."},
    "ask_fallback": {"uz": "🙏 Bu savolga javob topolmadim. Hududingiz koordinatorlariga yozing: ilova → Reyting → «Jamoa».",
                     "ru": "🙏 Не нашёл ответа на этот вопрос. Напишите координаторам вашего региона: приложение → Рейтинг → «Команда».",
                     "en": "🙏 I couldn't find an answer. Please message your region's coordinators: app → Top → «Team»."},
    "ask_limit": {"uz": "⏳ Bugungi savollar limiti tugadi ({n} ta). Ertaga yana so'rang yoki koordinatorga yozing: ilova → Reyting → «Jamoa».",
                  "ru": "⏳ Лимит вопросов на сегодня исчерпан ({n}). Спросите завтра или напишите координатору: приложение → Рейтинг → «Команда».",
                  "en": "⏳ Today's question limit is used up ({n}). Ask again tomorrow or message a coordinator: app → Top → «Team»."},
    "ask_ai_note": {"uz": "\n\n<i>🤖 Sun'iy intellekt javobi — xato bo'lishi mumkin.</i>", "ru": "\n\n<i>🤖 Ответ ИИ — может содержать ошибки.</i>",
                    "en": "\n\n<i>🤖 AI answer — may contain mistakes.</i>"},
    "voice_tip": {"uz": "🎤 Ovozli xabarni tinglay olmayman. Klaviaturadagi 🎙 mikrofonni bosib aytib yozing — telefon uni o'zi matnga aylantiradi.",
                  "ru": "🎤 Голосовые сообщения я не слушаю. Нажмите 🎙 на клавиатуре и продиктуйте — телефон сам превратит речь в текст.",
                  "en": "🎤 I can't listen to voice messages. Tap 🎙 on your keyboard and dictate — your phone turns it into text."},
    "adm_btn_cmd": {"uz": "🎙 Buyruq (matn yoki ovoz)", "ru": "🎙 Команда (текст или голос)", "en": "🎙 Command (text or voice)"},
    "cmd_help": {
        "uz": "🎙 <b>Buyruq rejimi</b> — yozing yoki <b>ovozli xabar</b> yuboring (o'zbekcha/ruscha):\n\n"
              "• <code>bugun toshkent excel</code> — kim keldi, Excel\n• <code>kecha samarqand kelganlar</code>\n"
              "• <code>farg'ona koordinatorlari</code>\n"
              "• <code>kelgusi tadbirlar</code>\n• <code>top Aziza</code> yoki <code>top +99890…</code>\n\n"
              "Faqat ko'rish va hisobotlar. Rol berish, xabar yuborish — tugmalar orqali.{ai}\nChiqish — «⬅️ Menyu».",
        "ru": "🎙 <b>Режим команд</b> — напишите или отправьте <b>голосовое</b> (узбекский/русский):\n\n"
              "• <code>сегодня ташкент excel</code> — кто пришёл, Excel\n• <code>вчера самарканд пришли</code>\n"
              "• <code>координаторы фергана</code>\n"
              "• <code>ближайшие мероприятия</code>\n• <code>найди Азиза</code> или <code>найди +99890…</code>\n\n"
              "Только просмотр и отчёты. Роли и рассылки — кнопками.{ai}\nВыйти — «⬅️ Меню».",
        "en": "🎙 <b>Command mode</b> — type or send a <b>voice message</b> (Uzbek/Russian):\n\n"
              "• <code>today tashkent excel</code> — who came, Excel\n• <code>yesterday samarkand attended</code>\n"
              "• <code>coordinators fergana</code>\n"
              "• <code>upcoming events</code>\n• <code>find Aziza</code> or <code>find +99890…</code>\n\n"
              "Read-only: reports and lookups. Roles and broadcasts — via buttons.{ai}\nLeave — «⬅️ Menu».",
    },
    "cmd_ai_on": {"uz": "\n🤖 Boshqacha aytsangiz ham tushunaman (bepul AI).", "ru": "\n🤖 Понимаю и свободные формулировки (бесплатный ИИ).",
                  "en": "\n🤖 Free-form phrasing works too (free AI)."},
    "cmd_doing": {"uz": "⏳ Tayyorlayapman: {what}", "ru": "⏳ Готовлю: {what}", "en": "⏳ Preparing: {what}"},
    "cmd_unknown": {"uz": "🤷 Tushunmadim. Masalan: <code>bugun toshkent excel</code>, <code>samarqand koordinatorlari</code>, <code>kelgusi tadbirlar</code>, <code>top Aziza</code>.",
                    "ru": "🤷 Не понял. Например: <code>сегодня ташкент excel</code>, <code>координаторы самарканд</code>, <code>ближайшие мероприятия</code>, <code>найди Азиза</code>.",
                    "en": "🤷 Didn't get that. E.g.: <code>today tashkent excel</code>, <code>coordinators samarkand</code>, <code>upcoming events</code>, <code>find Aziza</code>."},
    "cmd_coord_title": {"uz": "👥 <b>Jamoa</b> · {region} — {n}", "ru": "👥 <b>Команда</b> · {region} — {n}", "en": "👥 <b>Team</b> · {region} — {n}"},
    "cmd_events_title": {"uz": "📅 <b>Kelgusi tadbirlar</b> (30 kun) · {region} — {n}", "ru": "📅 <b>Ближайшие мероприятия</b> (30 дней) · {region} — {n}",
                         "en": "📅 <b>Upcoming events</b> (30 days) · {region} — {n}"},
    "cmd_none": {"uz": "🤷 Hech narsa topilmadi.", "ru": "🤷 Ничего не найдено.", "en": "🤷 Nothing found."},
    "cmd_find_none": {"uz": "🤷 «{q}» topilmadi.", "ru": "🤷 «{q}» не найден.", "en": "🤷 «{q}» not found."},
    "cmd_found": {"uz": "🔎 Topildi: {n}", "ru": "🔎 Найдено: {n}", "en": "🔎 Found: {n}"},
    "btn_invite": {"uz": "👥 Do'stni taklif qilish", "ru": "👥 Пригласить друга", "en": "👥 Invite a friend"},
    "invite_text": {
        "uz": "Do'stingizga shu havolani yuboring. U ro'yxatdan o'tib, birinchi tadbiriga kelganda sizga <b>+{bonus} ball</b> tushadi.\n\n{link}\n\nTaklif qilganlaringiz: <b>{invited}</b>, tadbirga kelgani: <b>{joined}</b>, ballaringiz: <b>+{earned}</b>",
        "ru": "Отправьте другу эту ссылку. Когда он зарегистрируется и впервые придёт на мероприятие, вам придут <b>+{bonus} баллов</b>.\n\n{link}\n\nПриглашено: <b>{invited}</b>, пришли: <b>{joined}</b>, ваши баллы: <b>+{earned}</b>",
        "en": "Send this link to a friend. When they sign up and come to their first event, you get <b>+{bonus} points</b>.\n\n{link}\n\nInvited: <b>{invited}</b>, came: <b>{joined}</b>, your points: <b>+{earned}</b>",
    },
    "invite_btn_share": {"uz": "📤 Do'stga yuborish", "ru": "📤 Отправить другу", "en": "📤 Send to a friend"},
    "invite_share_text": {
        "uz": "Yashil Qo'llar bilan birga chiqindi yig'amiz va daraxt ekamiz. Sen ham kel!",
        "ru": "Мы с Yashil Qo'llar убираем мусор и сажаем деревья. Приходи с нами!",
        "en": "We pick up litter and plant trees with Yashil Qo'llar. Come along!",
    },
    "ref_bonus": {
        "uz": "Do'stingiz <b>{name}</b> birinchi tadbiriga keldi. Sizga <b>+{bonus} ball</b>, balans: <b>{balance}</b>.",
        "ru": "Ваш друг <b>{name}</b> впервые пришёл на мероприятие. Вам <b>+{bonus} баллов</b>, баланс: <b>{balance}</b>.",
        "en": "Your friend <b>{name}</b> came to their first event. <b>+{bonus} points</b> for you, balance: <b>{balance}</b>.",
    },
    "rem_day": {
        "uz": "<b>Ertaga ko'rishamiz: {title}</b>\n\n🗓 {date}, {time}\n📍 {place}\n\nKelolmasangiz, pastdagi tugmani bosing: joyingiz boshqaga o'tadi.",
        "ru": "<b>Завтра увидимся: {title}</b>\n\n🗓 {date}, {time}\n📍 {place}\n\nЕсли не сможете прийти, нажмите кнопку ниже: место достанется другому.",
        "en": "<b>See you tomorrow: {title}</b>\n\n🗓 {date}, {time}\n📍 {place}\n\nIf you can't come, tap the button below so someone else gets the spot.",
    },
    "rem_2h": {
        "uz": "<b>2 soatdan keyin boshlaymiz: {title}</b>\n\n🕐 {time}\n📍 {place}\n\nQR-kodingizni koordinatorga ko'rsatishni unutmang.",
        "ru": "<b>Начинаем через 2 часа: {title}</b>\n\n🕐 {time}\n📍 {place}\n\nНе забудьте показать QR-код координатору.",
        "en": "<b>We start in 2 hours: {title}</b>\n\n🕐 {time}\n📍 {place}\n\nDon't forget to show your QR code to the coordinator.",
    },
    "rem_group": {"uz": "\n👥 Guruh: {link}", "ru": "\n👥 Группа: {link}", "en": "\n👥 Group: {link}"},
    "rem_btn_qr": {"uz": "🌿 QR-kod", "ru": "🌿 QR-код", "en": "🌿 QR code"},
    "rem_btn_no": {"uz": "❌ Kelolmayman", "ru": "❌ Не смогу", "en": "❌ Can't come"},
    "rem_cancelled": {
        "uz": "Xabar berganingiz uchun rahmat. «{title}» dagi joyingiz bo'shatildi. Keyingisida kutamiz!",
        "ru": "Спасибо, что предупредили. Ваше место на «{title}» освобождено. Ждём на следующем!",
        "en": "Thanks for letting us know. Your spot at «{title}» is free now. See you at the next one!",
    },
    "rem_cant_cancel": {"uz": "✅ Siz bu tadbirga allaqachon kelgansiz.", "ru": "✅ Вы уже отмечены на этом мероприятии.", "en": "✅ You're already checked in for this event."},
    "rem_not_found": {"uz": "Bu tadbirga yozilmagansiz.", "ru": "Вы не записаны на это мероприятие.", "en": "You're not signed up for this event."},
    "adm_btn_noshow": {"uz": "🚫 Kelmaganlar / kelolmayman", "ru": "🚫 Не пришли / отказались", "en": "🚫 No-shows / cancelled"},
    "adm_noshow_title": {"uz": "🚫 <b>{title}</b>", "ru": "🚫 <b>{title}</b>", "en": "🚫 <b>{title}</b>"},
    "adm_noshow_head": {"uz": "Yozilgan, lekin kelmagan: <b>{n}</b>", "ru": "Записались, но не пришли: <b>{n}</b>", "en": "Signed up but didn't come: <b>{n}</b>"},
    "adm_noshow_future": {"uz": "Tadbir hali o'tmagan. Hozir yozilganlar (kelishi kutilmoqda): <b>{n}</b>", "ru": "Мероприятие ещё не прошло. Сейчас записаны (ждём): <b>{n}</b>",
                          "en": "The event hasn't happened yet. Currently signed up: <b>{n}</b>"},
    "adm_cancel_head": {"uz": "❌ Eslatmada «Kelolmayman» deganlar: <b>{n}</b>", "ru": "❌ Нажали «Не смогу» в напоминании: <b>{n}</b>", "en": "❌ Tapped «Can't come» in a reminder: <b>{n}</b>"},
    "adm_btn_shopw": {"uz": "🛍 Do'kon: kim nima xohlaydi", "ru": "🛍 Магазин: что хотят", "en": "🛍 Shop: what people want"},
    "adm_shopw_title": {"uz": "🛍 <b>Eko-do'kon — «Xohlayman»</b>", "ru": "🛍 <b>Эко-магазин — «Хочу»</b>", "en": "🛍 <b>Eco shop — «I want it»</b>"},
    "adm_shopw_note": {"uz": "Shu raqamlarga qarab qaysi sovg'alarni birinchi tayyorlashni hal qiling.", "ru": "По этим цифрам решайте, какие подарки готовить первыми.",
                       "en": "Use these numbers to decide which gifts to prepare first."},
    "shop_stickers": {"uz": "🌿 Stikerlar", "ru": "🌿 Стикеры", "en": "🌿 Stickers"},
    "shop_pin": {"uz": "📍 Znachok", "ru": "📍 Значок", "en": "📍 Pin"},
    "shop_bracelet": {"uz": "📿 Bilaguzuk", "ru": "📿 Браслет", "en": "📿 Bracelet"},
    "shop_notebook": {"uz": "📓 Eko-bloknot", "ru": "📓 Эко-блокнот", "en": "📓 Notebook"},
    "shop_bag": {"uz": "👜 Eko-sumka", "ru": "👜 Эко-сумка", "en": "👜 Tote bag"},
    "shop_cap": {"uz": "🧢 Kepka", "ru": "🧢 Кепка", "en": "🧢 Cap"},
    "shop_tree": {"uz": "🌳 Nomingizdan ko'chat", "ru": "🌳 Дерево от имени", "en": "🌳 Tree in your name"},
    "shop_tshirt": {"uz": "👕 Futbolka", "ru": "👕 Футболка", "en": "👕 T-shirt"},
    "shop_thermos": {"uz": "🥤 Termos", "ru": "🥤 Термос", "en": "🥤 Thermos"},
    "shop_hoodie": {"uz": "🧥 Xudi", "ru": "🧥 Худи", "en": "🧥 Hoodie"},
    "rep_sheet_noshow": {"uz": "Kelmaganlar", "ru": "Не пришли", "en": "No-shows"},
    "digest_title": {"uz": "📅 <b>Bu hafta hududingizda:</b>", "ru": "📅 <b>На этой неделе в вашем регионе:</b>", "en": "📅 <b>This week in your region:</b>"},
    "digest_hint": {"uz": "Yozilish uchun pastdagi tugmani bosing 👇", "ru": "Чтобы записаться — нажмите кнопку ниже 👇", "en": "Tap a button below to sign up 👇"},
    "digest_full": {"uz": "joy yo'q — navbatga yozilish mumkin", "ru": "мест нет — можно встать в очередь", "en": "full — you can join the waitlist"},
    "digest_off_btn": {"uz": "🔕 Haftalik xabarni o'chirish", "ru": "🔕 Отключить еженедельную рассылку", "en": "🔕 Turn off weekly digest"},
    "digest_off_done": {"uz": "🔕 Haftalik xabar o'chirildi. Qayta yoqish: /digest", "ru": "🔕 Еженедельная рассылка отключена. Включить снова: /digest",
                        "en": "🔕 Weekly digest turned off. Turn it back on: /digest"},
    "digest_on_done": {"uz": "🔔 Haftalik xabar yoqildi — har dushanba hududingiz tadbirlari.", "ru": "🔔 Еженедельная рассылка включена — по понедельникам мероприятия вашего региона.",
                       "en": "🔔 Weekly digest is on — your region's events every Monday."},
    "cv_caption": {"uz": "📄 <b>Volontyorlik faoliyati</b> — barcha tadbirlaringiz, sanalar va sertifikat raqamlari. Universitet, ish yoki grant uchun ilova qiling.",
                   "ru": "📄 <b>Волонтёрская деятельность</b> — все ваши мероприятия, даты и номера сертификатов. Прикладывайте для вуза, работы или гранта.",
                   "en": "📄 <b>Volunteer record</b> — all your events, dates and certificate numbers. Attach it for university, jobs or grants."},
    "cert_caption": {
        "uz": "Sertifikatingiz tayyor: <b>«{title}»</b>\n№ {number}\n\nBarcha sertifikatlar: /sertifikat",
        "ru": "Ваш сертификат готов: <b>«{title}»</b>\n№ {number}\n\nВсе сертификаты: /sertifikat",
        "en": "Your certificate is ready: <b>«{title}»</b>\n№ {number}\n\nAll certificates: /sertifikat",
    },
    "cert_list": {
        "uz": "<b>Sertifikatlaringiz: {n}</b>\nKeraklisini bosing, PDF keladi. Hammasi bitta hujjatda: /cv",
        "ru": "<b>Ваши сертификаты: {n}</b>\nНажмите нужный, придёт PDF. Всё одним документом: /cv",
        "en": "<b>Your certificates: {n}</b>\nTap one to get the PDF. Everything in one document: /cv",
    },
    "cert_none": {
        "uz": "Hozircha sertifikat yo'q. Tadbirda koordinator QR-kodingizni skaner qilsa, ertasi kuni keladi.",
        "ru": "Сертификатов пока нет. Координатор отсканирует ваш QR-код на мероприятии, и на следующий день придёт сертификат.",
        "en": "No certificates yet. Once a coordinator scans your QR code at an event, the certificate comes the next day.",
    },
    "cert_past": {"uz": "🎓 <b>Yangilik!</b> Endi sertifikatlaringiz doim qo'lingizda. O'tgan tadbirlar uchun sertifikatlaringiz tayyor: <b>{n} ta</b>.\n\n📥 Olish: /sertifikat yoki ilovada Profil → «Sertifikatlarim».",
                  "ru": "🎓 <b>Новое!</b> Теперь ваши сертификаты всегда под рукой. Сертификаты за прошлые мероприятия готовы: <b>{n}</b>.\n\n📥 Получить: /sertifikat или в приложении Профиль → «Мои сертификаты».",
                  "en": "🎓 <b>New!</b> Your certificates are now always at hand. Certificates for past events are ready: <b>{n}</b>.\n\n📥 Get them: /sertifikat or in the app Profile → «My certificates»."},
    "voice_long": {"uz": "🎤 Ovozli xabar juda uzun. 2 daqiqagacha qilib, qisqaroq so'rang.", "ru": "🎤 Голосовое слишком длинное. Запишите покороче — до 2 минут.",
                   "en": "🎤 The voice message is too long. Please keep it under 2 minutes."},
    "ai_error": {"uz": "⚠️ Sun'iy intellekt hozir javob bera olmadi. Qayta yuboring yoki savolni matn bilan yozing. (Admin: /ai — sababini ko'rsatadi.)",
                 "ru": "⚠️ ИИ сейчас не смог ответить. Отправьте ещё раз или напишите вопрос текстом. (Админам: /ai — покажет причину.)",
                 "en": "⚠️ The AI couldn't answer right now. Send it again or type your question. (Admins: /ai shows why.)"},
    "ai_menu": {"uz": "🤖 Aniq javobni topa olmadim. Mavzuni tanlang — tayyor javob bor 👇\nYoki savolni boshqacha yozing.",
                "ru": "🤖 Не нашёл точного ответа. Выберите тему — там готовый ответ 👇\nИли сформулируйте вопрос по-другому.",
                "en": "🤖 I couldn't find an exact answer. Pick a topic — there's a ready answer 👇\nOr rephrase your question."},
    "voice_menu": {"uz": "🎤 Ovozli xabarni hozir ocholmadim. Mavzuni tanlang 👇 yoki savolni matn bilan yozing.",
                   "ru": "🎤 Сейчас не удалось разобрать голосовое. Выберите тему 👇 или напишите вопрос текстом.",
                   "en": "🎤 I couldn't process the voice message right now. Pick a topic 👇 or type your question."},
    "faqbtn_register_bot": {"uz": "📝 Ro'yxatdan o'tish", "ru": "📝 Регистрация", "en": "📝 Sign up"},
    "faqbtn_join_event": {"uz": "🌱 Tadbirga yozilish", "ru": "🌱 Записаться", "en": "🌱 Join an event"},
    "faqbtn_qr": {"uz": "🌿 QR-kod", "ru": "🌿 QR-код", "en": "🌿 QR code"},
    "faqbtn_certificate": {"uz": "🎓 Sertifikat", "ru": "🎓 Сертификат", "en": "🎓 Certificate"},
    "faqbtn_points": {"uz": "⭐ Ballar", "ru": "⭐ Баллы", "en": "⭐ Points"},
    "faqbtn_password": {"uz": "🔑 Parol / sayt", "ru": "🔑 Пароль / сайт", "en": "🔑 Password / site"},
    "faqbtn_app": {"uz": "📱 Ilova", "ru": "📱 Приложение", "en": "📱 App"},
    "faqbtn_contact": {"uz": "👥 Kimga yozish", "ru": "👥 Кому написать", "en": "👥 Who to contact"},
    "small_talk": {
        "uz": "Salom! Men Yashil Qo'llar yordamchisiman. Savolingizni yozing yoki ovozli xabar yuboring. Masalan: «tadbirga qanday yozilaman?»",
        "ru": "Привет! Я помощник Yashil Qo'llar. Напишите вопрос или отправьте голосовое. Например: «как записаться на мероприятие?»",
        "en": "Hi! I'm the Yashil Qo'llar assistant. Type your question or send a voice message. For example: «how do I join an event?»",
    },
    "ai_busy_day": {"uz": "⏳ Bugungi bepul AI limiti tugadi — taxminan soat {time} da tiklanadi. Hozircha savolni matn bilan yozing: tayyor javoblardan topishga harakat qilaman.",
                    "ru": "⏳ Бесплатный лимит ИИ на сегодня закончился — восстановится примерно в {time}. Пока напишите вопрос текстом: постараюсь найти готовый ответ.",
                    "en": "⏳ Today's free AI limit is used up — it resets around {time}. For now, type your question: I'll try the ready answers."},
    "ai_busy": {"uz": "⏳ Sun'iy intellekt hozir band (bepul limit). 1 daqiqadan keyin qayta yuboring yoki savolni matn bilan yozing.",
                "ru": "⏳ ИИ сейчас занят (бесплатный лимит). Отправьте ещё раз через минуту или напишите вопрос текстом.",
                "en": "⏳ The AI is busy right now (free limit). Send it again in a minute or type your question."},
    "btn_wait_join": {"uz": "⏳ Navbatga yozilish", "ru": "⏳ Встать в очередь", "en": "⏳ Join the waitlist"},
    "btn_wait_leave": {"uz": "❌ Navbatdan chiqish", "ru": "❌ Выйти из очереди", "en": "❌ Leave the waitlist"},
    "wait_offer": {"uz": "⏳ Navbatga yoziling: kimdir kela olmasa, joy <b>avtomatik</b> sizga o'tadi va bot xabar beradi.",
                   "ru": "⏳ Встаньте в очередь: если кто-то не сможет прийти, место <b>автоматически</b> перейдёт вам и бот сообщит.",
                   "en": "⏳ Join the waitlist: if someone can't come, the spot goes to you <b>automatically</b> and the bot will tell you."},
    "wait_joined": {"uz": "✅ Siz navbatdasiz: <b>№{pos}</b>. Joy bo'shashi bilan avtomatik yozamiz va xabar beramiz.",
                    "ru": "✅ Вы в очереди: <b>№{pos}</b>. Как только освободится место — запишем автоматически и сообщим.",
                    "en": "✅ You're on the waitlist: <b>#{pos}</b>. As soon as a spot frees up we'll sign you up and let you know."},
    "wait_left": {"uz": "👌 Navbatdan chiqdingiz.", "ru": "👌 Вы вышли из очереди.", "en": "👌 You left the waitlist."},
    "wait_promoted": {
        "uz": "<b>Joy bo'shadi, siz ro'yxatdasiz!</b>\n«{title}», {when}\n\nTadbirda <b>🌿 Mening QR-kodim</b> ni koordinatorga ko'rsating.",
        "ru": "<b>Место освободилось, вы записаны!</b>\n«{title}», {when}\n\nНа месте покажите координатору <b>🌿 Мой QR-код</b>.",
        "en": "<b>A spot opened up and it's yours!</b>\n«{title}», {when}\n\nAt the event show <b>🌿 My QR code</b> to the coordinator.",
    },
    "adm_btn_events": {"uz": "📅 Tadbirlar", "ru": "📅 Мероприятия", "en": "📅 Events"},
    "adm_btn_find": {"uz": "🔎 Qidirish", "ru": "🔎 Поиск", "en": "🔎 Search"},
    "adm_btn_users_xlsx": {"uz": "📥 Excel (hamma)", "ru": "📥 Excel (все)", "en": "📥 Excel (all users)"},
    "adm_btn_bc": {"uz": "📢 Rassilka", "ru": "📢 Рассылка", "en": "📢 Broadcast"},
    "adm_btn_menu": {"uz": "⬅️ Menyu", "ru": "⬅️ Меню", "en": "⬅️ Menu"},
    "adm_btn_excel": {"uz": "📥 Excel", "ru": "📥 Excel", "en": "📥 Excel"},
    "adm_btn_attended": {"uz": "✅ Kelganlar", "ru": "✅ Пришедшие", "en": "✅ Attended"},
    "adm_btn_add": {"uz": "➕ Odam qo'shish", "ru": "➕ Добавить человека", "en": "➕ Add a person"},
    "adm_btn_msg": {"uz": "✉️ Xabar yuborish", "ru": "✉️ Написать участникам", "en": "✉️ Message participants"},
    "adm_btn_photos": {"uz": "📸 Rasm qo'shish", "ru": "📸 Добавить фото", "en": "📸 Add photos"},
    "adm_btn_events_back": {"uz": "⬅️ Tadbirlar", "ru": "⬅️ Мероприятия", "en": "⬅️ Events"},
    "adm_btn_done": {"uz": "✔️ Tugatish", "ru": "✔️ Готово", "en": "✔️ Done"},
    "adm_btn_cancel": {"uz": "❌ Bekor qilish", "ru": "❌ Отмена", "en": "❌ Cancel"},
    "adm_btn_back_event": {"uz": "⬅️ Tadbirga qaytish", "ru": "⬅️ К мероприятию", "en": "⬅️ Back to event"},
    "adm_btn_add_to_event": {"uz": "📅 Tadbirga qo'shish", "ru": "📅 Добавить в мероприятие", "en": "📅 Add to event"},
    "adm_btn_role": {"uz": "🎭 Rolni o'zgartirish", "ru": "🎭 Сменить роль", "en": "🎭 Change role"},
    "adm_btn_make_admin": {"uz": "👑 Admin qilish", "ru": "👑 Сделать админом", "en": "👑 Make admin"},
    "adm_btn_remove_admin": {"uz": "👑 Adminlikni olish", "ru": "👑 Снять админку", "en": "👑 Remove admin"},
    "adm_no_events": {"uz": "Tadbirlar yo'q.", "ru": "Мероприятий нет.", "en": "No events."},
    "adm_events_title": {
        "uz": "📅 <b>Tadbirlar</b> (so'nggi 60)\n🟢 faol · ⚪️ yopilgan\nRaqamlar: <b>kelgan / yozilgan</b>\n\n👇 Tadbirni tanlang",
        "ru": "📅 <b>Мероприятия</b> (последние 60)\n🟢 активно · ⚪️ закрыто\nЦифры: <b>пришли / записались</b>\n\n👇 Выберите мероприятие",
        "en": "📅 <b>Events</b> (latest 60)\n🟢 active · ⚪️ closed\nNumbers: <b>attended / registered</b>\n\n👇 Pick an event",
    },
    "adm_event_card": {
        "uz": "📅 <b>{title}</b>\n🗓 {date} · {region}\n📍 {place}\n{active}\n\n"
              "📝 Yozilgan: <b>{reg}</b> / {max}\n✅ Kelgan: <b>{att}</b>\n\n"
              "<i>📥 Excel — qatnashchilar ro'yxati (kelganlar birinchi, sertifikat uchun)\n"
              "➕ Odam qo'shish — yozilmagan, lekin kelgan odamni qo'shish\n"
              "✉️ Xabar — shu tadbir qatnashchilarining hammasiga</i>",
        "ru": "📅 <b>{title}</b>\n🗓 {date} · {region}\n📍 {place}\n{active}\n\n"
              "📝 Записались: <b>{reg}</b> / {max}\n✅ Пришли: <b>{att}</b>\n\n"
              "<i>📥 Excel — список участников (пришедшие первыми, для сертификатов)\n"
              "➕ Добавить — если человек пришёл, но не записался\n"
              "✉️ Написать — сообщение всем участникам этого мероприятия</i>",
        "en": "📅 <b>{title}</b>\n🗓 {date} · {region}\n📍 {place}\n{active}\n\n"
              "📝 Registered: <b>{reg}</b> / {max}\n✅ Attended: <b>{att}</b>\n\n"
              "<i>📥 Excel — participant list (attended first, for certificates)\n"
              "➕ Add — someone came but didn't register\n"
              "✉️ Message — send to everyone in this event</i>",
    },
    "adm_active": {"uz": "🟢 Faol", "ru": "🟢 Активно", "en": "🟢 Active"},
    "adm_inactive": {"uz": "⚪️ Faol emas", "ru": "⚪️ Неактивно", "en": "⚪️ Inactive"},
    "adm_event_not_found": {"uz": "Tadbir topilmadi.", "ru": "Мероприятие не найдено.", "en": "Event not found."},
    "adm_no_attended": {"uz": "Hali hech kim tasdiqlanmagan.", "ru": "Пока никто не отмечен.", "en": "Nobody checked in yet."},
    "adm_attended_title": {
        "uz": "✅ <b>{title}</b> — kelganlar ({n}):",
        "ru": "✅ <b>{title}</b> — пришли ({n}):",
        "en": "✅ <b>{title}</b> — attended ({n}):",
    },
    "adm_preparing": {"uz": "Tayyorlanmoqda…", "ru": "Готовлю…", "en": "Preparing…"},
    "adm_no_participants": {"uz": "Qatnashchilar yo'q.", "ru": "Участников нет.", "en": "No participants."},
    "adm_excel_caption": {
        "uz": "📥 {title}\n✅ Kelgan: {att} · 📝 Jami: {total}",
        "ru": "📥 {title}\n✅ Пришли: {att} · 📝 Всего: {total}",
        "en": "📥 {title}\n✅ Attended: {att} · 📝 Total: {total}",
    },
    "adm_users_caption": {"uz": "👥 Jami: {n}", "ru": "👥 Всего: {n}", "en": "👥 Total: {n}"},
    "xl_sheet_participants": {"uz": "Qatnashchilar", "ru": "Участники", "en": "Participants"},
    "xl_sheet_users": {"uz": "Foydalanuvchilar", "ru": "Пользователи", "en": "Users"},
    "xl_event_headers": {
        "uz": ["№", "F.I.Sh", "Telefon", "Email", "Telegram", "Hudud", "Yosh", "O'qish joyi", "Status", "Yozilgan vaqt", "Tuman", "Mashg'uloti"],
        "ru": ["№", "ФИО", "Телефон", "Email", "Telegram", "Регион", "Возраст", "Место учёбы", "Статус", "Дата записи", "Район", "Занятие"],
        "en": ["#", "Full name", "Phone", "Email", "Telegram", "Region", "Age", "Education", "Status", "Registered at", "District", "Occupation"],
    },
    "xl_user_headers": {
        "uz": ["ID", "F.I.Sh", "Telefon", "Email", "Telegram", "TG ID", "Hudud", "Yosh", "Rol", "Ball",
               "Qatnashgan tadbirlar", "Qayerdan", "Sana"],
        "ru": ["ID", "ФИО", "Телефон", "Email", "Telegram", "TG ID", "Регион", "Возраст", "Роль", "Баллы",
               "Посещено мероприятий", "Откуда", "Дата"],
        "en": ["ID", "Full name", "Phone", "Email", "Telegram", "TG ID", "Region", "Age", "Role", "Points",
               "Events attended", "Source", "Date"],
    },
    "adm_add_prompt": {
        "uz": "➕ Kimni qo'shamiz? Yozing:\n• <code>@username</code>\n• telefon raqam\n• ism familiya\n• email\n• Telegram ID\n\n"
              "Bir nechta odamni ketma-ket qo'shish mumkin.\n"
              "<i>Bugungi yoki o'tgan tadbirga qo'shilgan odam darhol «kelgan» deb belgilanadi (+10 ball).</i>",
        "ru": "➕ Кого добавить? Напишите:\n• <code>@username</code>\n• телефон\n• имя и фамилию\n• email\n• Telegram ID\n\n"
              "Можно добавлять несколько человек подряд.\n"
              "<i>Если мероприятие сегодня или уже прошло — человек сразу отмечается пришедшим (+10 баллов).</i>",
        "en": "➕ Who should we add? Type:\n• <code>@username</code>\n• phone number\n• full name\n• email\n• Telegram ID\n\n"
              "You can add several people one after another.\n"
              "<i>If the event is today or already passed, the person is marked as attended right away (+10 points).</i>",
    },
    "adm_photo_prompt": {
        "uz": "📸 Shu tadbir uchun rasm yuboring (bir nechtasini birdan ham, albom ham bo'ladi).\n"
              "Hozir galeriyada: <b>{n}</b> ta rasm.\n\n"
              "<i>Bu rasmlar to'g'ridan-to'g'ri saytdagi shu blokning galeriyasiga tushadi — "
              "\"natija\"/statistika uchun emas, eski tadbirlarga ham rasm qo'shish mumkin.</i>",
        "ru": "📸 Отправьте фото для этого мероприятия (можно несколько сразу, альбомом).\n"
              "Сейчас в галерее: <b>{n}</b> фото.\n\n"
              "<i>Эти фото попадают прямо в галерею этого блока на сайте — не в статистику/«итоги», "
              "так можно добавить фото и в старые мероприятия.</i>",
        "en": "📸 Send photos for this event (several at once, or an album, both work).\n"
              "Gallery right now: <b>{n}</b> photo(s).\n\n"
              "<i>These go straight into this block's gallery on the website — not into the "
              "stats/\"results\" photos — so you can backfill old events too.</i>",
    },
    "adm_photo_ok": {
        "uz": "✅ Saqlandi. Galeriyada hozir: <b>{n}</b> ta rasm. Yana yuborishingiz mumkin.",
        "ru": "✅ Сохранено. В галерее сейчас: <b>{n}</b> фото. Можно отправить ещё.",
        "en": "✅ Saved. Gallery now has <b>{n}</b> photo(s). You can send more.",
    },
    "adm_photo_err": {
        "uz": "❌ Rasmni saqlab bo'lmadi. Qayta urinib ko'ring.",
        "ru": "❌ Не удалось сохранить фото. Попробуйте ещё раз.",
        "en": "❌ Couldn't save the photo. Please try again.",
    },
    "adm_photo_hint": {
        "uz": "📸 Shu yerga rasm (yoki bir nechta rasm/albom) yuboring.",
        "ru": "📸 Пришлите сюда фото (можно несколько/альбом).",
        "en": "📸 Send a photo here (or several / an album).",
    },
    "adm_not_found": {
        "uz": "❌ Topilmadi. Boshqacha yozib ko'ring (masalan @username yoki telefon).",
        "ru": "❌ Не найдено. Попробуйте иначе (например @username или телефон).",
        "en": "❌ Not found. Try another way (e.g. @username or phone).",
    },
    "adm_add_more": {
        "uz": "\n\nYana kimnidir qo'shasizmi? Yozing yoki «✔️ Tugatish».",
        "ru": "\n\nДобавить ещё кого-то? Напишите или нажмите «✔️ Готово».",
        "en": "\n\nAdd someone else? Type or tap «✔️ Done».",
    },
    "adm_many_found": {
        "uz": "Bir nechta odam topildi ({n}). Keraklisini tanlang 👇",
        "ru": "Найдено несколько человек ({n}). Выберите нужного 👇",
        "en": "Found several people ({n}). Pick the right one 👇",
    },
    "adm_added_attended": {
        "uz": "➕ <b>{name}</b> qo'shildi va kelgan deb belgilandi ✅",
        "ru": "➕ <b>{name}</b> добавлен и отмечен пришедшим ✅",
        "en": "➕ <b>{name}</b> added and marked as attended ✅",
    },
    "adm_added_registered": {
        "uz": "➕ <b>{name}</b> tadbirga yozildi 📝",
        "ru": "➕ <b>{name}</b> записан на мероприятие 📝",
        "en": "➕ <b>{name}</b> registered for the event 📝",
    },
    "adm_marked_attended": {
        "uz": "✅ <b>{name}</b> kelgan deb belgilandi",
        "ru": "✅ <b>{name}</b> отмечен пришедшим",
        "en": "✅ <b>{name}</b> marked as attended",
    },
    "adm_already_in": {
        "uz": "ℹ️ <b>{name}</b> allaqachon ro'yxatda ({status})",
        "ru": "ℹ️ <b>{name}</b> уже в списке ({status})",
        "en": "ℹ️ <b>{name}</b> is already on the list ({status})",
    },
    "adm_msg_prompt": {
        "uz": "✉️ Tadbir qatnashchilariga yuboriladigan xabarni yozing (matn, rasm, video — nima bo'lsa).",
        "ru": "✉️ Напишите сообщение для участников мероприятия (текст, фото, видео — что угодно).",
        "en": "✉️ Send the message for the event participants (text, photo, video — anything).",
    },
    "adm_sending": {"uz": "🚀 Yuborilmoqda: {n} kishi…", "ru": "🚀 Отправляю: {n} чел.…", "en": "🚀 Sending to {n} people…"},
    "adm_sent": {
        "uz": "✅ Yuborildi: {sent} · 🚫 bloklagan: {blocked}",
        "ru": "✅ Доставлено: {sent} · 🚫 заблокировали бота: {blocked}",
        "en": "✅ Delivered: {sent} · 🚫 blocked the bot: {blocked}",
    },
    "adm_find_prompt": {
        "uz": "🔎 Kimni qidiramiz? <code>@username</code>, telefon, ism, email yoki Telegram ID yozing.",
        "ru": "🔎 Кого ищем? Напишите <code>@username</code>, телефон, имя, email или Telegram ID.",
        "en": "🔎 Who are we looking for? Type <code>@username</code>, phone, name, email or Telegram ID.",
    },
    "adm_find_not_found": {
        "uz": "❌ Topilmadi. Boshqacha yozib ko'ring.",
        "ru": "❌ Не найдено. Попробуйте написать иначе.",
        "en": "❌ Not found. Try typing it differently.",
    },
    "adm_found_n": {"uz": "Topildi: {n}", "ru": "Найдено: {n}", "en": "Found: {n}"},
    "adm_user_card": {
        "uz": "👤 <b>{name}</b>{crown}\n🎭 Rol: {role}\n📱 {phone} · ✉️ {email}\n💬 {uname} · ID: <code>{tg}</code>\n"
              "📍 {region} · 🎂 {age}\n💰 {balance} ball · 📝 {total} tadbir · ✅ {att} kelgan\n🔐 {provider} · {date} · 🌐 {ulang}",
        "ru": "👤 <b>{name}</b>{crown}\n🎭 Роль: {role}\n📱 {phone} · ✉️ {email}\n💬 {uname} · ID: <code>{tg}</code>\n"
              "📍 {region} · 🎂 {age}\n💰 {balance} баллов · 📝 {total} записей · ✅ {att} пришёл\n🔐 {provider} · {date} · 🌐 {ulang}",
        "en": "👤 <b>{name}</b>{crown}\n🎭 Role: {role}\n📱 {phone} · ✉️ {email}\n💬 {uname} · ID: <code>{tg}</code>\n"
              "📍 {region} · 🎂 {age}\n💰 {balance} points · 📝 {total} events · ✅ {att} attended\n🔐 {provider} · {date} · 🌐 {ulang}",
    },
    "adm_last_events": {"uz": "<b>Oxirgi tadbirlar:</b>", "ru": "<b>Последние мероприятия:</b>", "en": "<b>Recent events:</b>"},
    "adm_choose_role": {
        "uz": "🎭 Yangi rolni tanlang:\n<i>Volontyordan boshqa har qanday rol QR skaner qila oladi. "
              "Rol berilganda odamga tabrik xabari boradi.</i>",
        "ru": "🎭 Выберите новую роль:\n<i>Любая роль, кроме «Волонтёр», может сканировать QR. "
              "Человеку придёт поздравление.</i>",
        "en": "🎭 Choose the new role:\n<i>Any role except Volunteer can scan QR codes. "
              "The person gets a congratulation message.</i>",
    },
    "adm_saved": {"uz": "Saqlandi ✅", "ru": "Сохранено ✅", "en": "Saved ✅"},
    "adm_cant_self": {
        "uz": "O'zingizdan adminlikni ola olmaysiz",
        "ru": "Нельзя снять админку с самого себя",
        "en": "You can't remove your own admin rights",
    },
    "adm_choose_event": {
        "uz": "📅 Qaysi tadbirga qo'shamiz?\n<i>Bugungi yoki o'tgan tadbir bo'lsa — darhol «kelgan» deb belgilanadi.</i>",
        "ru": "📅 В какое мероприятие добавить?\n<i>Если оно сегодня или уже прошло — человек сразу отмечается пришедшим.</i>",
        "en": "📅 Which event should we add them to?\n<i>If it's today or already passed, they're marked as attended right away.</i>",
    },
    "adm_bc_help": {
        "uz": "📢 <b>Rassilka</b>\n\nKerakli xabarni (matn/rasm/video) yozing, keyin unga <b>reply</b> qilib buyruq yuboring:\n\n"
              "<code>/send</code> — hammaga\n<code>/regionsend samarkand</code> — bitta hududga\n"
              "<code>/targetsend @nick1 @nick2</code> — aniq odamlarga\n<code>/adminsend</code> — faqat adminlarga\n"
              "<code>/remindregion</code> — hududi noto'g'ri bo'lganlarga eslatma\n<code>/check @nick</code> — kanalga obunani tekshirish\n\n"
              "Hudud kodlari: <code>{regions}</code>\n\n"
              "Bitta tadbir qatnashchilariga xabar — 📅 Tadbirlar → tadbir → ✉️",
        "ru": "📢 <b>Рассылка</b>\n\nНапишите сообщение (текст/фото/видео), затем ответьте на него (<b>reply</b>) командой:\n\n"
              "<code>/send</code> — всем\n<code>/regionsend samarkand</code> — одному региону\n"
              "<code>/targetsend @nick1 @nick2</code> — конкретным людям\n<code>/adminsend</code> — только админам\n"
              "<code>/remindregion</code> — напомнить тем, у кого неверный регион\n<code>/check @nick</code> — проверить подписку на канал\n\n"
              "Коды регионов: <code>{regions}</code>\n\n"
              "Сообщение участникам одного мероприятия — 📅 Мероприятия → мероприятие → ✉️",
        "en": "📢 <b>Broadcast</b>\n\nWrite the message (text/photo/video), then <b>reply</b> to it with a command:\n\n"
              "<code>/send</code> — everyone\n<code>/regionsend samarkand</code> — one region\n"
              "<code>/targetsend @nick1 @nick2</code> — specific people\n<code>/adminsend</code> — admins only\n"
              "<code>/remindregion</code> — remind people with a wrong region\n<code>/check @nick</code> — check channel subscription\n\n"
              "Region codes: <code>{regions}</code>\n\n"
              "Message one event's participants — 📅 Events → event → ✉️",
    },

    # ── команды рассылки (admin.py) ──
    "bc_reply_needed": {
        "uz": "ℹ️ Yuboriladigan xabarga <b>reply</b> qilib <code>{cmd}</code> yozing.",
        "ru": "ℹ️ Ответьте (<b>reply</b>) командой <code>{cmd}</code> на сообщение, которое нужно разослать.",
        "en": "ℹ️ <b>Reply</b> with <code>{cmd}</code> to the message you want to send.",
    },
    "bc_args_needed": {
        "uz": "⚠️ Buyruqdan keyin kimga yuborishni yozing. Masalan:\n<code>{example}</code>",
        "ru": "⚠️ Укажите после команды, кому отправить. Например:\n<code>{example}</code>",
        "en": "⚠️ Add who to send to after the command. Example:\n<code>{example}</code>",
    },
    "bc_empty": {"uz": "❌ Hech kim topilmadi.", "ru": "❌ Никого не найдено.", "en": "❌ Nobody found."},
    "bc_bad_region": {
        "uz": "❌ Bunday hudud kodi yo'q. Mavjud kodlar:\n<code>{regions}</code>",
        "ru": "❌ Нет такого кода региона. Доступные коды:\n<code>{regions}</code>",
        "en": "❌ Unknown region code. Available codes:\n<code>{regions}</code>",
    },
    "bc_started": {"uz": "🚀 <b>Rassilka boshlandi!</b>\nQabul qiluvchilar: {n}", "ru": "🚀 <b>Рассылка запущена!</b>\nПолучателей: {n}", "en": "🚀 <b>Broadcast started!</b>\nRecipients: {n}"},
    "bc_done": {
        "uz": "✅ <b>Rassilka tugadi!</b>\n\n📥 Yetkazildi: {sent}\n🚫 Bloklagan: {blocked}\n⚠️ Xatolar: {errors}",
        "ru": "✅ <b>Рассылка завершена!</b>\n\n📥 Доставлено: {sent}\n🚫 Заблокировали: {blocked}\n⚠️ Ошибок: {errors}",
        "en": "✅ <b>Broadcast finished!</b>\n\n📥 Delivered: {sent}\n🚫 Blocked: {blocked}\n⚠️ Errors: {errors}",
    },
    "bc_region_ok": {
        "uz": "✅ Hammada hudud to'g'ri ko'rsatilgan! Eslatma kerak emas.",
        "ru": "✅ У всех указан корректный регион! Рассылка не нужна.",
        "en": "✅ Everyone has a valid region! No reminder needed.",
    },
    "bc_region_list": {
        "uz": "📋 <b>Hududi noto'g'ri bo'lganlar ({n}):</b>",
        "ru": "📋 <b>Пользователи с неверным регионом ({n}):</b>",
        "en": "📋 <b>Users with an invalid region ({n}):</b>",
    },
    "chk_not_found": {"uz": "❌ <b>{q}</b> bazada topilmadi.", "ru": "❌ <b>{q}</b> не найден в базе.", "en": "❌ <b>{q}</b> not found."},
    "chk_result": {
        "uz": "👤 <b>Foydalanuvchi:</b> {name}\n🆔 <b>ID:</b> <code>{id}</code>\n📊 <b>Natija:</b> {res}",
        "ru": "👤 <b>Пользователь:</b> {name}\n🆔 <b>ID:</b> <code>{id}</code>\n📊 <b>Результат:</b> {res}",
        "en": "👤 <b>User:</b> {name}\n🆔 <b>ID:</b> <code>{id}</code>\n📊 <b>Result:</b> {res}",
    },
    "chk_member": {"uz": "✅ Obuna bo'lgan", "ru": "✅ Подписан", "en": "✅ Subscribed"},
    "chk_left": {"uz": "❌ Kanaldan chiqqan", "ru": "❌ Вышел из канала", "en": "❌ Left the channel"},
    "chk_kicked": {"uz": "🚫 Bloklangan", "ru": "🚫 Забанен", "en": "🚫 Banned"},
    "chk_admin": {"uz": "👨‍✈️ Kanal admini", "ru": "👨‍✈️ Админ канала", "en": "👨‍✈️ Channel admin"},
    "chk_error": {"uz": "⚠️ Tekshirishda xato: {e}", "ru": "⚠️ Ошибка проверки: {e}", "en": "⚠️ Check failed: {e}"},


    # ── 📊 итоги мероприятия (tgbot/handlers/impact.py) ──
    "imp_staff_only": {"uz": "📊 Natijalarni faqat hudud koordinatorlari kiritadi.", "ru": "📊 Итоги вносят только координаторы региона.", "en": "📊 Only regional coordinators can enter results."},
    "imp_no_events": {"uz": "📊 Oxirgi 2 haftada hududingizda o'tgan tadbir yo'q.", "ru": "📊 За последние 2 недели в вашем регионе не было мероприятий.", "en": "📊 No events in your region in the last 2 weeks."},
    "imp_pick": {"uz": "📊 <b>Tadbir natijalari</b>\nQaysi tadbir? (✅ — natija kiritilgan, bosib o'zgartirish mumkin)",
                 "ru": "📊 <b>Итоги мероприятия</b>\nКакое мероприятие? (✅ — итоги уже есть, можно изменить)",
                 "en": "📊 <b>Event results</b>\nWhich event? (✅ — results already in, tap to edit)"},
    "imp_head": {"uz": "📊 <b>«{title}»</b>", "ru": "📊 <b>«{title}»</b>", "en": "📊 <b>«{title}»</b>"},
    "imp_q_kg": {"uz": "1/4 🗑 Qancha chiqindi yig'ildi, <b>kg</b>? Taxminiy son ham bo'ladi (masalan: 120).",
                 "ru": "1/4 🗑 Сколько мусора собрали, <b>кг</b>? Можно примерно (например: 120).",
                 "en": "1/4 🗑 How much litter was collected, <b>kg</b>? A rough number is fine (e.g. 120)."},
    "imp_q_bags": {"uz": "2/4 🛍 Nechta <b>qop</b>?", "ru": "2/4 🛍 Сколько <b>мешков</b>?", "en": "2/4 🛍 How many <b>bags</b>?"},
    "imp_q_trees": {"uz": "3/4 🌳 Nechta <b>daraxt / ko'chat</b> ekildi? Ekilmagan bo'lsa — 0.",
                    "ru": "3/4 🌳 Сколько <b>деревьев / саженцев</b> посадили? Если не сажали — 0.",
                    "en": "3/4 🌳 How many <b>trees / seedlings</b> were planted? None — 0."},
    "imp_q_photos": {"uz": "4/4 📸 Tadbirdan <b>3–10 ta rasm</b> yuboring (albom ham bo'ladi). Hozir: {n} ta.\nTugatgach «✅ Tayyor» ni bosing.",
                     "ru": "4/4 📸 Пришлите <b>3–10 фото</b> с мероприятия (можно альбомом). Сейчас: {n}.\nПотом нажмите «✅ Готово».",
                     "en": "4/4 📸 Send <b>3–10 photos</b> from the event (albums work). Now: {n}.\nThen tap «✅ Done»."},
    "imp_now": {"uz": "\n<i>Hozir: {v}</i>", "ru": "\n<i>Сейчас: {v}</i>", "en": "\n<i>Now: {v}</i>"},
    "imp_btn_skip": {"uz": "⏭ O'tkazib yuborish", "ru": "⏭ Пропустить", "en": "⏭ Skip"},
    "imp_btn_cancel": {"uz": "✖️ Bekor qilish", "ru": "✖️ Отмена", "en": "✖️ Cancel"},
    "imp_btn_done": {"uz": "✅ Tayyor", "ru": "✅ Готово", "en": "✅ Done"},
    "imp_btn_clear": {"uz": "🗑 Eski rasmlarni o'chirish", "ru": "🗑 Удалить старые фото", "en": "🗑 Delete old photos"},
    "imp_btn_enter": {"uz": "📊 Natijalarni kiritish", "ru": "📊 Внести итоги", "en": "📊 Enter results"},
    "imp_btn_photos": {"uz": "📸 Rasmlarni ko'rish", "ru": "📸 Смотреть фото", "en": "📸 See photos"},
    "imp_cancelled": {"uz": "Bekor qilindi. Qaytadan: /natija", "ru": "Отменено. Заново: /natija", "en": "Cancelled. Start again: /natija"},
    "imp_bad_num": {"uz": "Raqam yozing, masalan: <b>120</b>", "ru": "Напишите число, например: <b>120</b>", "en": "Send a number, e.g. <b>120</b>"},
    "imp_photo_ok": {"uz": "📸 Qabul qilindi. Yana yuborishingiz yoki «✅ Tayyor» ni bosishingiz mumkin.", "ru": "📸 Принято. Можно прислать ещё или нажать «✅ Готово».", "en": "📸 Got it. Send more or tap «✅ Done»."},
    "imp_photo_hint": {"uz": "📸 Rasm yuboring yoki «✅ Tayyor» ni bosing.", "ru": "📸 Пришлите фото или нажмите «✅ Готово».", "en": "📸 Send a photo or tap «✅ Done»."},
    "imp_photo_err": {"uz": "⚠️ Rasmni saqlab bo'lmadi, boshqasini yuboring.", "ru": "⚠️ Не удалось сохранить фото, пришлите другое.", "en": "⚠️ Couldn't save that photo, try another."},
    "imp_photo_max": {"uz": "📸 Bitta tadbirga ko'pi bilan {n} ta rasm. «✅ Tayyor» ni bosing.", "ru": "📸 Не больше {n} фото на мероприятие. Нажмите «✅ Готово».", "en": "📸 At most {n} photos per event. Tap «✅ Done»."},
    "imp_cleared": {"uz": "🗑 Rasmlar o'chirildi. Yangilarini yuboring.", "ru": "🗑 Фото удалены. Пришлите новые.", "en": "🗑 Photos deleted. Send new ones."},
    "imp_saved": {"uz": "✅ <b>Saqlandi!</b> «{title}»\n{summary} · 📸 {n} ta rasm\n\nRahmat! Volontyorlar natijani ilovada ko'radi. O'zgartirish: /natija",
                  "ru": "✅ <b>Сохранено!</b> «{title}»\n{summary} · 📸 фото: {n}\n\nСпасибо! Волонтёры увидят итоги в приложении. Изменить: /natija",
                  "en": "✅ <b>Saved!</b> «{title}»\n{summary} · 📸 {n} photos\n\nThank you! Volunteers will see the results in the app. Edit: /natija"},
    "imp_thanks": {"uz": "🌍 <b>«{title}»</b> natijalari: birgalikda {summary}!\n\n{n} kishi edik — sizning hissangiz: <b>{mine}</b>. Rahmat! 💚",
                   "ru": "🌍 Итоги <b>«{title}»</b>: вместе — {summary}!\n\nНас было {n} — ваша доля: <b>{mine}</b>. Спасибо! 💚",
                   "en": "🌍 <b>«{title}»</b> results: together — {summary}!\n\nThere were {n} of us — your share: <b>{mine}</b>. Thank you! 💚"},
    "imp_prompt": {"uz": "📊 <b>«{title}»</b> tugadi — rahmat! 🙌\nNatijalarni kiriting (1 daqiqa): necha kg chiqindi, qop, ko'chat va 3–10 ta rasm. Volontyorlar o'z hissasini ko'radi.",
                   "ru": "📊 <b>«{title}»</b> прошло — спасибо! 🙌\nВнесите итоги (1 минута): сколько кг мусора, мешков, саженцев и 3–10 фото. Волонтёры увидят свой вклад.",
                   "en": "📊 <b>«{title}»</b> is over — thank you! 🙌\nEnter the results (1 minute): kg of litter, bags, seedlings and 3–10 photos. Volunteers will see their impact."},
    "imp_u_kg": {"uz": "{n} kg chiqindi", "ru": "{n} кг мусора", "en": "{n} kg of litter"},
    "imp_u_bags": {"uz": "{n} qop", "ru": "{n} мешк.", "en": "{n} bags"},
    "imp_u_trees": {"uz": "{n} ko'chat", "ru": "{n} саженц.", "en": "{n} trees"},

    # ── 📍 Iflos joy (tgbot/handlers/spots.py, app_telegram/spots.py) ──
    "btn_spot": {'uz': '📍 Iflos joy', 'ru': '📍 Грязное место', 'en': '📍 Dirty spot'},
    "spot_register": {'uz': "📍 Avval ro'yxatdan o'ting: /start", 'ru': '📍 Сначала зарегистрируйтесь: /start', 'en': '📍 Please register first: /start'},
    "spot_limit": {'uz': '📍 Bugun {n} ta xabar yubordingiz — rahmat! Ertaga yana yuborishingiz mumkin.', 'ru': '📍 Сегодня вы уже отправили {n} сообщения — спасибо! Завтра можно снова.', 'en': "📍 You've sent {n} reports today — thank you! You can send more tomorrow."},
    "spot_intro": {'uz': "📍 <b>Iflos joy haqida xabar bering</b>\nKo'p chiqindi bor joyni ko'rdingizmi? Bizga yuboring — tekshiramiz va u yerni birga tozalaymiz! 🧹\n\nQadamlar: rasm → joylashuv → bir nechta savol (1 daqiqa).", 'ru': '📍 <b>Сообщить о грязном месте</b>\nУвидели место, где много мусора? Пришлите нам — проверим и уберём его вместе! 🧹\n\nШаги: фото → геолокация → пара вопросов (1 минута).', 'en': "📍 <b>Report a dirty spot</b>\nSaw a place with lots of litter? Send it to us — we'll check it and clean it up together! 🧹\n\nSteps: photo → location → a few questions (1 minute)."},
    "spot_q_photos": {'uz': "1/6 📸 Joyning <b>1–5 ta rasmini</b> yuboring (albom ham bo'ladi).", 'ru': '1/6 📸 Пришлите <b>1–5 фото</b> места (можно альбомом).', 'en': '1/6 📸 Send <b>1–5 photos</b> of the place (albums work).'},
    "spot_photo_ok": {'uz': '📸 Qabul qilindi. Yana yuboring yoki «Davom etish» ni bosing.', 'ru': '📸 Принято. Пришлите ещё или нажмите «Дальше».', 'en': '📸 Got it. Send more or tap «Next».'},
    "spot_photo_max": {'uz': "📸 Ko'pi bilan {n} ta rasm — qolganlari olinmadi.", 'ru': '📸 Не больше {n} фото — остальные не взяли.', 'en': '📸 At most {n} photos — the rest were skipped.'},
    "spot_need_photo": {'uz': 'Kamida 1 ta rasm kerak 📸', 'ru': 'Нужно хотя бы 1 фото 📸', 'en': 'At least 1 photo is needed 📸'},
    "spot_btn_next": {'uz': '➡️ Davom etish', 'ru': '➡️ Дальше', 'en': '➡️ Next'},
    "spot_btn_cancel": {'uz': '✖️ Bekor qilish', 'ru': '✖️ Отмена', 'en': '✖️ Cancel'},
    "spot_btn_skip": {'uz': "⏭ O'tkazib yuborish", 'ru': '⏭ Пропустить', 'en': '⏭ Skip'},
    "spot_btn_here": {'uz': '📍 Hozirgi joylashuvimni yuborish', 'ru': '📍 Отправить мою геолокацию', 'en': '📍 Send my current location'},
    "spot_q_location": {'uz': "2/6 📍 <b>Joy qayerda?</b>\n• Hozir o'sha yerdamisiz — pastdagi tugmani bosing.\n• Boshqa joy bo'lsa — 📎 → <b>Joylashuv</b> → xaritada nuqtani tanlang.", 'ru': '2/6 📍 <b>Где это место?</b>\n• Вы сейчас там — нажмите кнопку внизу.\n• Место другое — 📎 → <b>Геопозиция</b> → выберите точку на карте.', 'en': "2/6 📍 <b>Where is it?</b>\n• You're there now — tap the button below.\n• Somewhere else — 📎 → <b>Location</b> → pick the point on the map."},
    "spot_not_uz": {'uz': "🌍 Hozircha faqat O'zbekiston hududidagi joylarni qabul qilamiz. Boshqa nuqtani yuboring.", 'ru': '🌍 Пока принимаем только места на территории Узбекистана. Пришлите другую точку.', 'en': '🌍 For now we only accept places in Uzbekistan. Please send another point.'},
    "spot_loc_ok": {'uz': '📍 Joylashuv qabul qilindi.', 'ru': '📍 Геопозиция получена.', 'en': '📍 Location received.'},
    "spot_dup_q": {'uz': "👀 Yaqin atrofda allaqachon xabar bor: <b>#{id}</b> ({status}). Bu o'sha joymi?", 'ru': '👀 Рядом уже есть сообщение: <b>#{id}</b> ({status}). Это то же место?', 'en': "👀 There's already a report nearby: <b>#{id}</b> ({status}). Is it the same place?"},
    "spot_btn_same": {'uz': "👍 Ha, o'sha joy — hali ham iflos", 'ru': '👍 Да, то же место — всё ещё грязно', 'en': '👍 Yes, same place — still dirty'},
    "spot_btn_other": {'uz': "➕ Yo'q, boshqa joy", 'ru': '➕ Нет, другое место', 'en': '➕ No, a different place'},
    "spot_dup_done": {'uz': '🙏 Rahmat! #{id} xabarini tasdiqladingiz — endi uni {n} kishi tasdiqlagan. Bu joy navbatda yuqoriroq turadi.', 'ru': '🙏 Спасибо! Вы подтвердили сообщение #{id} — его подтвердили уже {n} чел. Это место поднимется в очереди.', 'en': '🙏 Thanks! You confirmed report #{id} — {n} people have confirmed it now. It moves up the queue.'},
    "spot_q_region": {'uz': '3/6 🗺 Qaysi hudud?', 'ru': '3/6 🗺 Какой регион?', 'en': '3/6 🗺 Which region?'},
    "spot_btn_region_ok": {'uz': '✅ {region}', 'ru': '✅ {region}', 'en': '✅ {region}'},
    "spot_btn_region_other": {'uz': '✏️ Boshqa hudud', 'ru': '✏️ Другой регион', 'en': '✏️ Another region'},
    "spot_q_size": {'uz': '4/6 🗑 <b>Qancha chiqindi?</b>', 'ru': '4/6 🗑 <b>Сколько мусора?</b>', 'en': '4/6 🗑 <b>How much litter?</b>'},
    "spot_size_small": {'uz': '🛍 Oz — 1–3 qop', 'ru': '🛍 Немного — 1–3 мешка', 'en': '🛍 A little — 1–3 bags'},
    "spot_size_medium": {'uz': "🗑 Ko'p — 10–20 qop", 'ru': '🗑 Много — 10–20 мешков', 'en': '🗑 A lot — 10–20 bags'},
    "spot_size_large": {'uz': "🚛 Juda ko'p — yuk mashinasi kerak", 'ru': '🚛 Очень много — нужен грузовик', 'en': '🚛 Huge — needs a truck'},
    "spot_q_kind": {'uz': '5/6 ♻️ <b>Qanday chiqindi?</b>', 'ru': '5/6 ♻️ <b>Какой мусор?</b>', 'en': '5/6 ♻️ <b>What kind?</b>'},
    "spot_kind_household": {'uz': '🥡 Maishiy', 'ru': '🥡 Бытовой', 'en': '🥡 Household'},
    "spot_kind_plastic": {'uz': '🧴 Plastik', 'ru': '🧴 Пластик', 'en': '🧴 Plastic'},
    "spot_kind_construction": {'uz': '🧱 Qurilish', 'ru': '🧱 Строительный', 'en': '🧱 Construction'},
    "spot_kind_mixed": {'uz': '🔀 Aralash', 'ru': '🔀 Смешанный', 'en': '🔀 Mixed'},
    "spot_q_access": {'uz': '6/6 🚶 <b>U yerga volontyorlar bemalol bora oladimi?</b>', 'ru': '6/6 🚶 <b>Могут ли волонтёры спокойно туда подойти?</b>', 'en': '6/6 🚶 <b>Can volunteers get there easily?</b>'},
    "spot_acc_easy": {'uz': '✅ Ha, bemalol', 'ru': '✅ Да, свободно', 'en': '✅ Yes, easily'},
    "spot_acc_hard": {'uz': '⚠️ Qiyin yoki xavfli / xususiy hudud', 'ru': '⚠️ Сложно или опасно / частная территория', 'en': '⚠️ Hard or unsafe / private land'},
    "spot_acc_unknown": {'uz': '🤷 Bilmayman', 'ru': '🤷 Не знаю', 'en': '🤷 Not sure'},
    "spot_q_note": {'uz': "✍️ Izoh qoldiring (ixtiyoriy): mo'ljal, qanday borish, nima borligi…", 'ru': '✍️ Комментарий (по желанию): ориентир, как пройти, что там…', 'en': "✍️ Add a note (optional): landmark, how to get there, what's there…"},
    "spot_confirm": {'uz': "📍 <b>Tekshiring:</b>\n📸 Rasmlar: {n}\n🗺 {region} · {address}\n🗑 {size}\n♻️ {kind}\n🚶 {access}\n✍️ {note}\n\nHammasi to'g'rimi?", 'ru': '📍 <b>Проверьте:</b>\n📸 Фото: {n}\n🗺 {region} · {address}\n🗑 {size}\n♻️ {kind}\n🚶 {access}\n✍️ {note}\n\nВсё верно?', 'en': '📍 <b>Check:</b>\n📸 Photos: {n}\n🗺 {region} · {address}\n🗑 {size}\n♻️ {kind}\n🚶 {access}\n✍️ {note}\n\nAll correct?'},
    "spot_btn_send": {'uz': '✅ Yuborish', 'ru': '✅ Отправить', 'en': '✅ Send'},
    "spot_sending": {'uz': 'Yuborilmoqda…', 'ru': 'Отправляем…', 'en': 'Sending…'},
    "spot_sent": {'uz': '✅ <b>Rahmat!</b> Xabaringiz <b>#{id}</b> jamoaga yuborildi. Tekshirgach sizga xabar beramiz.\n\n🎁 Joy qabul qilinsa <b>+5 ball</b>, tozalansa yana <b>+10 ball</b>!', 'ru': '✅ <b>Спасибо!</b> Сообщение <b>#{id}</b> отправлено команде. После проверки мы вам напишем.\n\n🎁 Место примут — <b>+5 баллов</b>, уберём — ещё <b>+10</b>!', 'en': "✅ <b>Thank you!</b> Report <b>#{id}</b> has been sent to the team. We'll let you know after checking.\n\n🎁 Accepted — <b>+5 points</b>, cleaned — another <b>+10</b>!"},
    "spot_cancelled": {'uz': 'Bekor qilindi.', 'ru': 'Отменено.', 'en': 'Cancelled.'},
    "spot_card": {'uz': '📍 <b>Iflos joy #{id}</b> · {status}\n👤 {who}\n🗺 {region} · {address}\n🗑 {size}\n♻️ {kind}\n🚶 {access}\n✍️ {note}\n👍 Tasdiqlaganlar: {confirms}\n🕒 {date}\n\n<a href="{google}">Google Maps</a> · <a href="{yandex}">Yandex</a>', 'ru': '📍 <b>Грязное место #{id}</b> · {status}\n👤 {who}\n🗺 {region} · {address}\n🗑 {size}\n♻️ {kind}\n🚶 {access}\n✍️ {note}\n👍 Подтвердили: {confirms}\n🕒 {date}\n\n<a href="{google}">Google Maps</a> · <a href="{yandex}">Яндекс</a>', 'en': '📍 <b>Dirty spot #{id}</b> · {status}\n👤 {who}\n🗺 {region} · {address}\n🗑 {size}\n♻️ {kind}\n🚶 {access}\n✍️ {note}\n👍 Confirmed by: {confirms}\n🕒 {date}\n\n<a href="{google}">Google Maps</a> · <a href="{yandex}">Yandex</a>'},
    "spot_st_new": {'uz': '🆕 yangi', 'ru': '🆕 новое', 'en': '🆕 new'},
    "spot_st_accepted": {'uz': '✅ qabul qilindi', 'ru': '✅ принято', 'en': '✅ accepted'},
    "spot_st_planned": {'uz': '📅 tadbir rejalashtirildi', 'ru': '📅 мероприятие назначено', 'en': '📅 event planned'},
    "spot_st_cleaned": {'uz': '🧹 tozalandi', 'ru': '🧹 убрано', 'en': '🧹 cleaned'},
    "spot_st_rejected": {'uz': '❌ rad etildi', 'ru': '❌ отклонено', 'en': '❌ rejected'},
    "spot_st_duplicate": {'uz': '🔁 dublikat', 'ru': '🔁 дубликат', 'en': '🔁 duplicate'},
    "spot_m_accept": {'uz': '✅ Qabul qilish', 'ru': '✅ Принять', 'en': '✅ Accept'},
    "spot_m_reject": {'uz': '❌ Rad etish', 'ru': '❌ Отклонить', 'en': '❌ Reject'},
    "spot_m_event": {'uz': '📅 Tadbir yaratish', 'ru': '📅 Сделать мероприятие', 'en': '📅 Create event'},
    "spot_m_dup": {'uz': '🔁 Dublikat', 'ru': '🔁 Дубликат', 'en': '🔁 Duplicate'},
    "spot_m_clean": {'uz': '🧹 Tozalandi', 'ru': '🧹 Убрано', 'en': '🧹 Cleaned'},
    "spot_m_denied": {'uz': 'Buni faqat adminlar hal qiladi.', 'ru': 'Это решают только админы.', 'en': 'Only admins can do this.'},
    "spot_m_already": {'uz': 'Allaqachon: {status}', 'ru': 'Уже: {status}', 'en': 'Already: {status}'},
    "spot_m_done": {'uz': '— {status} · {who}', 'ru': '— {status} · {who}', 'en': '— {status} · {who}'},
    "spot_rr_clean": {'uz': 'Joy allaqachon toza', 'ru': 'Место уже чистое', 'en': 'Already clean'},
    "spot_rr_unclear": {'uz': 'Rasm yoki joy tushunarsiz', 'ru': 'Непонятное фото или место', 'en': 'Unclear photo or location'},
    "spot_rr_private": {'uz': 'Xususiy yoki yopiq hudud', 'ru': 'Частная или закрытая территория', 'en': 'Private or closed area'},
    "spot_rr_other": {'uz': 'Boshqa sabab', 'ru': 'Другая причина', 'en': 'Other reason'},
    "spot_event_made": {'uz': "📅 Tadbir qoralamasi yaratildi: <b>{title}</b> — {date} (hozircha yopiq).\nSana, vaqt va tavsifni tekshiring va «Faol» belgisini qo'ying:\n{url}", 'ru': '📅 Черновик мероприятия создан: <b>{title}</b> — {date} (пока выключен).\nПроверьте дату, время, описание и включите «Активно»:\n{url}', 'en': '📅 Event draft created: <b>{title}</b> — {date} (inactive for now).\nCheck the date, time, description and turn on «Active»:\n{url}'},
    "spot_n_accepted": {'uz': '✅ Xabaringiz <b>#{id}</b> qabul qilindi! Jamoa bu joyni tozalashni rejalashtiradi.', 'ru': '✅ Ваше сообщение <b>#{id}</b> принято! Команда запланирует уборку.', 'en': '✅ Your report <b>#{id}</b> was accepted! The team will plan a clean-up.'},
    "spot_n_planned": {'uz': "📅 Siz xabar bergan joy <b>#{id}</b> uchun tadbir rejalashtirildi: <b>«{title}»</b> — {date}. E'lon qilinganda «Tadbirlar» bo'limida chiqadi — birga tozalaymiz! 💪", 'ru': '📅 Для места <b>#{id}</b>, о котором вы сообщили, назначено мероприятие: <b>«{title}»</b> — {date}. Когда его опубликуют, оно появится в «Мероприятиях» — уберём вместе! 💪', 'en': "📅 An event is planned for spot <b>#{id}</b> you reported: <b>«{title}»</b> — {date}. It will appear in «Events» once published — let's clean it together! 💪"},
    "spot_n_cleaned": {'uz': '🧹 <b>Siz xabar bergan joy #{id} tozalandi!</b> Bu sizning hissangiz — rahmat! 💚', 'ru': '🧹 <b>Место #{id}, о котором вы сообщили, убрано!</b> Это и ваша заслуга — спасибо! 💚', 'en': '🧹 <b>Spot #{id} you reported has been cleaned!</b> This is your impact too — thank you! 💚'},
    "spot_n_rejected": {'uz': "Xabaringiz <b>#{id}</b> ko'rib chiqildi, lekin qabul qilinmadi: {reason}. Rahmat, boshqa joylar haqida ham yozing!", 'ru': 'Сообщение <b>#{id}</b> рассмотрено, но не принято: {reason}. Спасибо, пишите и о других местах!', 'en': 'Report <b>#{id}</b> was reviewed but not accepted: {reason}. Thanks — keep reporting other spots!'},
    "spot_n_duplicate": {'uz': 'Xabaringiz <b>#{id}</b> — bu joy haqida allaqachon xabar bor edi. Baribir rahmat! 🙏', 'ru': 'Сообщение <b>#{id}</b> — об этом месте уже сообщали. Всё равно спасибо! 🙏', 'en': 'Report <b>#{id}</b> — this spot was already reported. Thanks anyway! 🙏'},
    "spot_pts": {'uz': '🎁 +{pts} ball', 'ru': '🎁 +{pts} баллов', 'en': '🎁 +{pts} points'},
    "spot_before": {'uz': 'Oldin', 'ru': 'До', 'en': 'Before'},
    "spot_after": {'uz': 'Keyin', 'ru': 'После', 'en': 'After'},
    "spot_btn_map": {'uz': "🗺 Eko-xaritada ko'rish", 'ru': '🗺 Смотреть на эко-карте', 'en': '🗺 View on the eco-map'},
    # 🗺 эко-карта в боте (текстовый режим)
    "spot_hub": {"uz": "📍 <b>Iflos joylar</b> · {scope}\n\n🔴 Tozalanishi kerak: <b>{d}</b>\n🟡 Tadbir rejalashtirilgan: <b>{p}</b>\n🟢 Tozalandi: <b>{c}</b>\n\nKo'p chiqindi bor joyni ko'rdingizmi? Xabar bering — qabul qilinsa <b>+5 ball</b>, tozalansa yana <b>+10</b>!",
                 "ru": "📍 <b>Грязные места</b> · {scope}\n\n🔴 Нужно убрать: <b>{d}</b>\n🟡 Назначено мероприятие: <b>{p}</b>\n🟢 Убрано: <b>{c}</b>\n\nВидели место с кучей мусора? Сообщите — примем: <b>+5 баллов</b>, уберём: ещё <b>+10</b>!",
                 "en": "📍 <b>Dirty spots</b> · {scope}\n\n🔴 Need cleaning: <b>{d}</b>\n🟡 Event planned: <b>{p}</b>\n🟢 Cleaned: <b>{c}</b>\n\nSaw a place full of litter? Report it — accepted: <b>+5 points</b>, cleaned: <b>+10</b> more!"},
    "spot_hub_all": {"uz": "Butun O'zbekiston", "ru": "Весь Узбекистан", "en": "All of Uzbekistan"},
    "spot_btn_new": {"uz": "📍 Yangi iflos joy haqida xabar berish", "ru": "📍 Сообщить о новом грязном месте", "en": "📍 Report a new dirty spot"},
    "spot_btn_dirty": {"uz": "🔴 Iflos ({n})", "ru": "🔴 Грязно ({n})", "en": "🔴 Dirty ({n})"},
    "spot_btn_planned": {"uz": "🟡 Rejada ({n})", "ru": "🟡 В планах ({n})", "en": "🟡 Planned ({n})"},
    "spot_btn_cleaned": {"uz": "🟢 Tozalandi ({n})", "ru": "🟢 Убрано ({n})", "en": "🟢 Cleaned ({n})"},
    "spot_btn_mine": {"uz": "★ Mening xabarlarim ({n})", "ru": "★ Мои сообщения ({n})", "en": "★ My reports ({n})"},
    "spot_btn_scope_all": {"uz": "🌍 Butun O'zbekiston bo'yicha", "ru": "🌍 По всему Узбекистану", "en": "🌍 All of Uzbekistan"},
    "spot_btn_scope_region": {"uz": "🏠 Faqat mening hududim", "ru": "🏠 Только мой регион", "en": "🏠 Only my region"},
    "spot_btn_openmap": {"uz": "🗺 Xaritada ochish", "ru": "🗺 Открыть карту", "en": "🗺 Open the map"},
    "spot_btn_view": {"uz": "📍 Joyni ko'rish", "ru": "📍 Посмотреть место", "en": "📍 View the spot"},
    "spot_btn_loc": {"uz": "📍 Joylashuv", "ru": "📍 Точка на карте", "en": "📍 Location"},
    "spot_btn_ba": {"uz": "🧹 Oldin / keyin", "ru": "🧹 До / после", "en": "🧹 Before / after"},
    "spot_btn_still": {"uz": "👍 Hali ham iflos", "ru": "👍 Всё ещё грязно", "en": "👍 Still dirty"},
    "spot_btn_join": {"uz": "✅ Tozalashga yozilish", "ru": "✅ Записаться на уборку", "en": "✅ Join the clean-up"},
    "spot_btn_menu": {"uz": "⬅️ Menyu", "ru": "⬅️ Меню", "en": "⬅️ Menu"},
    "spot_empty": {"uz": "Hozircha bu yerda joy yo'q", "ru": "Здесь пока нет мест", "en": "Nothing here yet"},
    "spot_view": {"uz": "📍 <b>#{id}</b> · {status}\n🗺 {region}{address}\n🗑 {size} · ♻️ {kind}\n👍 {confirms} kishi · 🕒 {date}",
                  "ru": "📍 <b>#{id}</b> · {status}\n🗺 {region}{address}\n🗑 {size} · ♻️ {kind}\n👍 {confirms} чел. · 🕒 {date}",
                  "en": "📍 <b>#{id}</b> · {status}\n🗺 {region}{address}\n🗑 {size} · ♻️ {kind}\n👍 {confirms} people · 🕒 {date}"},
    "spot_ev_line": {"uz": "📅 Tadbir: <b>«{title}»</b> — {date}", "ru": "📅 Мероприятие: <b>«{title}»</b> — {date}", "en": "📅 Event: <b>«{title}»</b> — {date}"},
    "spot_ev_soon": {"uz": " (tez orada e'lon qilinadi)", "ru": " (скоро опубликуем)", "en": " (coming soon)"},
    "spot_confirm_ok": {"uz": "👍 Rahmat! Endi {n} kishi tasdiqlagan — bu joy navbatda yuqoriroq turadi.", "ru": "👍 Спасибо! Подтвердили уже {n} чел. — место поднимется в очереди.", "en": "👍 Thanks! {n} people have confirmed — the spot moves up the queue."},
    "spot_confirm_own": {"uz": "Bu sizning xabaringiz 🙂", "ru": "Это ваше сообщение 🙂", "en": "This is your report 🙂"},

    # ── 👑 отметка админом (tgbot/handlers/admin_scan.py) ──
    "ascan_pick": {'uz': '👑 <b>{name}</b> ({region})\nQaysi tadbirga «keldi» deb belgilaymiz? Oxirgi {days} kun va yaqin 7 kun (✅ — allaqachon belgilangan):', 'ru': '👑 <b>{name}</b> ({region})\nНа какое мероприятие отметить «пришёл»? Последние {days} дней и ближайшие 7 (✅ — уже отмечен):', 'en': '👑 <b>{name}</b> ({region})\nWhich event to mark as attended? Last {days} days and next 7 (✅ — already marked):'},
    "ascan_no_events": {'uz': "Bu davrda tadbir yo'q.", 'ru': 'За этот период мероприятий нет.', 'en': 'No events in this period.'},
    "ascan_ok": {'uz': '✅ <b>{name}</b> — «{project}» ({date}) tadbirida keldi deb belgilandi.{note}\nBalans: {balance} ball.', 'ru': '✅ <b>{name}</b> отмечен(а) на «{project}» ({date}).{note}\nБаланс: {balance} баллов.', 'en': '✅ <b>{name}</b> marked as attended at «{project}» ({date}).{note}\nBalance: {balance} points.'},
    "ascan_already": {'uz': 'ℹ️ <b>{name}</b> «{project}» ({date}) tadbirida allaqachon belgilangan.', 'ru': 'ℹ️ <b>{name}</b> уже отмечен(а) на «{project}» ({date}).', 'en': 'ℹ️ <b>{name}</b> is already marked at «{project}» ({date}).'},
    "ascan_cert_sent": {'uz': '🎓 Sertifikat unga darhol yuborildi.', 'ru': '🎓 Сертификат сразу отправлен ему.', 'en': '🎓 The certificate was sent right away.'},
    "ascan_cert_fail": {'uz': "⚠️ Sertifikatni yuborib bo'lmadi (botni bloklagan yoki Telegram yo'q). U /sertifikat orqali olishi mumkin.", 'ru': '⚠️ Не удалось отправить сертификат (заблокировал бота или нет Telegram). Он может взять его через /sertifikat.', 'en': "⚠️ Couldn't send the certificate (bot blocked or no Telegram). They can get it via /sertifikat."},
    "ascan_btn_cert": {'uz': '🎓 Sertifikatni yuborish', 'ru': '🎓 Отправить сертификат', 'en': '🎓 Send the certificate'},
    "csend_help": {'uz': '🎓 Odamga sertifikatni yuborish: <code>/sertifikat_yubor Ism</code> (yoki telefon, @username).', 'ru': '🎓 Отправить человеку сертификат: <code>/sertifikat_yubor Имя</code> (или телефон, @username).', 'en': '🎓 Send someone their certificate: <code>/sertifikat_yubor Name</code> (or phone, @username).'},
    "csend_find_none": {'uz': "«{q}» bo'yicha tadbirda qatnashgan hech kim topilmadi. Avval uni belgilang: /belgila {q}", 'ru': 'По «{q}» не нашлось никого с отметкой «пришёл». Сначала отметьте: /belgila {q}', 'en': 'Nobody with an attendance found for «{q}». Mark them first: /belgila {q}'},
    "csend_pick_event": {'uz': '🎓 <b>{name}</b> — qaysi tadbir sertifikatini yuboramiz?', 'ru': '🎓 <b>{name}</b> — сертификат за какое мероприятие отправить?', 'en': "🎓 <b>{name}</b> — which event's certificate to send?"},
    "csend_none": {'uz': '{name} hali hech bir tadbirda «keldi» deb belgilanmagan. Belgilash: /belgila', 'ru': '{name} ещё ни разу не отмечен(а) «пришёл». Отметить: /belgila', 'en': '{name} has no attendances yet. Mark: /belgila'},
    "csend_sent": {'uz': '✅ Yuborildi: <b>{name}</b> — «{project}» sertifikati.', 'ru': '✅ Отправлено: <b>{name}</b> — сертификат за «{project}».', 'en': '✅ Sent: <b>{name}</b> — certificate for «{project}».'},
    "csend_fail": {'uz': "⚠️ <b>{name}</b>ga yuborib bo'lmadi — botni bloklagan bo'lishi mumkin.", 'ru': '⚠️ Не удалось отправить <b>{name}</b> — возможно, заблокировал бота.', 'en': "⚠️ Couldn't send to <b>{name}</b> — they may have blocked the bot."},
    "ascan_find_help": {'uz': "👑 Odamni QRsiz belgilash: <code>/belgila Ism</code> (yoki telefon, @username).\nYoki QR skrinshotini shu yerga yuboring — o'zim o'qib olaman.", 'ru': '👑 Отметить человека без QR: <code>/belgila Имя</code> (или телефон, @username).\nИли пришлите сюда скриншот QR — я сам его прочитаю.', 'en': "👑 Mark someone without a QR: <code>/belgila Name</code> (or phone, @username).\nOr send me a screenshot of the QR — I'll read it myself."},
    "ascan_find_none": {'uz': "«{q}» bo'yicha hech kim topilmadi.", 'ru': 'По «{q}» никого не нашлось.', 'en': 'Nobody found for «{q}».'},
    "ascan_find_pick": {'uz': 'Topildi: {n}. Kimni belgilaymiz?', 'ru': 'Нашлось: {n}. Кого отмечаем?', 'en': 'Found: {n}. Who are we marking?'},

    # ── 🎁 итоги года (app_telegram/wrapped.py, tgbot/handlers/wrapped.py) ──
    "wr_title": {"uz": "Mening yashil yilim", "ru": "Мой зелёный год", "en": "My green year"},
    "wr_events": {"uz": "ta tadbirda qatnashdim", "ru": "мероприятий с моим участием", "en": "events I took part in"},
    "wr_vol_together": {"uz": "volontyor birga ishladi", "ru": "волонтёров работали вместе", "en": "volunteers worked together"},
    "wr_kg": {"uz": "kg chiqindi — mening hissam", "ru": "кг мусора — мой вклад", "en": "kg of litter — my share"},
    "wr_trees": {"uz": "ko'chat — mening hissam", "ru": "саженцев — мой вклад", "en": "trees — my share"},
    "wr_bags": {"uz": "qop chiqindi", "ru": "мешков мусора", "en": "bags of litter"},
    "wr_streak": {"uz": "oy ketma-ket", "ru": "мес. подряд", "en": "months in a row"},
    "wr_months": {"uz": "oy faol bo'ldim", "ru": "мес. активности", "en": "active months"},
    "wr_season": {"uz": "Sevimli fasl: {s}", "ru": "Любимый сезон: {s}", "en": "Favourite season: {s}"},
    "wr_join_next": {"uz": "Keyingi yil — birga!", "ru": "В следующем году — вместе!", "en": "Next year — together!"},
    "wr_together": {"uz": "{y}-yilda birgalikda", "ru": "Вместе в {y} году", "en": "Together in {y}"},
    "wr_c_vol": {"uz": "{n} volontyor", "ru": "{n} волонтёров", "en": "{n} volunteers"},
    "wr_c_events": {"uz": "{n} tadbir", "ru": "{n} мероприятий", "en": "{n} events"},
    "wr_checkins": {"uz": "qatnashuv", "ru": "участий", "en": "check-ins"},
    "wr_c_kg": {"uz": "{n} kg chiqindi", "ru": "{n} кг мусора", "en": "{n} kg of litter"},
    "wr_caption": {"uz": "🎁 <b>Yashil Qo'llar Wrapped {y}</b> — sizning yashil yilingiz!\n\nIlovada — to'liq hikoya. Rasmni Instagram yoki Telegram storiesga joylang va do'stlaringizni ham chaqiring 💚",
                   "ru": "🎁 <b>Yashil Qo'llar Wrapped {y}</b> — ваш зелёный год!\n\nВ приложении — вся история. Выложите картинку в сторис Instagram или Telegram и позовите друзей 💚",
                   "en": "🎁 <b>Yashil Qo'llar Wrapped {y}</b> — your green year!\n\nThe full story is in the app. Post the picture to your Instagram or Telegram stories and invite friends 💚"},
    "wr_caption2": {"uz": "🎁 <b>Sening {y}-yiling tayyor!</b>\n\nPastdagi tugmani bos: butun yilingni qisqa hikoyada ko'rasan 👇\n\n⭐ Rasmni storisga joyla, skrinshotni shu botga yubor va 30 ball ol!",
                    "ru": "🎁 <b>Твой {y} год готов!</b>\n\nЖми кнопку ниже: весь твой год в короткой истории 👇\n\n⭐ Выложи картинку в сторис, пришли скриншот в этот бот и получи 30 баллов!",
                    "en": "🎁 <b>Your {y} is ready!</b>\n\nTap the button below to see your whole year as a short story 👇\n\n⭐ Post the picture to your story, send the screenshot to this bot and get 30 points!"},
    "wr_all_ask": {"uz": "🎁 {y}-yil kartochkasini {n} kishiga yuboramizmi? (tadbirda kamida bir marta bo'lganlar)",
                   "ru": "🎁 Разослать карточку {y} года {n} людям? (кто был хотя бы на одном мероприятии)",
                   "en": "🎁 Send the {y} card to {n} people? (everyone who attended at least one event)"},
    "wr_all_go": {"uz": "✅ Ha, {n} kishiga", "ru": "✅ Да, {n} людям", "en": "✅ Yes, to {n}"},
    "wr_all_no": {"uz": "Bekor qilish", "ru": "Отмена", "en": "Cancel"},
    "wr_all_started": {"uz": "🚀 Yuborish boshlandi ({n} kishi). Tugagach yozaman.", "ru": "🚀 Рассылка началась ({n} человек). Напишу, когда закончу.", "en": "🚀 Sending started ({n} people). I'll report when done."},
    "wr_all_done": {"uz": "✅ Yuborildi: {n}", "ru": "✅ Отправлено: {n}", "en": "✅ Sent: {n}"},
    "wr_btn_open": {"uz": "🎁 Hikoyani ochish", "ru": "🎁 Открыть историю", "en": "🎁 Open the story"},
    "wr_soon": {"uz": "🎁 Yil yakunlari dekabrda chiqadi. Hozircha tadbirlarga qatnashing — yakun yanada chiroyli bo'ladi! 😉",
                "ru": "🎁 Итоги года выйдут в декабре. А пока ходите на мероприятия — итоги будут ещё красивее! 😉",
                "en": "🎁 Year results come out in December. Until then, join events — your results will look even better! 😉"},

    # ── 👥 Группы команды → сайт (tgbot/handlers/team_groups.py) ──
    "team_brand_face": {'uz': 'Brand Face', 'ru': 'Brand Face', 'en': 'Brand Face'},
    "team_coordinator": {'uz': 'Koordinatorlar', 'ru': 'Координаторы', 'en': 'Coordinators'},
    "team_mobilograph": {'uz': 'Mobilograflar', 'ru': 'Мобилографы', 'en': 'Mobilographers'},
    "team_mixed_btn": {"uz": "Turli odamlar, birma-bir tanlayman", "ru": "Разные люди, выберу по одному", "en": "Different people, I'll pick one by one"},
    "team_mixed": {"uz": "Turli odamlar", "ru": "Разные люди", "en": "Different people"},
    "team_roles_intro": {
        "uz": "{n} kishining vazifasi noma'lum, shuning uchun ular saytda yo'q. Har biriga bitta tugmani bosing. Xato bossangiz, boshqasini bosing.",
        "ru": "У {n} человек не указано, чем они занимаются, поэтому на сайте их нет. Нажмите по одной кнопке на каждого. Ошиблись, просто нажмите другую.",
        "en": "{n} people have no role yet, so they aren't on the website. Tap one button for each. If you make a mistake, just tap another.",
    },
    "team_roles_btn": {"uz": "Kim nima qiladi ({n})", "ru": "Кто чем занимается ({n})", "en": "Who does what ({n})"},
    "team_roles_none": {"uz": "✅ Hammaga vazifa belgilangan.", "ru": "✅ У всех указано, чем они занимаются.", "en": "✅ Everyone has a role."},
    "team_role_set": {"uz": "Saytda ko'rinadi: {section}", "ru": "Будет на сайте: {section}", "en": "Will be on the website: {section}"},
    "team_one_brand_face": {"uz": "Brand Face", "ru": "Brand Face", "en": "Brand Face"},
    "team_one_coordinator": {"uz": "Koordinator", "ru": "Координатор", "en": "Coordinator"},
    "team_one_mobilograph": {"uz": "Mobilograf", "ru": "Мобилограф", "en": "Mobilographer"},
    "team_role_q": {"uz": "Jamoada nima qiladi?", "ru": "Чем занимается в команде?", "en": "What do they do on the team?"},
    "team_role_hint": {"uz": "Ehtimol: {role}", "ru": "Скорее всего: {role}", "en": "Most likely: {role}"},
    "team_role_title": {"uz": "Guruhdagi unvoni: {title}", "ru": "Подпись в группе: {title}", "en": "Title in the group: {title}"},
    "team_man_how": {"uz": "➕ <b>Jamoaga qo'lda qo'shish</b> (botda akkaunti yo'q odam)\n\nOdamning suratini yuboring, izohiga ism-familiyasini yozing. Keyin bo'limni tanlaysiz. Bir nechta odamni ketma-ket qo'shish mumkin.\n\nQo'lda qo'shilganlar (o'chirish uchun bosing):",
                     "ru": "➕ <b>Добавить в команду вручную</b> (у человека нет аккаунта в боте)\n\nПришлите фото человека, в подписи напишите имя и фамилию. Потом выберете раздел. Можно добавлять несколько человек подряд.\n\nДобавленные вручную (нажмите, чтобы убрать):",
                     "en": "➕ <b>Add to the team by hand</b> (no bot account)\n\nSend the person's photo with their full name in the caption, then pick a section. You can add several in a row.\n\nAdded by hand (tap to remove):"},
    "team_man_need_name": {"uz": "Surat izohiga ism-familiyani yozing.", "ru": "Напишите имя и фамилию в подписи к фото.", "en": "Put the full name in the photo caption."},
    "team_man_which": {"uz": "«{name}» — qaysi bo'lim?", "ru": "«{name}» — какой раздел?", "en": "“{name}” — which section?"},
    "team_man_added": {"uz": "✅ {name} saytga qo'shildi: {section}. Keyingisini yuborishingiz mumkin.", "ru": "✅ {name} добавлен(а) на сайт: {section}. Можно присылать следующего.", "en": "✅ {name} added to the site: {section}. Send the next one."},
    "team_man_removed": {"uz": "Saytdan olindi", "ru": "Убран(а) с сайта", "en": "Removed from the site"},
    "team_man_expired": {"uz": "Suratni qaytadan yuboring: /jamoa_qosh", "ru": "Пришлите фото заново: /jamoa_qosh", "en": "Send the photo again: /jamoa_qosh"},
    "team_none": {"uz": "Bu guruh saytga kerak emas", "ru": "Эта группа для сайта не нужна", "en": "This group isn't for the website"},
    "team_ask": {
        "uz": "Meni «{title}» guruhiga qo'shishdi. U yerda kimlar bor?\n\nTanlagan bo'limingizda ular saytda ko'rinadi.",
        "ru": "Меня добавили в группу «{title}». Кто в ней?\n\nЭти люди появятся на сайте в выбранном разделе.",
        "en": "I was added to “{title}”. Who is in it?\n\nThey will appear on the website in the section you pick.",
    },
    "team_ph_ask": {"uz": "🌿 Assalomu alaykum! Yashil Qo'llar saytida jamoamiz sahifasini yangilayapmiz va sizni ham u yerda ko'rmoqchimiz.\n\nIltimos, shu chatga o'zingizning bitta suratingizni yuboring:\n• yuzingiz aniq ko'rinsin, yorug' joyda\n• kundalik yoki volontyorlik kiyimida, saranjom\n• faqat o'zingiz, filtrsiz\n\nRahmat! 💚",
                    "ru": "🌿 Здравствуйте! Мы обновляем страницу команды на сайте Yashil Qo'llar и хотим, чтобы там были и вы.\n\nПожалуйста, пришлите в этот чат одно своё фото:\n• лицо хорошо видно, светло\n• в повседневной или волонтёрской одежде, опрятно\n• только вы, без фильтров\n\nСпасибо! 💚",
                    "en": "🌿 Hi! We're updating the team page on the Yashil Qo'llar website and want you there too.\n\nPlease send one photo of yourself to this chat:\n• your face clearly visible, good light\n• everyday or volunteer clothes, neat\n• just you, no filters\n\nThank you! 💚"},
    "team_ph_thanks": {"uz": "Rahmat! Surat qabul qilindi, tez orada saytda paydo bo'ladi. 💚", "ru": "Спасибо! Фото получили, скоро оно появится на сайте. 💚", "en": "Thanks! Got your photo, it will be on the site soon. 💚"},
    "team_ph_preview": {"uz": "📸 <b>Yangi surat so'rash</b>\n\nKimga ({n}): jamoada bor, lekin saytda yo'q (surati yo'q yoki tasdiqlanmagan):\n{names}\n\nUlarga boradigan matn:\n\n{text}\n\nKelgan har bir suratni avval siz ko'rasiz, keyin saytga chiqadi.",
                        "ru": "📸 <b>Попросить новое фото</b>\n\nКому ({n}): они в команде, но на сайте их нет (фото нет или не одобрено):\n{names}\n\nТекст, который они получат:\n\n{text}\n\nКаждое присланное фото сначала увидите вы, потом оно выйдет на сайт.",
                        "en": "📸 <b>Ask for a new photo</b>\n\nTo ({n}): in the team but not on the site (no photo or not approved):\n{names}\n\nThe text they get:\n\n{text}\n\nYou'll see every photo before it goes on the site."},
    "team_ph_go": {"uz": "📨 {n} kishiga yuborish", "ru": "📨 Отправить {n} людям", "en": "📨 Send to {n} people"},
    "team_ph_no": {"uz": "Hozir emas", "ru": "Не сейчас", "en": "Not now"},
    "team_ph_later": {"uz": "Yaxshi, hech kimga yuborilmadi.", "ru": "Хорошо, никому не отправлено.", "en": "OK, nothing was sent."},
    "team_ph_sent": {"uz": "✅ Yuborildi: {n}. Yetib bormadi: {fail}. Suratlar kelishi bilan sizga ko'rsataman.", "ru": "✅ Отправлено: {n}. Не дошло: {fail}. Фото буду присылать вам по мере поступления.", "en": "✅ Sent: {n}. Failed: {fail}. I'll show you photos as they arrive."},
    "team_ph_nobody": {"uz": "Jamoada hammaning surati saytda bor.", "ru": "У всех в команде фото уже на сайте.", "en": "Everyone in the team already has a photo on the site."},
    "team_need_admin": {'uz': "Meni guruhda <b>admin</b> qiling, aks holda kim kirib-chiqqanini ko'rmayman.", 'ru': 'Сделайте меня <b>админом</b> группы, иначе я не увижу, кто вступил и кто вышел.', 'en': "Please make me an <b>admin</b> of the group, otherwise I can't see who joins and leaves."},
    "team_start": {'uz': "⏳ «{title}» → {section}. A'zolarni tekshiryapman, bu bir necha daqiqa oladi. Tugagach yozaman.", 'ru': '⏳ «{title}» → {section}. Сверяю участников, это займёт несколько минут. Напишу, когда закончу.', 'en': "⏳ “{title}” → {section}. Checking the members, this takes a few minutes. I'll message you when it's done."},
    "team_started": {'uz': 'Yangilash boshlandi. Tugagach yozaman.', 'ru': 'Обновление началось. Напишу, когда закончу.', 'en': "Refresh started. I'll message you when it's done."},
    "team_done": {'uz': "✅ <b>{section}</b> — «{title}»\nGuruhda: {total}\nBotda ro'yxatdan o'tgan: {reg}\nSaytda: {site}\nRasmi mos kelmadi: {wait}\n\nEndi kim kirsa yoki chiqsa, sayt o'zi yangilanadi.", 'ru': '✅ <b>{section}</b> — «{title}»\nВ группе: {total}\nЗарегистрированы в боте: {reg}\nНа сайте: {site}\nФото не подошло: {wait}\n\nДальше сайт обновляется сам, когда кто-то вступает или выходит.', 'en': '✅ <b>{section}</b> — “{title}”\nIn the group: {total}\nRegistered in the bot: {reg}\nOn the website: {site}\nPhoto not suitable: {wait}\n\nFrom now on the website updates itself when someone joins or leaves.'},
    "team_not_admin": {'uz': "«{title}» guruhida meni topa olmadim. Botni guruhga qayta qo'shing.", 'ru': 'Не нашёл себя в группе «{title}». Добавьте бота в группу ещё раз.', 'en': "I couldn't find myself in “{title}”. Please add the bot to the group again."},
    "team_fail": {'uz': "«{title}» guruhini tekshirib bo'lmadi. /jamoa orqali qayta urinib ko'ring.", 'ru': 'Не получилось проверить группу «{title}». Попробуйте ещё раз через /jamoa.', 'en': "Couldn't check “{title}”. Try again via /jamoa."},
    "team_ignored": {'uz': "Tushunarli, bu guruh saytga ta'sir qilmaydi.", 'ru': 'Понятно, эта группа на сайт не влияет.', 'en': "Got it, this group won't affect the website."},
    "team_gone": {'uz': 'Men bu guruhda emasman.', 'ru': 'Меня уже нет в этой группе.', 'en': "I'm no longer in this group."},
    "team_off": {'uz': "«{title}» guruhidan chiqarildim. Uning a'zolari saytdan olindi.", 'ru': 'Меня убрали из группы «{title}». Её участники больше не показываются на сайте.', 'en': 'I was removed from “{title}”. Its members are no longer shown on the website.'},
    "team_howto": {'uz': "👥 Hali birorta jamoa guruhi ulanmagan.\n\nMeni guruhga qo'shing va admin qiling, keyin qaysi jamoa ekanini so'rayman: Brand Face, koordinatorlar yoki mobilograflar.", 'ru': '👥 Пока не подключена ни одна группа команды.\n\nДобавьте меня в группу и сделайте админом. Я спрошу, какая это команда: Brand Face, координаторы или мобилографы.', 'en': "👥 No team groups are connected yet.\n\nAdd me to a group and make me an admin. I'll ask which team it is: Brand Face, coordinators or mobilographers."},
    "team_status": {
        "uz": "<b>Saytdagi jamoa</b>\nBo'limlar va ularga ulangan guruhlar:",
        "ru": "<b>Команда на сайте</b>\nРазделы и группы, из которых берём людей:",
        "en": "<b>Team on the website</b>\nSections and the groups people come from:",
    },
    "team_tip": {'uz': "Odamni ko'rsatish yoki yashirish: /jamoa @username", 'ru': 'Показать или скрыть человека: /jamoa @username', 'en': 'Show or hide a person: /jamoa @username'},
    "team_refresh": {'uz': '🔄 Hozir yangilash', 'ru': '🔄 Обновить сейчас', 'en': '🔄 Refresh now'},
    "team_review": {'uz': "🖼 Rasmlarni ko'rib chiqish ({n})", 'ru': '🖼 Проверить фото ({n})', 'en': '🖼 Review photos ({n})'},
    "team_more": {'uz': 'Yana {n} ta qoldi.', 'ru': 'Осталось ещё {n}.', 'en': '{n} more left.'},
    "team_unknown": {'uz': "Bunday odam botda ro'yxatdan o'tmagan.", 'ru': 'Такой человек не зарегистрирован в боте.', 'en': "This person isn't registered in the bot."},
    "team_show": {'uz': "✅ Saytda ko'rsatish", 'ru': '✅ Показать на сайте', 'en': '✅ Show on website'},
    "team_hide": {'uz': "🚫 Ko'rsatmaslik", 'ru': '🚫 Не показывать', 'en': "🚫 Don't show"},
    "team_shown": {'uz': "Bu rasm bilan ko'rsatiladi", 'ru': 'Будет показан с этим фото', 'en': 'Will be shown with this photo'},
    "team_hidden": {'uz': "Saytda ko'rsatilmaydi", 'ru': 'На сайте не показывается', 'en': 'Not shown on the website'},
    "team_why_none": {'uz': "Rasm yo'q", 'ru': 'Фото нет', 'en': 'No photo'},
    "team_why_no_face": {'uz': "Yuz aniq ko'rinmayapti", 'ru': 'Лица не видно', 'en': 'No visible face'},
    "team_why_far": {'uz': 'Yuz juda kichik', 'ru': 'Лицо слишком далеко', 'en': 'The face is too far away'},
    "team_why_dark": {'uz': "Rasm qorong'i", 'ru': 'Слишком темно', 'en': 'Too dark'},
    "team_why_blurry": {'uz': 'Rasm xira', 'ru': 'Фото размыто', 'en': 'The photo is blurry'},
    "team_why_small": {'uz': 'Rasm juda kichik', 'ru': 'Фото слишком маленькое', 'en': 'The photo is too small'},
    "team_why_broken": {'uz': 'Rasm ochilmadi', 'ru': 'Фото не открывается', 'en': "The photo can't be opened"},
    "team_why_no_cv": {'uz': 'Rasm hali tekshirilmagan', 'ru': 'Фото ещё не проверено', 'en': "The photo hasn't been checked yet"},
    # ── 📸 Skrinshot → ball (tgbot/handlers/proofs.py, app_telegram/proofs.py) ──
    "proof_intro": {
        "uz": "Yashil Qo'llar haqida storis joylang va skrinshotini shu chatga yuboring. Tekshirgach, <b>+{pts} ball</b> olasiz.",
        "ru": "Выложите сторис о Yashil Qo'llar и пришлите скриншот в этот чат. После проверки получите <b>+{pts} баллов</b>.",
        "en": "Post a story about Yashil Qo'llar and send the screenshot to this chat. Once we check it, you get <b>+{pts} points</b>.",
    },
    "proof_sent": {
        "uz": "✅ Skrinshotingizni oldik (#{id}). Tekshirgach, shu yerga yozamiz: <b>+{pts} ball</b>.",
        "ru": "✅ Получили ваш скриншот (#{id}). Проверим и напишем сюда: <b>+{pts} баллов</b>.",
        "en": "✅ We've got your screenshot (#{id}). We'll check it and write here: <b>+{pts} points</b>.",
    },
    "proof_limit": {'uz': '📸 Bugun {n} ta skrinshot yubordingiz. Ertaga yana yuborishingiz mumkin.', 'ru': '📸 Сегодня вы уже прислали {n} скриншота. Завтра можно снова.', 'en': "📸 You've already sent {n} screenshots today. You can send more tomorrow."},
    "proof_dup": {'uz': 'Bu skrinshot allaqachon yuborilgan. Boshqasini yuboring.', 'ru': 'Этот скриншот уже присылали. Пришлите другой.', 'en': 'This screenshot was already sent. Please send a different one.'},
    "proof_bad": {'uz': "Rasmni ochib bo'lmadi. Skrinshotni qaytadan yuboring.", 'ru': 'Не получилось открыть картинку. Пришлите скриншот ещё раз.', 'en': "We couldn't open the image. Please send the screenshot again."},
    "proof_guest": {"uz": "🆕 Ro'yxatdan o'tmagan: ballar ro'yxatdan o'tganda qo'shiladi", "ru": "🆕 Не зарегистрирован: баллы начислятся после регистрации", "en": "🆕 Not registered: points will be added on sign-up"},
    "proof_n_held": {
        "uz": "🎉 Skrinshot <b>#{id}</b> tasdiqlandi! <b>{pts} ball</b> sizni kutmoqda: ro'yxatdan o'tganingizda avtomatik qo'shiladi. Ro'yxatdan o'tish botda tez orada ochiladi 💚",
        "ru": "🎉 Скриншот <b>#{id}</b> одобрен! <b>{pts} баллов</b> ждут вас: они начислятся сами, когда вы зарегистрируетесь. Регистрация в боте скоро откроется 💚",
        "en": "🎉 Screenshot <b>#{id}</b> approved! <b>{pts} points</b> are waiting for you: they'll be added automatically when you sign up. Sign-up in the bot opens soon 💚",
    },
    "proof_claimed": {
        "uz": "🎁 Skrinshotlaringiz uchun <b>+{pts} ball</b> hisobingizga qo'shildi 💚",
        "ru": "🎁 <b>+{pts} баллов</b> за ваши скриншоты начислены 💚",
        "en": "🎁 <b>+{pts} points</b> for your screenshots have been added 💚",
    },
    "proof_old_failed": {
        "uz": "Bu kartadan odamni aniqlab bo'lmadi. Undan skrinshotni qayta yuborishini so'rang.",
        "ru": "По этой карточке не получилось определить человека. Попросите прислать скриншот ещё раз.",
        "en": "Couldn't identify the person from this card. Ask them to send the screenshot again.",
    },
    "bday_again": {
        "uz": "🎂 Tug'ilgan kuningizni hali yozmadingiz.\n\nShu yerga yozib yuboring, masalan: <code>15.03.2008</code>. O'sha kuni sizni tabriklaymiz va <b>{pts} ball</b> sovg'a qilamiz 🎁",
        "ru": "🎂 Мы всё ещё не знаем, когда у вас день рождения.\n\nНапишите дату прямо сюда, например: <code>15.03.2008</code>. В этот день поздравим вас и подарим <b>{pts} баллов</b> 🎁",
        "en": "🎂 We still don't know your birthday.\n\nJust write the date here as day.month.year, e.g. <code>15.03.2008</code>. On that day we'll congratulate you and give you <b>{pts} points</b> 🎁",
    },
    "bday_watch_hit": {
        "uz": "🚨🚨🚨 <b>MUHIM!</b> 🚨🚨🚨\n\n🎂🎂🎂 <b>{who} TUG'ILGAN KUNINI YOZDI!</b>\n\n👉👉👉 <b>{date}</b> 👈👈👈",
        "ru": "🚨🚨🚨 <b>ВАЖНО!</b> 🚨🚨🚨\n\n🎂🎂🎂 <b>{who} — ЕСТЬ ДАТА РОЖДЕНИЯ!</b>\n\n👉👉👉 <b>{date}</b> 👈👈👈",
        "en": "🚨🚨🚨 <b>IMPORTANT!</b> 🚨🚨🚨\n\n🎂🎂🎂 <b>{who} SHARED A BIRTHDAY!</b>\n\n👉👉👉 <b>{date}</b> 👈👈👈",
    },
    "bday_watch_on": {"uz": "👀 @{u} tug'ilgan kunini yozsa, sizga katta xabar yuboraman. Bekor qilish: /kuzat @{u}", "ru": "👀 Когда @{u} напишет дату рождения, пришлю вам большое сообщение. Отменить: /kuzat @{u}", "en": "👀 When @{u} writes a birth date, I'll send you a big message. Undo: /kuzat @{u}"},
    "bday_watch_off": {"uz": "@{u} endi kuzatilmaydi.", "ru": "За @{u} больше не слежу.", "en": "No longer watching @{u}."},
    "bday_watch_unknown": {"uz": "⚠️ @{u} bazada yo'q: unga savol bormaydi. Nikni tekshiring.", "ru": "⚠️ @{u} нет в базе: вопрос этому человеку не придёт. Проверьте ник.", "en": "⚠️ @{u} isn't in the database, so they won't get the question. Check the username."},
    "bday_watch_help": {"uz": "Yozing: <code>/kuzat @nik</code>\nHozir: {list}", "ru": "Напишите: <code>/kuzat @ник</code>\nСейчас: {list}", "en": "Write: <code>/kuzat @username</code>\nNow: {list}"},
    "proof_m_denied": {'uz': 'Buni faqat asoschi hal qiladi.', 'ru': 'Это решает только основатель.', 'en': 'Only the founder can do this.'},
    "proof_queue": {'uz': '👑 Tekshirish kerak: {n}', 'ru': '👑 Проверить: {n}', 'en': '👑 To review: {n}'},
    "proof_card": {'uz': '📸 <b>Skrinshot #{id}</b>\n👤 {who} · <b>+{pts} ball</b>', 'ru': '📸 <b>Скриншот #{id}</b>\n👤 {who} · <b>+{pts} баллов</b>', 'en': '📸 <b>Screenshot #{id}</b>\n👤 {who} · <b>+{pts} points</b>'},
    "proof_similar": {"uz": "⚠️ Boshqa odam xuddi shu rasmni yuborgan: #{id}", "ru": "⚠️ Точно такую же картинку прислал другой человек: #{id}", "en": "⚠️ Someone else sent exactly the same picture: #{id}"},
    "proof_repeat": {"uz": "🔁 <b>TAKROR!</b> Bu odam shunga o'xshashini yuborgan: {first}", "ru": "🔁 <b>ПОВТОР!</b> Этот человек уже присылал похожий: {first}", "en": "🔁 <b>REPEAT!</b> This person already sent a similar one: {first}"},
    "proof_others": {"uz": "👤 Shu odamdan yana: {list}", "ru": "👤 Ещё от этого человека: {list}", "en": "👤 Also from this person: {list}"},
    "proof_ask_repeat": {"uz": "🔁 Takror: shu odamning #{id} skrinshoti bor ({st}). Yana +{pts} berasizmi? Pastdagi tugmani bosing.", "ru": "🔁 Повтор: у этого человека есть #{id} ({st}). Дать ещё +{pts}? Выберите кнопкой ниже.", "en": "🔁 Repeat: this person has #{id} ({st}). Give another +{pts}? Choose below."},
    "proof_ask_paid": {"uz": "Bu odam #{id} uchun ball olgan. Yana +{pts} berasizmi? Pastdagi tugmani bosing.", "ru": "Этот человек уже получил баллы за #{id}. Дать ещё +{pts}? Выберите кнопкой ниже.", "en": "This person already got points for #{id}. Give another +{pts}? Choose below."},
    "proof_m_force": {"uz": "Baribir +{pts} berish", "ru": "Всё равно дать +{pts}", "en": "Give +{pts} anyway"},
    "proof_m_undo": {"uz": "↩️ {pts} ballni qaytarib olish", "ru": "↩️ Забрать {pts} баллов", "en": "↩️ Take back {pts} points"},
    "proof_m_undo_yes": {"uz": "Ha, {pts} ballni qaytarib olish", "ru": "Да, забрать {pts} баллов", "en": "Yes, take back {pts} points"},
    "proof_m_undo_no": {"uz": "Yo'q, qoldirish", "ru": "Нет, оставить", "en": "No, keep them"},
    "proof_again_new": {"uz": "Bu skrinshotingizni olganmiz (#{id}), tekshiryapmiz. Qayta yuborish shart emas 💚", "ru": "Этот скриншот мы уже получили (#{id}), он на проверке. Присылать ещё раз не нужно 💚", "en": "We already have this screenshot (#{id}) and are checking it. No need to send it again 💚"},
    "proof_again_approved": {"uz": "Bu skrinshotingiz (#{id}) allaqachon tasdiqlangan, ballar berilgan 💚", "ru": "Этот скриншот (#{id}) уже одобрен, баллы за него вы получили 💚", "en": "This screenshot (#{id}) is already approved and you got the points 💚"},
    "proof_n_closed": {"uz": "Skrinshot {ids} yopildi: yuborganlaringizdan bittasini hisoblaymiz, buning uchun alohida ball berilmaydi.", "ru": "Скриншот {ids} закрыт: из присланных вами засчитываем один, отдельных баллов за этот нет.", "en": "Screenshot {ids} is closed: we count one of those you sent, so there are no extra points for this one."},
    "proof_adm_ask": {"uz": "Admin-panelda skrinshotlarni tekshirmoqchimisiz?\nLogin: <b>{login}</b>\n\nSahifani o'zingiz ochgan bo'lsangizgina tasdiqlang.", "ru": "Это вы хотите проверять скриншоты в админке?\nЛогин: <b>{login}</b>\n\nПодтверждайте, только если сами открыли эту страницу.", "en": "Is it you reviewing screenshots in the admin?\nLogin: <b>{login}</b>\n\nConfirm only if you opened that page yourself."},
    "proof_adm_yes": {"uz": "✅ Ha, bu men", "ru": "✅ Да, это я", "en": "✅ Yes, it's me"},
    "proof_adm_ok": {"uz": "✅ Tayyor. Admin-panel sahifasiga qayting.", "ru": "✅ Готово. Вернитесь на страницу админки.", "en": "✅ Done. Go back to the admin page."},
    "proof_adm_old": {"uz": "Havola eskirgan. Admin-panel sahifasini yangilab, qaytadan bosing.", "ru": "Ссылка устарела. Обновите страницу админки и нажмите ещё раз.", "en": "The link has expired. Refresh the admin page and try again."},
    "proof_st_revoked": {"uz": "↩️ Ballar qaytarib olindi", "ru": "↩️ Баллы забрали", "en": "↩️ Points taken back"},
    "proof_m_ok": {'uz': '✅ Tasdiqlash (+{pts})', 'ru': '✅ Одобрить (+{pts})', 'en': '✅ Approve (+{pts})'},
    "proof_st_new": {'uz': '⏳ Tekshirilmoqda', 'ru': '⏳ На проверке', 'en': '⏳ In review'},
    "proof_st_approved": {'uz': '✅ Tasdiqlandi', 'ru': '✅ Одобрено', 'en': '✅ Approved'},
    "proof_st_rejected": {'uz': '❌ Rad etildi', 'ru': '❌ Отклонено', 'en': '❌ Rejected'},
    "proof_n_approved": {
        "uz": "<b>+{pts} ball!</b> Skrinshotingiz (#{id}) tasdiqlandi. Balansingiz: <b>{balance}</b>.",
        "ru": "<b>+{pts} баллов!</b> Ваш скриншот (#{id}) одобрен. Баланс: <b>{balance}</b>.",
        "en": "<b>+{pts} points!</b> Your screenshot (#{id}) is approved. Balance: <b>{balance}</b>.",
    },
    "proof_n_rejected": {
        "uz": "Skrinshotingiz (#{id}) mos kelmadi. Yashil Qo'llar haqidagi storis ko'rinib turgan boshqasini yuboring.",
        "ru": "Ваш скриншот (#{id}) не подошёл. Пришлите другой, где видна сторис о Yashil Qo'llar.",
        "en": "Your screenshot (#{id}) didn't work. Send another one where the story about Yashil Qo'llar is visible.",
    },
}

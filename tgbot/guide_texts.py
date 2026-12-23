"""
❓ Тексты инструкции бота. Кто какой раздел видит — tgbot/handlers/help.py.

Названия кнопок не пишем руками: {btn_events}, {adm_btn_find} и т.п. — это ключи из tgbot/i18n.py,
поэтому после переименования кнопки инструкция не врёт. Числа ({shot_pts}, {friend_pts}…) — из help.py.
Команды, которые сразу что-то рассылают, — только в <code>: иначе их можно отправить случайным касанием.
Добавил в бот функцию — допиши её сюда.
"""

BUTTONS = {
    "home": {"uz": "⬅️ Bo'limlar", "ru": "⬅️ Все разделы", "en": "⬅️ All sections"},
    "events": {"uz": "🌱 Tadbirlar", "ru": "🌱 Мероприятия", "en": "🌱 Events"},
    "points": {"uz": "⭐ Ballar", "ru": "⭐ Баллы", "en": "⭐ Points"},
    "me": {"uz": "👤 Profil va sertifikat", "ru": "👤 Профиль и сертификаты", "en": "👤 Profile, certificates"},
    "shots": {"uz": "📸 Skrinshotlar", "ru": "📸 Скриншоты", "en": "📸 Screenshots"},
    "staff": {"uz": "🧑‍💼 Tadbir kuni", "ru": "🧑‍💼 День мероприятия", "en": "🧑‍💼 Event day"},
    "panel": {"uz": "🛠 Admin panel", "ru": "🛠 Админ-панель", "en": "🛠 Admin panel"},
    "mark": {"uz": "👑 QRsiz belgilash", "ru": "👑 Отметить без QR", "en": "👑 Mark without QR"},
    "send": {"uz": "📢 Xabar yuborish", "ru": "📢 Рассылки", "en": "📢 Broadcasts"},
    "auto": {"uz": "⚙️ Bot o'zi nima qiladi", "ru": "⚙️ Что бот делает сам", "en": "⚙️ What runs by itself"},
    "team": {"uz": "👥 Saytdagi jamoa", "ru": "👥 Команда на сайте", "en": "👥 Team on the site"},
    "bday": {"uz": "🎂 Tug'ilgan kunlar", "ru": "🎂 Дни рождения", "en": "🎂 Birthdays"},
    "year": {"uz": "🎁 Yil yakuni", "ru": "🎁 Итоги года", "en": "🎁 Year recap"},
}

HOME = {
    "volunteer": {
        "uz": "📖 <b>Tadbirda qatnashish: 3 qadam</b>\n\n"
              "1. <b>{btn_events}</b> → <b>{btn_upcoming}</b> → <b>{btn_event_register}</b>. Har bir tadbirga alohida yoziling.\n"
              "2. Tadbirda <b>{btn_qr}</b> ni ochib, koordinatorga ko'rsating.\n"
              "3. <b>+{event_pts} ball</b> olasiz, ertasi kuni sertifikat keladi.\n\n"
              "Batafsil: bo'limni tanlang 👇",
        "ru": "📖 <b>Как попасть на мероприятие: 3 шага</b>\n\n"
              "1. <b>{btn_events}</b> → <b>{btn_upcoming}</b> → <b>{btn_event_register}</b>. На каждое мероприятие запись отдельная.\n"
              "2. На месте откройте <b>{btn_qr}</b> и покажите координатору.\n"
              "3. Получите <b>+{event_pts} баллов</b>, а на следующий день сертификат.\n\n"
              "Подробнее: выберите раздел 👇",
        "en": "📖 <b>Joining an event: 3 steps</b>\n\n"
              "1. <b>{btn_events}</b> → <b>{btn_upcoming}</b> → <b>{btn_event_register}</b>. Sign up for each event separately.\n"
              "2. At the event open <b>{btn_qr}</b> and show it to the coordinator.\n"
              "3. You get <b>+{event_pts} points</b>, and a certificate the next day.\n\n"
              "More: pick a section 👇",
    },
    "staff": {
        "uz": "📖 <b>Qo'llanma</b>\n\nFaqat sizda ishlaydigan funksiyalar ko'rsatilgan. Bo'limni tanlang 👇",
        "ru": "📖 <b>Инструкция</b>\n\nЗдесь только те функции, которые доступны вам. Выберите раздел 👇",
        "en": "📖 <b>Guide</b>\n\nOnly the features available to you are shown. Pick a section 👇",
    },
    "shot_only": {
        "uz": "\n\n⚠️ Hozir menyu faqat skrinshot moderatorlarida ishlaydi. Qolganlardan, koordinatorlardan ham, bot faqat storis skrinshotini so'raydi.",
        "ru": "\n\n⚠️ Сейчас меню работает только у модераторов скриншотов. У остальных, включая координаторов, бот просит только скриншот сторис.",
        "en": "\n\n⚠️ The menu currently works only for screenshot moderators. Everyone else, coordinators included, is only asked for a story screenshot.",
    },
}

SECTIONS = {
    "events": {
        "uz": "🌱 <b>Tadbirlar</b>\n\n"
              "<b>Yozilish.</b> {btn_events} → {btn_upcoming} → {btn_event_register}. Faqat hududingizdagi tadbirlar ko'rinadi.\n\n"
              "<b>Joy qolmagan bo'lsa.</b> «{btn_wait_join}» ni bosing, navbatga yozilasiz.\n\n"
              "<b>Tadbirda.</b> {btn_qr} ni koordinatorga ko'rsating. Kod skaner qilinmasa, ball va sertifikat berilmaydi.\n\n"
              "<b>Kelolmasangiz.</b> Tadbir eslatmasidagi «Kelolmayman» tugmasini bosing, joyingiz boshqaga o'tadi.\n\n"
              "/digest: haftalik tadbirlar xabarini yoqish yoki o'chirish",
        "ru": "🌱 <b>Мероприятия</b>\n\n"
              "<b>Записаться.</b> {btn_events} → {btn_upcoming} → {btn_event_register}. Показываются мероприятия вашего региона.\n\n"
              "<b>Мест нет.</b> Нажмите «{btn_wait_join}», чтобы встать в очередь.\n\n"
              "<b>На месте.</b> Покажите координатору {btn_qr}. Без сканирования нет ни баллов, ни сертификата.\n\n"
              "<b>Не получается прийти.</b> Нажмите «Не смогу» в напоминании, место достанется другому.\n\n"
              "/digest: включить или выключить еженедельный список мероприятий",
        "en": "🌱 <b>Events</b>\n\n"
              "<b>Sign up.</b> {btn_events} → {btn_upcoming} → {btn_event_register}. You see events in your region.\n\n"
              "<b>No seats left.</b> Tap «{btn_wait_join}» to join the waitlist.\n\n"
              "<b>At the event.</b> Show {btn_qr} to the coordinator. No scan means no points and no certificate.\n\n"
              "<b>Can't make it.</b> Tap «Can't come» in the reminder so someone else gets the seat.\n\n"
              "/digest: turn the weekly event list on or off",
    },
    "points": {
        "uz": "⭐ <b>Ball qanday yig'iladi</b>\n\n"
              "<b>+{event_pts}</b> tadbirga kelganingiz uchun\n"
              "<b>+{shot_pts}</b> storis skrinshoti uchun: rasmni shu chatga yuboring, tekshirilgach ball tushadi\n"
              "<b>+{friend_pts}</b> do'stingiz uchun: /invite havolasini yuboring, u birinchi marta tadbirga kelganda ball tushadi\n"
              "<b>+{spot_pts}</b> iflos joy uchun: /iflos, rasm va joylashuv. Tozalansa yana <b>+{clean_pts}</b>\n"
              "<b>+{bday_pts}</b> tug'ilgan kuningizda\n\n"
              "Balans: {btn_profile} → {btn_view_profile}",
        "ru": "⭐ <b>За что дают баллы</b>\n\n"
              "<b>+{event_pts}</b> за приход на мероприятие\n"
              "<b>+{shot_pts}</b> за скриншот сторис: пришлите картинку в этот чат, баллы придут после проверки\n"
              "<b>+{friend_pts}</b> за друга: отправьте ему ссылку из /invite, баллы придут, когда он впервые будет на мероприятии\n"
              "<b>+{spot_pts}</b> за грязное место: /iflos, фото и геолокация. Когда его уберут, ещё <b>+{clean_pts}</b>\n"
              "<b>+{bday_pts}</b> в день рождения\n\n"
              "Баланс: {btn_profile} → {btn_view_profile}",
        "en": "⭐ <b>How to earn points</b>\n\n"
              "<b>+{event_pts}</b> for coming to an event\n"
              "<b>+{shot_pts}</b> for a story screenshot: send the picture to this chat, points arrive after review\n"
              "<b>+{friend_pts}</b> for a friend: send them your /invite link, points arrive when they first attend an event\n"
              "<b>+{spot_pts}</b> for a dirty spot: /iflos, photo and location. Once it's cleaned, <b>+{clean_pts}</b> more\n"
              "<b>+{bday_pts}</b> on your birthday\n\n"
              "Balance: {btn_profile} → {btn_view_profile}",
    },
    "me": {
        "uz": "👤 <b>Profil va sertifikatlar</b>\n\n"
              "{btn_profile}: ism, rasm, hudud, balans\n"
              "/anketa: tug'ilgan kun va boshqa ma'lumotlarni to'ldirish\n"
              "/sertifikat: barcha sertifikatlaringiz\n"
              "/cv: barcha tadbirlaringiz ro'yxati PDFda, universitet yoki ish uchun\n"
              "/yakun: yil yakuni kartochkangiz\n"
              "/app: ilovani ochish\n"
              "/lang: tilni almashtirish\n"
              "/ask: savol berish",
        "ru": "👤 <b>Профиль и сертификаты</b>\n\n"
              "{btn_profile}: имя, фото, регион, баланс\n"
              "/anketa: дописать дату рождения и другие данные\n"
              "/sertifikat: все ваши сертификаты\n"
              "/cv: PDF со всеми вашими мероприятиями, для вуза или работы\n"
              "/yakun: ваша карточка с итогами года\n"
              "/app: открыть приложение\n"
              "/lang: сменить язык\n"
              "/ask: задать вопрос",
        "en": "👤 <b>Profile and certificates</b>\n\n"
              "{btn_profile}: name, photo, region, balance\n"
              "/anketa: add your birth date and other details\n"
              "/sertifikat: all your certificates\n"
              "/cv: a PDF of all your events, for university or work\n"
              "/yakun: your year recap card\n"
              "/app: open the app\n"
              "/lang: change the language\n"
              "/ask: ask a question",
    },
    "shots": {
        "uz": "📸 <b>Skrinshotlarni tekshirish</b>\n\n"
              "Volontyor rasm yuborsa, sizga ikki tugmali kartochka keladi:\n"
              "✅ tasdiqlash: unga <b>+{shot_pts} ball</b> tushadi\n"
              "❌ rad etish: ball berilmaydi\n"
              "Ikkala holatda ham bot unga o'zi yozadi.\n\n"
              "Birinchi bosgan moderatorning qarori qoladi. Adashib tasdiqlasangiz: kartochkadagi «↩️ qaytarib olish».\n"
              "🔁 TAKROR: shu odam o'xshashini yuborgan. Ball berish uchun ikkinchi marta bosish kerak.\n"
              "Odam ro'yxatdan o'tmagan bo'lsa, ball uni kutib turadi.\n\n"
              "/skrinshot: tekshirilmaganlarni ko'rsatish, 10 tadan\n"
              "Admin-panelda ham bor: «Skrinshotlar» sahifasi, odamlar bo'yicha\n\n"
              "O'zingiz yuborgan rasm ham skrinshot hisoblanadi, uni boshqa moderator tasdiqlaydi.",
        "ru": "📸 <b>Проверка скриншотов</b>\n\n"
              "Волонтёр присылает картинку, вам приходит карточка с кнопками:\n"
              "✅ одобрить: человек получает <b>+{shot_pts} баллов</b>\n"
              "❌ отклонить: баллов нет\n"
              "В обоих случаях бот сам ему напишет.\n\n"
              "Засчитывается решение того, кто нажал первым. Одобрили по ошибке: «↩️ Забрать» под карточкой.\n"
              "🔁 ПОВТОР: этот человек уже присылал похожий. Чтобы дать баллы, нужно нажать второй раз.\n"
              "Если человек не зарегистрирован, баллы ждут его регистрации.\n\n"
              "/skrinshot: показать непроверенные, по 10 штук\n"
              "То же есть в админке: страница «Скриншоты», там они собраны по людям\n\n"
              "Ваша собственная картинка тоже считается скриншотом, её одобряет другой модератор.",
        "en": "📸 <b>Reviewing screenshots</b>\n\n"
              "When a volunteer sends a picture, you get a card with buttons:\n"
              "✅ approve: they get <b>+{shot_pts} points</b>\n"
              "❌ reject: no points\n"
              "Either way the bot messages them itself.\n\n"
              "The first moderator to tap decides. Approved by mistake: “↩️ Take back” under the card.\n"
              "🔁 REPEAT: this person already sent a similar one. Giving points takes a second tap.\n"
              "If the person isn't registered, the points wait for them.\n\n"
              "/skrinshot: show unreviewed ones, 10 at a time\n"
              "Also in the admin: the “Screenshots” page, grouped by person\n\n"
              "A picture you send yourself also counts as a screenshot; another moderator approves it.",
    },
    "staff": {
        "uz": "🧑‍💼 <b>Tadbir kuni</b>\n\n"
              "<b>Kelganlarni belgilash.</b> Volontyorning QR-kodini telefon kamerasi bilan skaner qiling va havolani oching. "
              "U yozilmagan bo'lsa, bot o'zi qo'shadi.\n\n"
              "<b>Natijalarni kiritish.</b> /natija → tadbir → chiqindi (kg), qoplar, daraxtlar, rasmlar. "
              "Oxirgi 2 haftadagi tadbirlar chiqadi, raqamni keyin o'zgartirish mumkin.",
        "ru": "🧑‍💼 <b>День мероприятия</b>\n\n"
              "<b>Отметить пришедших.</b> Наведите камеру телефона на QR-код волонтёра и откройте ссылку. "
              "Если он не записался, бот добавит его сам.\n\n"
              "<b>Внести итоги.</b> /natija → мероприятие → мусор в кг, мешки, деревья, фото. "
              "Видны мероприятия за последние 2 недели, цифры можно потом исправить.",
        "en": "🧑‍💼 <b>Event day</b>\n\n"
              "<b>Mark who came.</b> Point your phone camera at the volunteer's QR code and open the link. "
              "If they didn't sign up, the bot adds them.\n\n"
              "<b>Enter results.</b> /natija → event → litter in kg, bags, trees, photos. "
              "You see events from the last 2 weeks and can correct the numbers later.",
    },
    "panel": {
        "uz": "🛠 <b>Admin panel</b>: /admin\n\n"
              "<b>{adm_btn_events}</b> → tadbirni tanlang:\n"
              "• {adm_btn_excel}: qatnashchilar ro'yxati\n"
              "• {adm_btn_attended}: kim keldi\n"
              "• {adm_btn_noshow}: kim kelmadi\n"
              "• {adm_btn_add}: tadbir o'tgan yoki bugun bo'lsa, darhol «keldi» va +{event_pts} ball\n"
              "• {adm_btn_msg}: shu tadbirga yozilganlarga, darhol ketadi\n"
              "• {adm_btn_photos}: saytdagi galereyaga\n\n"
              "<b>{adm_btn_find}</b>: odamni topish, rol berish, admin qilish\n"
              "<b>{adm_btn_report}</b>: davr va hudud bo'yicha Excel\n"
              "<b>{adm_btn_users_xlsx}</b>: barcha foydalanuvchilar\n"
              "<b>{adm_btn_shopw}</b>: qaysi sovg'ani ko'proq so'rashadi\n"
              "<b>{adm_btn_cmd}</b>: masalan, «bugun toshkent excel»",
        "ru": "🛠 <b>Админ-панель</b>: /admin\n\n"
              "<b>{adm_btn_events}</b> → выберите мероприятие:\n"
              "• {adm_btn_excel}: список участников\n"
              "• {adm_btn_attended}: кто был\n"
              "• {adm_btn_noshow}: кто не пришёл\n"
              "• {adm_btn_add}: если мероприятие сегодня или уже прошло, сразу ставит «пришёл» и +{event_pts} баллов\n"
              "• {adm_btn_msg}: всем записанным на него, уходит сразу\n"
              "• {adm_btn_photos}: в галерею на сайте\n\n"
              "<b>{adm_btn_find}</b>: найти человека, дать роль, сделать админом\n"
              "<b>{adm_btn_report}</b>: Excel по периоду и региону\n"
              "<b>{adm_btn_users_xlsx}</b>: все пользователи\n"
              "<b>{adm_btn_shopw}</b>: какие подарки просят чаще\n"
              "<b>{adm_btn_cmd}</b>: например, «сегодня ташкент excel»",
        "en": "🛠 <b>Admin panel</b>: /admin\n\n"
              "<b>{adm_btn_events}</b> → pick an event:\n"
              "• {adm_btn_excel}: participant list\n"
              "• {adm_btn_attended}: who came\n"
              "• {adm_btn_noshow}: who didn't\n"
              "• {adm_btn_add}: if the event is today or over, marks them as attended at once, +{event_pts} points\n"
              "• {adm_btn_msg}: to everyone signed up, sent at once\n"
              "• {adm_btn_photos}: to the website gallery\n\n"
              "<b>{adm_btn_find}</b>: find a person, give a role, make them admin\n"
              "<b>{adm_btn_report}</b>: Excel by period and region\n"
              "<b>{adm_btn_users_xlsx}</b>: all users\n"
              "<b>{adm_btn_shopw}</b>: which gifts people ask for most\n"
              "<b>{adm_btn_cmd}</b>: for example, «today tashkent excel»",
    },
    "mark": {
        "uz": "👑 <b>QRsiz belgilash</b>\n\n"
              "Odam QR-kodini ko'rsatishni unutgan bo'lsa:\n"
              "• <code>/belgila Ism</code> (telefon yoki @username ham bo'ladi) → odam → tadbir\n"
              "• yoki uning QR skrinshotini shu chatga yuboring, bot o'zi o'qiydi\n\n"
              "Uning hududidagi oxirgi 60 kunlik tadbirlar chiqadi. Tadbir o'tgan bo'lsa, sertifikat darhol ketadi.\n\n"
              "<b>Sertifikatni qayta yuborish:</b> <code>/sy Ism</code> → tadbir",
        "ru": "👑 <b>Отметить без QR</b>\n\n"
              "Если человек забыл показать QR-код:\n"
              "• <code>/belgila Имя</code> (можно телефон или @username) → человек → мероприятие\n"
              "• или пришлите в этот чат скриншот его QR, бот прочитает сам\n\n"
              "Показываются мероприятия его региона за последние 60 дней. Если мероприятие прошло, сертификат уходит сразу.\n\n"
              "<b>Отправить сертификат ещё раз:</b> <code>/sy Имя</code> → мероприятие",
        "en": "👑 <b>Mark without QR</b>\n\n"
              "If someone forgot to show their QR code:\n"
              "• <code>/belgila Name</code> (phone or @username also work) → person → event\n"
              "• or send a screenshot of their QR to this chat, the bot reads it\n\n"
              "You see events in their region from the last 60 days. If the event is over, the certificate goes out at once.\n\n"
              "<b>Send a certificate again:</b> <code>/sy Name</code> → event",
    },
    "send": {
        "uz": "📢 <b>Xabar yuborish</b>\n\n"
              "1. Xabarni shu chatga yozing (matn, rasm yoki video).\n"
              "2. Unga <b>javob (reply)</b> qilib buyruqni yuboring:\n\n"
              "<code>/send</code> hammaga\n"
              "<code>/regionsend samarkand</code> bitta hududga\n"
              "<code>/targetsend @nik1 @nik2</code> tanlangan odamlarga\n"
              "<code>/adminsend</code> faqat adminlarga\n\n"
              "⚠️ <b>Xabar darhol ketadi</b>, tasdiqlash so'ralmaydi va qaytarib bo'lmaydi. Avval <code>/targetsend @o'zingiz</code> bilan sinab ko'ring.\n\n"
              "<b>Reply kerak emas:</b>\n"
              "<code>/remindregion</code> hududi ko'rsatilmaganlarga eslatma, u ham darhol ketadi\n"
              "<code>/check @nik</code> kanalga obuna bo'lganmi\n\n"
              "Hudud kodlari: /admin → {adm_btn_bc}",
        "ru": "📢 <b>Рассылки</b>\n\n"
              "1. Напишите сообщение в этот чат (текст, фото или видео).\n"
              "2. <b>Ответьте на него (reply)</b> командой:\n\n"
              "<code>/send</code> всем\n"
              "<code>/regionsend samarkand</code> одному региону\n"
              "<code>/targetsend @ник1 @ник2</code> выбранным людям\n"
              "<code>/adminsend</code> только админам\n\n"
              "⚠️ <b>Сообщение уходит сразу</b>, без подтверждения, и вернуть его нельзя. Сначала проверьте на себе: <code>/targetsend @ваш_ник</code>.\n\n"
              "<b>Без reply:</b>\n"
              "<code>/remindregion</code> напомнить тем, у кого не указан регион, тоже уходит сразу\n"
              "<code>/check @ник</code> подписан ли человек на канал\n\n"
              "Коды регионов: /admin → {adm_btn_bc}",
        "en": "📢 <b>Broadcasts</b>\n\n"
              "1. Write the message in this chat (text, photo or video).\n"
              "2. <b>Reply to it</b> with a command:\n\n"
              "<code>/send</code> everyone\n"
              "<code>/regionsend samarkand</code> one region\n"
              "<code>/targetsend @nick1 @nick2</code> chosen people\n"
              "<code>/adminsend</code> admins only\n\n"
              "⚠️ <b>It goes out at once</b>, with no confirmation and no undo. Test on yourself first: <code>/targetsend @your_nick</code>.\n\n"
              "<b>No reply needed:</b>\n"
              "<code>/remindregion</code> remind people with no region set, also sent at once\n"
              "<code>/check @nick</code> is the person subscribed to the channel\n\n"
              "Region codes: /admin → {adm_btn_bc}",
    },
    "auto": {
        "uz": "⚙️ <b>Bot o'zi qiladi</b>\n\n"
              "• Tadbirdan bir kun oldin soat {remind_h}:00 da va 2 soat oldin yozilganlarga eslatma\n"
              "• Tadbirdan {impact_h} soat keyin hudud jamoasidan natijalarni so'raydi\n"
              "• Tadbirning ertasiga soat {cert_h}:00 da kelganlarga sertifikat\n"
              "• Dushanba {digest_h}:00 da har kimga hududining haftalik tadbirlari\n"
              "• Soat {bday_h}:00 da tug'ilgan kun tabrigi va +{bday_pts} ball\n"
              "• @yashilqollarchat guruhida loyiha haqidagi savollarga javob\n"
              "• Kanalga obuna bo'lmaganlardan avval obunani so'raydi\n\n"
              "/ai: bot yordamchisi ishlayaptimi",
        "ru": "⚙️ <b>Бот делает сам</b>\n\n"
              "• Напоминает записанным: накануне в {remind_h}:00 и за 2 часа до начала\n"
              "• Через {impact_h} ч после начала просит у команды региона итоги\n"
              "• На следующий день в {cert_h}:00 шлёт сертификаты тем, кто пришёл\n"
              "• По понедельникам в {digest_h}:00 шлёт каждому мероприятия его региона на неделю\n"
              "• В {bday_h}:00 поздравляет именинников и даёт +{bday_pts} баллов\n"
              "• Отвечает на вопросы о проекте в группе @yashilqollarchat\n"
              "• Кто не подписан на канал, того сначала просит подписаться\n\n"
              "/ai: работает ли помощник бота",
        "en": "⚙️ <b>The bot does this itself</b>\n\n"
              "• Reminds people who signed up: the day before at {remind_h}:00 and 2 hours before the start\n"
              "• {impact_h} h after the start, asks the regional team for results\n"
              "• The next day at {cert_h}:00, sends certificates to those who came\n"
              "• Mondays at {digest_h}:00, sends everyone their region's events for the week\n"
              "• At {bday_h}:00, greets birthday people and gives +{bday_pts} points\n"
              "• Answers questions about the project in @yashilqollarchat\n"
              "• Asks anyone not subscribed to the channel to subscribe first\n\n"
              "/ai: is the bot's assistant working",
    },
    "team": {
        "uz": "👥 <b>Saytdagi «Jamoa» bo'limi</b>\n\n"
              "<b>Guruhni ulash.</b> Botni jamoa guruhiga qo'shib, admin qiling. Bot sizdan bo'limni so'raydi: "
              "{team_brand_face}, {team_coordinator}, {team_mobilograph} yoki «{team_mixed_btn}».\n"
              "Oxirgisini tanlasangiz, bot har bir odam haqida alohida so'raydi.\n\n"
              "/jamoa: ulangan guruhlar, yangilash, rasmlarni ko'rib chiqish\n"
              "<code>/jamoa @nik</code>: bitta odamni ko'rsatish, yashirish yoki bo'limini o'zgartirish\n"
              "/rasm_sorash: saytda yo'q jamoa a'zolaridan surat so'rash. Avval ro'yxat va matnni ko'rasiz, faqat tugmani bossangiz ketadi\n\n"
              "Yangi surat saytga faqat siz «{team_show}» ni bossangiz chiqadi.\n\n"
              "Bot faqat o'zida ro'yxatdan o'tganlarni ko'radi. Kimdir guruhga kirsa yoki chiqsa, sayt o'zi yangilanadi.",
        "ru": "👥 <b>Раздел «Команда» на сайте</b>\n\n"
              "<b>Подключить группу.</b> Добавьте бота в группу команды и сделайте админом. Бот спросит у вас раздел: "
              "{team_brand_face}, {team_coordinator}, {team_mobilograph} или «{team_mixed_btn}».\n"
              "Если выбрать последнее, бот спросит про каждого человека отдельно.\n\n"
              "/jamoa: подключённые группы, обновить, проверить фото\n"
              "<code>/jamoa @ник</code>: показать человека, скрыть или сменить ему раздел\n"
              "/rasm_sorash: попросить фото у тех из команды, кого нет на сайте. Сначала увидите список и текст, уйдёт только после вашей кнопки\n\n"
              "Новое фото выходит на сайт, только когда вы нажмёте «{team_show}».\n\n"
              "Бот видит только тех, кто в нём зарегистрирован. Когда кто-то входит в группу или выходит, сайт обновляется сам.",
        "en": "👥 <b>The Team section on the website</b>\n\n"
              "<b>Connect a group.</b> Add the bot to the team's group and make it an admin. It asks you for the section: "
              "{team_brand_face}, {team_coordinator}, {team_mobilograph} or “{team_mixed_btn}”.\n"
              "If you choose the last one, the bot asks about each person separately.\n\n"
              "/jamoa: connected groups, refresh, review photos\n"
              "<code>/jamoa @nick</code>: show a person, hide them or change their section\n"
              "/rasm_sorash: ask team members who are not on the site for a photo. You first see the list and the text; it goes out only after you tap the button\n\n"
              "A new photo goes on the site only when you tap «{team_show}».\n\n"
              "The bot only sees people registered in it. When someone joins or leaves the group, the site updates itself.",
    },
    "bday": {
        "uz": "🎂 <b>Tug'ilgan kunlar</b>\n\n"
              "Har kuni soat {bday_h}:00 da bot tug'ilgan kun egalarini tabriklaydi, +{bday_pts} ball beradi va sizga ularning ro'yxatini yuboradi.\n\n"
              "/tugilgan_kun: sanasi yo'qlardan tug'ilgan kunini so'rash. Avval xabar namunasi va odamlar sonini ko'rasiz, "
              "faqat tugmani bossangiz ketadi. Javob bermaganlardan 3 kundan keyin va yana 7 kundan keyin qayta so'raydi.\n\n"
              "<code>/kuzat @nik</code>: shu odam sanasini yozsa, sizga xabar keladi. Yana yuborsangiz, kuzatish o'chadi.",
        "ru": "🎂 <b>Дни рождения</b>\n\n"
              "Каждый день в {bday_h}:00 бот поздравляет именинников, даёт им +{bday_pts} баллов и присылает вам их список.\n\n"
              "/tugilgan_kun: спросить дату рождения у тех, у кого её нет. Сначала увидите само сообщение и число людей, "
              "уйдёт только после вашей кнопки. Кто не ответил, тех бот спросит ещё через 3 дня и потом через 7.\n\n"
              "<code>/kuzat @ник</code>: сообщить вам, когда этот человек напишет дату. Та же команда ещё раз выключает слежение.",
        "en": "🎂 <b>Birthdays</b>\n\n"
              "Every day at {bday_h}:00 the bot greets birthday people, gives them +{bday_pts} points and sends you the list.\n\n"
              "/tugilgan_kun: ask people with no birth date for it. You first see the message and the number of people; "
              "it goes out only after you tap the button. Those who don't answer are asked again after 3 days and then after 7.\n\n"
              "<code>/kuzat @nick</code>: get told when that person writes their date. Send it again to stop.",
    },
    "year": {
        "uz": "🎁 <b>Yil yakuni</b>\n\n"
              "/yakun: o'zingizning kartochkangiz, boshqalarga ketmaydi\n\n"
              "/yakun_hammaga: yil davomida kamida bitta tadbirga kelganlarga yuborish. Bot nechta odamligini ko'rsatadi, "
              "tasdiqlasangiz ketadi. Kartochkani shu buyruq orqali olganlarga ikkinchi marta bormaydi.",
        "ru": "🎁 <b>Итоги года</b>\n\n"
              "/yakun: ваша собственная карточка, другим не уходит\n\n"
              "/yakun_hammaga: разослать карточки всем, кто был хотя бы на одном мероприятии за год. Бот покажет число людей "
              "и отправит после подтверждения. Кто уже получил карточку этой командой, второй раз её не получит.",
        "en": "🎁 <b>Year recap</b>\n\n"
              "/yakun: your own card, not sent to anyone else\n\n"
              "/yakun_hammaga: send cards to everyone who came to at least one event this year. The bot shows the number of people "
              "and sends after you confirm. Anyone who already got a card through this command won't get it twice.",
    },
}

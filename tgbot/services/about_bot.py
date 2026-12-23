"""
Что видно до нажатия «Старт» (описание) и в профиле бота (короткое описание), на языке Telegram человека.
Меняем тексты здесь: при запуске бот сам сверяет и обновляет. Картинку к описанию Telegram разрешает ставить только через @BotFather.
"""
import logging

log = logging.getLogger(__name__)

DESCRIPTION = {
    "uz": "Yashil Qo'llar: O'zbekiston yoshlari birga chiqindi yig'adi va daraxt ekadi.\n\nBu yerda ball yig'asiz va jamoa bilan bog'lanasiz.\n\nBarqaror kelajak sari kichik qadamlar 🌿",
    "ru": "Yashil Qo'llar: молодёжь Узбекистана вместе убирает мусор и сажает деревья.\n\nЗдесь вы получаете баллы и держите связь с командой.\n\nМаленькие шаги к устойчивому будущему 🌿",
    "en": "Yashil Qo'llar: young people in Uzbekistan picking up litter and planting trees together.\n\nHere you collect points and stay in touch with the team.\n\nSmall steps toward a sustainable future 🌿",
}
SHORT = {
    "uz": "Barqaror kelajak sari kichik qadamlar 🌿 yashilqollar.uz",
    "ru": "Маленькие шаги к устойчивому будущему 🌿 yashilqollar.uz",
    "en": "Small steps toward a sustainable future 🌿 yashilqollar.uz",
}


async def setup_descriptions(bot):
    try:
        for kind, field, texts in (("Description", "description", DESCRIPTION), ("ShortDescription", "short_description", SHORT)):
            for code, text in (("", texts["uz"]), ("ru", texts["ru"]), ("en", texts["en"])):      # пустой код — все остальные языки
                now = await bot.request(f"getMy{kind}", {"language_code": code})
                if now.get(field) != text:
                    await bot.request(f"setMy{kind}", {"language_code": code, field: text})
    except Exception as e:                       # оформление не должно мешать боту работать
        log.warning("bot description: %s", e)

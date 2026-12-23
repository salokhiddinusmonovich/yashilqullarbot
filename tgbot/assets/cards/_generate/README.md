# Фоны картинок бота

Собраны из настоящих компонентов сайта (`yashilqollarfronted`, ветка с новым дизайном), поэтому бот и сайт выглядят одинаково.
Слова и числа на картинки пишет `tgbot/services/cards.py`, здесь только фоны.

Пересобрать, если на сайте поменялся рисунок:

1. Скопировать `botart.html` в корень сайта, `botart.tsx` в `src/`, запустить `npx vite --port 5199`.
2. `node shoot.cjs /tmp/art` (нужен playwright): 8 сцен × 5 сезонов в png.
3. `python webp.py /tmp/art` сохранит их сюда в webp.
4. Увеличить `VERSION` в `cards.py`. Файлы `botart.*` из сайта убрать.

Шрифт Onest (лицензия OFL) собран из файлов сайта: `python fonts.py <сайт>/src/assets/fonts ../fonts`.

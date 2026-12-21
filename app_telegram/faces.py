"""
🙂 Годится ли фото для страницы «Команда»: видно лицо, оно не крошечное, не размыто и не в темноте.

Всё считается на сервере, фото никуда не отправляются. Детектор — каскады Хаара из пакета OpenCV
(opencv-python-headless): отдельные файлы моделей не нужны. Пакета нет → check() вернёт "no_cv", и фото
на сайт не попадёт, пока его не поставят (лучше никого не показать, чем показать плохое фото).

Это фильтр, а не судья: спорное фото основатель может одобрить или скрыть руками (tgbot/handlers/team_groups.py).
"""
import logging
from functools import lru_cache
from io import BytesIO

from PIL import Image, ImageOps

log = logging.getLogger(__name__)

SIDE = 640            # до такого размера уменьшаем перед проверкой
MIN_PX = 320          # меньшая сторона исходника
MIN_FACE = .15        # ширина лица от ширины кадра
MIN_SHARP = 45        # резкость лица (дисперсия лапласиана на 160×160)
MIN_LIGHT = 55        # средняя яркость лица, 0–255
ANGLES = (0, 15, -15, 30, -30)


@lru_cache(maxsize=1)
def _cascades():
    import cv2
    load = lambda n: cv2.CascadeClassifier(cv2.data.haarcascades + n)     # noqa: E731
    return load("haarcascade_frontalface_alt2.xml"), load("haarcascade_frontalface_default.xml"), load("haarcascade_eye_tree_eyeglasses.xml"), load("haarcascade_eye.xml")


def _find(gray):
    """Самое крупное лицо, подтверждённое глазами или обоими каскадами: (вырезка лица, ширина) или None."""
    import cv2
    alt, std, eye_g, eye = _cascades()
    h, w = gray.shape
    least = int(w * MIN_FACE * .6)
    for angle in ANGLES:
        img = gray
        if angle:
            img = cv2.warpAffine(gray, cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1), (w, h), borderMode=cv2.BORDER_REPLICATE)
        eq = cv2.equalizeHist(img)
        a = [tuple(map(int, b)) for b in alt.detectMultiScale(eq, 1.08, 4, minSize=(least, least))]
        b = [tuple(map(int, b)) for b in std.detectMultiScale(eq, 1.08, 6, minSize=(least, least))]
        good = []
        for box in a + b:
            x, y, bw, bh = box
            top = cv2.resize(img[y:y + int(bh * .6), x:x + bw], (240, 144))
            eyes = max(len(c.detectMultiScale(top, 1.05, 4, minSize=(26, 26))) for c in (eye_g, eye))
            both = any(abs(x + bw / 2 - (p + r / 2)) < bw * .25 and abs(y + bh / 2 - (q + s / 2)) < bh * .25
                       for p, q, r, s in (b if box in a else a))
            if eyes >= 2 or (eyes == 1 and both):
                good.append(box)
        if good:
            x, y, bw, bh = max(good, key=lambda g: g[2])
            return img[y:y + bh, x:x + bw], bw
    return None


def check(data: bytes) -> str:
    """"ok" или причина отказа: broken | small | no_face | far | dark | blurry | no_cv."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        log.warning("OpenCV не установлен: фото команды не проверяются (docker compose up -d --build web bot)")
        return "no_cv"
    try:
        with Image.open(BytesIO(data)) as im:
            im = ImageOps.exif_transpose(im).convert("L")
    except Exception:
        return "broken"
    if min(im.size) < MIN_PX:
        return "small"
    im.thumbnail((SIDE, SIDE))
    gray = np.array(im)
    found = _find(gray)
    if not found:
        return "no_face"
    face, width = found
    if width < gray.shape[1] * MIN_FACE:
        return "far"
    if face.mean() < MIN_LIGHT:
        return "dark"
    if cv2.Laplacian(cv2.resize(face, (160, 160)), cv2.CV_64F).var() < MIN_SHARP:
        return "blurry"
    return "ok"

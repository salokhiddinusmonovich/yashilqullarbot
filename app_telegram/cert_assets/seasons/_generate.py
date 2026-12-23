"""Фоны сезонных сертификатов: _generate/art.html → Chrome → <сезон>.png (3508×2480, A4 300 dpi).

  python _generate.py            → kuz.png, qish.png, bahor.png, yoz.png рядом с этим файлом

На фоне только постоянное: ладонь из точек, сезон, логотипы, подпись. Имя, мероприятие, дату, номер, QR
и оранжевую точку пишет app_telegram/certificates.py. Место ладони (PALM в scene.js) = PALM в certificates.py.
Нужен Chrome (переменная CHROME, по умолчанию google-chrome).
"""
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
for season in ("kuz", "qish", "bahor", "yoz"):
    subprocess.run([
        os.environ.get("CHROME", "google-chrome"), "--headless=new", "--no-sandbox", "--hide-scrollbars",
        "--allow-file-access-from-files", "--force-device-scale-factor=2", "--window-size=1754,1240",
        "--virtual-time-budget=5000", f"--screenshot={HERE / (season + '.png')}",
        f"{(HERE / '_generate' / 'art.html').as_uri()}?s={season}",
    ], check=True)

"""🚪 Выход с сайта: refresh-токен гасится, повторный выход и мусор — 400, а не 500."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DJANGO_SETTINGS_MODULE"] = "test_settings"
import django; django.setup()
from django.conf import settings; settings.ALLOWED_HOSTS = ["*"]
from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
from django.test import Client
from app_telegram.models import TGUser
from API.authentication import CustomRefreshToken

ok = 0
def check(c, m):
    global ok; assert c, m; ok += 1; print("  ✓", m)

web = Client(raise_request_exception=False)
def post(url, **body): return web.post(url, body, content_type="application/json").status_code

user = TGUser.objects.create(tg_id=1, fullname="Test")
token = str(CustomRefreshToken.for_user_obj(user))
check(post("/logout/", refresh=token) == 200, "выход — 200")
check(post("/logout/", refresh=token) == 400, "повторный выход тем же токеном — 400")
check(post("/logout/", refresh="мусор") == 400, "битый токен — 400")
check(post("/logout/") == 400, "без токена — 400")
print(f"OK: {ok} проверок")

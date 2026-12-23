from dj_ac.settings import *  # noqa
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": __import__("os").environ.get("TDB", ":memory:")}}
class _NoMig(dict):
    def __contains__(self, k): return True
    def __getitem__(self, k): return None
MIGRATION_MODULES = _NoMig()
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
STATICFILES_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"
PUBLIC_CACHE_SECONDS = 0      # тесты сразу видят свои правки; сам кэш проверяет test_public_cache.py

# Настоящий Telegram в тестах недоступен никогда: незаглушённый метод Bot падает сразу и одинаково, есть сеть или нет
from aiogram.bot.base import BaseBot
from aiogram.utils.exceptions import Unauthorized


async def _no_telegram(self, method, *a, **k):
    raise Unauthorized(f"тест обратился к настоящему Telegram: {method} — заглушите этот метод Bot")
BaseBot.request = _no_telegram

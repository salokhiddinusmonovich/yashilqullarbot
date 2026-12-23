"""Добавляет недостающие колонки (app_telegram/schema.py). Запускается сама при старте web и bot."""
from django.core.management.base import BaseCommand

from app_telegram.schema import ensure_columns


class Command(BaseCommand):
    help = "Добавить в базу недостающие колонки (безопасно запускать повторно)"
    requires_system_checks = []

    def handle(self, *args, **options):
        added = ensure_columns()
        self.stdout.write("ensure_schema: " + (", ".join(added) if added else "всё на месте"))

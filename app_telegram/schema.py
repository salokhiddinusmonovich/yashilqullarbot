"""
Колонки, которые код добавляет в базу сам при старте контейнера (python manage.py ensure_schema).

Зачем: migrate на сервере автоматически не запускается (история миграций отстаёт от базы, см. docker-compose.yml),
а автодеплой выкатывает код без команд руками. Без колонки падал бы любой запрос к пользователям.
Только добавление пустой (NULL) колонки: данные не трогаются, прежняя версия кода с ней тоже работает — откат безопасен.
"""
from django.db import connection as default_connection

COLUMNS = [
    ("app_telegram_tguser", "birth_date", "date"),
    ("app_telegram_tguser", "district", "varchar(100)"),
    ("app_telegram_tguser", "occupation", "varchar(20)"),
]


def ensure_columns(connection=None) -> list[str]:
    """Повторный запуск и одновременный старт web + bot безопасны. Возвращает, что добавлено."""
    connection = connection or default_connection
    added = []
    with connection.cursor() as cur:
        for table, column, sql_type in COLUMNS:
            if column in {c.name for c in connection.introspection.get_table_description(cur, table)}:
                continue
            guard = "IF NOT EXISTS " if connection.vendor == "postgresql" else ""
            cur.execute(f'ALTER TABLE "{table}" ADD COLUMN {guard}"{column}" {sql_type} NULL')
            added.append(f"{table}.{column}")
    return added

from django.db import migrations, models


def add_column(apps, schema_editor):
    # На сервере колонку уже добавила команда ensure_schema — тогда здесь ничего не делаем
    from app_telegram.schema import ensure_columns
    ensure_columns(schema_editor.connection)


class Migration(migrations.Migration):

    dependencies = [
        ('app_telegram', '0044_sync_labels_and_indexes'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[migrations.RunPython(add_column, migrations.RunPython.noop)],
            state_operations=[
                migrations.AddField(
                    model_name='tguser',
                    name='birth_date',
                    field=models.DateField(blank=True, null=True, verbose_name='Дата рождения'),
                ),
            ],
        ),
    ]

from django.db import migrations, models


def add_columns(apps, schema_editor):
    # На сервере колонки уже добавила команда ensure_schema — тогда здесь ничего не делаем
    from app_telegram.schema import ensure_columns
    ensure_columns(schema_editor.connection)


class Migration(migrations.Migration):

    dependencies = [
        ('app_telegram', '0044_sync_labels_and_indexes'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[migrations.RunPython(add_columns, migrations.RunPython.noop)],
            state_operations=[
                migrations.AddField('tguser', 'birth_date', models.DateField(blank=True, null=True, verbose_name='Дата рождения')),
                migrations.AddField('tguser', 'district', models.CharField(blank=True, max_length=100, null=True, verbose_name='Район или город')),
                migrations.AddField('tguser', 'occupation', models.CharField(blank=True, choices=[('school', 'Школьник'), ('college', 'Колледж или лицей'), ('university', 'Студент'), ('work', 'Работаю'), ('other', 'Другое')], max_length=20, null=True, verbose_name='Занятие')),
            ],
        ),
    ]

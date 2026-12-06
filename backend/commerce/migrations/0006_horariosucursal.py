import re
import unicodedata
from datetime import time

import django.db.models.deletion
from django.db import migrations, models


WEEKDAYS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
DAY = "|".join(WEEKDAYS)
WEEKLY_RANGE = re.compile(
    rf"(?P<first>{DAY})(?:\s+a\s+(?P<last>{DAY}))?\s*[·,]?\s*"
    r"(?P<opening>[0-2]?\d:[0-5]\d)\s*[-–—]\s*(?P<closing>[0-2]?\d:[0-5]\d)"
)


def split_weekly_hours(apps, schema_editor):
    Branch = apps.get_model("commerce", "Sucursal")
    Hours = apps.get_model("commerce", "HorarioSucursal")
    db = schema_editor.connection.alias

    for branch in Branch.objects.using(db).exclude(horario="").iterator():
        text = unicodedata.normalize("NFKD", branch.horario.strip().lower())
        text = "".join(char for char in text if not unicodedata.combining(char))
        match = WEEKLY_RANGE.fullmatch(text)
        if not match:
            continue
        first = WEEKDAYS.index(match["first"])
        last = WEEKDAYS.index(match["last"] or match["first"])
        try:
            opening, closing = (
                time(*map(int, raw.split(":"))) for raw in (match["opening"], match["closing"])
            )
        except ValueError:
            continue
        if first <= last and opening < closing:
            Hours.objects.using(db).bulk_create([
                Hours(sucursal_id=branch.pk, dia=day, apertura=opening, cierre=closing)
                for day in range(first, last + 1)
            ])


class Migration(migrations.Migration):

    dependencies = [
        ('commerce', '0005_promociones'),
    ]

    operations = [
        migrations.CreateModel(
            name='HorarioSucursal',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('dia', models.PositiveSmallIntegerField(choices=[(0, 'Lunes'), (1, 'Martes'), (2, 'Miércoles'), (3, 'Jueves'), (4, 'Viernes'), (5, 'Sábado'), (6, 'Domingo')])),
                ('apertura', models.TimeField()),
                ('cierre', models.TimeField()),
                ('sucursal', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='horarios', to='commerce.sucursal')),
            ],
            options={
                'verbose_name_plural': 'horarios de sucursal',
                'ordering': ('dia',),
                'constraints': [models.UniqueConstraint(fields=('sucursal', 'dia'), name='commerce_horario_un_dia'), models.CheckConstraint(condition=models.Q(('dia__lte', 6)), name='commerce_horario_dia_valido'), models.CheckConstraint(condition=models.Q(('apertura__lt', models.F('cierre'))), name='commerce_horario_orden')],
            },
        ),
        migrations.RunPython(split_weekly_hours, migrations.RunPython.noop),
    ]

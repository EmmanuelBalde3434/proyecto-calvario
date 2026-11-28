from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0021_checklistpreoperativo_bitacora'),
    ]

    operations = [
        migrations.AddField(
            model_name='operador',
            name='telefono',
            field=models.CharField(blank=True, max_length=20, verbose_name='Teléfono'),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='error_envio',
            field=models.TextField(blank=True),
        ),
    ]

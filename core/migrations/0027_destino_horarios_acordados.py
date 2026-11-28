from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0026_operador_accidente_seguridad_vial'),
    ]

    operations = [
        migrations.AddField(
            model_name='destino',
            name='horario_salida_convoy',
            field=models.TimeField(blank=True, null=True, verbose_name='Horario de salida convoy'),
        ),
        migrations.AddField(
            model_name='destino',
            name='horario_llegada_acordada',
            field=models.TimeField(blank=True, null=True, verbose_name='Horario de llegada acordada'),
        ),
        migrations.AddField(
            model_name='destino',
            name='tiempo_descarga_acordada',
            field=models.DurationField(blank=True, null=True, verbose_name='Tiempo de descarga acordada'),
        ),
    ]

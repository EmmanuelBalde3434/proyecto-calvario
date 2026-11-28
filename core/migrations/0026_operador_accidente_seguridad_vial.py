from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0025_operador_datos_portal'),
    ]

    operations = [
        migrations.AddField(
            model_name='operador',
            name='costo_accidente',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                max_digits=12,
                null=True,
                verbose_name='Costo del accidente',
            ),
        ),
        migrations.AddField(
            model_name='operador',
            name='fecha_bloqueo_seguridad_vial',
            field=models.DateTimeField(
                blank=True,
                null=True,
                verbose_name='Fecha bloqueo por seguridad vial',
            ),
        ),
        migrations.AddField(
            model_name='operador',
            name='observaciones_accidente',
            field=models.TextField(blank=True, verbose_name='Observaciones accidente'),
        ),
        migrations.AddField(
            model_name='operador',
            name='pendiente_subir_seguridad_vial',
            field=models.BooleanField(default=False, verbose_name='Pendiente por subir a seguridad vial'),
        ),
        migrations.AddField(
            model_name='operador',
            name='tipo_accidente',
            field=models.CharField(blank=True, max_length=120, verbose_name='Tipo de accidente'),
        ),
        migrations.AddField(
            model_name='operador',
            name='tuvo_accidente',
            field=models.BooleanField(default=False, verbose_name='Tuvo accidente'),
        ),
    ]

# Generated manually on 2026-07-11

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0052_ubicacionoperador'),
    ]

    operations = [
        migrations.AddField(
            model_name='rendimientodiesel',
            name='tolerancia_litros',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=10, verbose_name='Tolerancia litros'),
        ),
        migrations.AddField(
            model_name='rendimientodiesel',
            name='tolerancia_porcentaje',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=5, verbose_name='Tolerancia %'),
        ),
        migrations.AddField(
            model_name='rendimientodiesel',
            name='precio_combustible_litro',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=10, verbose_name='Precio combustible por litro'),
        ),
        migrations.AddField(
            model_name='rendimientodiesel',
            name='descuento_nomina',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Descuento combustible'),
        ),
        migrations.AddField(
            model_name='rendimientodiesel',
            name='premio_nomina',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Bono rendimiento'),
        ),
    ]

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0035_nominaoperador_formato_excel'),
    ]

    operations = [
        migrations.AddField(
            model_name='operador',
            name='pago_dia_nomina',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=10, verbose_name='Pago diario nomina'),
        ),
    ]

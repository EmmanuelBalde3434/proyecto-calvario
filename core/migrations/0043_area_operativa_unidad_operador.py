from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0042_recolecta_operador_vigilancia'),
    ]

    operations = [
        migrations.AddField(
            model_name='operador',
            name='area_operativa',
            field=models.CharField(
                choices=[
                    ('Reparto', 'Reparto'),
                    ('Recolecta', 'Recolecta'),
                    ('Compartida', 'Compartida / autorizado para ambos'),
                ],
                default='Reparto',
                max_length=20,
                verbose_name='Area operativa',
            ),
        ),
        migrations.AddField(
            model_name='unidad',
            name='area_operativa',
            field=models.CharField(
                choices=[
                    ('Reparto', 'Reparto'),
                    ('Recolecta', 'Recolecta'),
                    ('Compartida', 'Compartida / autorizada para ambos'),
                ],
                default='Reparto',
                max_length=20,
                verbose_name='Area operativa',
            ),
        ),
    ]

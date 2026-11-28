from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0031_cargadiesel_tablones_devolucion_carpeta'),
    ]

    operations = [
        migrations.AlterField(
            model_name='cargadiesel',
            name='estado_documentos_operador',
            field=models.CharField(
                choices=[
                    ('Pendiente', 'Pendiente'),
                    ('Aceptado', 'Aceptado por operador'),
                    ('Devuelto', 'Devuelto a Estacion Diesel'),
                    ('Rechazado', 'No entregados / no firmo'),
                ],
                default='Pendiente',
                max_length=20,
                verbose_name='Respuesta operador documentos',
            ),
        ),
    ]

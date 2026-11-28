from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0030_cargadiesel_documentos_operador'),
    ]

    operations = [
        migrations.AddField(
            model_name='cargadiesel',
            name='tablones_faltantes',
            field=models.BooleanField(default=False, verbose_name='Tablones faltantes'),
        ),
        migrations.AddField(
            model_name='cargadiesel',
            name='cantidad_tablones_faltantes',
            field=models.PositiveIntegerField(blank=True, null=True, verbose_name='Cantidad tablones faltantes'),
        ),
        migrations.AddField(
            model_name='cargadiesel',
            name='trae_producto_devolucion',
            field=models.BooleanField(default=False, verbose_name='Trae producto de devolucion'),
        ),
        migrations.AddField(
            model_name='cargadiesel',
            name='descripcion_producto_devolucion',
            field=models.TextField(blank=True, verbose_name='Producto de devolucion / regreso'),
        ),
        migrations.AddField(
            model_name='cargadiesel',
            name='carpeta_documentos',
            field=models.CharField(blank=True, max_length=180, verbose_name='Carpeta / sobre entregado'),
        ),
    ]

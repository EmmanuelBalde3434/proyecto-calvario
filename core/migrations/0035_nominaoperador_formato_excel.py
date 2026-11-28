from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0034_nominaoperador'),
    ]

    operations = [
        migrations.AddField(
            model_name='nominaoperador',
            name='numero_empleado',
            field=models.CharField(blank=True, max_length=30, verbose_name='Numero empleado'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='viaje_1',
            field=models.CharField(blank=True, max_length=30, verbose_name='Viaje 1'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='viaje_2',
            field=models.CharField(blank=True, max_length=30, verbose_name='Viaje 2'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='viaje_3',
            field=models.CharField(blank=True, max_length=30, verbose_name='Viaje 3'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='viaje_4',
            field=models.CharField(blank=True, max_length=30, verbose_name='Viaje 4'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='viaje_5',
            field=models.CharField(blank=True, max_length=30, verbose_name='Viaje 5'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='viaje_6',
            field=models.CharField(blank=True, max_length=30, verbose_name='Viaje 6'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='viaje_7',
            field=models.CharField(blank=True, max_length=30, verbose_name='Viaje 7'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='viaje_8',
            field=models.CharField(blank=True, max_length=30, verbose_name='Viaje 8'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='viaje_9',
            field=models.CharField(blank=True, max_length=30, verbose_name='Viaje 9'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='viaje_10',
            field=models.CharField(blank=True, max_length=30, verbose_name='Viaje 10'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='cono',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Cono'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='premio',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Premio'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='estancia',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Estancia'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='recoleccion',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Recoleccion'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='diesel_casetas',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Diesel - Casetas'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='asistencia_martes_1',
            field=models.CharField(blank=True, max_length=5, verbose_name='Martes 1'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='asistencia_miercoles_1',
            field=models.CharField(blank=True, max_length=5, verbose_name='Miercoles 1'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='asistencia_jueves',
            field=models.CharField(blank=True, max_length=5, verbose_name='Jueves'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='asistencia_viernes',
            field=models.CharField(blank=True, max_length=5, verbose_name='Viernes'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='asistencia_sabado',
            field=models.CharField(blank=True, max_length=5, verbose_name='Sabado'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='asistencia_domingo',
            field=models.CharField(blank=True, max_length=5, verbose_name='Domingo'),
        ),
        migrations.AddField(
            model_name='nominaoperador',
            name='asistencia_lunes',
            field=models.CharField(blank=True, max_length=5, verbose_name='Lunes'),
        ),
    ]

import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0043_area_operativa_unidad_operador'),
    ]

    operations = [
        migrations.AlterField(
            model_name='remolque',
            name='tipo_caja',
            field=models.CharField(
                blank=True,
                choices=[
                    ('Thermo', 'Thermo'),
                    ('Caja seca', 'Caja seca'),
                    ('Plataforma', 'Plataforma'),
                    ('Tolva', 'Tolva'),
                ],
                max_length=20,
                verbose_name='Tipo de caja',
            ),
        ),
        migrations.AlterField(
            model_name='operador',
            name='area_operativa',
            field=models.CharField(
                choices=[
                    ('Reparto', 'Reparto'),
                    ('Recolecta', 'Recolecta'),
                    ('Tolvas', 'Tolvas'),
                    ('Compartida', 'Compartida / autorizado para ambos'),
                ],
                default='Reparto',
                max_length=20,
                verbose_name='Area operativa',
            ),
        ),
        migrations.AlterField(
            model_name='unidad',
            name='area_operativa',
            field=models.CharField(
                choices=[
                    ('Reparto', 'Reparto'),
                    ('Recolecta', 'Recolecta'),
                    ('Tolvas', 'Tolvas'),
                    ('Compartida', 'Compartida / autorizada para ambos'),
                ],
                default='Reparto',
                max_length=20,
                verbose_name='Area operativa',
            ),
        ),
        migrations.CreateModel(
            name='ProgramacionHuamantla',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fecha_programacion', models.DateTimeField(default=django.utils.timezone.now)),
                ('tipo_operacion', models.CharField(choices=[('Salida', 'Salida'), ('Retorno', 'Retorno'), ('Intercambio', 'Intercambio')], default='Salida', max_length=20)),
                ('tipo_viaje', models.CharField(choices=[('Sencillo', 'Sencillo'), ('Full', 'Full')], default='Sencillo', max_length=20)),
                ('carga_salida', models.CharField(blank=True, choices=[('Alimento', 'Alimento'), ('Empaque', 'Empaque'), ('Vacío', 'Vacío'), ('Otro', 'Otro')], max_length=30)),
                ('carga_retorno', models.CharField(blank=True, choices=[('Huevo', 'Huevo'), ('Vacío', 'Vacío'), ('Otro', 'Otro')], max_length=30)),
                ('descripcion_carga', models.TextField(blank=True)),
                ('estado_operativo', models.CharField(choices=[('Programado', 'Programado'), ('En proceso', 'En proceso'), ('Cerrado', 'Cerrado'), ('Cancelado', 'Cancelado')], default='Programado', max_length=20)),
                ('observaciones', models.TextField(blank=True)),
                ('destino', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='core.destino')),
                ('dolly', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='core.dolly')),
                ('operador', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='core.operador')),
                ('remolque_1', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='huamantla_como_remolque_1', to='core.remolque')),
                ('remolque_2', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='huamantla_como_remolque_2', to='core.remolque')),
                ('unidad', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='core.unidad')),
            ],
            options={
                'verbose_name': 'Programación Huamantla',
                'verbose_name_plural': 'Programación Huamantla',
                'ordering': ['-fecha_programacion'],
            },
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='programacion_huamantla',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='aviso_operador', to='core.programacionhuamantla'),
        ),
        migrations.AddField(
            model_name='checklistpreoperativo',
            name='programacion_huamantla',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='checklist_preoperativo', to='core.programacionhuamantla'),
        ),
        migrations.AddField(
            model_name='registrovigilancia',
            name='programacion_huamantla',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='registro_vigilancia', to='core.programacionhuamantla'),
        ),
    ]

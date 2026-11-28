from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0028_pronosticounidad_checklist_kilometraje'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='unidad',
            name='kilometraje_actual',
            field=models.PositiveIntegerField(blank=True, null=True, verbose_name='Kilometraje actual'),
        ),
        migrations.CreateModel(
            name='CargaDiesel',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fecha_hora', models.DateTimeField(default=django.utils.timezone.now)),
                ('tipo_movimiento', models.CharField(choices=[('Salida de viaje', 'Salida de viaje'), ('Llegada de viaje', 'Llegada de viaje')], max_length=30, verbose_name='Movimiento')),
                ('area', models.CharField(choices=[('Recolecta', 'Recolecta'), ('Patios', 'Patios'), ('Reparto', 'Reparto'), ('Huamantla', 'Huamantla'), ('Arandanos', 'Arandanos'), ('Nuevos proyectos', 'Nuevos proyectos'), ('Supervisiones', 'Supervisiones'), ('Otra', 'Otra')], max_length=30, verbose_name='Area')),
                ('otra_area', models.CharField(blank=True, max_length=120, verbose_name='Otra area')),
                ('litros_a_cargar', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, verbose_name='Litros a cargar')),
                ('litros_cargados', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, verbose_name='Litros cargados')),
                ('km_anterior', models.PositiveIntegerField(blank=True, null=True, verbose_name='KM anterior')),
                ('km_actual', models.PositiveIntegerField(verbose_name='KM actual')),
                ('llanta_auxiliar', models.BooleanField(default=False, verbose_name='Trae llanta auxiliar')),
                ('tiene_golpes', models.BooleanField(default=False, verbose_name='Tiene golpes')),
                ('golpes_unidad', models.BooleanField(default=False, verbose_name='Golpes en unidad')),
                ('golpes_remolque', models.BooleanField(default=False, verbose_name='Golpes en remolque')),
                ('descripcion_golpes', models.TextField(blank=True, verbose_name='Descripcion de golpes')),
                ('documentos_entregados', models.BooleanField(default=False, verbose_name='Documentos entregados al operador')),
                ('firma_recibido_operador', models.CharField(blank=True, max_length=180, verbose_name='Firma recibido operador')),
                ('observaciones', models.TextField(blank=True)),
                ('destino', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='cargas_diesel', to='core.destino')),
                ('operador', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='cargas_diesel', to='core.operador')),
                ('programacion_unidad', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='cargas_diesel', to='core.programacionunidad')),
                ('unidad', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='cargas_diesel', to='core.unidad')),
                ('usuario_registro', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='cargas_diesel_registradas', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Estacion Diesel',
                'verbose_name_plural': 'Estacion Diesel',
                'ordering': ['-fecha_hora'],
            },
        ),
    ]

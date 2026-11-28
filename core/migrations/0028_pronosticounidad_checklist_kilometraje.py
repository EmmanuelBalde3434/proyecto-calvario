from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0027_destino_horarios_acordados'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='checklistpreoperativo',
            name='kilometraje_unidad',
            field=models.PositiveIntegerField(blank=True, null=True, verbose_name='Kilometraje de la unidad'),
        ),
        migrations.CreateModel(
            name='PronosticoUnidad',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tipo_alerta', models.CharField(choices=[('Mantenimiento A', 'Mantenimiento A'), ('Mantenimiento B', 'Mantenimiento B'), ('Mantenimiento C', 'Mantenimiento C'), ('Mantenimiento D', 'Mantenimiento D'), ('Mantenimiento E', 'Mantenimiento E'), ('Mantenimiento F', 'Mantenimiento F'), ('Mantenimiento G', 'Mantenimiento G'), ('Verificacion', 'Verificacion'), ('Detalle checklist', 'Detalle checklist'), ('Otro', 'Otro')], max_length=40, verbose_name='Tipo de alerta')),
                ('mensaje', models.TextField(verbose_name='Mensaje / alarma')),
                ('fecha_limite', models.DateField(blank=True, null=True, verbose_name='Fecha limite')),
                ('km_reportado', models.PositiveIntegerField(blank=True, null=True, verbose_name='Kilometraje reportado')),
                ('activo', models.BooleanField(default=True)),
                ('atendido', models.BooleanField(default=False)),
                ('fecha_atendido', models.DateTimeField(blank=True, null=True)),
                ('observaciones', models.TextField(blank=True)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('fecha_actualizacion', models.DateTimeField(auto_now=True)),
                ('checklist_origen', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='pronosticos_generados', to='core.checklistpreoperativo')),
                ('operador_notificado', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='pronosticos_unidad_notificados', to='core.operador')),
                ('unidad', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='pronosticos', to='core.unidad')),
                ('usuario_atendio', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='pronosticos_unidad_atendidos', to=settings.AUTH_USER_MODEL)),
                ('usuario_creo', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='pronosticos_unidad_creados', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Pronostico',
                'verbose_name_plural': 'Pronosticos',
                'ordering': ['-activo', '-fecha_creacion'],
            },
        ),
    ]

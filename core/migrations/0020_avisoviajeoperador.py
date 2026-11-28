from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('core', '0019_operador_usuario'),
    ]

    operations = [
        migrations.CreateModel(
            name='AvisoViajeOperador',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo_verificacion', models.CharField(blank=True, max_length=12)),
                ('fecha_generacion_codigo', models.DateTimeField(blank=True, null=True)),
                ('codigo_usado', models.BooleanField(default=False)),
                ('fecha_validacion_codigo', models.DateTimeField(blank=True, null=True)),
                ('estado_aviso', models.CharField(choices=[('Pendiente', 'Pendiente'), ('Enviado', 'Enviado'), ('Aceptado', 'Aceptado'), ('Rechazado', 'Rechazado'), ('Reasignado', 'Reasignado'), ('Cancelado', 'Cancelado')], default='Pendiente', max_length=20)),
                ('mensaje_generado', models.TextField(blank=True)),
                ('telefono_destino', models.CharField(blank=True, max_length=20)),
                ('fecha_envio', models.DateTimeField(blank=True, null=True)),
                ('fecha_respuesta', models.DateTimeField(blank=True, null=True)),
                ('fecha_aceptacion', models.DateTimeField(blank=True, null=True)),
                ('fecha_rechazo', models.DateTimeField(blank=True, null=True)),
                ('motivo_rechazo', models.TextField(blank=True)),
                ('latitud_respuesta', models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True)),
                ('longitud_respuesta', models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True)),
                ('observaciones', models.TextField(blank=True)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('fecha_actualizacion', models.DateTimeField(auto_now=True)),
                ('creado_por', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='avisos_operador_creados', to=settings.AUTH_USER_MODEL)),
                ('operador', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='avisos_viaje', to='core.operador')),
                ('programacion_unidad', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='aviso_operador', to='core.programacionunidad')),
            ],
            options={
                'verbose_name': 'Aviso de viaje al operador',
                'verbose_name_plural': 'Avisos de viaje al operador',
                'ordering': ['-fecha_creacion'],
            },
        ),
    ]

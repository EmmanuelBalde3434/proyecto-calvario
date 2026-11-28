from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0046_registroasistenciaoperador'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='PropuestaModuloIA',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('solicitud_original', models.TextField(verbose_name='Solicitud original')),
                ('nombre_modulo', models.CharField(max_length=150, verbose_name='Nombre del modulo')),
                ('descripcion', models.TextField(blank=True)),
                ('objetivo', models.TextField(blank=True)),
                ('usuarios_destino', models.TextField(blank=True, verbose_name='Usuarios que lo usaran')),
                ('campos_requeridos', models.TextField(blank=True)),
                ('campos_opcionales', models.TextField(blank=True)),
                ('pestanas', models.TextField(blank=True, verbose_name='Pestanas')),
                ('acciones', models.TextField(blank=True)),
                ('permisos', models.TextField(blank=True)),
                ('conexiones', models.TextField(blank=True)),
                ('reportes', models.TextField(blank=True)),
                ('reglas_validacion', models.TextField(blank=True)),
                ('semaforos', models.TextField(blank=True)),
                ('exportacion_excel', models.BooleanField(default=True)),
                ('requiere_archivos', models.BooleanField(default=False)),
                ('requiere_migracion', models.BooleanField(default=True)),
                ('archivos_estimados', models.TextField(blank=True)),
                ('riesgos', models.TextField(blank=True)),
                ('vista_previa', models.TextField(blank=True)),
                ('estado', models.CharField(choices=[('Propuesta', 'Propuesta'), ('Aprobada', 'Aprobada'), ('Rechazada', 'Rechazada'), ('Ejecutada', 'Ejecutada')], default='Propuesta', max_length=20)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('fecha_decision', models.DateTimeField(blank=True, null=True)),
                ('bitacora', models.TextField(blank=True)),
                ('consulta', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='propuestas_modulos', to='core.consultaadminia')),
                ('usuario_aprobo', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='propuestas_modulos_aprobadas', to=settings.AUTH_USER_MODEL)),
                ('usuario_solicito', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='propuestas_modulos_solicitadas', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Propuesta IA de modulo',
                'verbose_name_plural': 'Propuestas IA de modulos',
                'ordering': ['-fecha_creacion'],
            },
        ),
    ]

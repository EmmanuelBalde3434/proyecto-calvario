from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0047_propuestamoduloia'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Empresa',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=150, unique=True)),
                ('nombre_comercial', models.CharField(blank=True, max_length=150)),
                ('rfc', models.CharField(blank=True, max_length=20)),
                ('activa', models.BooleanField(default=True)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('administrador_maestro', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='empresas_administradas_maestro', to=settings.AUTH_USER_MODEL)),
                ('usuarios', models.ManyToManyField(blank=True, related_name='empresas_erp', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Empresa',
                'verbose_name_plural': 'Empresas',
                'ordering': ['nombre'],
            },
        ),
        migrations.CreateModel(
            name='ConfiguracionPortalOperador',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('activo', models.BooleanField(default=True)),
                ('aceptar_viaje', models.BooleanField(default=True)),
                ('validar_codigo', models.BooleanField(default=True)),
                ('checklist_preoperativo', models.BooleanField(default=True)),
                ('bitacora_viaje', models.BooleanField(default=True)),
                ('gastos_viaje', models.BooleanField(default=True)),
                ('evidencias_fotos', models.BooleanField(default=True)),
                ('documentos', models.BooleanField(default=True)),
                ('confirmar_salida', models.BooleanField(default=True)),
                ('confirmar_llegada_cliente', models.BooleanField(default=True)),
                ('confirmar_regreso', models.BooleanField(default=True)),
                ('permitir_rechazo_viaje', models.BooleanField(default=True)),
                ('requiere_foto_unidad', models.BooleanField(default=False)),
                ('requiere_foto_remolque', models.BooleanField(default=False)),
                ('requiere_foto_dolly', models.BooleanField(default=False)),
                ('requiere_evidencia_entrega', models.BooleanField(default=False)),
                ('checklist_config', models.JSONField(blank=True, default=dict)),
                ('evidencias_config', models.JSONField(blank=True, default=dict)),
                ('flujo_config', models.JSONField(blank=True, default=dict)),
                ('reglas_validacion', models.JSONField(blank=True, default=dict)),
                ('observaciones', models.TextField(blank=True)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('fecha_actualizacion', models.DateTimeField(auto_now=True)),
                ('actualizado_por', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='configuraciones_portal_operador_actualizadas', to=settings.AUTH_USER_MODEL)),
                ('empresa', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='configuracion_portal_operador', to='core.empresa')),
            ],
            options={
                'verbose_name': 'Configuracion Portal Operador',
                'verbose_name_plural': 'Configuraciones Portal Operador',
                'ordering': ['empresa__nombre'],
            },
        ),
    ]

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0032_cargadiesel_estado_documentos_devuelto'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='RegistroECM',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fecha', models.DateField(default=django.utils.timezone.localdate)),
                ('km_recorridos_lectura', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, verbose_name='Kms. recorridos lectura')),
                ('litros_consumidos_lectura', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, verbose_name='Litros consumidos lectura')),
                ('kms_acumulados_odometro', models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True, verbose_name='Kms acum. odometro')),
                ('max_rpm', models.PositiveIntegerField(blank=True, null=True, verbose_name='MAX RPM')),
                ('cantidad_frenadas', models.PositiveIntegerField(blank=True, null=True, verbose_name='Cantidad de frenadas')),
                ('velocidad_maxima', models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True, verbose_name='Velocidad maxima')),
                ('frenadas_panico', models.PositiveIntegerField(blank=True, null=True, verbose_name='Frenadas de panico')),
                ('tiempo_exceso_velocidad', models.DurationField(blank=True, null=True, verbose_name='Tiempo de exceso de velocidad')),
                ('porcentaje_tiempo_exceso_velocidad', models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True, verbose_name='% tiempo exc. vel.')),
                ('observaciones', models.TextField(blank=True)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('destino', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='registros_ecm', to='core.destino')),
                ('operador', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='registros_ecm', to='core.operador')),
                ('programacion_unidad', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='registros_ecm', to='core.programacionunidad')),
                ('unidad', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='registros_ecm', to='core.unidad')),
                ('usuario_registro', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='registros_ecm_creados', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'ECM',
                'verbose_name_plural': 'ECM',
                'ordering': ['-fecha', '-fecha_creacion'],
            },
        ),
        migrations.CreateModel(
            name='RendimientoDiesel',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('litros_foraneos', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, verbose_name='Litros foraneos')),
                ('ticket_foraneo', models.CharField(blank=True, max_length=120, verbose_name='Ticket foraneo')),
                ('kms_recorridos_fisico', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, verbose_name='Kms. recorridos fisico')),
                ('litros_consumidos_fisico', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, verbose_name='Litros consumidos fisico')),
                ('observaciones', models.TextField(blank=True)),
                ('fecha_actualizacion', models.DateTimeField(auto_now=True)),
                ('carga_diesel', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='rendimiento', to='core.cargadiesel')),
                ('registro_ecm', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='rendimientos', to='core.registroecm')),
                ('usuario_registro', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='rendimientos_diesel_creados', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Rendimiento',
                'verbose_name_plural': 'Rendimiento',
                'ordering': ['-carga_diesel__fecha_hora'],
            },
        ),
    ]

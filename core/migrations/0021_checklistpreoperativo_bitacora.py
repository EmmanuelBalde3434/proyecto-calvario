from django.conf import settings
from django.db import migrations, models
import django.core.validators
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('core', '0020_avisoviajeoperador'),
    ]

    operations = [
        migrations.CreateModel(
            name='ChecklistPreoperativo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('estado_checklist', models.CharField(choices=[('Pendiente', 'Pendiente'), ('Aprobado', 'Aprobado'), ('Con observaciones', 'Con observaciones'), ('Rechazado', 'Rechazado / requiere autorización')], default='Pendiente', max_length=30)),
                ('fecha_inicio', models.DateTimeField(default=django.utils.timezone.now)),
                ('fecha_fin', models.DateTimeField(blank=True, null=True)),
                ('latitud', models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True)),
                ('longitud', models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True)),
                ('observaciones_generales', models.TextField(blank=True)),
                ('autorizado_excepcion', models.BooleanField(default=False)),
                ('motivo_autorizacion', models.TextField(blank=True)),
                ('autorizado_por', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='checklists_operador_autorizados', to=settings.AUTH_USER_MODEL)),
                ('operador', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='checklists_preoperativos', to='core.operador')),
                ('programacion_unidad', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='checklist_preoperativo', to='core.programacionunidad')),
            ],
            options={
                'verbose_name': 'Checklist preoperativo',
                'verbose_name_plural': 'Checklists preoperativos',
                'ordering': ['-fecha_inicio'],
            },
        ),
        migrations.CreateModel(
            name='BitacoraViajeOperador',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tipo_evento', models.CharField(choices=[('Checklist terminado', 'Checklist terminado'), ('Salida de central', 'Salida de central'), ('Parada', 'Parada'), ('Reanudación', 'Reanudación'), ('Llegada a cliente', 'Llegada a cliente'), ('Retorno', 'Retorno'), ('Llegada a central', 'Llegada a central')], max_length=40)),
                ('fecha_hora', models.DateTimeField(default=django.utils.timezone.now)),
                ('latitud', models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True)),
                ('longitud', models.DecimalField(blank=True, decimal_places=7, max_digits=10, null=True)),
                ('motivo', models.CharField(blank=True, max_length=120)),
                ('observaciones', models.TextField(blank=True)),
                ('foto', models.ImageField(blank=True, null=True, upload_to='portal_operadores/bitacora/', validators=[django.core.validators.FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])])),
                ('operador', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='bitacoras_viaje', to='core.operador')),
                ('programacion_unidad', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='bitacora_operador', to='core.programacionunidad')),
            ],
            options={
                'verbose_name': 'Bitácora de viaje operador',
                'verbose_name_plural': 'Bitácora de viaje operadores',
                'ordering': ['-fecha_hora'],
            },
        ),
        migrations.CreateModel(
            name='ChecklistPreoperativoDetalle',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('categoria', models.CharField(max_length=80)),
                ('concepto', models.CharField(max_length=160)),
                ('ok', models.BooleanField(blank=True, null=True)),
                ('observaciones', models.TextField(blank=True)),
                ('foto', models.ImageField(blank=True, null=True, upload_to='portal_operadores/checklist/', validators=[django.core.validators.FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])])),
                ('es_critico', models.BooleanField(default=False)),
                ('fecha_hora', models.DateTimeField(auto_now=True)),
                ('checklist', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='detalles', to='core.checklistpreoperativo')),
            ],
            options={
                'verbose_name': 'Detalle checklist preoperativo',
                'verbose_name_plural': 'Detalles checklist preoperativo',
                'ordering': ['categoria', 'id'],
            },
        ),
    ]

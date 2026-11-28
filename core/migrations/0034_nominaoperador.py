from decimal import Decimal

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0033_registroecm_rendimientodiesel'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='NominaOperador',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('semana_inicio', models.DateField(verbose_name='Semana inicio')),
                ('semana_fin', models.DateField(verbose_name='Semana fin')),
                ('total_viajes', models.PositiveIntegerField(default=0, verbose_name='Viajes realizados')),
                ('total_asistencias', models.PositiveIntegerField(default=0, verbose_name='Asistencias')),
                ('total_faltas_revision', models.PositiveIntegerField(default=0, verbose_name='Dias por revisar')),
                ('motivo_revision', models.CharField(choices=[('Sin revision', 'Sin revision'), ('Falta', 'Falta'), ('Tema personal', 'Tema personal'), ('Incapacidad', 'Incapacidad'), ('Permiso', 'Permiso'), ('Otro', 'Otro')], default='Sin revision', max_length=30, verbose_name='Motivo asistencia/falta')),
                ('total_costo_viajes', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Costo viajes semana')),
                ('pago_dia', models.DecimalField(decimal_places=2, default=0, max_digits=10, verbose_name='Pago del dia')),
                ('pago_viajes', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Pago por viajes')),
                ('descuentos_rendimiento', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Descuentos rendimiento')),
                ('premio_rendimiento', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Premio buen rendimiento')),
                ('otros_descuentos', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Otros descuentos')),
                ('bonos', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Bonos')),
                ('total_nomina', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Total nomina')),
                ('observaciones', models.TextField(blank=True)),
                ('fecha_actualizacion', models.DateTimeField(auto_now=True)),
                ('operador', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='nominas', to='core.operador')),
                ('usuario_actualizo', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='nominas_actualizadas', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Nomina',
                'verbose_name_plural': 'Nominas',
                'ordering': ['-semana_inicio', 'operador__nombre'],
                'unique_together': {('operador', 'semana_inicio')},
            },
        ),
    ]

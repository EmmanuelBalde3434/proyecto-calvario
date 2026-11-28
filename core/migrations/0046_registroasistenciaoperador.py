from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0045_cargadiesel_golpes_dolly'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='RegistroAsistenciaOperador',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fecha', models.DateField(default=django.utils.timezone.localdate)),
                ('hora', models.TimeField(blank=True, null=True)),
                ('tipo_checada', models.CharField(choices=[('Entrada', 'Entrada'), ('Salida', 'Salida'), ('Asistencia', 'Asistencia')], default='Asistencia', max_length=20)),
                ('fuente', models.CharField(choices=[('Reloj checador', 'Reloj checador'), ('Importacion', 'Importacion'), ('Manual Admin', 'Manual Admin')], default='Reloj checador', max_length=30)),
                ('dispositivo', models.CharField(blank=True, max_length=120)),
                ('valida_nomina', models.BooleanField(default=True, verbose_name='Cuenta para nomina')),
                ('observaciones', models.TextField(blank=True)),
                ('fecha_registro', models.DateTimeField(auto_now_add=True)),
                ('operador', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='checadas_asistencia', to='core.operador')),
                ('usuario_registro', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='checadas_operadores_registradas', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Checada de operador',
                'verbose_name_plural': 'Checadas de operadores',
                'ordering': ['-fecha', '-hora', 'operador__nombre'],
                'unique_together': {('operador', 'fecha', 'tipo_checada', 'hora')},
            },
        ),
    ]

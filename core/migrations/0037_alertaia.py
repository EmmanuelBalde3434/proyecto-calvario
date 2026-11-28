from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0036_operador_pago_dia_nomina'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='AlertaIA',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('modulo', models.CharField(max_length=80, verbose_name='Modulo')),
                ('responsable', models.CharField(blank=True, max_length=120, verbose_name='Responsable')),
                ('prioridad', models.CharField(choices=[('Alta', 'Alta'), ('Media', 'Media'), ('Baja', 'Baja')], default='Media', max_length=20)),
                ('mensaje', models.TextField()),
                ('atendida', models.BooleanField(default=False)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('usuario_creo', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='alertas_ia_creadas', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Alerta IA',
                'verbose_name_plural': 'Alertas IA',
                'ordering': ['atendida', '-fecha_creacion'],
            },
        ),
    ]

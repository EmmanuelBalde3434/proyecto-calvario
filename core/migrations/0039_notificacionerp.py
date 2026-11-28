from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0038_consultaadminia'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='NotificacionERP',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('modulo_destino', models.CharField(blank=True, max_length=120, verbose_name='Modulo destino')),
                ('titulo', models.CharField(default='Notificacion ERP', max_length=120)),
                ('mensaje', models.TextField()),
                ('tipo', models.CharField(default='Sirena', max_length=30)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('fecha_expiracion', models.DateTimeField(blank=True, null=True)),
                ('activa', models.BooleanField(default=True)),
                ('creado_por', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='notificaciones_erp_creadas', to=settings.AUTH_USER_MODEL)),
                ('operador_destino', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='notificaciones_erp', to='core.operador')),
            ],
            options={
                'verbose_name': 'Notificacion ERP',
                'verbose_name_plural': 'Notificaciones ERP',
                'ordering': ['-fecha_creacion'],
            },
        ),
    ]

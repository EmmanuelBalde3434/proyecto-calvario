from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0039_notificacionerp'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='GrupoOperacionIA',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=150, unique=True, verbose_name='Nombre del grupo')),
                ('area', models.CharField(blank=True, max_length=120)),
                ('responsable', models.CharField(blank=True, max_length=120)),
                ('instrucciones', models.TextField(blank=True, help_text='Criterios, tono, pasos y responsables para este grupo.', verbose_name='Instrucciones para responder')),
                ('activo', models.BooleanField(default=True)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'verbose_name': 'Grupo de operacion IA',
                'verbose_name_plural': 'Grupos de operacion IA',
                'ordering': ['nombre'],
            },
        ),
        migrations.CreateModel(
            name='CasoOperacionIA',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('modulo_relacionado', models.CharField(blank=True, max_length=120)),
                ('remitente', models.CharField(blank=True, max_length=120)),
                ('mensaje_recibido', models.TextField()),
                ('respuesta_sugerida', models.TextField(blank=True)),
                ('accion_recomendada', models.TextField(blank=True)),
                ('estado', models.CharField(choices=[('Nuevo', 'Nuevo'), ('Sugerido', 'Sugerido'), ('Aprobado', 'Aprobado'), ('Aprendido', 'Aprendido')], default='Nuevo', max_length=20)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('grupo', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='casos', to='core.grupooperacionia')),
                ('usuario_registro', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='casos_operacion_ia_registrados', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Caso de operacion IA',
                'verbose_name_plural': 'Casos de operacion IA',
                'ordering': ['-fecha_creacion'],
            },
        ),
    ]

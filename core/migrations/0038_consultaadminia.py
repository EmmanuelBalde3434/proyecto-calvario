from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0037_alertaia'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ConsultaAdminIA',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tipo_consulta', models.CharField(choices=[('Configuracion', 'Configuracion'), ('Usuarios y permisos', 'Usuarios y permisos'), ('Programacion', 'Programacion'), ('Operadores', 'Operadores'), ('Costo beneficio', 'Costo beneficio'), ('Uso del sistema', 'Uso del sistema'), ('Otro', 'Otro')], default='Uso del sistema', max_length=40, verbose_name='Tipo de consulta')),
                ('pregunta', models.TextField(verbose_name='Pregunta')),
                ('respuesta', models.TextField(blank=True, verbose_name='Respuesta')),
                ('mensaje_para_destinatario', models.TextField(blank=True, verbose_name='Mensaje para usuario u operador')),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('destinatario_operador', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='consultas_admin_ia_recibidas', to='core.operador')),
                ('destinatario_usuario', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='consultas_admin_ia_recibidas', to=settings.AUTH_USER_MODEL)),
                ('usuario_creo', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='consultas_admin_ia_creadas', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Asistente IA Admin',
                'verbose_name_plural': 'Asistente IA Admin',
                'ordering': ['-fecha_creacion'],
            },
        ),
    ]

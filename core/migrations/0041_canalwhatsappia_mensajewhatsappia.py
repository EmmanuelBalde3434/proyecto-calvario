from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0040_grupooperacionia_casooperacionia'),
    ]

    operations = [
        migrations.CreateModel(
            name='CanalWhatsAppIA',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=150)),
                ('telefono_o_id', models.CharField(blank=True, max_length=120, verbose_name='Telefono o ID externo')),
                ('activo', models.BooleanField(default=True)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('grupo_operacion', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='canales_whatsapp', to='core.grupooperacionia')),
            ],
            options={
                'verbose_name': 'Canal WhatsApp IA',
                'verbose_name_plural': 'Canales WhatsApp IA',
                'ordering': ['nombre'],
            },
        ),
        migrations.CreateModel(
            name='MensajeWhatsAppIA',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('remitente', models.CharField(blank=True, max_length=150)),
                ('telefono_remitente', models.CharField(blank=True, max_length=80)),
                ('whatsapp_message_id', models.CharField(blank=True, db_index=True, max_length=180)),
                ('tipo_mensaje', models.CharField(blank=True, max_length=40)),
                ('mensaje', models.TextField()),
                ('respuesta_sugerida', models.TextField(blank=True)),
                ('procesado', models.BooleanField(default=False)),
                ('fecha_mensaje', models.DateTimeField(blank=True, null=True)),
                ('fecha_recepcion', models.DateTimeField(auto_now_add=True)),
                ('canal', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='mensajes', to='core.canalwhatsappia')),
                ('caso_generado', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='mensajes_whatsapp', to='core.casooperacionia')),
                ('grupo_operacion', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='mensajes_whatsapp', to='core.grupooperacionia')),
            ],
            options={
                'verbose_name': 'Mensaje WhatsApp IA',
                'verbose_name_plural': 'Mensajes WhatsApp IA',
                'ordering': ['-fecha_recepcion'],
            },
        ),
    ]

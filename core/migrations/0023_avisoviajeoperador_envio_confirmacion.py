from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('core', '0022_operador_telefono_avisoviajeoperador_error_envio'),
    ]

    operations = [
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='autorizado_excepcion',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='autorizado_por',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='avisos_operador_autorizados', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='codigo_verificado',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='enviado_automaticamente',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='error_sms',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='error_whatsapp',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='fecha_autorizacion',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='fecha_envio_sms',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='fecha_envio_whatsapp',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='mensaje_sms',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='metodo_envio',
            field=models.CharField(choices=[('WhatsApp', 'WhatsApp'), ('SMS', 'SMS'), ('Manual', 'Manual'), ('No enviado', 'No enviado')], default='No enviado', max_length=20),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='motivo_autorizacion',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='respuesta_operador',
            field=models.CharField(choices=[('Pendiente', 'Pendiente de respuesta'), ('Aceptado', 'Aceptado'), ('Rechazado', 'Rechazado')], default='Pendiente', max_length=20),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='respuesta_sms',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='respuesta_whatsapp',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='sms_enviado',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='whatsapp_enviado',
            field=models.BooleanField(default=False),
        ),
        migrations.AlterField(
            model_name='avisoviajeoperador',
            name='estado_aviso',
            field=models.CharField(choices=[('Pendiente', 'Pendiente'), ('Mensaje generado', 'Mensaje generado'), ('Enviado', 'Enviado'), ('WhatsApp enviado', 'WhatsApp enviado'), ('WhatsApp error', 'WhatsApp error'), ('SMS enviado', 'SMS enviado'), ('SMS error', 'SMS error'), ('Sin teléfono', 'Sin teléfono'), ('Código verificado', 'Código verificado'), ('Aceptado', 'Aceptado'), ('Rechazado', 'Rechazado'), ('Reasignado', 'Reasignado'), ('Cancelado', 'Cancelado')], default='Pendiente', max_length=20),
        ),
    ]

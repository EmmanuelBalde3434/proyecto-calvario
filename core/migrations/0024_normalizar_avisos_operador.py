from django.db import migrations


def normalizar_avisos(apps, schema_editor):
    AvisoViajeOperador = apps.get_model('core', 'AvisoViajeOperador')
    for aviso in AvisoViajeOperador.objects.all():
        campos = []
        if aviso.codigo_usado and not aviso.codigo_verificado:
            aviso.codigo_verificado = True
            campos.append('codigo_verificado')
        if aviso.estado_aviso == 'Aceptado' and aviso.respuesta_operador != 'Aceptado':
            aviso.respuesta_operador = 'Aceptado'
            campos.append('respuesta_operador')
        elif aviso.estado_aviso == 'Rechazado' and aviso.respuesta_operador != 'Rechazado':
            aviso.respuesta_operador = 'Rechazado'
            campos.append('respuesta_operador')
        if aviso.telefono_destino and aviso.metodo_envio == 'No enviado' and aviso.fecha_envio:
            aviso.metodo_envio = 'Manual'
            campos.append('metodo_envio')
        if campos:
            aviso.save(update_fields=campos)


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0023_avisoviajeoperador_envio_confirmacion'),
    ]

    operations = [
        migrations.RunPython(normalizar_avisos, migrations.RunPython.noop),
    ]

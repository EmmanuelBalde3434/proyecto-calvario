from django.db import migrations


def crear_flujos_base(apps, schema_editor):
    FlujoModuloIA = apps.get_model('core', 'FlujoModuloIA')
    flujos = [
        {
            'nombre': 'Vigilancia salida -> Estacion Diesel',
            'descripcion': 'Cuando Vigilancia confirma salida, avisa a Estacion Diesel.',
            'modulo_origen': 'Vigilancia',
            'evento_disparador': 'vigilancia_salida_confirmada',
            'modulo_destino': 'Estacion Diesel',
            'accion': 'Avisar a Estacion Diesel cuando Vigilancia confirma salida.',
        },
        {
            'nombre': 'Estacion Diesel carga -> Rendimiento',
            'descripcion': 'Cuando Estacion Diesel captura una carga, crea o actualiza Rendimiento.',
            'modulo_origen': 'Estacion Diesel',
            'evento_disparador': 'diesel_carga_capturada',
            'modulo_destino': 'Rendimiento',
            'accion': 'Crear o actualizar el rendimiento cuando Estacion Diesel captura una carga.',
        },
        {
            'nombre': 'Rendimiento bajo -> Mantenimiento',
            'descripcion': 'Cuando Rendimiento detecta bajo rendimiento, genera alerta a Mantenimiento.',
            'modulo_origen': 'Rendimiento',
            'evento_disparador': 'rendimiento_bajo_detectado',
            'modulo_destino': 'Mantenimiento',
            'accion': 'Generar alerta a Mantenimiento cuando Rendimiento detecta bajo rendimiento.',
        },
        {
            'nombre': 'Operador evidencia -> Liquidaciones',
            'descripcion': 'Cuando el operador sube evidencia, relaciona el viaje con Liquidaciones.',
            'modulo_origen': 'Portal Operador',
            'evento_disparador': 'operador_evidencia_subida',
            'modulo_destino': 'Gastos y Liquidaciones',
            'accion': 'Relacionar evidencia del operador con la liquidacion del viaje.',
        },
        {
            'nombre': 'Liquidaciones cierre -> Nomina',
            'descripcion': 'Cuando Liquidaciones cierra un viaje, actualiza Nomina semanal.',
            'modulo_origen': 'Gastos y Liquidaciones',
            'evento_disparador': 'liquidacion_viaje_cerrada',
            'modulo_destino': 'Nominas',
            'accion': 'Actualizar Nomina cuando Liquidaciones cierra un viaje.',
        },
        {
            'nombre': 'IA Admin aprobacion -> Flujo entre modulos',
            'descripcion': 'Cuando IA Admin aprueba un modulo, crea su flujo base entre modulos.',
            'modulo_origen': 'Asistente IA Admin',
            'evento_disparador': 'ia_modulo_aprobado',
            'modulo_destino': 'Flujos entre modulos IA',
            'accion': 'Crear flujo base cuando IA Admin aprueba una propuesta de modulo.',
        },
    ]
    for datos in flujos:
        FlujoModuloIA.objects.get_or_create(
            nombre=datos['nombre'],
            defaults=datos,
        )


def eliminar_flujos_base(apps, schema_editor):
    FlujoModuloIA = apps.get_model('core', 'FlujoModuloIA')
    FlujoModuloIA.objects.filter(nombre__in=[
        'Vigilancia salida -> Estacion Diesel',
        'Estacion Diesel carga -> Rendimiento',
        'Rendimiento bajo -> Mantenimiento',
        'Operador evidencia -> Liquidaciones',
        'Liquidaciones cierre -> Nomina',
        'IA Admin aprobacion -> Flujo entre modulos',
    ]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0049_flujomoduloia_bitacoraflujomoduloia'),
    ]

    operations = [
        migrations.RunPython(crear_flujos_base, eliminar_flujos_base),
    ]

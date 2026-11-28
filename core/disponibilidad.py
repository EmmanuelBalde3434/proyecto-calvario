from django.db.models import Q

from .models import (
    Dolly,
    MovimientoAlmacenRemolque,
    Operador,
    LiquidacionOperador,
    LiquidacionViaje,
    ProgramacionHuamantla,
    ProgramacionRecolecta,
    ProgramacionRemolque,
    ProgramacionUnidad,
    PronosticoUnidad,
    RegistroVigilancia,
    Remolque,
    Unidad,
)


COLOR_TEXTO = {
    'success': 'Verde',
    'warning': 'Amarillo',
    'danger': 'Rojo',
}


def movimientos_actuales():
    movimientos = MovimientoAlmacenRemolque.objects.select_related(
        'remolque',
        'usuario',
        'supervisor_asigno',
    ).order_by('remolque_id', '-fecha_hora', '-pk')
    actuales = {}
    for movimiento in movimientos:
        if movimiento.remolque_id not in actuales:
            actuales[movimiento.remolque_id] = movimiento
    return list(actuales.values())


def color_movimiento_almacen(movimiento):
    verdes = [
        MovimientoAlmacenRemolque.Estatus.VACIO,
        MovimientoAlmacenRemolque.Estatus.LIBERADO_TALLER,
    ]
    if movimiento.estatus in verdes:
        return 'success'
    if movimiento.estatus == MovimientoAlmacenRemolque.Estatus.PRONTO_LIBERARSE:
        return 'warning'
    if movimiento.hora_estimada_liberacion and not movimiento.remolque.disponible:
        return 'warning'
    return 'danger'


def preparar_movimiento_almacen(movimiento):
    color = color_movimiento_almacen(movimiento)
    movimiento.color_estado = color
    movimiento.color_texto = COLOR_TEXTO[color]
    movimiento.tomable_recolecta = color == 'success'
    return movimiento


def movimientos_actuales_preparados():
    return [preparar_movimiento_almacen(movimiento) for movimiento in movimientos_actuales()]


def movimiento_actual_de_remolque(remolque):
    movimiento = MovimientoAlmacenRemolque.objects.filter(remolque=remolque).select_related(
        'remolque',
        'usuario',
        'supervisor_asigno',
    ).order_by('-fecha_hora', '-pk').first()
    return preparar_movimiento_almacen(movimiento) if movimiento else None


def viajes_activos():
    return ProgramacionUnidad.objects.filter(estado__in=ProgramacionUnidad.estados_activos())


def viaje_activo_de_remolque(remolque):
    return viajes_activos().filter(
        Q(programacion_remolque__remolque=remolque)
        | Q(programacion_remolque__remolque_1=remolque)
        | Q(programacion_remolque__remolque_2=remolque)
        | Q(programacion_remolque_1__remolque=remolque)
        | Q(programacion_remolque_1__remolque_1=remolque)
        | Q(programacion_remolque_1__remolque_2=remolque)
        | Q(programacion_remolque_2__remolque=remolque)
        | Q(programacion_remolque_2__remolque_1=remolque)
        | Q(programacion_remolque_2__remolque_2=remolque)
    ).select_related('unidad', 'operador').first()


def remolque_en_vigilancia_sin_regreso(remolque):
    return RegistroVigilancia.objects.filter(
        salida_confirmada=True,
        regreso_confirmado=False,
    ).filter(
        Q(programacion_unidad__programacion_remolque__remolque=remolque)
        | Q(programacion_unidad__programacion_remolque__remolque_1=remolque)
        | Q(programacion_unidad__programacion_remolque__remolque_2=remolque)
        | Q(programacion_unidad__programacion_remolque_1__remolque=remolque)
        | Q(programacion_unidad__programacion_remolque_1__remolque_1=remolque)
        | Q(programacion_unidad__programacion_remolque_1__remolque_2=remolque)
        | Q(programacion_unidad__programacion_remolque_2__remolque=remolque)
        | Q(programacion_unidad__programacion_remolque_2__remolque_1=remolque)
        | Q(programacion_unidad__programacion_remolque_2__remolque_2=remolque)
        | Q(programacion_huamantla__remolque_1=remolque)
        | Q(programacion_huamantla__remolque_2=remolque)
    ).first()


def vigilancia_sin_regreso_de_recurso(campo, recurso):
    return RegistroVigilancia.objects.filter(
        salida_confirmada=True,
        regreso_confirmado=False,
    ).filter(
        Q(**{f'programacion_unidad__{campo}': recurso})
        | Q(**{f'programacion_huamantla__{campo}': recurso})
    ).first()


def programacion_recolecta_activa_de_remolque(remolque):
    return ProgramacionRecolecta.objects.filter(
        remolque=remolque,
        estado_operativo__in=ProgramacionRecolecta.estados_activos(),
    ).first()


def programacion_huamantla_activa_de_remolque(remolque):
    return ProgramacionHuamantla.objects.filter(
        Q(remolque_1=remolque) | Q(remolque_2=remolque),
        estado_operativo__in=ProgramacionHuamantla.estados_activos(),
    ).first()


def programacion_remolque_pendiente_de_remolque(remolque):
    return ProgramacionRemolque.objects.filter(
        Q(remolque=remolque) | Q(remolque_1=remolque) | Q(remolque_2=remolque),
        programaciones_unidad_principales__isnull=True,
    ).first()


def color_por_disponible(disponible):
    return 'success' if disponible else 'danger'


def obtener_estado_disponibilidad_remolque(remolque):
    movimiento = movimiento_actual_de_remolque(remolque)
    viaje = viaje_activo_de_remolque(remolque)
    vigilancia = remolque_en_vigilancia_sin_regreso(remolque)
    recolecta = programacion_recolecta_activa_de_remolque(remolque)
    huamantla = programacion_huamantla_activa_de_remolque(remolque)
    programacion_remolque = programacion_remolque_pendiente_de_remolque(remolque)

    disponible = True
    color = 'success'
    motivo = 'Disponible'
    if movimiento:
        color = movimiento.color_estado
        if movimiento.color_estado == 'success':
            motivo = f'{movimiento.area} - {movimiento.estatus}'
        elif movimiento.color_estado == 'warning':
            motivo = f'{movimiento.area} - pronto a liberarse'
            disponible = False
        else:
            motivo = f'{movimiento.area} - {movimiento.estatus}'
            disponible = False

    if programacion_remolque:
        motivo = 'En Programación Remolques activa'
        color = 'danger'
        disponible = False
    if recolecta:
        motivo = 'En Programación Recolecta activa'
        color = 'danger'
        disponible = False
    if huamantla:
        motivo = 'En Programacion Huamantla activa'
        color = 'danger'
        disponible = False
    if viaje:
        motivo = f'En viaje activo: {viaje.tipo_viaje}'
        color = 'danger'
        disponible = False
    if vigilancia:
        motivo = 'Salió por vigilancia y no ha regresado'
        color = 'danger'
        disponible = False

    return {
        'recurso': remolque,
        'tipo_recurso': 'Remolque',
        'identificador': remolque.numero_economico,
        'tipo': remolque.tipo_remolque,
        'tipo_extra': remolque.tipo_caja,
        'placa': remolque.placa,
        'disponible': disponible,
        'color': color,
        'color_texto': COLOR_TEXTO[color],
        'area_actual': movimiento.area if movimiento else remolque.ubicacion_actual,
        'estatus': movimiento.estatus if movimiento else '',
        'motivo': motivo,
        'hora_estimada_liberacion': movimiento.hora_estimada_liberacion if movimiento else '',
        'ultimo_usuario': movimiento.usuario if movimiento else '',
        'ultima_actualizacion': movimiento.fecha_hora if movimiento else '',
        'observaciones': movimiento.observaciones if movimiento else '',
    }


def viaje_activo_de_recurso(campo, recurso):
    return viajes_activos().filter(**{campo: recurso}).select_related('unidad', 'operador').first()


def recolecta_activa_de_recurso(campo, recurso):
    return ProgramacionRecolecta.objects.filter(
        estado_operativo__in=ProgramacionRecolecta.estados_activos(),
        **{campo: recurso},
    ).first()


def huamantla_activa_de_recurso(campo, recurso):
    return ProgramacionHuamantla.objects.filter(
        estado_operativo__in=ProgramacionHuamantla.estados_activos(),
        **{campo: recurso},
    ).first()


def obtener_estado_disponibilidad_unidad(unidad):
    viaje = viaje_activo_de_recurso('unidad', unidad)
    recolecta = recolecta_activa_de_recurso('unidad', unidad)
    huamantla = huamantla_activa_de_recurso('unidad', unidad)
    vigilancia = vigilancia_sin_regreso_de_recurso('unidad', unidad)
    alerta_bloqueante = PronosticoUnidad.objects.filter(
        unidad=unidad,
        activo=True,
        atendido=False,
    ).order_by('fecha_creacion').first()
    disponible = True
    motivo = 'Disponible'
    if not unidad.placa:
        motivo = 'Sin placa'
        disponible = False
    if recolecta:
        motivo = 'En Programación Recolecta activa'
        disponible = False
    if huamantla:
        motivo = 'En Programacion Huamantla activa'
        disponible = False
    if viaje:
        motivo = f'En viaje activo: {viaje.tipo_viaje}'
        disponible = False
    if vigilancia:
        motivo = 'Salió por vigilancia y no ha regresado'
        disponible = False
    if alerta_bloqueante and alerta_bloqueante.bloquea_unidad:
        motivo = f'Bloqueada por pronostico: {alerta_bloqueante.tipo_alerta}'
        disponible = False
    color = color_por_disponible(disponible)
    return {
        'recurso': unidad,
        'tipo_recurso': 'Unidad',
        'identificador': unidad.numero_economico,
        'tipo': unidad.tipo_unidad,
        'tipo_extra': '',
        'placa': unidad.placa,
        'disponible': disponible,
        'color': color,
        'color_texto': COLOR_TEXTO[color],
        'area_actual': '',
        'estatus': 'Disponible' if disponible else 'No disponible',
        'motivo': motivo,
        'viaje_activo': viaje,
        'operador_asignado': viaje.operador if viaje else '',
        'hora_estimada_liberacion': '',
        'ultimo_usuario': '',
        'ultima_actualizacion': '',
        'observaciones': '',
    }


def obtener_estado_disponibilidad_dolly(dolly):
    viaje = viaje_activo_de_recurso('dolly', dolly)
    huamantla = huamantla_activa_de_recurso('dolly', dolly)
    vigilancia = vigilancia_sin_regreso_de_recurso('dolly', dolly)
    disponible = True
    motivo = 'Disponible'
    if viaje:
        motivo = f'En viaje activo: {viaje.tipo_viaje}'
        disponible = False
    if huamantla:
        motivo = 'En Programacion Huamantla activa'
        disponible = False
    if vigilancia:
        motivo = 'Salió por vigilancia y no ha regresado'
        disponible = False
    color = color_por_disponible(disponible)
    return {
        'recurso': dolly,
        'tipo_recurso': 'Dolly',
        'identificador': dolly.numero_economico,
        'tipo': 'Dolly',
        'tipo_extra': '',
        'placa': dolly.placa,
        'disponible': disponible,
        'color': color,
        'color_texto': COLOR_TEXTO[color],
        'area_actual': '',
        'estatus': 'Disponible' if disponible else 'No disponible',
        'motivo': motivo,
        'viaje_activo': viaje,
        'operador_asignado': viaje.operador if viaje else '',
        'hora_estimada_liberacion': '',
        'ultimo_usuario': '',
        'ultima_actualizacion': '',
        'observaciones': '',
    }


def obtener_estado_disponibilidad_operador(operador):
    viaje = viaje_activo_de_recurso('operador', operador)
    recolecta = recolecta_activa_de_recurso('operador', operador)
    huamantla = huamantla_activa_de_recurso('operador', operador)
    vigilancia = vigilancia_sin_regreso_de_recurso('operador', operador)
    documentos_vencidos = not operador.licencia_federal or not operador.medico_actualizado or not operador.licencia_estatal
    estado_liquidacion = obtener_estado_liquidacion_operador(operador)
    disponible_fisicamente = True
    puede_salir = estado_liquidacion['puede_salir']
    motivo = estado_liquidacion['mensaje']
    if operador.bloqueado:
        motivo = 'Operador bloqueado'
        disponible_fisicamente = False
        puede_salir = False
    if documentos_vencidos:
        motivo = 'Operador con documentos vencidos'
        disponible_fisicamente = False
        puede_salir = False
    if operador.pendiente_subir_seguridad_vial:
        tiempo = operador.tiempo_bloqueado_seguridad_vial
        motivo = 'Pendiente por subir a seguridad vial'
        if tiempo:
            motivo = f'{motivo} ({tiempo})'
        disponible_fisicamente = False
        puede_salir = False
    if recolecta:
        motivo = 'En Programación Recolecta activa'
        disponible_fisicamente = False
        puede_salir = False
    if huamantla:
        motivo = 'En Programacion Huamantla activa'
        disponible_fisicamente = False
        puede_salir = False
    if viaje:
        motivo = f'En viaje activo: {viaje.tipo_viaje}'
        disponible_fisicamente = False
        puede_salir = False
    if vigilancia:
        motivo = 'Salió por vigilancia y no ha regresado'
        disponible_fisicamente = False
        puede_salir = False
    color = estado_liquidacion['color'] if disponible_fisicamente else 'danger'
    return {
        'recurso': operador,
        'tipo_recurso': 'Operador',
        'identificador': operador.nombre,
        'tipo': 'Operador',
        'tipo_extra': '',
        'placa': '',
        'disponible': puede_salir,
        'disponible_fisicamente': disponible_fisicamente,
        'puede_salir': puede_salir,
        'liquidaciones_pendientes': estado_liquidacion['cantidad_pendientes'],
        'color_liquidacion': estado_liquidacion['color'],
        'mensaje_liquidacion': estado_liquidacion['mensaje'],
        'requiere_autorizacion': estado_liquidacion['requiere_autorizacion'],
        'bloqueado': operador.bloqueado,
        'licencia_federal': operador.licencia_federal,
        'medico_actualizado': operador.medico_actualizado,
        'licencia_estatal': operador.licencia_estatal,
        'color': color,
        'color_texto': COLOR_TEXTO[color],
        'area_actual': '',
        'estatus': 'Puede salir' if puede_salir else 'No asignable',
        'motivo': motivo,
        'viaje_activo': viaje,
        'unidad_asignada': viaje.unidad if viaje else '',
        'hora_estimada_liberacion': '',
        'ultimo_usuario': '',
        'ultima_actualizacion': '',
        'observaciones': '',
    }


def obtener_estado_liquidacion_operador(operador):
    liquidaciones_viaje = LiquidacionViaje.objects.filter(
        operador=operador,
        estado_liquidacion__in=LiquidacionViaje.estados_pendientes_operador(),
    )
    liquidaciones_operador = LiquidacionOperador.objects.filter(
        operador=operador,
        estado__in=LiquidacionOperador.estados_pendientes(),
    )
    cantidad = liquidaciones_viaje.count() + liquidaciones_operador.count()
    saldo = (
        sum((liquidacion.saldo_pendiente for liquidacion in liquidaciones_viaje), 0)
        + sum((liquidacion.saldo_pendiente for liquidacion in liquidaciones_operador), 0)
    )
    ultimo_pendiente = liquidaciones_viaje.select_related('programacion_unidad').first()

    if cantidad == 0:
        return {
            'cantidad_pendientes': 0,
            'color': 'success',
            'mensaje': 'Sin pendientes',
            'puede_salir': True,
            'requiere_autorizacion': False,
            'saldo_pendiente': saldo,
            'ultimo_pendiente': ultimo_pendiente,
        }
    if cantidad == 1:
        return {
            'cantidad_pendientes': 1,
            'color': 'warning',
            'mensaje': 'Operador con 1 liquidación pendiente',
            'puede_salir': True,
            'requiere_autorizacion': False,
            'saldo_pendiente': saldo,
            'ultimo_pendiente': ultimo_pendiente,
        }
    return {
        'cantidad_pendientes': cantidad,
        'color': 'danger',
        'mensaje': 'Operador no puede salir: tiene liquidaciones pendientes acumuladas',
        'puede_salir': False,
        'requiere_autorizacion': True,
        'saldo_pendiente': saldo,
        'ultimo_pendiente': ultimo_pendiente,
    }


def filas_remolques():
    return [obtener_estado_disponibilidad_remolque(remolque) for remolque in Remolque.objects.all()]


def filas_unidades():
    return [obtener_estado_disponibilidad_unidad(unidad) for unidad in Unidad.objects.all()]


def filas_dollys():
    return [obtener_estado_disponibilidad_dolly(dolly) for dolly in Dolly.objects.all()]


def filas_operadores():
    return [obtener_estado_disponibilidad_operador(operador) for operador in Operador.objects.all()]


def filas_almacenes():
    filas = []
    for movimiento in movimientos_actuales_preparados():
        estado_remolque = obtener_estado_disponibilidad_remolque(movimiento.remolque)
        filas.append({
            'recurso': movimiento.remolque,
            'tipo_recurso': 'Almacén',
            'identificador': movimiento.remolque.numero_economico,
            'tipo': movimiento.remolque.tipo_remolque,
            'tipo_extra': movimiento.remolque.tipo_caja,
            'placa': movimiento.remolque.placa,
            'disponible': estado_remolque['disponible'],
            'color': estado_remolque['color'],
            'color_texto': estado_remolque['color_texto'],
            'area_actual': movimiento.area,
            'estatus': movimiento.estatus,
            'motivo': estado_remolque['motivo'],
            'hora_estimada_liberacion': movimiento.hora_estimada_liberacion,
            'ultimo_usuario': movimiento.usuario,
            'supervisor_asigno': movimiento.supervisor_asigno,
            'fecha_asignacion': movimiento.fecha_asignacion,
            'ultima_actualizacion': movimiento.fecha_hora,
            'observaciones': movimiento.observaciones,
        })
    return filas


def filas_todas_disponibilidad():
    return filas_remolques() + filas_unidades() + filas_dollys() + filas_operadores() + filas_almacenes()


def obtener_disponibilidad_remolque(remolque):
    return obtener_estado_disponibilidad_remolque(remolque)


def obtener_disponibilidad_unidad(unidad):
    return obtener_estado_disponibilidad_unidad(unidad)


def obtener_disponibilidad_dolly(dolly):
    return obtener_estado_disponibilidad_dolly(dolly)


def obtener_disponibilidad_operador(operador):
    return obtener_estado_disponibilidad_operador(operador)

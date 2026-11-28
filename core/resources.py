from import_export import fields, resources
from import_export.widgets import ForeignKeyWidget

from .models import (
    Destino,
    Dolly,
    HistoricoViaje,
    NominaOperador,
    Operador,
    ProgramacionRemolque,
    ProgramacionUnidad,
    RegistroECM,
    Remolque,
    RendimientoDiesel,
    Unidad,
    Venta,
)


class DestinoResource(resources.ModelResource):
    class Meta:
        model = Destino
        import_id_fields = ('destino',)
        fields = (
            'id',
            'destino',
            'kilometros',
            'tipo_viaje',
            'costo_viaje',
            'horario_salida_convoy',
            'horario_llegada_acordada',
            'tiempo_descarga_acordada',
        )
        export_order = fields
        skip_unchanged = True
        report_skipped = True


class RemolqueResource(resources.ModelResource):
    class Meta:
        model = Remolque
        import_id_fields = ('numero_economico',)
        fields = (
            'id',
            'numero_economico',
            'tipo_remolque',
            'tipo_caja',
            'placa',
            'permiso_federal',
            'permiso_full',
            'disponible',
            'ubicacion_actual',
        )
        export_order = fields
        skip_unchanged = True
        report_skipped = True


class UnidadResource(resources.ModelResource):
    class Meta:
        model = Unidad
        import_id_fields = ('numero_economico',)
        fields = (
            'id',
            'numero_economico',
            'tipo_unidad',
            'placa',
            'kilometraje_actual',
            'permiso_federal',
            'permiso_full',
            'disponible',
        )
        export_order = fields
        skip_unchanged = True
        report_skipped = True


class DollyResource(resources.ModelResource):
    class Meta:
        model = Dolly
        import_id_fields = ('numero_economico',)
        fields = ('id', 'numero_economico', 'placa', 'disponible')
        export_order = fields
        skip_unchanged = True
        report_skipped = True


class OperadorResource(resources.ModelResource):
    class Meta:
        model = Operador
        import_id_fields = ('nombre',)
        fields = (
            'id',
            'nombre',
            'telefono',
            'correo',
            'apodo_1028',
            'fecha_nacimiento',
            'tipo_licencia',
            'fecha_vigencia_licencia',
            'contacto_emergencia',
            'telefono_emergencia',
            'pago_dia_nomina',
            'datos_actualizados_por_operador',
            'documentos_pendientes_revision',
            'revisado_por_admin',
            'tuvo_accidente',
            'tipo_accidente',
            'costo_accidente',
            'pendiente_subir_seguridad_vial',
            'fecha_bloqueo_seguridad_vial',
            'observaciones_accidente',
            'licencia_federal',
            'medico_actualizado',
            'licencia_estatal',
            'disponible',
            'bloqueado',
            'faltas_consecutivas',
            'fecha_ultimo_descanso',
        )
        export_order = fields
        skip_unchanged = True
        report_skipped = True


class VentaResource(resources.ModelResource):
    destino = fields.Field(
        column_name='destino',
        attribute='destino',
        widget=ForeignKeyWidget(Destino, 'destino'),
    )

    class Meta:
        model = Venta
        import_id_fields = ('id',)
        fields = (
            'id',
            'fecha',
            'prioridad',
            'destino',
            'cliente',
            'numero_cajas',
            'piezas',
            'peso',
            'tipo_producto',
            'descripcion_producto',
            'comentarios',
        )
        export_order = fields
        skip_unchanged = True
        report_skipped = True


class ProgramacionRemolqueResource(resources.ModelResource):
    venta = fields.Field(
        column_name='venta',
        attribute='venta',
        widget=ForeignKeyWidget(Venta, 'id'),
    )
    remolque_1 = fields.Field(
        column_name='remolque_1',
        attribute='remolque_1',
        widget=ForeignKeyWidget(Remolque, 'numero_economico'),
    )
    remolque_2 = fields.Field(
        column_name='remolque_2',
        attribute='remolque_2',
        widget=ForeignKeyWidget(Remolque, 'numero_economico'),
    )

    class Meta:
        model = ProgramacionRemolque
        import_id_fields = ('id',)
        fields = (
            'id',
            'venta',
            'remolque_1',
            'remolque_2',
            'numero_remision',
            'numero_pedido',
            'numero_guia',
            'numero_vale_salida',
            'observaciones_almacen',
            'fecha_programacion',
        )
        export_order = fields
        skip_unchanged = True
        report_skipped = True


class ProgramacionUnidadResource(resources.ModelResource):
    programacion_remolque = fields.Field(
        column_name='programacion_remolque',
        attribute='programacion_remolque',
        widget=ForeignKeyWidget(ProgramacionRemolque, 'id'),
    )
    unidad = fields.Field(
        column_name='unidad',
        attribute='unidad',
        widget=ForeignKeyWidget(Unidad, 'numero_economico'),
    )
    dolly = fields.Field(
        column_name='dolly',
        attribute='dolly',
        widget=ForeignKeyWidget(Dolly, 'numero_economico'),
    )
    operador = fields.Field(
        column_name='operador',
        attribute='operador',
        widget=ForeignKeyWidget(Operador, 'nombre'),
    )

    class Meta:
        model = ProgramacionUnidad
        import_id_fields = ('id',)
        fields = (
            'id',
            'programacion_remolque',
            'unidad',
            'dolly',
            'operador',
            'tipo_viaje',
            'numero_vale_cena',
            'observaciones_programacion',
            'estado',
            'fecha_programacion',
        )
        export_order = fields
        skip_unchanged = True
        report_skipped = True


class HistoricoViajeResource(ProgramacionUnidadResource):
    class Meta(ProgramacionUnidadResource.Meta):
        model = HistoricoViaje


class RegistroECMResource(resources.ModelResource):
    programacion_unidad = fields.Field(
        column_name='programacion_unidad',
        attribute='programacion_unidad',
        widget=ForeignKeyWidget(ProgramacionUnidad, 'id'),
    )
    unidad = fields.Field(
        column_name='unidad',
        attribute='unidad',
        widget=ForeignKeyWidget(Unidad, 'numero_economico'),
    )
    operador = fields.Field(
        column_name='operador',
        attribute='operador',
        widget=ForeignKeyWidget(Operador, 'nombre'),
    )
    destino = fields.Field(
        column_name='destino',
        attribute='destino',
        widget=ForeignKeyWidget(Destino, 'destino'),
    )

    class Meta:
        model = RegistroECM
        import_id_fields = ('id',)
        fields = (
            'id',
            'fecha',
            'programacion_unidad',
            'unidad',
            'operador',
            'destino',
            'km_recorridos_lectura',
            'litros_consumidos_lectura',
            'kms_acumulados_odometro',
            'max_rpm',
            'cantidad_frenadas',
            'velocidad_maxima',
            'frenadas_panico',
            'tiempo_exceso_velocidad',
            'porcentaje_tiempo_exceso_velocidad',
            'observaciones',
        )
        export_order = fields
        skip_unchanged = True
        report_skipped = True


class RendimientoDieselResource(resources.ModelResource):
    class Meta:
        model = RendimientoDiesel
        import_id_fields = ('id',)
        fields = (
            'id',
            'carga_diesel',
            'registro_ecm',
            'litros_foraneos',
            'ticket_foraneo',
            'tolerancia_litros',
            'tolerancia_porcentaje',
            'precio_combustible_litro',
            'descuento_nomina',
            'premio_nomina',
            'kms_recorridos_fisico',
            'litros_consumidos_fisico',
            'observaciones',
        )
        export_order = fields


class NominaOperadorResource(resources.ModelResource):
    operador = fields.Field(
        column_name='operador',
        attribute='operador',
        widget=ForeignKeyWidget(Operador, 'nombre'),
    )

    class Meta:
        model = NominaOperador
        import_id_fields = ('id',)
        fields = (
            'id',
            'operador',
            'numero_empleado',
            'semana_inicio',
            'semana_fin',
            'viaje_1',
            'viaje_2',
            'viaje_3',
            'viaje_4',
            'viaje_5',
            'viaje_6',
            'viaje_7',
            'viaje_8',
            'viaje_9',
            'viaje_10',
            'cono',
            'premio',
            'estancia',
            'recoleccion',
            'diesel_casetas',
            'asistencia_martes_1',
            'asistencia_miercoles_1',
            'asistencia_jueves',
            'asistencia_viernes',
            'asistencia_sabado',
            'asistencia_domingo',
            'asistencia_lunes',
            'total_viajes',
            'total_asistencias',
            'total_faltas_revision',
            'motivo_revision',
            'total_costo_viajes',
            'pago_dia',
            'pago_viajes',
            'descuentos_rendimiento',
            'premio_rendimiento',
            'otros_descuentos',
            'bonos',
            'total_nomina',
            'observaciones',
        )
        export_order = fields
        skip_unchanged = True
        report_skipped = True

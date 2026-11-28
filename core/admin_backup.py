from django.contrib import admin

from .models import (
    Destino,
    Dolly,
    Operador,
    ProgramacionOperador,
    ProgramacionRemolque,
    ProgramacionUnidad,
    Remolque,
    Unidad,
    Venta,
    Viaje,
)


@admin.register(Remolque)
class RemolqueAdmin(admin.ModelAdmin):
    list_display = (
        'numero_economico',
        'tipo_remolque',
        'placa',
        'permiso_federal',
        'permiso_full_admin',
        'disponible',
        'ubicacion_actual',
    )
    search_fields = ('numero_economico', 'placa', 'ubicacion_actual')
    list_filter = ('tipo_remolque', 'permiso_federal', 'permiso_full', 'disponible')
    ordering = ('numero_economico',)

    @admin.display(boolean=True, description='Permiso Full', ordering='permiso_full')
    def permiso_full_admin(self, obj):
        return obj.permiso_full

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'permiso_full':
            kwargs['label'] = 'Permiso Full'
        return super().formfield_for_dbfield(db_field, request, **kwargs)


@admin.register(Unidad)
class UnidadAdmin(admin.ModelAdmin):
    list_display = (
        'numero_economico',
        'tipo_unidad',
        'placa',
        'permiso_federal',
        'permiso_full_admin',
        'disponible',
    )
    search_fields = ('numero_economico', 'placa')
    list_filter = ('tipo_unidad', 'permiso_federal', 'permiso_full', 'disponible')
    ordering = ('numero_economico',)

    @admin.display(boolean=True, description='Permiso Full', ordering='permiso_full')
    def permiso_full_admin(self, obj):
        return obj.permiso_full

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'permiso_full':
            kwargs['label'] = 'Permiso Full'
        return super().formfield_for_dbfield(db_field, request, **kwargs)


@admin.register(Dolly)
class DollyAdmin(admin.ModelAdmin):
    list_display = ('numero_economico', 'placa', 'disponible')
    search_fields = ('numero_economico', 'placa')
    list_filter = ('disponible',)
    ordering = ('numero_economico',)


@admin.register(Operador)
class OperadorAdmin(admin.ModelAdmin):
    list_display = (
        'nombre',
        'licencia_federal',
        'medico_actualizado',
        'licencia_estatal',
        'disponible',
        'bloqueado',
        'faltas_consecutivas',
        'fecha_ultimo_descanso',
    )
    search_fields = ('nombre',)
    list_filter = (
        'licencia_federal',
        'medico_actualizado',
        'licencia_estatal',
        'disponible',
        'bloqueado',
    )
    ordering = ('nombre',)


@admin.register(Destino)
class DestinoAdmin(admin.ModelAdmin):
    list_display = ('destino', 'kilometros', 'tipo_viaje')
    search_fields = ('destino',)
    list_filter = ('tipo_viaje',)
    ordering = ('destino',)


@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    list_display = (
        'fecha_creacion',
        'prioridad',
        'destino',
        'cliente',
        'numero_cajas',
    )
    search_fields = ('cliente', 'descripcion_producto', 'comentarios')
    list_filter = ('prioridad', 'destino', 'fecha_creacion')
    ordering = ('-fecha_creacion',)
    list_select_related = ('destino',)


@admin.register(ProgramacionRemolque)
class ProgramacionRemolqueAdmin(admin.ModelAdmin):
    list_display = (
        'fecha_programacion',
        'venta',
        'remolque',
        'numero_remision',
        'numero_guia',
        'numero_pedido',
        'numero_vale_salida',
    )
    search_fields = (
        'venta__cliente',
        'remolque__numero_economico',
        'numero_remision',
        'numero_guia',
        'numero_pedido',
        'numero_vale_salida',
    )
    list_filter = ('fecha_programacion',)
    ordering = ('-fecha_programacion',)
    list_select_related = ('venta', 'remolque')


@admin.register(ProgramacionUnidad)
class ProgramacionUnidadAdmin(admin.ModelAdmin):
    list_display = (
        'fecha_programacion',
        'tipo_viaje',
        'unidad',
        'programacion_remolque_1',
        'programacion_remolque_2',
        'dolly',
        'numero_vale_cena',
        'numero_vale_combustible',
    )
    search_fields = (
        'unidad__numero_economico',
        'programacion_remolque_1__venta__cliente',
        'programacion_remolque_2__venta__cliente',
        'numero_vale_cena',
        'numero_vale_combustible',
    )
    list_filter = ('tipo_viaje', 'fecha_programacion')
    ordering = ('-fecha_programacion',)
    list_select_related = (
        'unidad',
        'programacion_remolque_1',
        'programacion_remolque_2',
        'dolly',
    )


@admin.register(ProgramacionOperador)
class ProgramacionOperadorAdmin(admin.ModelAdmin):
    list_display = (
        'fecha_programacion',
        'operador',
        'tipo_viaje',
        'destino',
        'cliente',
        'unidad',
        'remolque_1',
        'remolque_2',
        'dolly',
        'estado',
    )
    search_fields = (
        'operador__nombre',
        'destino__destino',
        'cliente',
        'unidad__numero_economico',
        'remolque_1__numero_economico',
        'remolque_2__numero_economico',
        'observaciones',
    )
    list_filter = ('fecha_programacion', 'tipo_viaje', 'estado', 'destino', 'operador')
    ordering = ('-fecha_programacion',)
    list_select_related = (
        'venta',
        'viaje',
        'operador',
        'destino',
        'unidad',
        'remolque_1',
        'remolque_2',
        'dolly',
    )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'operador':
            kwargs['queryset'] = Operador.objects.filter(
                disponible=True,
                bloqueado=False,
                licencia_federal=True,
                medico_actualizado=True,
                licencia_estatal=True,
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Viaje)
class ViajeAdmin(admin.ModelAdmin):
    list_display = (
        'fecha',
        'prioridad',
        'destino',
        'cliente',
        'cajas',
        'descripcion_producto',
        'comentarios_adicionales',
        'remolque_1',
        'destino_remolque_1',
        'cliente_remolque_1',
        'remolque_2',
        'destino_remolque_2',
        'cliente_remolque_2',
        'unidad',
        'tipo_unidad_programada',
        'dolly',
        'operador',
        'tipo_viaje_admin',
        'estatus',
        'numero_vale_cena',
        'numero_vale_salida',
        'numero_remision',
        'numero_pedido',
        'numero_guia',
    )
    search_fields = (
        'destino__destino',
        'cliente',
        'descripcion_producto',
        'comentarios_adicionales',
        'destino_remolque_1__destino',
        'destino_remolque_2__destino',
        'cliente_remolque_1',
        'cliente_remolque_2',
        'numero_vale_cena',
        'numero_vale_salida',
        'numero_remision',
        'numero_pedido',
        'numero_guia',
        'operador__nombre',
        'unidad__numero_economico',
        'remolque_1__numero_economico',
        'remolque_2__numero_economico',
        'dolly__numero_economico',
    )
    list_filter = ('fecha', 'prioridad', 'tipo_viaje', 'estatus', 'destino', 'operador')
    ordering = ('-fecha',)
    list_select_related = (
        'venta',
        'programacion_remolque',
        'programacion_unidad',
        'destino',
        'destino_remolque_1',
        'destino_remolque_2',
        'operador',
        'unidad',
        'remolque_1',
        'remolque_2',
        'dolly',
    )

    @admin.display(description='Tipo viaje', ordering='tipo_viaje')
    def tipo_viaje_admin(self, obj):
        if obj.tipo_viaje == 'Lleno':
            return 'Full'
        return obj.tipo_viaje

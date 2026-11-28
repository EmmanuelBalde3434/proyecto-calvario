from django import forms
from django.db.models import Q

from .models import (
    AvisoViajeOperador,
    AvisoInicioERP,
    AutorizacionDocumentalSalida,
    CartaPorte,
    CartaPorteMercancia,
    CartaPorteUbicacion,
    BonoLiquidacion,
    BitacoraViajeOperador,
    CertificadoSelloDigital,
    ChecklistPreoperativo,
    ChecklistPreoperativoDetalle,
    CargaDiesel,
    ClienteFiscal,
    ClienteFiscalContacto,
    ClienteFiscalFormato,
    ContraReciboCliente,
    CuentaCorreoERP,
    DescuentoLiquidacion,
    Destino,
    Dolly,
    EstadoCuentaEnvio,
    Factura,
    FacturaConcepto,
    FolioFiscalERP,
    GastoViaje,
    Empresa,
    EstadoERP,
    LiquidacionViaje,
    MovimientoAlmacenRemolque,
    MemoERP,
    NominaOperador,
    NotaCreditoCobranza,
    Operador,
    PagoAbonoCobranza,
    ProgramacionHuamantla,
    ProgramacionRecolecta,
    ProgramacionRemolque,
    ProgramacionUnidad,
    PronosticoUnidad,
    ParadaAutorizada,
    PaisERP,
    PlantillaCorreoERP,
    ProductoMercancia,
    RegistroECM,
    RegistroVigilancia,
    Remolque,
    RendimientoDiesel,
    RutaMonitoreo,
    TipoCambioDiario,
    Unidad,
    Venta,
)
from . import disponibilidad

UBICACIONES_NO_DISPONIBLES = [
    'taller',
    'carga',
    'descarga',
    'almacen',
    'almacén',
    'lavadora',
    'seleccionadora',
    'desecho',
    'planta moldeadora',
    'proceso',
    'cargado',
    'taller mecánico',
    'taller mecanico',
]


class TipoCambioDiarioForm(forms.ModelForm):
    class Meta:
        model = TipoCambioDiario
        fields = ('fecha', 'moneda', 'tipo_cambio', 'fuente', 'observaciones')
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}),
            'tipo_cambio': forms.NumberInput(attrs={'step': '0.000001', 'min': '0'}),
            'observaciones': forms.Textarea(attrs={'rows': 2}),
        }


class AvisoInicioERPForm(forms.ModelForm):
    class Meta:
        model = AvisoInicioERP
        fields = (
            'titulo',
            'tipo',
            'mensaje',
            'fecha_evento',
            'url_accion',
            'texto_boton',
            'modulo_destino',
            'activo',
            'mostrar_desde',
            'mostrar_hasta',
        )
        widgets = {
            'fecha_evento': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'mostrar_desde': forms.DateInput(attrs={'type': 'date'}),
            'mostrar_hasta': forms.DateInput(attrs={'type': 'date'}),
            'mensaje': forms.Textarea(attrs={'rows': 4}),
        }


class EmpresaParametrosGeneralesForm(forms.ModelForm):
    class Meta:
        model = Empresa
        fields = (
            'rfc',
            'registro_patronal',
            'nombre',
            'nombre_comercial',
            'regimen_fiscal',
            'retencion_iva',
            'pais',
            'codigo_postal',
            'estado',
            'municipio',
            'localidad',
            'colonia',
            'calle',
            'numero_exterior',
            'numero_interior',
            'telefonos',
            'usuario_timbrado',
            'password_timbrado',
            'api_key_timbrado',
            'timbrar_pruebas',
            'varios_centros_imss',
            'solicitar_cambio_password',
            'dias_cambio_password',
            'usuarios_inactivos',
            'logo',
            'color_encabezado',
            'color_pie_pagina',
        )
        widgets = {
            'password_timbrado': forms.PasswordInput(render_value=True),
            'api_key_timbrado': forms.TextInput(attrs={'autocomplete': 'off'}),
            'color_encabezado': forms.TextInput(attrs={'type': 'color'}),
            'color_pie_pagina': forms.TextInput(attrs={'type': 'color'}),
        }
        labels = {
            'nombre': 'Nombre fiscal',
            'nombre_comercial': 'Nombre comercial',
            'rfc': 'RFC',
            'registro_patronal': 'Registro patronal',
            'usuario_timbrado': 'Usuario servicios de timbrado',
            'password_timbrado': 'Contraseña timbrado',
            'api_key_timbrado': 'API Key',
            'timbrar_pruebas': 'Timbrar de pruebas',
            'varios_centros_imss': 'Manejo de varios centros de trabajo IMSS',
            'solicitar_cambio_password': 'Solicitar cambio de contraseña al usuario',
            'dias_cambio_password': 'Cada cuántos días',
            'usuarios_inactivos': 'Usuarios inactivos',
            'color_encabezado': 'Color encabezado',
            'color_pie_pagina': 'Color pie de página',
        }


class PaisERPForm(forms.ModelForm):
    class Meta:
        model = PaisERP
        fields = ('codigo', 'nombre', 'moneda', 'origen_mercancia', 'activo')


class EstadoERPForm(forms.ModelForm):
    class Meta:
        model = EstadoERP
        fields = ('pais', 'codigo', 'nombre', 'abreviacion', 'activo')


class CuentaCorreoERPForm(forms.ModelForm):
    class Meta:
        model = CuentaCorreoERP
        fields = (
            'empresa',
            'tipo_cuenta',
            'plantilla',
            'servidor',
            'puerto',
            'usuario',
            'password',
            'seguridad',
            'remitente_nombre',
            'correo_respuesta',
            'activo',
        )
        widgets = {
            'password': forms.PasswordInput(render_value=True),
        }


class PlantillaCorreoERPForm(forms.ModelForm):
    class Meta:
        model = PlantillaCorreoERP
        fields = ('empresa', 'codigo', 'descripcion', 'tipo', 'asunto', 'contenido_html', 'activa')
        widgets = {
            'contenido_html': forms.Textarea(attrs={'rows': 14}),
        }


class MemoERPForm(forms.ModelForm):
    class Meta:
        model = MemoERP
        fields = ('solicitante', 'usuarios_destino', 'descripcion', 'fecha_inicio', 'hora_inicio', 'archivo', 'activa')
        widgets = {
            'usuarios_destino': forms.CheckboxSelectMultiple(),
            'descripcion': forms.Textarea(attrs={'rows': 4}),
            'fecha_inicio': forms.DateInput(attrs={'type': 'date'}),
            'hora_inicio': forms.TimeInput(attrs={'type': 'time'}),
        }


def remolques_disponibles_para_viaje():
    remolques_disponibles = [
        fila['recurso'].pk
        for fila in disponibilidad.filas_remolques()
        if fila['disponible'] and fila['color'] == 'success'
    ]
    return Remolque.objects.filter(pk__in=remolques_disponibles)


def liberar_recursos_programacion(programacion):
    programacion.liberar_recursos()


def estado_disponibilidad(obj):
    if isinstance(obj, Remolque):
        if obj.disponible:
            return 'Disponible', 'success'
        ubicacion = (obj.ubicacion_actual or '').lower()
        for palabra in UBICACIONES_NO_DISPONIBLES:
            if palabra in ubicacion:
                return 'Proceso', 'warning'
        return ('Disponible', 'success') if obj.disponible else ('No disponible', 'danger')

    if isinstance(obj, Operador):
        if obj.bloqueado:
            return 'Bloqueado', 'danger'
        return ('Disponible', 'success') if obj.disponible else ('No disponible', 'danger')

    if hasattr(obj, 'disponible'):
        return ('Disponible', 'success') if obj.disponible else ('No disponible', 'danger')

    return '', ''


class CodigoVerificacionOperadorForm(forms.Form):
    codigo = forms.CharField(
        label='Código de verificación',
        max_length=12,
        widget=forms.TextInput(attrs={'autocomplete': 'one-time-code'}),
    )

    def __init__(self, *args, aviso=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.aviso = aviso

    def clean_codigo(self):
        codigo = self.cleaned_data['codigo'].strip().upper()
        if not self.aviso:
            raise forms.ValidationError('No se encontró el aviso del viaje.')
        if self.aviso.codigo_verificado:
            raise forms.ValidationError('Este código ya fue usado.')
        if codigo != (self.aviso.codigo_verificacion or '').upper():
            raise forms.ValidationError('El código no es correcto.')
        return codigo


class AceptarViajeOperadorForm(forms.Form):
    latitud = forms.DecimalField(required=False, max_digits=10, decimal_places=7, widget=forms.HiddenInput())
    longitud = forms.DecimalField(required=False, max_digits=10, decimal_places=7, widget=forms.HiddenInput())


class RechazarViajeOperadorForm(forms.Form):
    motivo = forms.CharField(
        label='Motivo',
        widget=forms.Textarea(attrs={'rows': 4}),
    )
    latitud = forms.DecimalField(required=False, max_digits=10, decimal_places=7, widget=forms.HiddenInput())
    longitud = forms.DecimalField(required=False, max_digits=10, decimal_places=7, widget=forms.HiddenInput())


class ChecklistPreoperativoForm(forms.ModelForm):
    latitud = forms.DecimalField(required=False, max_digits=10, decimal_places=7, widget=forms.HiddenInput())
    longitud = forms.DecimalField(required=False, max_digits=10, decimal_places=7, widget=forms.HiddenInput())

    class Meta:
        model = ChecklistPreoperativo
        fields = ['latitud', 'longitud', 'kilometraje_unidad', 'observaciones_generales']
        widgets = {
            'observaciones_generales': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_kilometraje_unidad(self):
        kilometraje = self.cleaned_data.get('kilometraje_unidad')
        if kilometraje is None:
            raise forms.ValidationError('El kilometraje de la unidad es obligatorio.')
        return kilometraje


class PronosticoUnidadForm(forms.ModelForm):
    class Meta:
        model = PronosticoUnidad
        fields = [
            'unidad',
            'tipo_alerta',
            'mensaje',
            'operador_notificado',
            'fecha_limite',
            'km_reportado',
            'observaciones',
            'activo',
        ]
        widgets = {
            'fecha_limite': forms.DateInput(attrs={'type': 'date'}),
            'mensaje': forms.Textarea(attrs={'rows': 4}),
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }


class CargaDieselForm(forms.ModelForm):
    class Meta:
        model = CargaDiesel
        fields = [
            'tipo_movimiento',
            'area',
            'otra_area',
            'programacion_unidad',
            'unidad',
            'operador',
            'destino',
            'litros_cargados',
            'km_anterior',
            'km_actual',
            'llanta_auxiliar',
            'tiene_golpes',
            'golpes_unidad',
            'golpes_remolque',
            'golpes_dolly',
            'descripcion_golpes',
            'tablones_faltantes',
            'cantidad_tablones_faltantes',
            'trae_producto_devolucion',
            'descripcion_producto_devolucion',
            'documentos_entregados',
            'documentos_unidad',
            'documentos_remolque_1',
            'documentos_remolque_2',
            'documentos_dolly',
            'carpeta_documentos',
            'firma_recibido_operador',
            'observaciones',
        ]
        widgets = {
            'descripcion_golpes': forms.Textarea(attrs={'rows': 3}),
            'descripcion_producto_devolucion': forms.Textarea(attrs={'rows': 3}),
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['programacion_unidad'].required = False
        self.fields['km_anterior'].required = False
        self.fields['programacion_unidad'].queryset = ProgramacionUnidad.objects.select_related(
            'programacion_remolque',
            'programacion_remolque__venta',
            'unidad',
            'operador',
        ).order_by('-fecha_programacion')

    def clean(self):
        cleaned_data = super().clean()
        unidad = cleaned_data.get('unidad')
        km_anterior = cleaned_data.get('km_anterior')
        km_actual = cleaned_data.get('km_actual')
        area = cleaned_data.get('area')
        otra_area = cleaned_data.get('otra_area')
        documentos_seleccionados = any([
            cleaned_data.get('documentos_unidad'),
            cleaned_data.get('documentos_remolque_1'),
            cleaned_data.get('documentos_remolque_2'),
            cleaned_data.get('documentos_dolly'),
        ])
        if documentos_seleccionados:
            cleaned_data['documentos_entregados'] = True
        if unidad and km_anterior is None:
            cleaned_data['km_anterior'] = unidad.kilometraje_actual
            km_anterior = cleaned_data['km_anterior']
        programacion = cleaned_data.get('programacion_unidad')
        if programacion:
            cleaned_data['unidad'] = programacion.unidad
            cleaned_data['operador'] = programacion.operador
            programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
            venta = programacion_remolque.venta if programacion_remolque else None
            if venta and venta.destino:
                cleaned_data['destino'] = venta.destino
        if km_anterior is not None and km_actual is not None and km_actual < km_anterior:
            self.add_error('km_actual', 'El KM actual no puede ser menor al KM anterior.')
        if area == CargaDiesel.Area.OTRA and not (otra_area or '').strip():
            self.add_error('otra_area', 'Especifica el area cuando seleccionas Otra.')
        return cleaned_data


class RegistroECMForm(forms.ModelForm):
    class Meta:
        model = RegistroECM
        fields = [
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
        ]
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}),
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, bloquear_viaje=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['programacion_unidad'].required = False
        self.fields['unidad'].required = False
        self.fields['operador'].required = False
        self.fields['destino'].required = False
        self.fields['programacion_unidad'].queryset = ProgramacionUnidad.objects.select_related(
            'unidad',
            'operador',
            'programacion_remolque',
            'programacion_remolque__venta',
            'programacion_remolque__venta__destino',
        ).order_by('-fecha_programacion')
        if bloquear_viaje or self.instance.programacion_unidad_id:
            for campo in ('programacion_unidad', 'unidad', 'operador', 'destino'):
                self.fields[campo].disabled = True
                self.fields[campo].help_text = 'Se toma automaticamente del viaje programado.'

    def clean(self):
        cleaned_data = super().clean()
        programacion = cleaned_data.get('programacion_unidad')
        if programacion:
            cleaned_data['unidad'] = programacion.unidad
            cleaned_data['operador'] = programacion.operador
            programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
            venta = programacion_remolque.venta if programacion_remolque else None
            if venta and venta.destino:
                cleaned_data['destino'] = venta.destino
        if not cleaned_data.get('unidad'):
            self.add_error('unidad', 'Selecciona una unidad o una programacion de viaje.')
        return cleaned_data


class RendimientoDieselForm(forms.ModelForm):
    class Meta:
        model = RendimientoDiesel
        fields = [
            'litros_foraneos',
            'ticket_foraneo',
            'tolerancia_litros',
            'tolerancia_porcentaje',
            'precio_combustible_litro',
            'premio_nomina',
            'observaciones',
        ]
        widgets = {
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, carga_diesel=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.carga_diesel = carga_diesel


class RutaMonitoreoForm(forms.ModelForm):
    class Meta:
        model = RutaMonitoreo
        fields = [
            'programacion_unidad',
            'programacion_recolecta',
            'programacion_huamantla',
            'nombre',
            'url_google_maps',
            'instrucciones',
            'max_detencion_no_autorizada_min',
            'mensaje_detencion_no_autorizada',
            'activa',
            'permitir_avisos_ia',
        ]
        widgets = {
            'instrucciones': forms.Textarea(attrs={'rows': 3}),
            'mensaje_detencion_no_autorizada': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in ('programacion_unidad', 'programacion_recolecta', 'programacion_huamantla'):
            self.fields[campo].required = False
        self.fields['programacion_unidad'].queryset = ProgramacionUnidad.objects.select_related(
            'unidad',
            'operador',
            'programacion_remolque',
            'programacion_remolque__venta',
            'programacion_remolque__venta__destino',
        ).order_by('-fecha_programacion')
        self.fields['programacion_recolecta'].queryset = ProgramacionRecolecta.objects.select_related(
            'unidad',
            'remolque',
            'dolly',
            'operador',
        ).order_by('-fecha_programacion')
        self.fields['programacion_huamantla'].queryset = ProgramacionHuamantla.objects.select_related(
            'destino',
            'unidad',
            'remolque_1',
            'remolque_2',
            'dolly',
            'operador',
        ).order_by('-fecha_programacion')
        self.fields['programacion_unidad'].label = 'Programacion Reparto'
        self.fields['programacion_recolecta'].label = 'Programacion Recolecta'
        self.fields['programacion_huamantla'].label = 'Programacion Huamantla'

    def clean(self):
        cleaned_data = super().clean()
        asignadas = [
            cleaned_data.get('programacion_unidad'),
            cleaned_data.get('programacion_recolecta'),
            cleaned_data.get('programacion_huamantla'),
        ]
        if sum(1 for valor in asignadas if valor) != 1:
            raise forms.ValidationError('Selecciona exactamente una programacion: reparto, recolecta o Huamantla.')
        return cleaned_data


class ParadaAutorizadaForm(forms.ModelForm):
    class Meta:
        model = ParadaAutorizada
        fields = ['nombre', 'latitud', 'longitud', 'radio_metros', 'tiempo_autorizado_min', 'orden', 'observaciones']
        widgets = {
            'observaciones': forms.Textarea(attrs={'rows': 2}),
        }


class ClienteFiscalForm(forms.ModelForm):
    class Meta:
        model = ClienteFiscal
        fields = [
            'numero_cliente',
            'razon_social',
            'nombre_comercial',
            'rfc',
            'curp',
            'fecha_alta',
            'tipo_cliente',
            'moneda',
            'iva_cliente',
            'grupo',
            'sucursal',
            'operador_logistico',
            'aplicar_detalle_viaje_xml',
            'regimen_fiscal',
            'uso_cfdi',
            'correo_facturacion',
            'telefono',
            'celular',
            'domicilio_fiscal',
            'codigo_postal',
            'municipio',
            'estado',
            'pais',
            'localidad',
            'colonia',
            'calle',
            'numero_exterior',
            'numero_interior',
            'contacto',
            'forma_pago',
            'dias_credito',
            'limite_credito_pesos',
            'limite_credito_dolares',
            'saldo_facturado_pesos',
            'saldo_facturado_dolares',
            'viajes_pendientes_facturar_pesos',
            'viajes_pendientes_facturar_dolares',
            'limitar_viajes',
            'limite_facturas_vencidas',
            'banco_ordenante',
            'banco_ordenante_extranjero',
            'banco_rfc',
            'banco_no_cuenta',
            'frecuencia_estado_cuenta_dias',
            'enviar_estado_cuenta_cada',
            'enviar_estado_cuenta_a_partir_de',
            'activar_envio_seguimiento_viajes',
            'importar_ubicaciones',
            'importar_folio_manhattan',
            'mostrar_solo_id_origen',
            'valor_mercancia_moneda_xml',
            'no_equivalencia_idubicacion',
            'calculo_amortizacion',
            'excluir_condiciones_pago_xml',
            'short_name_sap',
            'integracion_icl_mazda',
            'correo_procesos',
            'edi_ups',
            'scac',
            'permitir_agrupar_conceptos_facturar',
            'ajustar_decimales_conceptos',
            'aplicar_detalle_concepto_xml',
            'desglosar_detalle_concepto_xml',
            'no_registro_identidad_fiscal',
            'desglosar_info_viaje_xml',
            'desglose_nombre_concepto',
            'desglose_descripcion_ruta',
            'desglose_fecha_viaje',
            'desglose_no_viaje_cliente',
            'desglose_observaciones_factura',
            'clave_tar',
            'distancia_distribuidora_cliente',
            'no_proveedor',
            'longitud',
            'latitud',
            'complemento',
            'clave_ifs',
            'descripcion_observacion',
            'archivo_observacion',
            'observaciones_cliente',
            'activo',
        ]
        widgets = {
            'domicilio_fiscal': forms.Textarea(attrs={'rows': 3}),
            'fecha_alta': forms.DateInput(attrs={'type': 'date'}),
            'enviar_estado_cuenta_a_partir_de': forms.DateInput(attrs={'type': 'date'}),
            'observaciones_cliente': forms.Textarea(attrs={'rows': 4}),
        }


class CertificadoSelloDigitalForm(forms.ModelForm):
    class Meta:
        model = CertificadoSelloDigital
        fields = [
            'empresa',
            'certificado',
            'llave_privada',
            'no_serie',
            'vigente_desde',
            'vigente_hasta',
            'password_llave',
            'activo',
            'observaciones',
        ]
        widgets = {
            'vigente_desde': forms.DateInput(attrs={'type': 'date'}),
            'vigente_hasta': forms.DateInput(attrs={'type': 'date'}),
            'password_llave': forms.PasswordInput(render_value=True),
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }


class FolioFiscalERPForm(forms.ModelForm):
    class Meta:
        model = FolioFiscalERP
        fields = [
            'empresa',
            'documento',
            'sucursal',
            'serie',
            'folio_inicial',
            'folio_actual',
            'folio_final',
            'aprobacion',
            'anio_aprobacion',
            'fecha_aprobacion',
            'estatus',
            'complemento_timbrado',
            'activo',
        ]
        widgets = {
            'fecha_aprobacion': forms.DateInput(attrs={'type': 'date'}),
        }


class PagoAbonoCobranzaForm(forms.ModelForm):
    class Meta:
        model = PagoAbonoCobranza
        fields = [
            'factura',
            'cliente',
            'tipo',
            'fecha',
            'moneda',
            'importe',
            'referencia_bancaria',
            'forma_pago',
            'estado',
            'observaciones',
        ]
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}),
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['factura'].queryset = Factura.objects.select_related('cliente_fiscal').order_by('-fecha_creacion')
        self.fields['cliente'].queryset = ClienteFiscal.objects.filter(activo=True).order_by('razon_social')


class NotaCreditoCobranzaForm(forms.ModelForm):
    class Meta:
        model = NotaCreditoCobranza
        fields = ['factura', 'cliente', 'folio', 'uuid', 'fecha', 'importe', 'motivo', 'estado']
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}),
            'motivo': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['factura'].queryset = Factura.objects.select_related('cliente_fiscal').order_by('-fecha_creacion')
        self.fields['cliente'].queryset = ClienteFiscal.objects.filter(activo=True).order_by('razon_social')


class ContraReciboClienteForm(forms.ModelForm):
    class Meta:
        model = ContraReciboCliente
        fields = ['cliente', 'facturas', 'folio', 'fecha', 'fecha_promesa_pago', 'estado', 'observaciones']
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}),
            'fecha_promesa_pago': forms.DateInput(attrs={'type': 'date'}),
            'facturas': forms.CheckboxSelectMultiple,
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cliente'].queryset = ClienteFiscal.objects.filter(activo=True).order_by('razon_social')
        self.fields['facturas'].queryset = Factura.objects.select_related('cliente_fiscal').order_by('-fecha_creacion')[:100]


class EstadoCuentaEnvioForm(forms.ModelForm):
    class Meta:
        model = EstadoCuentaEnvio
        fields = ['cliente', 'desde', 'hasta', 'correo_destino', 'archivo', 'estado', 'observaciones']
        widgets = {
            'desde': forms.DateInput(attrs={'type': 'date'}),
            'hasta': forms.DateInput(attrs={'type': 'date'}),
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cliente'].queryset = ClienteFiscal.objects.filter(activo=True).order_by('razon_social')


class ClienteFiscalFormatoForm(forms.ModelForm):
    class Meta:
        model = ClienteFiscalFormato
        fields = ['formato', 'tipo_proceso', 'activo']


class ClienteFiscalContactoForm(forms.ModelForm):
    class Meta:
        model = ClienteFiscalContacto
        fields = ['nombre', 'correo', 'telefonos', 'parametros_configurados', 'activo']
        widgets = {
            'parametros_configurados': forms.Textarea(attrs={'rows': 2}),
        }


class ProductoMercanciaForm(forms.ModelForm):
    class Meta:
        model = ProductoMercancia
        fields = ['nombre', 'descripcion', 'clave_sat', 'unidad_sat', 'peso_promedio', 'material_peligroso', 'embalaje', 'activo']
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 3}),
        }


class CartaPorteForm(forms.ModelForm):
    class Meta:
        model = CartaPorte
        fields = [
            'programacion_unidad',
            'cliente_fiscal',
            'destino',
            'tipo_cfdi',
            'tipo_traslado',
            'estado',
            'folio',
            'uuid',
            'xml',
            'pdf',
            'estatus_sat',
            'error_timbrado',
            'observaciones',
        ]
        widgets = {
            'error_timbrado': forms.Textarea(attrs={'rows': 3}),
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, bloquear_viaje=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['programacion_unidad'].queryset = ProgramacionUnidad.objects.select_related(
            'unidad',
            'operador',
            'programacion_remolque',
            'programacion_remolque__venta',
            'programacion_remolque__venta__destino',
        ).order_by('-fecha_programacion')
        self.fields['cliente_fiscal'].queryset = ClienteFiscal.objects.filter(activo=True).order_by('razon_social')
        if bloquear_viaje or self.instance.programacion_unidad_id:
            self.fields['programacion_unidad'].disabled = True


class CartaPorteMercanciaForm(forms.ModelForm):
    class Meta:
        model = CartaPorteMercancia
        fields = [
            'producto',
            'producto_texto',
            'descripcion',
            'cantidad',
            'unidad_medida',
            'peso',
            'valor_mercancia',
            'clave_producto_sat',
            'clave_unidad_sat',
            'material_peligroso',
            'embalaje',
            'observaciones',
        ]
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 3}),
            'observaciones': forms.Textarea(attrs={'rows': 2}),
        }


class CartaPorteUbicacionForm(forms.ModelForm):
    class Meta:
        model = CartaPorteUbicacion
        fields = [
            'tipo',
            'nombre',
            'rfc',
            'domicilio',
            'municipio',
            'estado',
            'codigo_postal',
            'latitud',
            'longitud',
            'fecha_hora_programada',
        ]
        widgets = {
            'domicilio': forms.Textarea(attrs={'rows': 3}),
            'fecha_hora_programada': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


class FacturaForm(forms.ModelForm):
    class Meta:
        model = Factura
        fields = [
            'programacion_unidad',
            'carta_porte',
            'cliente_fiscal',
            'rfc_cliente',
            'razon_social',
            'regimen_fiscal',
            'domicilio_fiscal',
            'uso_cfdi',
            'forma_pago',
            'metodo_pago',
            'moneda',
            'subtotal',
            'iva',
            'retenciones',
            'concepto',
            'descripcion_servicio',
            'uuid',
            'folio_interno',
            'serie',
            'estado',
            'xml',
            'pdf',
            'error_timbrado',
            'observaciones',
        ]
        widgets = {
            'domicilio_fiscal': forms.Textarea(attrs={'rows': 3}),
            'descripcion_servicio': forms.Textarea(attrs={'rows': 3}),
            'error_timbrado': forms.Textarea(attrs={'rows': 3}),
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, bloquear_viaje=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['programacion_unidad'].queryset = ProgramacionUnidad.objects.select_related(
            'unidad',
            'operador',
            'programacion_remolque',
            'programacion_remolque__venta',
            'programacion_remolque__venta__destino',
        ).order_by('-fecha_programacion')
        self.fields['cliente_fiscal'].queryset = ClienteFiscal.objects.filter(activo=True).order_by('razon_social')
        if self.instance.programacion_unidad_id:
            self.fields['carta_porte'].queryset = CartaPorte.objects.filter(programacion_unidad=self.instance.programacion_unidad)
        if bloquear_viaje or self.instance.programacion_unidad_id:
            self.fields['programacion_unidad'].disabled = True


class FacturaConceptoForm(forms.ModelForm):
    class Meta:
        model = FacturaConcepto
        fields = ['concepto', 'descripcion', 'cantidad', 'precio_unitario']
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 3}),
        }


class AutorizacionDocumentalSalidaForm(forms.ModelForm):
    class Meta:
        model = AutorizacionDocumentalSalida
        fields = ['motivo']
        widgets = {
            'motivo': forms.Textarea(attrs={'rows': 3}),
        }


class NominaOperadorForm(forms.ModelForm):
    class Meta:
        model = NominaOperador
        fields = [
            'observaciones',
        ]
        widgets = {
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }


class ChecklistPreoperativoDetalleForm(forms.ModelForm):
    ok = forms.TypedChoiceField(
        label='Estado',
        required=False,
        choices=(('', 'Pendiente'), ('true', '✓ Está bien'), ('false', '✕ Está mal')),
        coerce=lambda value: True if value == 'true' else False if value == 'false' else None,
        empty_value=None,
        widget=forms.RadioSelect(attrs={'class': 'quick-check-options'}),
    )

    class Meta:
        model = ChecklistPreoperativoDetalle
        fields = ['ok', 'observaciones', 'foto']
        widgets = {
            'observaciones': forms.Textarea(attrs={'rows': 2}),
        }


class BitacoraSalidaCentralForm(forms.ModelForm):
    latitud = forms.DecimalField(required=False, max_digits=10, decimal_places=7, widget=forms.HiddenInput())
    longitud = forms.DecimalField(required=False, max_digits=10, decimal_places=7, widget=forms.HiddenInput())

    class Meta:
        model = BitacoraViajeOperador
        fields = ['latitud', 'longitud', 'observaciones', 'foto']
        widgets = {
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }


class OperadorBitacoraNormaForm(forms.ModelForm):
    MOTIVOS_DETENCION = [
        ('Descanso', 'Descanso'),
        ('Comida', 'Comida'),
        ('Carga combustible', 'Carga combustible'),
        ('Revision mecanica', 'Revision mecanica'),
        ('Trafico / bloqueo', 'Trafico / bloqueo'),
        ('Espera cliente', 'Espera cliente'),
        ('Falla mecanica', 'Falla mecanica'),
        ('Otro', 'Otro'),
    ]
    CALIFICACIONES = [
        ('', '---------'),
        ('Bien', 'Bien'),
        ('Regular', 'Regular'),
        ('Mal', 'Mal'),
    ]

    latitud = forms.DecimalField(required=False, max_digits=10, decimal_places=7, widget=forms.HiddenInput())
    longitud = forms.DecimalField(required=False, max_digits=10, decimal_places=7, widget=forms.HiddenInput())
    motivo = forms.ChoiceField(label='Motivo de detencion / evento', choices=MOTIVOS_DETENCION, required=False)
    firma_recibido = forms.CharField(label='Nombre de quien recibe / firma producto', required=False, max_length=120)
    servicio_puntualidad = forms.ChoiceField(label='Puntualidad del servicio', choices=CALIFICACIONES, required=False)
    servicio_trato = forms.ChoiceField(label='Trato recibido', choices=CALIFICACIONES, required=False)
    servicio_producto = forms.ChoiceField(label='Producto / descarga sin problema', choices=CALIFICACIONES, required=False)

    class Meta:
        model = BitacoraViajeOperador
        fields = ['latitud', 'longitud', 'motivo', 'observaciones', 'foto']
        widgets = {
            'observaciones': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, tipo_evento='', **kwargs):
        super().__init__(*args, **kwargs)
        self.tipo_evento = tipo_evento
        if tipo_evento == 'parada':
            self.fields['motivo'].required = True
            self.fields['observaciones'].label = 'Observaciones de la detencion'
            for campo in ('firma_recibido', 'servicio_puntualidad', 'servicio_trato', 'servicio_producto'):
                self.fields.pop(campo, None)
        elif tipo_evento == 'reanudar':
            self.fields['motivo'].label = 'Motivo que termina'
            self.fields['observaciones'].label = 'Observaciones al reanudar'
            for campo in ('firma_recibido', 'servicio_puntualidad', 'servicio_trato', 'servicio_producto'):
                self.fields.pop(campo, None)
        elif tipo_evento in ('cliente', 'cierre'):
            self.fields['motivo'].label = 'Motivo / estado de llegada'
            self.fields['firma_recibido'].required = tipo_evento == 'cliente'
        elif tipo_evento == 'evaluacion':
            for campo in ('motivo', 'firma_recibido', 'foto'):
                self.fields.pop(campo, None)
            self.fields['observaciones'].label = 'Comentario general del servicio'
        else:
            for campo in ('firma_recibido', 'servicio_puntualidad', 'servicio_trato', 'servicio_producto'):
                self.fields.pop(campo, None)

    def observaciones_completas(self):
        partes = []
        observaciones = self.cleaned_data.get('observaciones')
        if observaciones:
            partes.append(f'Observaciones: {observaciones}')
        firma = self.cleaned_data.get('firma_recibido')
        if firma:
            partes.append(f'Firma / recibido por: {firma}')
        evaluacion = [
            ('Puntualidad', self.cleaned_data.get('servicio_puntualidad')),
            ('Trato', self.cleaned_data.get('servicio_trato')),
            ('Producto / descarga', self.cleaned_data.get('servicio_producto')),
        ]
        evaluacion = [f'{label}: {valor}' for label, valor in evaluacion if valor]
        if evaluacion:
            partes.append('Evaluacion servicio: ' + ' | '.join(evaluacion))
        return '\n'.join(partes)



class DestinoForm(forms.ModelForm):
    class Meta:
        model = Destino
        fields = [
            'destino',
            'kilometros',
            'tipo_viaje',
            'costo_viaje',
            'domicilio',
            'municipio',
            'estado',
            'codigo_postal',
            'pais',
            'latitud',
            'longitud',
            'cliente_relacionado',
            'horario_salida_convoy',
            'horario_llegada_acordada',
            'tiempo_descarga_acordada',
        ]
        widgets = {
            'domicilio': forms.Textarea(attrs={'rows': 3}),
            'horario_salida_convoy': forms.TimeInput(attrs={'type': 'time'}),
            'horario_llegada_acordada': forms.TimeInput(attrs={'type': 'time'}),
        }


class RemolqueForm(forms.ModelForm):
    class Meta:
        model = Remolque
        fields = [
            'numero_economico',
            'tipo_remolque',
            'tipo_caja',
            'placa',
            'permiso_federal',
            'permiso_full',
            'permiso_sct',
            'numero_permiso_sct',
            'ubicacion_actual',
        ]


ESTATUS_AREAS_NORMALES = [
    MovimientoAlmacenRemolque.Estatus.VACIO,
    MovimientoAlmacenRemolque.Estatus.PROCESO_CARGA,
    MovimientoAlmacenRemolque.Estatus.PROCESO_DESCARGA,
    MovimientoAlmacenRemolque.Estatus.CARGADO,
    MovimientoAlmacenRemolque.Estatus.PRONTO_LIBERARSE,
]

ESTATUS_TALLER = [
    MovimientoAlmacenRemolque.Estatus.PREVENTIVO_A,
    MovimientoAlmacenRemolque.Estatus.PREVENTIVO_B,
    MovimientoAlmacenRemolque.Estatus.PREVENTIVO_C,
    MovimientoAlmacenRemolque.Estatus.PREVENTIVO_D,
    MovimientoAlmacenRemolque.Estatus.PREVENTIVO_E,
    MovimientoAlmacenRemolque.Estatus.PREVENTIVO_F,
    MovimientoAlmacenRemolque.Estatus.CORRECTIVO,
    MovimientoAlmacenRemolque.Estatus.PRONTO_LIBERARSE,
    MovimientoAlmacenRemolque.Estatus.LIBERADO_TALLER,
]


class MovimientoAlmacenSupervisorForm(forms.ModelForm):
    class Meta:
        model = MovimientoAlmacenRemolque
        fields = ['remolque', 'area', 'estatus', 'hora_estimada_liberacion', 'observaciones']
        labels = {
            'area': 'Área asignada',
            'hora_estimada_liberacion': 'Hora estimada de liberación',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['remolque'].queryset = Remolque.objects.all().order_by('numero_economico')

    def clean(self):
        cleaned_data = super().clean()
        area = cleaned_data.get('area')
        estatus = cleaned_data.get('estatus')
        if area == MovimientoAlmacenRemolque.Area.TALLER_MECANICO:
            estatus_validos = ESTATUS_TALLER
        else:
            estatus_validos = ESTATUS_AREAS_NORMALES
        if estatus and estatus not in estatus_validos:
            self.add_error('estatus', 'Este estatus no corresponde al área seleccionada.')
        return cleaned_data


class MovimientoAlmacenAreaForm(forms.ModelForm):
    class Meta:
        model = MovimientoAlmacenRemolque
        fields = ['estatus', 'hora_estimada_liberacion', 'observaciones']
        labels = {
            'hora_estimada_liberacion': 'Hora estimada de liberación',
        }

    def __init__(self, *args, area=None, **kwargs):
        self.area = area
        super().__init__(*args, **kwargs)
        estatus_validos = ESTATUS_TALLER if area == MovimientoAlmacenRemolque.Area.TALLER_MECANICO else ESTATUS_AREAS_NORMALES
        self.fields['estatus'].choices = [
            choice
            for choice in MovimientoAlmacenRemolque.Estatus.choices
            if choice[0] in estatus_validos
        ]

    def clean(self):
        cleaned_data = super().clean()
        estatus = cleaned_data.get('estatus')
        estatus_validos = ESTATUS_TALLER if self.area == MovimientoAlmacenRemolque.Area.TALLER_MECANICO else ESTATUS_AREAS_NORMALES
        if estatus and estatus not in estatus_validos:
            self.add_error('estatus', 'Este estatus no corresponde a tu área.')
        return cleaned_data


class MovimientoAlmacenRemolqueForm(MovimientoAlmacenAreaForm):
    pass


class UnidadForm(forms.ModelForm):
    class Meta:
        model = Unidad
        fields = [
            'numero_economico',
            'tipo_unidad',
            'area_operativa',
            'placa',
            'kilometraje_actual',
            'permiso_federal',
            'permiso_full',
            'configuracion_vehicular',
            'permiso_sct',
            'numero_permiso_sct',
            'aseguradora',
            'poliza_responsabilidad_civil',
            'poliza_medio_ambiente',
        ]


class DollyForm(forms.ModelForm):
    class Meta:
        model = Dolly
        fields = ['numero_economico', 'placa']


class OperadorForm(forms.ModelForm):
    class Meta:
        model = Operador
        fields = [
            'nombre',
            'area_operativa',
            'usuario',
            'telefono',
            'correo',
            'rfc',
            'apodo_1028',
            'fecha_nacimiento',
            'foto_reconocimiento',
            'foto_licencia',
            'tipo_licencia',
            'numero_licencia',
            'fecha_vigencia_licencia',
            'contacto_emergencia',
            'telefono_emergencia',
            'pago_dia_nomina',
            'observaciones_operador',
            'documentos_pendientes_revision',
            'revisado_por_admin',
            'observaciones_revision_admin',
            'tuvo_accidente',
            'tipo_accidente',
            'costo_accidente',
            'pendiente_subir_seguridad_vial',
            'fecha_bloqueo_seguridad_vial',
            'observaciones_accidente',
            'licencia_federal',
            'medico_actualizado',
            'licencia_estatal',
            'bloqueado',
            'faltas_consecutivas',
            'fecha_ultimo_descanso',
        ]


class OperadorPortalForm(forms.ModelForm):
    class Meta:
        model = Operador
        fields = [
            'telefono',
            'correo',
            'apodo_1028',
            'fecha_nacimiento',
            'foto_reconocimiento',
            'contacto_emergencia',
            'telefono_emergencia',
            'observaciones_operador',
        ]
        widgets = {
            'observaciones_operador': forms.Textarea(attrs={'rows': 3}),
        }


class VentaForm(forms.ModelForm):
    class Meta:
        model = Venta
        fields = [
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
        ]


class ProgramacionRemolqueForm(forms.ModelForm):
    class Meta:
        model = ProgramacionRemolque
        fields = [
            'venta',
            'remolque_1',
            'remolque_2',
            'numero_remision',
            'numero_pedido',
            'numero_guia',
            'numero_vale_salida',
            'observaciones_almacen',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        remolques = remolques_disponibles_para_viaje()
        if self.instance.pk:
            remolques = Remolque.objects.filter(
                Q(disponible=True)
                | Q(pk=self.instance.remolque_1_id)
                | Q(pk=self.instance.remolque_2_id)
            )
        self.fields['remolque_1'].queryset = remolques.distinct()
        self.fields['remolque_2'].queryset = remolques.distinct()

    def clean(self):
        cleaned_data = super().clean()
        remolque_1 = cleaned_data.get('remolque_1')
        remolque_2 = cleaned_data.get('remolque_2')

        if remolque_1 and remolque_2 and remolque_1 == remolque_2:
            raise forms.ValidationError('No puedes seleccionar el mismo remolque dos veces.')

        disponibles = remolques_disponibles_para_viaje()
        if self.instance.pk:
            disponibles = Remolque.objects.filter(
                Q(pk__in=disponibles.values_list('pk', flat=True))
                | Q(pk=self.instance.remolque_1_id)
                | Q(pk=self.instance.remolque_2_id)
            )

        for remolque in (remolque_1, remolque_2):
            if remolque and not disponibles.filter(pk=remolque.pk).exists():
                raise forms.ValidationError('Este remolque no está disponible para viaje.')

        return cleaned_data


class ProgramacionUnidadForm(forms.ModelForm):
    class Meta:
        model = ProgramacionUnidad
        fields = [
            'programacion_remolque',
            'unidad',
            'dolly',
            'operador',
            'tipo_viaje',
            'numero_vale_cena',
            'observaciones_programacion',
            'estado',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        unidades = Unidad.objects.filter(pk__in=[
            fila['recurso'].pk for fila in disponibilidad.filas_unidades() if fila['disponible']
        ]).filter(area_operativa__in=[Unidad.AreaOperativa.REPARTO, Unidad.AreaOperativa.COMPARTIDA])
        dollys = Dolly.objects.filter(pk__in=[
            fila['recurso'].pk for fila in disponibilidad.filas_dollys() if fila['disponible']
        ])
        operadores = Operador.objects.filter(pk__in=[
            fila['recurso'].pk for fila in disponibilidad.filas_operadores() if fila['disponible']
        ]).filter(area_operativa__in=[Operador.AreaOperativa.REPARTO, Operador.AreaOperativa.COMPARTIDA])
        programaciones_remolque = ProgramacionRemolque.objects.select_related(
            'venta',
            'venta__destino',
            'remolque_1',
            'remolque_2',
        ).filter(programaciones_unidad_principales__isnull=True)

        if self.instance.pk:
            unidades = Unidad.objects.filter(Q(pk__in=unidades.values_list('pk', flat=True)) | Q(pk=self.instance.unidad_id))
            dollys = Dolly.objects.filter(Q(pk__in=dollys.values_list('pk', flat=True)) | Q(pk=self.instance.dolly_id))
            operadores = Operador.objects.filter(Q(pk__in=operadores.values_list('pk', flat=True)) | Q(pk=self.instance.operador_id))
            programaciones_remolque = ProgramacionRemolque.objects.select_related(
                'venta',
                'venta__destino',
                'remolque_1',
                'remolque_2',
            ).filter(
                Q(programaciones_unidad_principales__isnull=True)
                | Q(pk=self.instance.programacion_remolque_id)
                | Q(pk=self.instance.programacion_remolque_1_id)
            )

        self.fields['programacion_remolque'].label = 'Venta con remolque asignado'
        self.fields['programacion_remolque'].queryset = programaciones_remolque.distinct()
        self.fields['unidad'].queryset = unidades.distinct()
        self.fields['dolly'].queryset = dollys.distinct()
        self.fields['operador'].queryset = operadores.distinct()
        self.fields['unidad'].label_from_instance = self._unidad_label_pronostico

    def _es_recurso_actual(self, field_name, recurso):
        return bool(self.instance.pk and recurso and getattr(self.instance, f'{field_name}_id') == recurso.pk)

    def _alerta_pronostico_unidad(self, unidad):
        if not unidad:
            return None
        return PronosticoUnidad.objects.filter(
            unidad=unidad,
            activo=True,
            atendido=False,
        ).order_by('fecha_creacion').first()

    def _unidad_label_pronostico(self, unidad):
        etiqueta = str(unidad)
        alerta = self._alerta_pronostico_unidad(unidad)
        if alerta:
            estado = 'BLOQUEA' if alerta.bloquea_unidad else 'ALERTA'
            etiqueta = f'{etiqueta} | {estado}: {alerta.tipo_alerta}'
        return etiqueta

    def clean(self):
        cleaned_data = super().clean()
        unidad = cleaned_data.get('unidad')
        dolly = cleaned_data.get('dolly')
        operador = cleaned_data.get('operador')

        if (
            unidad
            and not disponibilidad.obtener_estado_disponibilidad_unidad(unidad)['disponible']
            and not self._es_recurso_actual('unidad', unidad)
        ):
            self.add_error('unidad', 'Esta unidad no está disponible para viaje.')

        alerta_unidad = self._alerta_pronostico_unidad(unidad)
        if alerta_unidad and alerta_unidad.bloquea_unidad and not self._es_recurso_actual('unidad', unidad):
            self.add_error('unidad', f'Unidad bloqueada por pronostico: {alerta_unidad.tipo_alerta}. Debe atenderse antes de programar.')

        if (
            unidad
            and unidad.area_operativa == Unidad.AreaOperativa.RECOLECTA
            and not self._es_recurso_actual('unidad', unidad)
        ):
            self.add_error(
                'unidad',
                'Esta unidad es de Recolecta. Para usarla en Reparto marca su area como Compartida.',
            )

        if (
            dolly
            and not disponibilidad.obtener_estado_disponibilidad_dolly(dolly)['disponible']
            and not self._es_recurso_actual('dolly', dolly)
        ):
            self.add_error('dolly', 'Este dolly no está disponible para viaje.')

        if operador:
            operador_actual = self._es_recurso_actual('operador', operador)
            if operador.area_operativa == Operador.AreaOperativa.RECOLECTA and not operador_actual:
                self.add_error(
                    'operador',
                    'Este operador es de Recolecta. Para usarlo en Reparto marca su area como Compartida.',
                )
            if not disponibilidad.obtener_estado_disponibilidad_operador(operador)['disponible'] and not operador_actual:
                self.add_error('operador', 'Este operador no está disponible para viaje.')
            if operador.bloqueado:
                self.add_error('operador', 'No se puede programar un operador bloqueado.')
            documentos_incompletos = (
                not operador.licencia_federal
                or not operador.medico_actualizado
                or not operador.licencia_estatal
            )
            if documentos_incompletos:
                self.add_error('operador', 'El operador no tiene documentos completos.')

        return cleaned_data

    def save(self, commit=True):
        if commit and self.instance.estado in (
            ProgramacionUnidad.Estado.CERRADO,
            ProgramacionUnidad.Estado.CANCELADO,
        ):
            liberar_recursos_programacion(self.instance)
        programacion = super().save(commit=commit)
        if commit and programacion.estado in (
            ProgramacionUnidad.Estado.CERRADO,
            ProgramacionUnidad.Estado.CANCELADO,
        ):
            liberar_recursos_programacion(programacion)
        return programacion


class ProgramacionRecolectaForm(forms.ModelForm):
    seccion = forms.ChoiceField(
        choices=[(str(numero), str(numero)) for numero in range(1, 34)] + [('Cono', 'Cono')],
        label='Sección',
    )

    class Meta:
        model = ProgramacionRecolecta
        fields = [
            'fecha_programacion',
            'seccion',
            'remolque',
            'unidad',
            'dolly',
            'operador',
            'carga_para_granja',
            'descripcion_carga_granja',
            'estado_operativo',
            'observaciones',
        ]
        labels = {
            'carga_para_granja': 'Qué lleva para la granja',
            'descripcion_carga_granja': 'Descripción adicional de carga',
            'estado_operativo': 'Estado operativo',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        remolques = remolques_disponibles_para_viaje()
        unidades = Unidad.objects.filter(pk__in=[
            fila['recurso'].pk for fila in disponibilidad.filas_unidades() if fila['disponible']
        ]).filter(area_operativa__in=[Unidad.AreaOperativa.RECOLECTA, Unidad.AreaOperativa.COMPARTIDA])
        operadores = Operador.objects.filter(pk__in=[
            fila['recurso'].pk for fila in disponibilidad.filas_operadores() if fila['disponible']
        ]).filter(area_operativa__in=[Operador.AreaOperativa.RECOLECTA, Operador.AreaOperativa.COMPARTIDA])
        dollys = Dolly.objects.filter(pk__in=[
            fila['recurso'].pk for fila in disponibilidad.filas_dollys() if fila['disponible']
        ])

        if self.instance.pk:
            remolques = Remolque.objects.filter(Q(pk__in=remolques.values_list('pk', flat=True)) | Q(pk=self.instance.remolque_id))
            unidades = Unidad.objects.filter(Q(pk__in=unidades.values_list('pk', flat=True)) | Q(pk=self.instance.unidad_id))
            operadores = Operador.objects.filter(Q(pk__in=operadores.values_list('pk', flat=True)) | Q(pk=self.instance.operador_id))
            if self.instance.dolly_id:
                dollys = Dolly.objects.filter(Q(pk__in=dollys.values_list('pk', flat=True)) | Q(pk=self.instance.dolly_id))

        self.fields['remolque'].queryset = remolques.distinct()
        self.fields['unidad'].queryset = unidades.distinct()
        self.fields['dolly'].queryset = dollys.distinct()
        self.fields['operador'].queryset = operadores.distinct()

    def _es_recurso_actual(self, field_name, recurso):
        return bool(self.instance.pk and recurso and getattr(self.instance, f'{field_name}_id') == recurso.pk)

    def clean(self):
        cleaned_data = super().clean()
        unidad = cleaned_data.get('unidad')
        operador = cleaned_data.get('operador')

        if (
            unidad
            and unidad.area_operativa == Unidad.AreaOperativa.REPARTO
            and not self._es_recurso_actual('unidad', unidad)
        ):
            self.add_error(
                'unidad',
                'Esta unidad es de Reparto. Para usarla en Recolecta marca su area como Compartida.',
            )

        if (
            operador
            and operador.area_operativa == Operador.AreaOperativa.REPARTO
            and not self._es_recurso_actual('operador', operador)
        ):
            self.add_error(
                'operador',
                'Este operador es de Reparto. Para usarlo en Recolecta marca su area como Compartida.',
            )

        return cleaned_data


class ProgramacionHuamantlaForm(forms.ModelForm):
    class Meta:
        model = ProgramacionHuamantla
        fields = [
            'fecha_programacion',
            'tipo_operacion',
            'tipo_viaje',
            'destino',
            'unidad',
            'remolque_1',
            'remolque_2',
            'dolly',
            'operador',
            'carga_salida',
            'carga_retorno',
            'descripcion_carga',
            'estado_operativo',
            'observaciones',
        ]
        labels = {
            'remolque_1': 'Remolque / Tolva 1',
            'remolque_2': 'Remolque / Tolva 2',
            'descripcion_carga': 'Descripción de carga',
            'estado_operativo': 'Estado operativo',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        remolques = remolques_disponibles_para_viaje()
        unidades = Unidad.objects.filter(pk__in=[
            fila['recurso'].pk for fila in disponibilidad.filas_unidades() if fila['disponible']
        ]).filter(area_operativa__in=[Unidad.AreaOperativa.TOLVAS, Unidad.AreaOperativa.COMPARTIDA])
        operadores = Operador.objects.filter(pk__in=[
            fila['recurso'].pk for fila in disponibilidad.filas_operadores() if fila['disponible']
        ]).filter(area_operativa__in=[Operador.AreaOperativa.TOLVAS, Operador.AreaOperativa.COMPARTIDA])
        dollys = Dolly.objects.filter(pk__in=[
            fila['recurso'].pk for fila in disponibilidad.filas_dollys() if fila['disponible']
        ])

        if self.instance.pk:
            remolques = Remolque.objects.filter(
                Q(pk__in=remolques.values_list('pk', flat=True))
                | Q(pk=self.instance.remolque_1_id)
                | Q(pk=self.instance.remolque_2_id)
            )
            unidades = Unidad.objects.filter(Q(pk__in=unidades.values_list('pk', flat=True)) | Q(pk=self.instance.unidad_id))
            operadores = Operador.objects.filter(Q(pk__in=operadores.values_list('pk', flat=True)) | Q(pk=self.instance.operador_id))
            if self.instance.dolly_id:
                dollys = Dolly.objects.filter(Q(pk__in=dollys.values_list('pk', flat=True)) | Q(pk=self.instance.dolly_id))

        self.fields['remolque_1'].queryset = remolques.distinct()
        self.fields['remolque_2'].queryset = remolques.distinct()
        self.fields['unidad'].queryset = unidades.distinct()
        self.fields['dolly'].queryset = dollys.distinct()
        self.fields['operador'].queryset = operadores.distinct()

    def clean(self):
        cleaned_data = super().clean()
        unidad = cleaned_data.get('unidad')
        operador = cleaned_data.get('operador')
        remolque_1 = cleaned_data.get('remolque_1')
        remolque_2 = cleaned_data.get('remolque_2')
        tipo_viaje = cleaned_data.get('tipo_viaje')
        dolly = cleaned_data.get('dolly')

        if remolque_1 and remolque_2 and remolque_1 == remolque_2:
            self.add_error('remolque_2', 'No puedes seleccionar el mismo remolque/tolva dos veces.')
        if unidad and unidad.area_operativa not in [Unidad.AreaOperativa.TOLVAS, Unidad.AreaOperativa.COMPARTIDA]:
            self.add_error('unidad', 'Esta unidad no es de Tolvas/Huamantla. Para usarla aqui marca su area como Compartida.')
        if operador and operador.area_operativa not in [Operador.AreaOperativa.TOLVAS, Operador.AreaOperativa.COMPARTIDA]:
            self.add_error('operador', 'Este operador no es de Tolvas/Huamantla. Para usarlo aqui marca su area como Compartida.')
        if tipo_viaje == ProgramacionHuamantla.TipoViaje.SENCILLO and (remolque_2 or dolly):
            self.add_error('tipo_viaje', 'Huamantla sencillo requiere 1 remolque/tolva, sin segundo remolque ni dolly.')
        if tipo_viaje == ProgramacionHuamantla.TipoViaje.FULL and (not remolque_2 or not dolly):
            self.add_error('tipo_viaje', 'Huamantla full requiere 2 remolques/tolvas y 1 dolly.')
        return cleaned_data


class RegistroVigilanciaSalidaForm(forms.ModelForm):
    class Meta:
        model = RegistroVigilancia
        fields = [
            'confirma_unidad',
            'confirma_remolque_1',
            'confirma_remolque_2',
            'confirma_dolly',
            'confirma_operador',
            'confirma_destino',
            'llanta_auxiliar_salida',
            'checklist_mecanico',
            'observaciones_salida',
        ]

    def __init__(self, *args, programacion=None, **kwargs):
        self.programacion = programacion
        super().__init__(*args, **kwargs)
        if programacion:
            programacion_remolque = None
            if hasattr(programacion, 'programacion_remolque'):
                programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
            elif hasattr(programacion, 'remolque'):
                programacion_remolque = programacion
            if not (
                programacion_remolque
                and (
                    getattr(programacion_remolque, 'remolque_id', None)
                    or getattr(programacion_remolque, 'remolque_1_id', None)
                )
            ):
                self.fields['confirma_remolque_1'].required = False
                self.fields['confirma_remolque_1'].help_text = 'No aplica si no hay remolque.'
            if not (programacion_remolque and getattr(programacion_remolque, 'remolque_2_id', None)):
                self.fields['confirma_remolque_2'].required = False
                self.fields['confirma_remolque_2'].help_text = 'No aplica si no hay segundo remolque.'
            if not getattr(programacion, 'dolly_id', None):
                self.fields['confirma_dolly'].required = False
                self.fields['confirma_dolly'].help_text = 'No aplica si no hay dolly.'

    def clean(self):
        cleaned_data = super().clean()
        programacion_remolque = None
        if self.programacion:
            if hasattr(self.programacion, 'programacion_remolque'):
                programacion_remolque = self.programacion.programacion_remolque or self.programacion.programacion_remolque_1
            elif hasattr(self.programacion, 'remolque'):
                programacion_remolque = self.programacion
            elif hasattr(self.programacion, 'remolque_1'):
                programacion_remolque = self.programacion

        obligatorios = [
            ('confirma_unidad', 'Debes confirmar la unidad.'),
            ('confirma_operador', 'Debes confirmar el operador.'),
            ('confirma_destino', 'Debes confirmar el destino.'),
            ('checklist_mecanico', 'Debes confirmar el checklist mecánico.'),
        ]
        if programacion_remolque and (
            getattr(programacion_remolque, 'remolque_id', None)
            or getattr(programacion_remolque, 'remolque_1_id', None)
        ):
            obligatorios.append(('confirma_remolque_1', 'Debes confirmar el remolque 1.'))
        if programacion_remolque and getattr(programacion_remolque, 'remolque_2_id', None):
            obligatorios.append(('confirma_remolque_2', 'Debes confirmar el remolque 2.'))
        if self.programacion and getattr(self.programacion, 'dolly_id', None):
            obligatorios.append(('confirma_dolly', 'Debes confirmar el dolly.'))

        for campo, mensaje in obligatorios:
            if not cleaned_data.get(campo):
                self.add_error(campo, mensaje)

        return cleaned_data


class RegistroVigilanciaRegresoForm(forms.ModelForm):
    class Meta:
        model = RegistroVigilancia
        fields = [
            'regreso_unidad',
            'regreso_remolque_1',
            'regreso_remolque_2',
            'regreso_dolly',
            'regreso_operador',
            'llanta_auxiliar_regreso',
            'trae_devolucion',
            'descripcion_devolucion',
            'trae_producto_regreso',
            'descripcion_producto_regreso',
            'observaciones_regreso',
        ]

    def __init__(self, *args, programacion=None, **kwargs):
        self.programacion = programacion
        super().__init__(*args, **kwargs)
        if programacion:
            programacion_remolque = None
            if hasattr(programacion, 'programacion_remolque'):
                programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
            elif hasattr(programacion, 'remolque'):
                programacion_remolque = programacion
            if not (
                programacion_remolque
                and (
                    getattr(programacion_remolque, 'remolque_id', None)
                    or getattr(programacion_remolque, 'remolque_1_id', None)
                )
            ):
                self.fields['regreso_remolque_1'].required = False
                self.fields['regreso_remolque_1'].help_text = 'No aplica si no hay remolque.'
            if not (programacion_remolque and getattr(programacion_remolque, 'remolque_2_id', None)):
                self.fields['regreso_remolque_2'].required = False
                self.fields['regreso_remolque_2'].help_text = 'No aplica si no hay segundo remolque.'
            if not getattr(programacion, 'dolly_id', None):
                self.fields['regreso_dolly'].required = False
                self.fields['regreso_dolly'].help_text = 'No aplica si no hay dolly.'

    def clean(self):
        cleaned_data = super().clean()
        return cleaned_data


class LiquidacionViajeForm(forms.ModelForm):
    class Meta:
        model = LiquidacionViaje
        fields = ['anticipo_entregado', 'total_comprobado', 'observaciones']
        labels = {
            'anticipo_entregado': 'Anticipo entregado',
            'total_comprobado': 'Total comprobado / pagado',
        }


class GastoViajeForm(forms.ModelForm):
    class Meta:
        model = GastoViaje
        fields = [
            'concepto',
            'concepto_otro',
            'monto',
            'requiere_comprobante',
            'comprobante',
            'estatus_gasto',
            'observaciones',
        ]
        labels = {
            'concepto_otro': 'Concepto específico si es Otros gastos',
            'estatus_gasto': 'Estatus del gasto',
        }


class GastoViajeOperadorForm(forms.ModelForm):
    class Meta:
        model = GastoViaje
        fields = [
            'concepto',
            'concepto_otro',
            'monto',
            'requiere_comprobante',
            'comprobante',
            'observaciones',
        ]
        labels = {
            'concepto_otro': 'Concepto específico si es Otros gastos',
        }


class DescuentoLiquidacionForm(forms.ModelForm):
    class Meta:
        model = DescuentoLiquidacion
        fields = ['concepto', 'monto', 'observaciones']


class BonoLiquidacionForm(forms.ModelForm):
    class Meta:
        model = BonoLiquidacion
        fields = ['concepto', 'monto', 'observaciones']


class SaldarLiquidacionForm(forms.Form):
    monto = forms.DecimalField(label='Monto pagado o comprobado', max_digits=10, decimal_places=2)
    observaciones = forms.CharField(label='Observaciones', widget=forms.Textarea, required=False)

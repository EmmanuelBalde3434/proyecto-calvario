from datetime import date, datetime, time, timedelta
from decimal import Decimal
import json
import math
import re
from urllib.parse import quote

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q, Sum
from django.db.models.deletion import ProtectedError
from django.forms import inlineformset_factory, modelformset_factory
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from . import disponibilidad
from .forms import (
    AceptarViajeOperadorForm,
    AutorizacionDocumentalSalidaForm,
    AvisoInicioERPForm,
    BitacoraSalidaCentralForm,
    BonoLiquidacionForm,
    CargaDieselForm,
    CartaPorteForm,
    CartaPorteMercanciaForm,
    CartaPorteUbicacionForm,
    CertificadoSelloDigitalForm,
    ChecklistPreoperativoDetalleForm,
    ChecklistPreoperativoForm,
    ClienteFiscalContactoForm,
    ClienteFiscalFormatoForm,
    ClienteFiscalForm,
    ContraReciboClienteForm,
    CodigoVerificacionOperadorForm,
    CuentaCorreoERPForm,
    DescuentoLiquidacionForm,
    DestinoForm,
    DollyForm,
    EmpresaParametrosGeneralesForm,
    EstadoERPForm,
    EstadoCuentaEnvioForm,
    GastoViajeForm,
    GastoViajeOperadorForm,
    FacturaConceptoForm,
    FacturaForm,
    FolioFiscalERPForm,
    LiquidacionViajeForm,
    MovimientoAlmacenAreaForm,
    MovimientoAlmacenRemolqueForm,
    MovimientoAlmacenSupervisorForm,
    MemoERPForm,
    NominaOperadorForm,
    NotaCreditoCobranzaForm,
    OperadorForm,
    OperadorBitacoraNormaForm,
    OperadorPortalForm,
    ParadaAutorizadaForm,
    PaisERPForm,
    PagoAbonoCobranzaForm,
    PlantillaCorreoERPForm,
    ProgramacionHuamantlaForm,
    ProgramacionRecolectaForm,
    ProgramacionRemolqueForm,
    ProgramacionUnidadForm,
    PronosticoUnidadForm,
    RegistroECMForm,
    RegistroVigilanciaRegresoForm,
    RegistroVigilanciaSalidaForm,
    RechazarViajeOperadorForm,
    RemolqueForm,
    RendimientoDieselForm,
    RutaMonitoreoForm,
    SaldarLiquidacionForm,
    TipoCambioDiarioForm,
    UnidadForm,
    VentaForm,
)
from .models import (
    AlertaIA,
    AutorizacionDocumentalSalida,
    AvisoInicioERP,
    AvisoInicioERPLeido,
    AvisoViajeOperador,
    BitacoraFlujoModuloIA,
    BitacoraViajeOperador,
    BitacoraFiscalDocumento,
    BonoLiquidacion,
    CargaDiesel,
    CanalWhatsAppIA,
    CartaPorte,
    CartaPorteMercancia,
    CartaPorteUbicacion,
    CasoOperacionIA,
    CertificadoSelloDigital,
    ChecklistPreoperativo,
    ChecklistPreoperativoDetalle,
    ClienteFiscal,
    ClienteFiscalContacto,
    ClienteFiscalFormato,
    ConfiguracionModuloEmpresa,
    ContraReciboCliente,
    CuentaCorreoERP,
    DescuentoLiquidacion,
    Destino,
    Dolly,
    Empresa,
    EstadoERP,
    EstadoCuentaEnvio,
    Factura,
    FacturaConcepto,
    FolioFiscalERP,
    FlujoModuloIA,
    GrupoOperacionIA,
    GastoViaje,
    LiquidacionViaje,
    MensajeWhatsAppIA,
    MemoERP,
    MemoERPAtencion,
    MovimientoAlmacenRemolque,
    NominaOperador,
    NotificacionERP,
    NotaCreditoCobranza,
    Operador,
    EventoMonitoreo,
    ParadaAutorizada,
    PaisERP,
    PagoAbonoCobranza,
    PlantillaCorreoERP,
    ProgramacionHuamantla,
    ProgramacionRecolecta,
    ProgramacionRemolque,
    ProgramacionUnidad,
    PronosticoUnidad,
    RegistroAsistenciaOperador,
    RegistroECM,
    RegistroVigilancia,
    Remolque,
    RendimientoDiesel,
    RutaMonitoreo,
    TipoCambioDiario,
    UbicacionOperador,
    Unidad,
    Venta,
)


MODULOS_MENSAJE_OPERADOR = {
    'Rendimiento',
    'Pronosticos',
    'Programacion Unidades y Operadores',
    'Monitoreo',
}


def empresa_principal():
    return Empresa.objects.filter(activa=True).order_by('nombre').first() or Empresa.objects.order_by('nombre').first()


def modulo_empresa_activo(slug):
    if not slug:
        return True
    empresa = empresa_principal()
    if not empresa:
        return True
    config = ConfiguracionModuloEmpresa.objects.filter(empresa=empresa, modulo=slug).only('activo').first()
    return True if config is None else config.activo


def configuracion_modulo_empresa(slug):
    empresa = empresa_principal()
    if not empresa:
        return None
    return ConfiguracionModuloEmpresa.objects.filter(empresa=empresa, modulo=slug).first()


def reglas_documentales_empresa():
    carta_config = configuracion_modulo_empresa(ConfiguracionModuloEmpresa.Modulo.CARTA_PORTE)
    factura_config = configuracion_modulo_empresa(ConfiguracionModuloEmpresa.Modulo.FACTURACION)
    carta_activa = modulo_empresa_activo(ConfiguracionModuloEmpresa.Modulo.CARTA_PORTE)
    factura_activa = modulo_empresa_activo(ConfiguracionModuloEmpresa.Modulo.FACTURACION)
    requiere_carta = carta_activa and (
        carta_config is None
        or carta_config.requiere_carta_porte
        or carta_config.obligatorio_para_salida
        or carta_config.bloquea_salida
    )
    requiere_factura = factura_activa and (
        factura_config is None
        or factura_config.requiere_factura
        or factura_config.obligatorio_para_salida
        or factura_config.bloquea_salida
    )
    return {
        'requiere_carta_porte': requiere_carta,
        'requiere_factura': requiere_factura,
        'bloquea_carta_porte': requiere_carta and (True if carta_config is None else carta_config.bloquea_salida),
        'bloquea_factura': requiere_factura and (True if factura_config is None else factura_config.bloquea_salida),
        'permite_excepcion': (
            (True if carta_config is None else carta_config.permite_excepcion)
            and (True if factura_config is None else factura_config.permite_excepcion)
        ),
    }


URL_MODULO_EMPRESA = {
    '/ventas/': ConfiguracionModuloEmpresa.Modulo.VENTAS,
    '/programacion-remolques/': ConfiguracionModuloEmpresa.Modulo.PROGRAMACION_REMOLQUES,
    '/programacion-unidades-operadores/': ConfiguracionModuloEmpresa.Modulo.PROGRAMACION_UNIDADES,
    '/programacion-recolecta/': ConfiguracionModuloEmpresa.Modulo.RECOLECTA,
    '/programacion-huamantla/': ConfiguracionModuloEmpresa.Modulo.HUAMANTLA,
    '/almacenes/': ConfiguracionModuloEmpresa.Modulo.ALMACENES,
    '/disponibilidad/': ConfiguracionModuloEmpresa.Modulo.DISPONIBILIDAD,
    '/vigilancia/': ConfiguracionModuloEmpresa.Modulo.VIGILANCIA,
    '/monitoreo/': ConfiguracionModuloEmpresa.Modulo.MONITOREO,
    '/carta-porte/': ConfiguracionModuloEmpresa.Modulo.CARTA_PORTE,
    '/facturacion/': ConfiguracionModuloEmpresa.Modulo.FACTURACION,
    '/cobranza/': ConfiguracionModuloEmpresa.Modulo.COBRANZA,
    '/gastos-liquidaciones/': ConfiguracionModuloEmpresa.Modulo.GASTOS_LIQUIDACIONES,
    '/nominas/': ConfiguracionModuloEmpresa.Modulo.NOMINAS,
    '/estacion-diesel/': ConfiguracionModuloEmpresa.Modulo.DIESEL,
    '/ecm/': ConfiguracionModuloEmpresa.Modulo.ECM,
    '/inteligencia-artificial/': ConfiguracionModuloEmpresa.Modulo.IA_ADMIN,
    '/historico-viajes/': ConfiguracionModuloEmpresa.Modulo.HISTORICO,
    '/nivel-servicio/': ConfiguracionModuloEmpresa.Modulo.NIVEL_SERVICIO,
    '/pronosticos/': ConfiguracionModuloEmpresa.Modulo.PRONOSTICOS,
}


def filtrar_modulos_empresa(modulos):
    visibles = []
    for modulo in modulos:
        slug = modulo.get('config_slug') or URL_MODULO_EMPRESA.get(modulo.get('url'))
        if modulo_empresa_activo(slug):
            visibles.append(modulo)
    return visibles


def filtrar_metricas_empresa(metricas):
    return [metrica for metrica in metricas if modulo_empresa_activo(URL_MODULO_EMPRESA.get(metrica.get('url')))]


CATALOGOS = {
    'destinos': {
        'titulo': 'Destinos',
        'model': Destino,
        'form': DestinoForm,
        'fields': [('destino', 'Destino'), ('kilometros', 'Kilómetros'), ('tipo_viaje', 'Tipo viaje'), ('costo_viaje', 'Costo del viaje')],
        'cancel_permission': 'core.can_cancelar_destino',
    },
    'remolques': {
        'titulo': 'Remolques',
        'model': Remolque,
        'form': RemolqueForm,
        'fields': [('numero_economico', 'Número económico'), ('tipo_remolque', 'Tipo remolque'), ('tipo_caja', 'Tipo caja'), ('placa', 'Placa'), ('permiso_federal', 'Permiso federal'), ('permiso_full', 'Permiso Full'), ('disponible', 'Disponible'), ('ubicacion_actual', 'Ubicación actual')],
        'block_permission': 'core.can_bloquear_remolque',
        'cancel_permission': 'core.can_cancelar_remolque',
        'availability_field': 'disponible',
    },
    'unidades': {
        'titulo': 'Unidades',
        'model': Unidad,
        'form': UnidadForm,
        'fields': [('numero_economico', 'Número económico'), ('tipo_unidad', 'Tipo unidad'), ('placa', 'Placa'), ('permiso_federal', 'Permiso federal'), ('permiso_full', 'Permiso Full'), ('disponible', 'Disponible')],
        'block_permission': 'core.can_bloquear_unidad',
        'cancel_permission': 'core.can_cancelar_unidad',
        'availability_field': 'disponible',
    },
    'dollys': {
        'titulo': 'Dollys',
        'model': Dolly,
        'form': DollyForm,
        'fields': [('numero_economico', 'Número económico'), ('placa', 'Placa'), ('disponible', 'Disponible')],
        'block_permission': 'core.can_bloquear_dolly',
        'cancel_permission': 'core.can_cancelar_dolly',
        'availability_field': 'disponible',
    },
    'operadores': {
        'titulo': 'Operadores',
        'model': Operador,
        'form': OperadorForm,
        'fields': [
            ('nombre', 'Nombre'),
            ('apodo_1028', 'Apodo / 10-28'),
            ('usuario', 'Usuario'),
            ('telefono', 'Teléfono'),
            ('correo', 'Correo'),
            ('edad', 'Edad'),
            ('tipo_licencia', 'Tipo licencia'),
            ('fecha_vigencia_licencia', 'Vigencia licencia'),
            ('estado_licencia', 'Estado licencia'),
            ('datos_actualizados_por_operador', 'Actualizado por operador'),
            ('tuvo_accidente', 'Tuvo accidente'),
            ('tipo_accidente', 'Tipo de accidente'),
            ('costo_accidente', 'Costo accidente'),
            ('pendiente_subir_seguridad_vial', 'Pendiente seguridad vial'),
            ('tiempo_bloqueado_seguridad_vial', 'Tiempo bloqueado seguridad vial'),
            ('documentos_pendientes_revision', 'Pendiente revisión'),
            ('licencia_federal', 'Licencia federal'),
            ('medico_actualizado', 'Médico actualizado'),
            ('licencia_estatal', 'Licencia estatal'),
            ('disponible', 'Disponible'),
            ('bloqueado', 'Bloqueado'),
        ],
        'block_permission': 'core.can_bloquear_operador',
        'unblock_permission': 'core.can_desbloquear_operador',
        'cancel_permission': 'core.can_cancelar_operador',
        'availability_field': 'disponible',
        'blocked_field': 'bloqueado',
    },
}


def sugerir_respuesta_whatsapp_ia(texto):
    texto_bajo = (texto or '').lower()
    lineas = [
        'Recibido. Para dar seguimiento necesito unidad, operador, ubicacion y evidencia si aplica.',
    ]
    if 'accidente' in texto_bajo or 'seguridad vial' in texto_bajo:
        lineas = [
            'Recibido Seguridad Vial.',
            'Confirmen ubicacion exacta, unidad, operador, fotos, si hay lesionados y si ya hay autoridad en sitio.',
            'No mover la unidad si hay lesionados o autoridad, salvo riesgo inmediato.',
            'Se debe registrar incidente y revisar bloqueo de unidad/operador.',
        ]
    elif 'detenido' in texto_bajo or 'parado' in texto_bajo or 'ruta' in texto_bajo:
        lineas = [
            'Recibido Monitoreo.',
            'Confirmen ubicacion, motivo de detencion, tiempo estimado y si requiere apoyo.',
            'Validar bitacora NOM-087 y estatus de vigilancia.',
        ]
    elif 'almacen' in texto_bajo or 'almacén' in texto_bajo or 'huevo' in texto_bajo:
        lineas = [
            'Recibido Almacen.',
            'Confirmen remolque, area, estatus, hora estimada de liberacion y observaciones.',
            'Si esta en proceso o cargado, debe permanecer no disponible.',
        ]
    elif 'medico' in texto_bajo or 'médico' in texto_bajo or 'incapacidad' in texto_bajo:
        lineas = [
            'Recibido area medica.',
            'Confirmen operador, motivo, vigencia del documento y si puede salir a viaje.',
            'Si no esta apto, bloquear salida y registrar motivo para asistencia/nomina.',
        ]
    return '\n'.join(lineas)


def canal_whatsapp_por_payload(value, contacto):
    phone_number_id = value.get('metadata', {}).get('phone_number_id', '')
    remitente = contacto.get('profile', {}).get('name', '') if contacto else ''
    telefono = contacto.get('wa_id', '') if contacto else ''
    canal = None
    if phone_number_id:
        canal = CanalWhatsAppIA.objects.filter(telefono_o_id=phone_number_id, activo=True).first()
    if not canal and telefono:
        canal = CanalWhatsAppIA.objects.filter(telefono_o_id=telefono, activo=True).first()
    if not canal:
        canal = CanalWhatsAppIA.objects.filter(nombre__iexact=remitente, activo=True).first()
    return canal


def registrar_mensaje_whatsapp_ia(value, message, contacto):
    message_id = message.get('id', '')
    if message_id and MensajeWhatsAppIA.objects.filter(whatsapp_message_id=message_id).exists():
        return None
    tipo = message.get('type', '')
    texto = ''
    if tipo == 'text':
        texto = message.get('text', {}).get('body', '')
    else:
        texto = f'Mensaje tipo {tipo} recibido. Revisar en WhatsApp.'
    canal = canal_whatsapp_por_payload(value, contacto)
    grupo = canal.grupo_operacion if canal else None
    remitente = contacto.get('profile', {}).get('name', '') if contacto else ''
    telefono = message.get('from') or (contacto.get('wa_id', '') if contacto else '')
    fecha_mensaje = None
    if message.get('timestamp'):
        fecha_mensaje = timezone.datetime.fromtimestamp(int(message['timestamp']), tz=timezone.get_current_timezone())
    sugerencia = sugerir_respuesta_whatsapp_ia(texto)
    caso = CasoOperacionIA.objects.create(
        grupo=grupo,
        modulo_relacionado='WhatsApp',
        remitente=remitente or telefono,
        mensaje_recibido=texto,
        respuesta_sugerida=sugerencia,
        accion_recomendada='Revisar, clasificar y responder desde operacion.',
        estado=CasoOperacionIA.Estado.SUGERIDO,
    )
    registro = MensajeWhatsAppIA.objects.create(
        canal=canal,
        grupo_operacion=grupo,
        remitente=remitente,
        telefono_remitente=telefono,
        whatsapp_message_id=message_id,
        tipo_mensaje=tipo,
        mensaje=texto,
        respuesta_sugerida=sugerencia,
        caso_generado=caso,
        procesado=True,
        fecha_mensaje=fecha_mensaje,
    )
    NotificacionERP.objects.create(
        modulo_destino='Admin',
        titulo='WhatsApp IA',
        mensaje=f'Nuevo mensaje de {remitente or telefono}: {texto[:180]}',
        tipo='Sirena',
        fecha_expiracion=timezone.now() + timedelta(minutes=3),
    )
    return registro


@csrf_exempt
def whatsapp_ia_webhook(request):
    if request.method == 'GET':
        verify_token = getattr(settings, 'WHATSAPP_VERIFY_TOKEN', '')
        mode = request.GET.get('hub.mode')
        token = request.GET.get('hub.verify_token')
        challenge = request.GET.get('hub.challenge')
        if mode == 'subscribe' and token == verify_token:
            return HttpResponse(challenge or '')
        return HttpResponse('Token invalido', status=403)
    if request.method != 'POST':
        return JsonResponse({'ok': False}, status=405)
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'json invalido'}, status=400)
    registros = 0
    for entry in payload.get('entry', []):
        for change in entry.get('changes', []):
            value = change.get('value', {})
            contacts = value.get('contacts', [])
            contacto = contacts[0] if contacts else {}
            for message in value.get('messages', []):
                if registrar_mensaje_whatsapp_ia(value, message, contacto):
                    registros += 1
    return JsonResponse({'ok': True, 'mensajes_registrados': registros})

AREAS_ALMACEN = {
    'andenes': {
        'nombre': MovimientoAlmacenRemolque.Area.ANDENES,
        'grupo': 'Andenes',
        'permiso': 'core.can_access_andenes',
    },
    'lavadora': {
        'nombre': MovimientoAlmacenRemolque.Area.LAVADORA,
        'grupo': 'Lavadora',
        'permiso': 'core.can_access_lavadora',
    },
    'seleccionadora': {
        'nombre': MovimientoAlmacenRemolque.Area.SELECCIONADORA,
        'grupo': 'Seleccionadora',
        'permiso': 'core.can_access_seleccionadora',
    },
    'almacen-huevo': {
        'nombre': MovimientoAlmacenRemolque.Area.ALMACEN_HUEVO,
        'grupo': 'Almacén de huevo',
        'permiso': 'core.can_access_almacen_huevo',
    },
    'almacen-empaque': {
        'nombre': MovimientoAlmacenRemolque.Area.ALMACEN_EMPAQUE,
        'grupo': 'Almacén de empaque',
        'permiso': 'core.can_access_almacen_empaque',
    },
    'desecho': {
        'nombre': MovimientoAlmacenRemolque.Area.DESECHO,
        'grupo': 'Desecho',
        'permiso': 'core.can_access_desecho',
    },
    'planta-moldeadora': {
        'nombre': MovimientoAlmacenRemolque.Area.PLANTA_MOLDEADORA,
        'grupo': 'Planta Moldeadora',
        'permiso': 'core.can_access_planta_moldeadora',
    },
    'taller-mecanico': {
        'nombre': MovimientoAlmacenRemolque.Area.TALLER_MECANICO,
        'grupo': 'Taller Mecánico',
        'permiso': 'core.can_access_taller_mecanico',
    },
    'cono': {
        'nombre': MovimientoAlmacenRemolque.Area.CONO,
        'grupo': 'Cono',
        'permiso': 'core.can_access_cono',
    },
    'sin-asignar': {
        'nombre': MovimientoAlmacenRemolque.Area.SIN_ASIGNAR,
        'grupo': 'Supervisor',
        'permiso': 'core.view_movimientoalmacenremolque',
    },
}

VENTA_COLUMNS = [('fecha', 'Fecha'), ('prioridad', 'Prioridad'), ('destino', 'Destino'), ('cliente', 'Cliente'), ('numero_cajas', 'Cajas'), ('piezas', 'Piezas'), ('peso', 'Peso'), ('tipo_producto', 'Tipo producto'), ('descripcion_producto', 'Descripción producto'), ('comentarios', 'Observaciones')]
PROGRAMACION_REMOLQUE_COLUMNS = [('venta_id', 'Venta ID'), ('venta_cliente', 'Cliente'), ('venta_destino', 'Destino'), ('remolque_1', 'Remolque 1'), ('remolque_2', 'Remolque 2'), ('numero_remision', 'Número remisión'), ('numero_pedido', 'Número pedido'), ('numero_guia', 'Número guía'), ('numero_vale_salida', 'Número vale salida'), ('observaciones_almacen', 'Observaciones almacén')]
PROGRAMACION_UNIDAD_COLUMNS = [('programacion_remolque_id', 'Programación Remolque ID'), ('cliente', 'Cliente'), ('destino', 'Destino'), ('remolque_1', 'Remolque 1'), ('remolque_2', 'Remolque 2'), ('unidad', 'Unidad'), ('dolly', 'Dolly'), ('operador', 'Operador'), ('tipo_viaje', 'Tipo viaje'), ('numero_vale_cena', 'Número vale cena'), ('observaciones_programacion', 'Observaciones programación'), ('estado', 'Estado')]
HISTORICO_COLUMNS = [
    ('fecha', 'Fecha'),
    ('prioridad', 'Prioridad'),
    ('destino', 'Destino'),
    ('cliente', 'Cliente'),
    ('cajas', 'Cajas'),
    ('piezas', 'Piezas'),
    ('peso', 'Peso'),
    ('tipo_producto', 'Tipo producto'),
    ('descripcion_producto', 'Descripción producto'),
    ('observaciones', 'Observaciones venta'),
    ('remolque_1', 'Remolque 1'),
    ('remolque_2', 'Remolque 2'),
    ('numero_remision', 'Número remisión'),
    ('numero_pedido', 'Número pedido'),
    ('numero_guia', 'Número guía'),
    ('numero_vale_salida', 'Número vale salida'),
    ('observaciones_almacen', 'Observaciones almacén'),
    ('unidad', 'Unidad'),
    ('dolly', 'Dolly'),
    ('operador', 'Operador'),
    ('tipo_viaje', 'Tipo viaje'),
    ('numero_vale_cena', 'Número vale cena'),
    ('observaciones_programacion', 'Observaciones programación'),
    ('carta_porte', 'Carta Porte'),
    ('folio_carta_porte', 'Folio Carta Porte'),
    ('uuid_carta_porte', 'UUID Carta Porte'),
    ('factura', 'Factura'),
    ('folio_factura', 'Folio Factura'),
    ('uuid_factura', 'UUID Factura'),
    ('estado_documental', 'Estado fiscal/documental'),
    ('estado', 'Estado'),
]
VIGILANCIA_COLUMNS = [
    ('fecha', 'Fecha'),
    ('destino', 'Destino'),
    ('cliente', 'Cliente'),
    ('remolque_1', 'Remolque 1'),
    ('remolque_2', 'Remolque 2'),
    ('unidad', 'Unidad'),
    ('dolly', 'Dolly'),
    ('operador', 'Operador'),
    ('tipo_viaje', 'Tipo viaje'),
    ('estado', 'Estado'),
    ('fecha_salida', 'Fecha salida'),
    ('fecha_regreso', 'Fecha regreso'),
    ('checklist_mecanico', 'Checklist mecánico'),
    ('llanta_auxiliar_salida', 'Llanta auxiliar salida'),
    ('llanta_auxiliar_regreso', 'Llanta auxiliar regreso'),
    ('devolucion', 'Devolución'),
    ('producto_regreso', 'Producto regreso'),
    ('observaciones_salida', 'Observaciones salida'),
    ('observaciones_regreso', 'Observaciones regreso'),
]
ECM_COLUMNS = [
    ('id', 'ID'),
    ('fecha', 'Fecha'),
    ('programacion_unidad_id', 'Programacion unidad ID'),
    ('unidad', 'Unidad'),
    ('operador', 'Operador'),
    ('destino', 'Destino'),
    ('km_recorridos_lectura', 'Kms. recorridos lectura'),
    ('litros_consumidos_lectura', 'Litros consumidos lectura'),
    ('kms_acumulados_odometro', 'Kms acum. odometro'),
    ('rendimiento_lectura', 'Rendimiento lectura'),
    ('max_rpm', 'MAX RPM'),
    ('cantidad_frenadas', 'Cantidad de frenadas'),
    ('velocidad_maxima', 'Velocidad maxima'),
    ('frenadas_panico', 'Frenadas de panico'),
    ('tiempo_exceso_velocidad', 'Tiempo de exceso de velocidad'),
    ('porcentaje_tiempo_exceso_velocidad', '% tiempo exc. vel.'),
    ('observaciones', 'Observaciones'),
]
RENDIMIENTO_COLUMNS = [
    ('fecha', 'Fecha'),
    ('unidad', 'Unidad'),
    ('operador', 'Nombre del operador'),
    ('destino', 'Destino'),
    ('tipo_viaje', 'Sencillo/Full/Torton'),
    ('litros_cargados', 'Litros cargados Diesel'),
    ('km_anterior', 'KM anterior'),
    ('km_actual', 'KM actual'),
    ('km_recorridos', 'KM recorridos Diesel'),
    ('litros_foraneos', 'Litros foraneos'),
    ('ticket_foraneo', 'Ticket foraneo'),
    ('litros_totales_fisico', 'Litros fisicos totales'),
    ('km_recorridos_lectura', 'Kms. recorridos lectura'),
    ('litros_consumidos_lectura', 'Litros consumidos lectura'),
    ('kms_acumulados_odometro', 'Kms acum. odometro'),
    ('rendimiento_lectura', 'Rendimiento lectura'),
    ('kms_recorridos_fisico', 'Kms. recorridos fisico'),
    ('litros_consumidos_fisico', 'Litros consumidos fisico'),
    ('rendimiento_fisico', 'Rendimiento fisico'),
    ('diferencia_kms_lectura_fisico', 'Dif. kms lectura vs fisico'),
    ('diferencia_litros_lectura_fisico', 'Dif. litros lectura vs fisico'),
    ('tolerancia_litros', 'Tolerancia litros'),
    ('tolerancia_porcentaje', 'Tolerancia %'),
    ('tolerancia_litros_total', 'Tolerancia total litros'),
    ('litros_faltantes_cobrables', 'Litros faltantes cobrables'),
    ('precio_combustible_litro', 'Precio combustible litro'),
    ('descuento_nomina', 'Descuento a nomina'),
    ('premio_nomina', 'Bono a nomina'),
    ('max_rpm', 'MAX RPM'),
    ('cantidad_frenadas', 'Cantidad de frenadas'),
    ('velocidad_maxima', 'Velocidad maxima'),
    ('frenadas_panico', 'Frenadas de panico'),
    ('tiempo_exceso_velocidad', 'Tiempo de exc. vel.'),
    ('porcentaje_tiempo_exceso_velocidad', '% tiempo exc. vel.'),
]
PROGRAMACION_RECOLECTA_COLUMNS = [
    ('fecha_programacion', 'Fecha'),
    ('seccion', 'Sección'),
    ('remolque', 'Remolque'),
    ('carga_para_granja', 'Qué lleva para la granja'),
    ('descripcion_carga_granja', 'Descripción adicional de carga'),
    ('unidad', 'Unidad'),
    ('operador', 'Operador'),
    ('estado_operativo', 'Estado operativo'),
    ('disponible', 'Disponible'),
    ('observaciones', 'Observaciones'),
]
ASIGNACION_ALMACEN_RECOLECTA_COLUMNS = [
    ('remolque', 'Remolque'),
    ('area', 'Area'),
    ('estatus', 'Estatus'),
    ('hora_estimada_liberacion', 'Hora estimada liberacion'),
    ('observaciones', 'Observaciones'),
    ('ultimo_usuario', 'Ultimo usuario'),
    ('ultima_actualizacion', 'Ultima actualizacion'),
]


CATALOGOS['destinos']['fields'].extend([
    ('domicilio', 'Domicilio'),
    ('municipio', 'Municipio'),
    ('estado', 'Estado'),
    ('codigo_postal', 'Codigo postal'),
    ('cliente_relacionado', 'Cliente relacionado'),
    ('horario_salida_convoy', 'Horario de salida convoy'),
    ('horario_llegada_acordada', 'Horario de llegada acordada'),
    ('tiempo_descarga_acordada', 'Tiempo de descarga acordada'),
])
CATALOGOS['unidades']['fields'].append(('kilometraje_actual', 'Kilometraje actual'))
CATALOGOS['unidades']['fields'].extend([
    ('configuracion_vehicular', 'Configuracion vehicular'),
    ('permiso_sct', 'Permiso SCT'),
    ('numero_permiso_sct', 'Numero permiso SCT'),
    ('aseguradora', 'Aseguradora'),
    ('poliza_responsabilidad_civil', 'Poliza RC'),
])
CATALOGOS['remolques']['fields'].extend([
    ('permiso_sct', 'Permiso SCT'),
    ('numero_permiso_sct', 'Numero permiso SCT'),
])
CATALOGOS['operadores']['fields'].extend([
    ('rfc', 'RFC'),
    ('numero_licencia', 'Numero licencia'),
])


def user_in_group(user, group_name):
    aliases = {
        'Almacén de huevo': ['Almacén de huevo', 'Almacen de huevo'],
        'Almacén de empaque': ['Almacén de empaque', 'Almacen de empaque'],
        'Programación': ['Programación', 'Programacion'],
        'Consulta / Dirección': ['Consulta / Dirección', 'Consulta / Direccion'],
        'Planta Moldeadora': ['Planta Moldeadora', 'Planta moldeadora'],
        'Taller Mecánico': ['Taller Mecánico', 'Taller Mecanico'],
        'Facturacion': ['Facturacion', 'Facturación'],
        'Facturación': ['Facturacion', 'Facturación'],
        'Carta Porte': ['Carta Porte'],
        'Andenes': ['Andenes'],
        'Cono': ['Cono'],
        'Gastos y Liquidaciones': ['Gastos y Liquidaciones'],
    }
    names = aliases.get(group_name, [group_name])
    return user.is_superuser or user.groups.filter(name__in=names).exists()


def user_in_any_group(user, group_names):
    return user.is_superuser or any(user_in_group(user, group_name) for group_name in group_names)


def require_groups(user, group_names):
    if not user_in_any_group(user, group_names):
        raise PermissionDenied('No tienes permiso para acceder a este módulo.')


def require_permission(user, permission):
    if not user.has_perm(permission):
        raise PermissionDenied('No tienes permiso para acceder a este módulo.')


def user_can_access_area(user, area_config, readonly=False):
    if user.is_superuser:
        return True
    if readonly and user_in_group(user, 'Consulta / Dirección'):
        return True
    return user.has_perm(area_config['permiso']) or user_in_group(user, area_config['grupo'])


def require_area_access(user, area_config, readonly=False):
    if not user_can_access_area(user, area_config, readonly=readonly):
        raise PermissionDenied('No tienes permiso para acceder a este módulo.')


def areas_visibles_para_usuario(user, readonly=False):
    return [
        {'slug': slug, **config}
        for slug, config in AREAS_ALMACEN.items()
        if user_can_access_area(user, config, readonly=readonly)
    ]


def movimientos_actuales():
    return disponibilidad.movimientos_actuales()


def color_movimiento_almacen(movimiento):
    return disponibilidad.color_movimiento_almacen(movimiento)


def preparar_movimiento_almacen(movimiento):
    return disponibilidad.preparar_movimiento_almacen(movimiento)


def movimiento_actual_de_remolque(remolque):
    return disponibilidad.movimiento_actual_de_remolque(remolque)


def movimientos_actuales_preparados():
    return disponibilidad.movimientos_actuales_preparados()


def catalog_permission(config, action):
    return f"core.{action}_{config['model']._meta.model_name}"


def catalog_permissions_for_user(user, config):
    carta = getattr(programacion, 'carta_porte', None)
    factura = getattr(programacion, 'factura', None)
    estado_documental = estado_documental_programacion(programacion)
    return {
        'view': user.has_perm(catalog_permission(config, 'view')),
        'add': user.has_perm(catalog_permission(config, 'add')),
        'change': user.has_perm(catalog_permission(config, 'change')),
        'delete': user.has_perm(catalog_permission(config, 'delete')),
        'block': bool(config.get('block_permission') and user.has_perm(config['block_permission'])),
        'unblock': bool(config.get('unblock_permission') and user.has_perm(config['unblock_permission'])),
        'cancel': bool(config.get('cancel_permission') and user.has_perm(config['cancel_permission'])),
    }


def excel_response(filename, columns, rows):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Datos'
    sheet.append([label for _field, label in columns])
    for row in rows:
        sheet.append([valor_excel(row.get(field, '')) for field, _label in columns])
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    workbook.save(response)
    return response


def valor_excel(valor):
    if valor is None:
        return ''
    if isinstance(valor, datetime):
        if timezone.is_aware(valor):
            valor = timezone.localtime(valor)
        return valor.replace(tzinfo=None)
    if isinstance(valor, time):
        return valor.replace(tzinfo=None)
    if hasattr(valor, '_meta'):
        return str(valor)
    return valor


def read_excel_rows(uploaded_file):
    workbook = load_workbook(uploaded_file, data_only=True)
    sheet = workbook.active
    headers = [cell.value for cell in next(sheet.iter_rows(min_row=1, max_row=1))]
    rows = []
    for excel_row in sheet.iter_rows(min_row=2, values_only=True):
        if any(excel_row):
            rows.append({str(headers[i]).strip().lower(): value for i, value in enumerate(excel_row) if headers[i]})
    return rows


def datos_historico(programacion):
    programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
    venta = programacion_remolque.venta if programacion_remolque else None
    remolque_1 = None
    remolque_2 = None
    if programacion_remolque:
        remolque_1 = programacion_remolque.remolque_1 or programacion_remolque.remolque
        remolque_2 = programacion_remolque.remolque_2
    carta = getattr(programacion, 'carta_porte', None)
    factura = getattr(programacion, 'factura', None)
    estado_documental = estado_documental_programacion(programacion)
    return {
        'fecha': venta.fecha if venta else '',
        'prioridad': venta.prioridad if venta else '',
        'destino': str(venta.destino) if venta and venta.destino else 'Sin venta',
        'cliente': venta.cliente if venta else 'Sin venta',
        'cajas': venta.numero_cajas if venta else '',
        'piezas': venta.piezas if venta else '',
        'peso': venta.peso if venta else '',
        'tipo_producto': venta.tipo_producto if venta else '',
        'descripcion_producto': venta.descripcion_producto if venta else '',
        'observaciones': venta.comentarios if venta else '',
        'remolque_1': str(remolque_1) if remolque_1 else 'Sin remolque',
        'remolque_2': str(remolque_2) if remolque_2 else 'Sin segundo remolque',
        'numero_remision': programacion_remolque.numero_remision if programacion_remolque else '',
        'numero_pedido': programacion_remolque.numero_pedido if programacion_remolque else '',
        'numero_guia': programacion_remolque.numero_guia if programacion_remolque else '',
        'numero_vale_salida': programacion_remolque.numero_vale_salida if programacion_remolque else '',
        'observaciones_almacen': programacion_remolque.observaciones_almacen if programacion_remolque else '',
        'unidad': str(programacion.unidad) if programacion.unidad else 'Sin unidad',
        'dolly': str(programacion.dolly) if programacion.dolly else 'Sin dolly',
        'operador': str(programacion.operador) if programacion.operador else 'Sin operador',
        'tipo_viaje': programacion.tipo_viaje,
        'numero_vale_cena': programacion.numero_vale_cena,
        'observaciones_programacion': programacion.observaciones_programacion,
        'carta_porte': carta.estado if carta else 'No',
        'folio_carta_porte': carta.folio if carta else '',
        'uuid_carta_porte': carta.uuid if carta else '',
        'factura': factura.estado if factura else 'No',
        'folio_factura': factura.folio_interno if factura else '',
        'uuid_factura': factura.uuid if factura else '',
        'estado_documental': 'Autorizado' if estado_documental['autorizado'] else 'Pendiente',
        'estado': programacion.estado,
    }


def venta_de_programacion(programacion):
    programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
    return programacion_remolque.venta if programacion_remolque else None


def destino_de_programacion(programacion):
    venta = venta_de_programacion(programacion)
    return venta.destino if venta and venta.destino else None


def cliente_fiscal_para_venta(venta):
    if not venta or not venta.cliente:
        return None
    return ClienteFiscal.objects.filter(
        Q(razon_social__iexact=venta.cliente)
        | Q(nombre_comercial__iexact=venta.cliente)
    ).first()


def crear_bitacora_fiscal(accion, user=None, carta_porte=None, factura=None, antes='', despues='', observaciones=''):
    BitacoraFiscalDocumento.objects.create(
        carta_porte=carta_porte,
        factura=factura,
        usuario=user if user and user.is_authenticated else None,
        accion=accion,
        antes=antes,
        despues=despues,
        observaciones=observaciones,
    )


def obtener_o_crear_carta_porte(programacion, user=None):
    venta = venta_de_programacion(programacion)
    destino = destino_de_programacion(programacion)
    carta, creada = CartaPorte.objects.get_or_create(
        programacion_unidad=programacion,
        defaults={
            'cliente_fiscal': cliente_fiscal_para_venta(venta),
            'destino': destino,
            'tipo_traslado': programacion.tipo_viaje,
            'usuario_genero': user if user and user.is_authenticated else None,
        },
    )
    if creada:
        crear_bitacora_fiscal('Creacion Carta Porte', user=user, carta_porte=carta, observaciones='Creada desde viaje programado.')
        if venta:
            CartaPorteMercancia.objects.create(
                carta_porte=carta,
                producto_texto=venta.tipo_producto or 'Mercancia',
                descripcion=venta.descripcion_producto,
                cantidad=Decimal(str(venta.numero_cajas or 0)),
                unidad_medida='Caja',
                peso=venta.peso,
            )
        if destino:
            CartaPorteUbicacion.objects.create(
                carta_porte=carta,
                tipo=CartaPorteUbicacion.TipoUbicacion.DESTINO,
                nombre=str(destino),
                domicilio=destino.domicilio,
                municipio=destino.municipio,
                estado=destino.estado,
                codigo_postal=destino.codigo_postal,
                latitud=destino.latitud,
                longitud=destino.longitud,
            )
    return carta


def obtener_o_crear_factura(programacion, user=None):
    venta = venta_de_programacion(programacion)
    destino = destino_de_programacion(programacion)
    cliente = cliente_fiscal_para_venta(venta)
    carta = getattr(programacion, 'carta_porte', None)
    subtotal = destino.costo_viaje if destino and destino.costo_viaje else Decimal('0')
    factura, creada = Factura.objects.get_or_create(
        programacion_unidad=programacion,
        defaults={
            'carta_porte': carta,
            'cliente_fiscal': cliente,
            'rfc_cliente': cliente.rfc if cliente else '',
            'razon_social': cliente.razon_social if cliente else (venta.cliente if venta else ''),
            'regimen_fiscal': cliente.regimen_fiscal if cliente else '',
            'domicilio_fiscal': cliente.domicilio_fiscal if cliente else '',
            'uso_cfdi': cliente.uso_cfdi if cliente else '',
            'subtotal': subtotal,
            'iva': subtotal * Decimal('0.16') if subtotal else Decimal('0'),
            'descripcion_servicio': f'Servicio de transporte {destino or ""}'.strip(),
            'usuario_genero': user if user and user.is_authenticated else None,
        },
    )
    if creada:
        crear_bitacora_fiscal('Creacion factura', user=user, factura=factura, observaciones='Creada desde viaje programado.')
        if subtotal:
            FacturaConcepto.objects.create(
                factura=factura,
                concepto=Factura.ConceptoBase.SERVICIO_TRANSPORTE,
                descripcion=f'Servicio de transporte {destino or ""}'.strip(),
                cantidad=Decimal('1'),
                precio_unitario=subtotal,
            )
    return factura


def estado_documental_programacion(programacion):
    reglas = reglas_documentales_empresa()
    carta = getattr(programacion, 'carta_porte', None)
    factura = getattr(programacion, 'factura', None)
    carta_estado = carta.estado if carta else ('Pendiente' if reglas['requiere_carta_porte'] else CartaPorte.Estado.NO_REQUERIDA)
    factura_estado = factura.estado if factura else ('Pendiente' if reglas['requiere_factura'] else Factura.Estado.NO_REQUERIDA)
    carta_ok = (
        not reglas['requiere_carta_porte']
        or bool(carta and carta.estado in (CartaPorte.Estado.VALIDADA, CartaPorte.Estado.TIMBRADA, CartaPorte.Estado.NO_REQUERIDA))
    )
    factura_ok = (
        not reglas['requiere_factura']
        or bool(factura and factura.estado in (Factura.Estado.VALIDADA, Factura.Estado.TIMBRADA, Factura.Estado.NO_REQUERIDA))
    )
    faltantes = []
    bloqueantes = []
    if reglas['requiere_carta_porte'] and not carta:
        faltantes.append('Falta Carta Porte')
        if reglas['bloquea_carta_porte']:
            bloqueantes.append('Falta Carta Porte')
    elif reglas['requiere_carta_porte'] and carta.validar_datos_requeridos():
        faltantes_carta = carta.validar_datos_requeridos()
        faltantes.extend(faltantes_carta)
        if reglas['bloquea_carta_porte']:
            bloqueantes.extend(faltantes_carta)
    if reglas['requiere_factura'] and not factura:
        faltantes.append('Falta factura')
        if reglas['bloquea_factura']:
            bloqueantes.append('Falta factura')
    elif reglas['requiere_factura'] and factura.validar_datos_requeridos():
        faltantes_factura = factura.validar_datos_requeridos()
        faltantes.extend(faltantes_factura)
        if reglas['bloquea_factura']:
            bloqueantes.extend(faltantes_factura)
    excepcion = AutorizacionDocumentalSalida.objects.filter(programacion_unidad=programacion, activa=True).first()
    autorizado = not bloqueantes or (bool(excepcion) and reglas['permite_excepcion'])
    if autorizado and not faltantes:
        color = 'success'
    elif excepcion and reglas['permite_excepcion']:
        color = 'warning'
    else:
        color = 'danger' if bloqueantes else 'warning'
    return {
        'carta': carta,
        'factura': factura,
        'carta_estado': carta_estado,
        'factura_estado': factura_estado,
        'carta_ok': carta_ok,
        'factura_ok': factura_ok,
        'autorizado': autorizado,
        'color': color,
        'faltantes': faltantes,
        'bloqueantes': bloqueantes,
        'excepcion': excepcion,
        'reglas': reglas,
    }


def adjuntar_estado_documental(programaciones):
    for programacion in programaciones:
        programacion.estado_documental = estado_documental_programacion(programacion)
    return programaciones


def timbrado_configurado():
    return bool(
        getattr(settings, 'FACTURACION_API_ENABLED', False)
        and getattr(settings, 'FACTURACION_PROVIDER', '')
        and getattr(settings, 'FACTURACION_API_URL', '')
        and getattr(settings, 'FACTURACION_API_KEY', '')
    )


def formato_hora_evento(evento):
    if not evento:
        return ''
    return timezone.localtime(evento.fecha_hora).strftime('%H:%M')


def formato_hora(valor):
    if not valor:
        return ''
    return valor.strftime('%H:%M')


def formato_duracion(valor):
    if not valor:
        return ''
    total_minutos = int(valor.total_seconds() // 60)
    horas, minutos = divmod(max(total_minutos, 0), 60)
    if horas:
        return f'{horas} h {minutos} min'
    return f'{minutos} min'


def evento_bitacora_nivel(programacion, tipo_evento):
    eventos = BitacoraViajeOperador.objects.filter(
        programacion_unidad=programacion,
        tipo_evento=tipo_evento,
    ).order_by('fecha_hora')
    if tipo_evento == BitacoraViajeOperador.TipoEvento.LLEGADA_CLIENTE:
        eventos = eventos.exclude(observaciones__icontains='Evaluacion servicio')
    return eventos.first()


def evaluar_hora(evento, hora_acordada):
    if not hora_acordada:
        return 'pendiente', 'Sin horario acordado'
    if not evento:
        return 'pendiente', 'Sin registro operador'
    hora_real = timezone.localtime(evento.fecha_hora).time()
    if hora_real <= hora_acordada:
        return 'cumple', 'Cumple'
    return 'no_cumple', 'No cumple'


def evaluar_descarga(llegada_cliente, salida_cliente, tiempo_acordado):
    if not tiempo_acordado:
        return 'pendiente', 'Sin tiempo acordado', None
    if not llegada_cliente or not salida_cliente:
        return 'pendiente', 'Sin llegada o salida de cliente', None
    tiempo_real = salida_cliente.fecha_hora - llegada_cliente.fecha_hora
    if tiempo_real <= tiempo_acordado:
        return 'cumple', 'Cumple', tiempo_real
    return 'no_cumple', 'No cumple', tiempo_real


def datos_nivel_servicio(programacion):
    datos = datos_historico(programacion)
    programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
    venta = programacion_remolque.venta if programacion_remolque else None
    destino = venta.destino if venta and venta.destino else None

    salida_central = evento_bitacora_nivel(programacion, BitacoraViajeOperador.TipoEvento.SALIDA_CENTRAL)
    llegada_cliente = evento_bitacora_nivel(programacion, BitacoraViajeOperador.TipoEvento.LLEGADA_CLIENTE)
    salida_cliente = evento_bitacora_nivel(programacion, BitacoraViajeOperador.TipoEvento.RETORNO)

    salida_estado, salida_texto = evaluar_hora(
        salida_central,
        getattr(destino, 'horario_salida_convoy', None),
    )
    llegada_estado, llegada_texto = evaluar_hora(
        llegada_cliente,
        getattr(destino, 'horario_llegada_acordada', None),
    )
    descarga_estado, descarga_texto, descarga_real = evaluar_descarga(
        llegada_cliente,
        salida_cliente,
        getattr(destino, 'tiempo_descarga_acordada', None),
    )
    estados = [salida_estado, llegada_estado, descarga_estado]
    if 'no_cumple' in estados:
        estado_general = 'no_cumple'
        estado_texto = 'No cumple'
        row_class = 'nivel-no-cumple'
    elif all(estado == 'cumple' for estado in estados):
        estado_general = 'cumple'
        estado_texto = 'Cumple'
        row_class = 'nivel-cumple'
    else:
        estado_general = 'pendiente'
        estado_texto = 'Pendiente'
        row_class = 'nivel-pendiente'

    return {
        **datos,
        'programacion': programacion,
        'horario_salida_convoy': formato_hora(getattr(destino, 'horario_salida_convoy', None)),
        'salida_central_real': formato_hora_evento(salida_central),
        'salida_estado': salida_estado,
        'salida_texto': salida_texto,
        'horario_llegada_acordada': formato_hora(getattr(destino, 'horario_llegada_acordada', None)),
        'llegada_cliente_real': formato_hora_evento(llegada_cliente),
        'llegada_estado': llegada_estado,
        'llegada_texto': llegada_texto,
        'tiempo_descarga_acordada': formato_duracion(getattr(destino, 'tiempo_descarga_acordada', None)),
        'tiempo_descarga_real': formato_duracion(descarga_real),
        'salida_cliente_real': formato_hora_evento(salida_cliente),
        'descarga_estado': descarga_estado,
        'descarga_texto': descarga_texto,
        'estado_general': estado_general,
        'estado_texto': estado_texto,
        'row_class': row_class,
    }


def resumen_nivel_servicio_mes():
    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)
    programaciones = query_programaciones_completas().filter(fecha_programacion__date__gte=inicio_mes)
    total = programaciones.count()
    cumplidos = 0
    no_cumplidos = 0
    pendientes = 0
    vigilancia_resumen = {
        'programadas': 0,
        'en_viaje': 0,
        'regresadas': 0,
        'sin_salida': 0,
    }
    for programacion in programaciones:
        estado = datos_nivel_servicio(programacion)['estado_general']
        if estado == 'cumple':
            cumplidos += 1
        elif estado == 'no_cumple':
            no_cumplidos += 1
        else:
            pendientes += 1
    porcentaje = 0 if total == 0 else round((cumplidos / total) * 100, 1)
    return {
        'total': total,
        'cumplidos': cumplidos,
        'no_cumplidos': no_cumplidos,
        'pendientes': pendientes,
        'porcentaje': porcentaje,
    }


def query_programaciones_completas():
    return ProgramacionUnidad.objects.select_related(
        'programacion_remolque',
        'programacion_remolque__venta',
        'programacion_remolque__venta__destino',
        'programacion_remolque__remolque',
        'programacion_remolque__remolque_1',
        'programacion_remolque__remolque_2',
        'programacion_remolque_1',
        'programacion_remolque_1__venta',
        'programacion_remolque_1__venta__destino',
        'programacion_remolque_1__remolque',
        'programacion_remolque_1__remolque_1',
        'programacion_remolque_1__remolque_2',
        'unidad',
        'dolly',
        'operador',
        'registro_vigilancia',
        'carta_porte',
        'factura',
        'factura__carta_porte',
    )


def registro_vigilancia(programacion):
    try:
        return programacion.registro_vigilancia
    except RegistroVigilancia.DoesNotExist:
        return None


def adjuntar_registro_vigilancia(programaciones):
    programaciones = list(programaciones)
    for programacion in programaciones:
        programacion.registro_vigilancia_seguro = registro_vigilancia(programacion)
    return programaciones


def adjuntar_estado_liquidacion(programaciones):
    programaciones = list(programaciones)
    for programacion in programaciones:
        programacion.liquidacion_viaje_segura = liquidacion_para_programacion(programacion)
        programacion.liquidacion_color_texto = liquidacion_color_texto(programacion.liquidacion_viaje_segura)
        if programacion.operador_id:
            programacion.estado_liquidacion_operador = disponibilidad.obtener_estado_liquidacion_operador(programacion.operador)
        else:
            programacion.estado_liquidacion_operador = None
    return programaciones


def datos_vigilancia(programacion):
    datos = datos_historico(programacion)
    registro = registro_vigilancia(programacion)
    return {
        'fecha': datos['fecha'],
        'destino': datos['destino'],
        'cliente': datos['cliente'],
        'remolque_1': datos['remolque_1'],
        'remolque_2': datos['remolque_2'],
        'unidad': datos['unidad'],
        'dolly': datos['dolly'],
        'operador': datos['operador'],
        'tipo_viaje': datos['tipo_viaje'],
        'estado': datos['estado'],
        'fecha_salida': registro.fecha_salida if registro else '',
        'fecha_regreso': registro.fecha_regreso if registro else '',
        'checklist_mecanico': 'Sí' if registro and registro.checklist_mecanico else 'No',
        'llanta_auxiliar_salida': 'Sí' if registro and registro.llanta_auxiliar_salida else 'No',
        'llanta_auxiliar_regreso': 'Sí' if registro and registro.llanta_auxiliar_regreso else 'No',
        'devolucion': registro.descripcion_devolucion if registro and registro.trae_devolucion else 'No',
        'producto_regreso': registro.descripcion_producto_regreso if registro and registro.trae_producto_regreso else 'No',
        'observaciones_salida': registro.observaciones_salida if registro else '',
        'observaciones_regreso': registro.observaciones_regreso if registro else '',
    }


def dashboard_sections(user):
    sections = []
    catalogos = []
    for slug, config in CATALOGOS.items():
        if user.has_perm(catalog_permission(config, 'view')):
            catalogos.append({'name': config['titulo'], 'url': f'/catalogos/{slug}/'})
    if catalogos:
        sections.append({'title': 'Catálogos', 'modules': catalogos})

    operacion = []
    if user_in_any_group(user, ['Ventas', 'Almacén de huevo', 'Programación']):
        operacion.append({'name': 'Ventas', 'url': '/ventas/'})
    if user_in_any_group(user, ['Almacén de huevo', 'Programación']):
        operacion.append({'name': 'Programación Remolques', 'url': '/programacion-remolques/'})
    if user_in_group(user, 'Programación'):
        operacion.append({'name': 'Programación Unidades y Operadores', 'url': '/programacion-unidades-operadores/'})
    if user_in_any_group(user, ['Supervisor', 'Consulta / Dirección']):
        operacion.append({'name': 'Programación Recolecta', 'url': '/programacion-recolecta/'})
    if user_in_any_group(user, ['Programación', 'Consulta / Dirección']):
        operacion.append({'name': 'Histórico de Viajes', 'url': '/historico-viajes/'})
    if user_in_any_group(user, ['Vigilancia', 'Consulta / Dirección']):
        operacion.append({'name': 'Vigilancia', 'url': '/vigilancia/'})
    if areas_visibles_para_usuario(user, readonly=True):
        operacion.append({'name': 'Almacenes', 'url': '/almacenes/'})
    if user_in_any_group(user, ['Programación', 'Supervisor', 'Consulta / Dirección']):
        operacion.append({'name': 'Disponibilidad', 'url': '/disponibilidad/'})
    if user_in_any_group(user, ['Gastos y Liquidaciones', 'Consulta / Dirección']):
        operacion.append({'name': 'Gastos y Liquidaciones', 'url': '/gastos-liquidaciones/'})
    operacion = filtrar_modulos_empresa(operacion)
    if operacion:
        sections.append({'title': 'Operación', 'modules': operacion})

    if user_in_group(user, 'Consulta / Dirección'):
        sections.append({'title': 'Reportes', 'modules': [{'name': 'Dashboard', 'url': '/dashboard/'}]})
    if user.is_superuser:
        sections.append({'title': 'Administración', 'modules': [{'name': 'Panel Admin', 'url': '/admin/'}, {'name': 'Usuarios', 'url': '/admin/auth/user/'}, {'name': 'Grupos', 'url': '/admin/auth/group/'}]})
    return sections


def dashboard_disponibilidad():
    almacenes = disponibilidad.filas_almacenes()
    verdes = sum(1 for fila in almacenes if fila['color'] == 'success')
    amarillos = sum(1 for fila in almacenes if fila['color'] == 'warning')
    rojos = sum(1 for fila in almacenes if fila['color'] == 'danger')
    disponibles_recolecta = sum(1 for fila in almacenes if fila['disponible'] and fila['color'] == 'success')
    remolques = disponibilidad.filas_remolques()
    unidades = disponibilidad.filas_unidades()
    dollys = disponibilidad.filas_dollys()
    operadores = disponibilidad.filas_operadores()
    operadores_sin_pendientes = sum(1 for fila in operadores if fila.get('liquidaciones_pendientes') == 0)
    operadores_un_pendiente = sum(1 for fila in operadores if fila.get('liquidaciones_pendientes') == 1)
    operadores_dos_pendientes = sum(1 for fila in operadores if fila.get('liquidaciones_pendientes', 0) >= 2)
    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)
    total_gastos_dia = sum((gasto.monto for gasto in GastoViaje.objects.filter(fecha_creacion__date=hoy)), 0)
    total_gastos_mes = sum((gasto.monto for gasto in GastoViaje.objects.filter(fecha_creacion__date__gte=inicio_mes)), 0)
    total_descuentos = sum((descuento.monto for descuento in DescuentoLiquidacion.objects.all()), 0)
    total_bonos = sum((bono.monto for bono in BonoLiquidacion.objects.all()), 0)
    saldo_pendiente_total = sum((liquidacion.saldo_pendiente for liquidacion in LiquidacionViaje.objects.all()), 0)
    metricas = [
        {'label': 'Remolques disponibles', 'value': sum(1 for fila in remolques if fila['disponible']), 'status': 'success', 'url': '/disponibilidad/remolques/disponibles/'},
        {'label': 'Remolques no disponibles', 'value': sum(1 for fila in remolques if not fila['disponible']), 'status': 'danger', 'url': '/disponibilidad/remolques/no-disponibles/'},
        {'label': 'Almacén verde', 'value': verdes, 'status': 'success', 'url': '/disponibilidad/almacenes/?color=success'},
        {'label': 'Almacén pronto a liberarse', 'value': amarillos, 'status': 'warning', 'url': '/disponibilidad/almacenes/?color=warning'},
        {'label': 'Almacén no disponible', 'value': rojos, 'status': 'danger', 'url': '/disponibilidad/almacenes/?color=danger'},
        {'label': 'Disponibles para recolecta', 'value': disponibles_recolecta, 'status': 'success', 'url': '/disponibilidad/almacenes/?recolecta=1'},
        {'label': 'Unidades disponibles', 'value': sum(1 for fila in unidades if fila['disponible']), 'status': 'success', 'url': '/disponibilidad/unidades/disponibles/'},
        {'label': 'Unidades no disponibles', 'value': sum(1 for fila in unidades if not fila['disponible']), 'status': 'danger', 'url': '/disponibilidad/unidades/no-disponibles/'},
        {'label': 'Dollys disponibles', 'value': sum(1 for fila in dollys if fila['disponible']), 'status': 'success', 'url': '/disponibilidad/dollys/disponibles/'},
        {'label': 'Dollys no disponibles', 'value': sum(1 for fila in dollys if not fila['disponible']), 'status': 'danger', 'url': '/disponibilidad/dollys/no-disponibles/'},
        {'label': 'Operadores disponibles', 'value': sum(1 for fila in operadores if fila['disponible']), 'status': 'success', 'url': '/disponibilidad/operadores/disponibles/'},
        {'label': 'Operadores no disponibles', 'value': sum(1 for fila in operadores if not fila['disponible']), 'status': 'danger', 'url': '/disponibilidad/operadores/no-disponibles/'},
        {'label': 'Operadores bloqueados', 'value': Operador.objects.filter(bloqueado=True).count(), 'status': 'danger', 'url': '/disponibilidad/operadores/?bloqueado=1'},
        {'label': 'Operadores sin pendientes', 'value': operadores_sin_pendientes, 'status': 'success', 'url': '/disponibilidad/operadores/?pendientes=0'},
        {'label': 'Operadores con 1 liquidación pendiente', 'value': operadores_un_pendiente, 'status': 'warning', 'url': '/disponibilidad/operadores/?pendientes=1'},
        {'label': 'Operadores no asignables por liquidación', 'value': operadores_dos_pendientes, 'status': 'danger', 'url': '/disponibilidad/operadores/?pendientes=2'},
        {'label': 'Viajes pendientes de liquidación', 'value': LiquidacionViaje.objects.exclude(estado_liquidacion=LiquidacionViaje.EstadoLiquidacion.LIQUIDADO).count(), 'status': 'danger', 'url': '/gastos-liquidaciones/'},
        {'label': 'Viajes liquidados', 'value': LiquidacionViaje.objects.filter(estado_liquidacion=LiquidacionViaje.EstadoLiquidacion.LIQUIDADO).count(), 'status': 'success', 'url': '/gastos-liquidaciones/'},
        {'label': 'Viajes con saldo pendiente', 'value': LiquidacionViaje.objects.filter(estado_liquidacion=LiquidacionViaje.EstadoLiquidacion.PENDIENTE_SALDO).count(), 'status': 'danger', 'url': '/gastos-liquidaciones/'},
        {'label': 'Viajes con saldo a favor', 'value': LiquidacionViaje.objects.filter(estado_liquidacion=LiquidacionViaje.EstadoLiquidacion.SALDO_FAVOR).count(), 'status': 'warning', 'url': '/gastos-liquidaciones/'},
        {'label': 'Total gastos del día', 'value': total_gastos_dia, 'status': 'warning', 'url': '/gastos-liquidaciones/'},
        {'label': 'Total gastos del mes', 'value': total_gastos_mes, 'status': 'warning', 'url': '/gastos-liquidaciones/'},
        {'label': 'Total descuentos', 'value': total_descuentos, 'status': 'warning', 'url': '/gastos-liquidaciones/'},
        {'label': 'Total bonos', 'value': total_bonos, 'status': 'warning', 'url': '/gastos-liquidaciones/'},
        {'label': 'Saldo pendiente total', 'value': saldo_pendiente_total, 'status': 'danger', 'url': '/gastos-liquidaciones/'},
        {'label': 'Cartas Porte pendientes', 'value': CartaPorte.objects.exclude(estado__in=[CartaPorte.Estado.TIMBRADA, CartaPorte.Estado.VALIDADA, CartaPorte.Estado.NO_REQUERIDA]).count(), 'status': 'warning', 'url': '/carta-porte/'},
        {'label': 'Facturas pendientes', 'value': Factura.objects.exclude(estado__in=[Factura.Estado.TIMBRADA, Factura.Estado.VALIDADA, Factura.Estado.NO_REQUERIDA]).count(), 'status': 'warning', 'url': '/facturacion/'},
        {'label': 'Cartas Porte timbradas', 'value': CartaPorte.objects.filter(estado=CartaPorte.Estado.TIMBRADA).count(), 'status': 'success', 'url': '/carta-porte/'},
        {'label': 'Facturas timbradas', 'value': Factura.objects.filter(estado=Factura.Estado.TIMBRADA).count(), 'status': 'success', 'url': '/facturacion/'},
        {'label': 'Errores fiscales', 'value': CartaPorte.objects.filter(estado=CartaPorte.Estado.ERROR_TIMBRADO).count() + Factura.objects.filter(estado=Factura.Estado.ERROR_TIMBRADO).count(), 'status': 'danger', 'url': '/facturacion/'},
        {'label': 'Viajes sin Carta Porte', 'value': ProgramacionUnidad.objects.filter(carta_porte__isnull=True, estado__in=ProgramacionUnidad.estados_activos()).count(), 'status': 'danger', 'url': '/programacion-unidades/'},
        {'label': 'Viajes sin factura', 'value': ProgramacionUnidad.objects.filter(factura__isnull=True, estado__in=ProgramacionUnidad.estados_activos()).count(), 'status': 'danger', 'url': '/programacion-unidades/'},
    ]
    return filtrar_metricas_empresa(metricas)


def dashboard_operacion_modules(user):
    modules = [
        {'name': 'Programación Recolecta', 'url': '/programacion-recolecta/', 'groups': ['Supervisor', 'Consulta / Dirección'], 'style': 'yellow'},
        {'name': 'Programacion Huamantla', 'url': '/programacion-huamantla/', 'groups': ['ProgramaciÃ³n', 'Supervisor', 'Consulta / DirecciÃ³n'], 'style': 'orange'},
        {'name': 'Almacenes', 'url': '/almacenes/', 'groups': None, 'style': 'blue', 'areas_required': True},
        {'name': 'Venta', 'url': '/ventas/', 'groups': ['Ventas', 'Almacén de huevo', 'Programación', 'Consulta / Dirección'], 'style': 'green'},
        {'name': 'Programación Remolques', 'url': '/programacion-remolques/', 'groups': ['Almacén de huevo', 'Programación', 'Consulta / Dirección'], 'style': 'purple'},
        {'name': 'Programación Unidades y Operadores', 'url': '/programacion-unidades-operadores/', 'groups': ['Programación', 'Consulta / Dirección'], 'style': 'teal'},
        {'name': 'Histórico Viajes', 'url': '/historico-viajes/', 'groups': ['Programación', 'Consulta / Dirección'], 'style': 'orange'},
        {'name': 'Gastos y Liquidaciones', 'url': '/gastos-liquidaciones/', 'groups': ['Gastos y Liquidaciones', 'Consulta / Dirección'], 'style': 'navy'},
        {'name': 'Monitoreo', 'url': '/monitoreo/', 'groups': ['Monitoreo', 'Programación', 'Consulta / Dirección'], 'style': 'blue'},
        {'name': 'Carta Porte', 'url': '/carta-porte/', 'groups': ['Carta Porte', 'Facturacion', 'Facturación', 'Programación', 'Consulta / Dirección'], 'style': 'teal'},
        {'name': 'Facturacion', 'url': '/facturacion/', 'groups': ['Facturacion', 'Facturación', 'Carta Porte', 'Programación', 'Consulta / Dirección'], 'style': 'navy'},
        {'name': 'Vigilancia', 'url': '/vigilancia/', 'groups': ['Vigilancia', 'Consulta / Dirección'], 'style': 'red'},
        {'name': 'Rendimiento', 'url': '/rendimiento/', 'groups': ['Rendimiento', 'Consulta / Dirección'], 'style': 'green'},
        {'name': 'ECM', 'url': '/ecm/', 'groups': ['ECM', 'Rendimiento', 'Consulta / Dirección'], 'style': 'blue'},
        {'name': 'Nominas', 'url': '/nominas/', 'groups': ['Nominas', 'Consulta / Dirección'], 'style': 'purple'},
        {'name': 'Inteligencia Artificial', 'url': '/inteligencia-artificial/', 'groups': ['Inteligencia Artificial', 'Programación', 'Consulta / Dirección'], 'style': 'teal'},
    ]
    visibles = []
    for module in modules:
        if module.get('areas_required'):
            permitido = bool(areas_visibles_para_usuario(user, readonly=True))
        else:
            permitido = user_in_any_group(user, module['groups'])
        if permitido:
            visibles.append(module)
    return filtrar_modulos_empresa(visibles)


def dashboard_catalogo_modules(user):
    orden = [
        ('remolques', 'Remolques', 'blue'),
        ('operadores', 'Operadores', 'blue'),
        ('unidades', 'Unidades', 'green'),
        ('dollys', 'Dollys', 'purple'),
        ('destinos', 'Destinos', 'orange'),
    ]
    modules = []
    if user.is_superuser or user_in_any_group(user, ['Consulta / DirecciÃ³n', 'Facturacion', 'FacturaciÃ³n']):
        modules.extend([
            {'name': 'Parametros generales', 'url': '/configuracion/parametros-generales/', 'style': 'navy'},
            {'name': 'Paises / Estados', 'url': '/configuracion/paises-estados/', 'style': 'blue'},
            {'name': 'Cuentas de correo', 'url': '/configuracion/cuentas-correo/', 'style': 'teal'},
            {'name': 'Plantillas de correo', 'url': '/configuracion/plantillas-correo/', 'style': 'orange'},
            {'name': 'Memos', 'url': '/configuracion/memos/', 'style': 'purple'},
            {'name': 'Usuarios y permisos', 'url': '/configuracion/usuarios-permisos/', 'style': 'red'},
            {'name': 'Catalogos facturacion', 'url': '/facturacion/catalogos/', 'style': 'navy'},
            {'name': 'Tipos de cambio', 'url': '/admin/core/tipocambiodiario/', 'style': 'green'},
        ])
    for slug, name, style in orden:
        config = CATALOGOS.get(slug)
        if config and user.has_perm(catalog_permission(config, 'view')):
            modules.append({'name': name, 'url': f'/catalogos/{slug}/', 'style': style})
    if user_in_any_group(user, ['Programación', 'Consulta / Dirección']):
        modules.append({'name': 'Nivel de servicio', 'url': '/nivel-servicio/', 'style': 'teal'})
        modules.append({'name': 'Pronosticos', 'url': '/pronosticos/', 'style': 'navy'})
    if user_in_any_group(user, ['Estacion Diesel', 'Consulta / Dirección']):
        modules.append({'name': 'Estacion Diesel', 'url': '/estacion-diesel/', 'style': 'green'})
        modules.append({'name': 'Incidentes', 'url': '/incidentes/', 'style': 'red'})
    if user_in_any_group(user, ['Estacion Diesel', 'Programación', 'Consulta / Dirección']):
        modules.append({'name': 'Gestoria', 'url': '/gestoria/', 'style': 'purple'})
    return filtrar_modulos_empresa(modules)


def costo_programacion(programacion):
    venta = getattr(getattr(programacion, 'programacion_remolque', None), 'venta', None)
    destino = getattr(venta, 'destino', None)
    return getattr(destino, 'costo_viaje', None) or Decimal('0')


def saldo_liquidacion_programacion(programacion):
    try:
        return programacion.liquidacion_viaje.saldo_pendiente or Decimal('0')
    except LiquidacionViaje.DoesNotExist:
        return Decimal('0')


def dashboard_ganancia_operadores():
    hoy = timezone.localdate()
    inicio_semana = hoy - timedelta(days=hoy.weekday())
    fin_semana = inicio_semana + timedelta(days=7)
    programaciones = ProgramacionUnidad.objects.select_related(
        'operador',
        'unidad',
        'liquidacion_viaje',
        'programacion_remolque__venta__destino',
    ).filter(
        fecha_programacion__date__gte=inicio_semana,
        fecha_programacion__date__lt=fin_semana,
        operador__isnull=False,
    )

    resumen = {}
    camionetas = {
        Unidad.TipoUnidad.CAMIONETA_3_TONELADAS,
        Unidad.TipoUnidad.CAMIONETA_5_TONELADAS,
    }
    for programacion in programaciones:
        operador = programacion.operador
        key = operador.pk
        if key not in resumen:
            resumen[key] = {
                'operador': operador.nombre,
                'viajes_semana': 0,
                'full': 0,
                'torton': 0,
                'camioneta': 0,
                'ingreso_estimado': Decimal('0'),
                'pendiente_liquidacion': Decimal('0'),
                'estado': 'Al día',
            }
        fila = resumen[key]
        fila['viajes_semana'] += 1
        if programacion.tipo_viaje == ProgramacionUnidad.TipoViaje.FULL:
            fila['full'] += 1
        if programacion.tipo_viaje == ProgramacionUnidad.TipoViaje.TORTON or programacion.unidad.tipo_unidad == Unidad.TipoUnidad.TORTON:
            fila['torton'] += 1
        if programacion.unidad.tipo_unidad in camionetas:
            fila['camioneta'] += 1
        fila['ingreso_estimado'] += costo_programacion(programacion)
        fila['pendiente_liquidacion'] += saldo_liquidacion_programacion(programacion)

    for fila in resumen.values():
        if fila['pendiente_liquidacion'] > 0:
            fila['estado'] = 'Pendiente'
    return sorted(resumen.values(), key=lambda item: item['operador'])


def dashboard_metricas_mes():
    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)
    programaciones = list(ProgramacionUnidad.objects.select_related(
        'unidad',
        'programacion_remolque__remolque_1',
        'programacion_remolque__remolque_2',
    ).filter(fecha_programacion__date__gte=inicio_mes))

    camionetas = {
        Unidad.TipoUnidad.CAMIONETA_3_TONELADAS,
        Unidad.TipoUnidad.CAMIONETA_5_TONELADAS,
    }
    valores = {
        'Viajes programados': len(programaciones),
        'Viajes Full': sum(1 for item in programaciones if item.tipo_viaje == ProgramacionUnidad.TipoViaje.FULL),
        'Viajes Torton': sum(1 for item in programaciones if item.tipo_viaje == ProgramacionUnidad.TipoViaje.TORTON or item.unidad.tipo_unidad == Unidad.TipoUnidad.TORTON),
        'Viajes Camionetas': sum(1 for item in programaciones if item.unidad.tipo_unidad in camionetas),
        'Viajes Thermo': sum(
            1
            for item in programaciones
            if item.programacion_remolque
            and (
                getattr(item.programacion_remolque.remolque_1, 'tipo_caja', '') == Remolque.TipoCaja.THERMO
                or getattr(item.programacion_remolque.remolque_2, 'tipo_caja', '') == Remolque.TipoCaja.THERMO
            )
        ),
        'Rentados': 0,
    }
    maximo = max(valores.values()) if valores else 0
    colores = ['blue', 'navy', 'green', 'yellow', 'purple', 'red']
    return [
        {
            'label': label,
            'value': value,
            'pct': 0 if maximo == 0 else max(8, round((value / maximo) * 100)),
            'style': colores[index],
        }
        for index, (label, value) in enumerate(valores.items())
    ]


def preparar_dashboard_cards(disponibilidad_items):
    iconos = {
        'Remolques disponibles': 'RM',
        'Remolques no disponibles': 'RM',
        'AlmacÃ©n verde': 'AL',
        'AlmacÃ©n pronto a liberarse': 'AL',
        'AlmacÃ©n no disponible': 'AL',
        'Disponibles para recolecta': 'RC',
        'Unidades disponibles': 'UN',
        'Unidades no disponibles': 'UN',
        'Dollys disponibles': 'DY',
        'Dollys no disponibles': 'DY',
        'Operadores disponibles': 'OP',
        'Operadores no disponibles': 'OP',
        'Operadores bloqueados': 'BL',
        'Operadores sin pendientes': 'OK',
        'Operadores con 1 liquidaciÃ³n pendiente': 'LQ',
        'Operadores no asignables por liquidaciÃ³n': 'NO',
        'Viajes pendientes de liquidaciÃ³n': 'VJ',
        'Viajes liquidados': 'VJ',
    }
    operativos = []
    for item in disponibilidad_items[:18]:
        valor = item.get('value') or 0
        if isinstance(valor, Decimal):
            valor = int(valor)
        try:
            valor_numero = int(valor)
        except (TypeError, ValueError):
            valor_numero = 0
        card = dict(item)
        card['value'] = valor_numero
        card['icon'] = iconos.get(item['label'], item['label'][:2].upper())
        card['total'] = 5 if valor_numero <= 5 else valor_numero
        card['pct'] = 0 if card['total'] == 0 else min(100, round((valor_numero / card['total']) * 100))
        operativos.append(card)
    return operativos


def dashboard_resumen_general(cards):
    resumen = {
        'disponibles': sum(item['value'] for item in cards if item['status'] == 'success'),
        'no_disponibles': sum(item['value'] for item in cards if item['status'] == 'danger'),
        'pendientes': sum(item['value'] for item in cards if item['status'] == 'warning'),
        'bloqueados': sum(item['value'] for item in cards if 'bloqueados' in item['label'].lower()),
    }
    resumen['total'] = resumen['disponibles'] + resumen['no_disponibles'] + resumen['pendientes'] + resumen['bloqueados']
    resumen['pct_disponibles'] = 0 if resumen['total'] == 0 else round((resumen['disponibles'] / resumen['total']) * 100)
    return resumen


def dashboard_alertas(cards):
    alertas = []
    for item in cards:
        if item['value'] and item['status'] in ('danger', 'warning'):
            alertas.append({
                'label': item['label'],
                'detail': f"{item['value']} registros requieren revisiÃ³n",
                'status': item['status'],
                'url': item['url'],
            })
    return alertas[:4]


def tipo_cambio_pendiente_dashboard():
    hoy = timezone.localdate()
    existe = TipoCambioDiario.objects.filter(fecha=hoy, moneda=TipoCambioDiario.Moneda.USD).exists()
    if existe:
        return None
    return TipoCambioDiarioForm(initial={
        'fecha': hoy,
        'moneda': TipoCambioDiario.Moneda.USD,
        'tipo_cambio': Decimal('17.000000'),
        'fuente': 'Captura manual al iniciar sesion',
    })


def aviso_inicio_pendiente(user):
    hoy = timezone.localdate()
    avisos = AvisoInicioERP.objects.filter(
        activo=True,
        mostrar_desde__lte=hoy,
    ).filter(
        Q(mostrar_hasta__isnull=True) | Q(mostrar_hasta__gte=hoy)
    ).exclude(
        lecturas__usuario=user,
        lecturas__no_volver_mostrar=True,
    )
    return avisos.first()


@login_required(login_url='login')
def tipo_cambio_guardar(request):
    if request.method != 'POST':
        return redirect('dashboard')
    form = TipoCambioDiarioForm(request.POST)
    if form.is_valid():
        tipo_cambio, _ = TipoCambioDiario.objects.update_or_create(
            fecha=form.cleaned_data['fecha'],
            moneda=form.cleaned_data['moneda'],
            defaults={
                'tipo_cambio': form.cleaned_data['tipo_cambio'],
                'fuente': form.cleaned_data['fuente'],
                'observaciones': form.cleaned_data['observaciones'],
                'capturado_por': request.user,
            },
        )
        messages.success(request, f'Tipo de cambio guardado: {tipo_cambio.moneda} {tipo_cambio.tipo_cambio}.')
    else:
        messages.error(request, 'No se pudo guardar el tipo de cambio. Revisa fecha, moneda e importe.')
    return redirect('dashboard')


@login_required(login_url='login')
def aviso_inicio_marcar_leido(request, pk):
    aviso = get_object_or_404(AvisoInicioERP, pk=pk, activo=True)
    no_volver = request.POST.get('no_volver_mostrar') == 'on'
    lectura, _ = AvisoInicioERPLeido.objects.get_or_create(
        aviso=aviso,
        usuario=request.user,
        defaults={'no_volver_mostrar': no_volver},
    )
    if no_volver and not lectura.no_volver_mostrar:
        lectura.no_volver_mostrar = True
        lectura.save(update_fields=['no_volver_mostrar'])
    return redirect('dashboard')


def require_configuracion_access(user):
    if user.is_superuser or user_in_any_group(user, ['Consulta / DirecciÃ³n', 'Facturacion', 'FacturaciÃ³n']):
        return
    raise PermissionDenied('No tienes permiso para acceder a configuracion.')


def empresa_configuracion_actual():
    empresa = empresa_principal()
    if empresa:
        return empresa
    return Empresa.objects.create(nombre='Empresa principal', nombre_comercial='Empresa principal')


@login_required(login_url='login')
def parametros_generales(request):
    require_configuracion_access(request.user)
    empresa = empresa_configuracion_actual()
    form = EmpresaParametrosGeneralesForm(request.POST or None, request.FILES or None, instance=empresa)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Parametros generales guardados correctamente.')
        return redirect('parametros_generales')
    return render(request, 'core/configuracion/parametros_generales.html', {
        'empresa': empresa,
        'form': form,
    })


@login_required(login_url='login')
def paises_estados_lista(request):
    require_configuracion_access(request.user)
    pais_form = PaisERPForm(request.POST or None, prefix='pais')
    estado_form = EstadoERPForm(request.POST or None, prefix='estado')
    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'pais':
            pais_form = PaisERPForm(request.POST, prefix='pais')
            if pais_form.is_valid():
                pais_form.save()
                messages.success(request, 'Pais guardado correctamente.')
                return redirect('paises_estados_lista')
        if accion == 'estado':
            estado_form = EstadoERPForm(request.POST, prefix='estado')
            if estado_form.is_valid():
                estado_form.save()
                messages.success(request, 'Estado guardado correctamente.')
                return redirect('paises_estados_lista')
    return render(request, 'core/configuracion/paises_estados.html', {
        'paises': PaisERP.objects.prefetch_related('estados'),
        'estados': EstadoERP.objects.select_related('pais'),
        'pais_form': pais_form,
        'estado_form': estado_form,
    })


@login_required(login_url='login')
def cuentas_correo_lista(request):
    require_configuracion_access(request.user)
    empresa = empresa_configuracion_actual()
    cuenta = None
    cuenta_id = request.GET.get('editar')
    if cuenta_id:
        cuenta = get_object_or_404(CuentaCorreoERP, pk=cuenta_id)
    form = CuentaCorreoERPForm(request.POST or None, instance=cuenta, initial={'empresa': empresa})
    if request.method == 'POST' and form.is_valid():
        cuenta_guardada = form.save(commit=False)
        cuenta_guardada.actualizado_por = request.user
        cuenta_guardada.save()
        messages.success(request, 'Cuenta de correo guardada correctamente.')
        return redirect('cuentas_correo_lista')
    return render(request, 'core/configuracion/cuentas_correo.html', {
        'empresa': empresa,
        'cuentas': CuentaCorreoERP.objects.select_related('empresa').order_by('tipo_cuenta'),
        'form': form,
        'cuenta': cuenta,
    })


@login_required(login_url='login')
def plantillas_correo_lista(request):
    require_configuracion_access(request.user)
    empresa = empresa_configuracion_actual()
    plantilla = None
    plantilla_id = request.GET.get('editar')
    if plantilla_id:
        plantilla = get_object_or_404(PlantillaCorreoERP, pk=plantilla_id)
    form = PlantillaCorreoERPForm(request.POST or None, instance=plantilla, initial={'empresa': empresa})
    if request.method == 'POST' and form.is_valid():
        plantilla_guardada = form.save(commit=False)
        plantilla_guardada.actualizado_por = request.user
        plantilla_guardada.save()
        messages.success(request, 'Plantilla de correo guardada correctamente.')
        return redirect('plantillas_correo_lista')
    return render(request, 'core/configuracion/plantillas_correo.html', {
        'empresa': empresa,
        'plantillas': PlantillaCorreoERP.objects.select_related('empresa').order_by('codigo'),
        'form': form,
        'plantilla': plantilla,
    })


@login_required(login_url='login')
def memos_lista(request):
    require_configuracion_access(request.user)
    memo = None
    memo_id = request.GET.get('editar')
    if memo_id:
        memo = get_object_or_404(MemoERP, pk=memo_id)
    form = MemoERPForm(request.POST or None, request.FILES or None, instance=memo, initial={'solicitante': request.user})
    if request.method == 'POST' and form.is_valid():
        memo_guardado = form.save(commit=False)
        if not memo_guardado.creado_por_id:
            memo_guardado.creado_por = request.user
        memo_guardado.save()
        form.save_m2m()
        messages.success(request, 'Memo, aviso o notificacion guardado correctamente.')
        return redirect('memos_lista')
    memos = MemoERP.objects.select_related('solicitante', 'creado_por').prefetch_related('usuarios_destino', 'atenciones__usuario')
    return render(request, 'core/configuracion/memos.html', {
        'memos': memos,
        'form': form,
        'memo': memo,
    })


@login_required(login_url='login')
def memo_atender(request, pk):
    memo = get_object_or_404(MemoERP, pk=pk, activa=True)
    MemoERPAtencion.objects.get_or_create(
        memo=memo,
        usuario=request.user,
        defaults={'comentarios': request.POST.get('comentarios', '')},
    )
    messages.success(request, 'Memo marcado como atendido.')
    return redirect('memos_lista')


@login_required(login_url='login')
def usuarios_permisos_lista(request):
    require_configuracion_access(request.user)
    User = get_user_model()
    usuarios = User.objects.prefetch_related('groups', 'user_permissions').order_by('username')
    grupos = Group.objects.prefetch_related('permissions').order_by('name')
    return render(request, 'core/configuracion/usuarios_permisos.html', {
        'usuarios': usuarios,
        'grupos': grupos,
    })


@login_required(login_url='login')
def dashboard(request):
    disponibilidad_items = dashboard_disponibilidad()
    dashboard_cards = preparar_dashboard_cards(disponibilidad_items)
    tipo_cambio_form = tipo_cambio_pendiente_dashboard()
    aviso_inicio = None if tipo_cambio_form else aviso_inicio_pendiente(request.user)
    return render(request, 'core/dashboard.html', {
        'sections': dashboard_sections(request.user),
        'disponibilidad': disponibilidad_items,
        'dashboard_top_cards': dashboard_cards[:4],
        'dashboard_resource_cards': dashboard_cards[4:18],
        'dashboard_summary': dashboard_resumen_general(dashboard_cards),
        'dashboard_alertas': dashboard_alertas(dashboard_cards),
        'dashboard_today': timezone.localdate(),
        'operacion_modules': dashboard_operacion_modules(request.user),
        'catalogo_modules': dashboard_catalogo_modules(request.user),
        'ganancia_operadores': dashboard_ganancia_operadores(),
        'metricas_mes': dashboard_metricas_mes(),
        'nivel_servicio_mes': resumen_nivel_servicio_mes(),
        'tipo_cambio_form': tipo_cambio_form,
        'aviso_inicio': aviso_inicio,
    })


def operador_de_usuario(user):
    if not user.is_authenticated:
        return None
    try:
        return user.operador
    except Operador.DoesNotExist:
        return None


def require_operador_portal(user):
    if user.is_superuser:
        return None
    operador = operador_de_usuario(user)
    if not operador:
        raise PermissionDenied('Tu usuario no está relacionado con un operador.')
    return operador


def programacion_operador_or_404(user, pk):
    operador = require_operador_portal(user)
    filtros = {'pk': pk}
    if operador:
        filtros['operador'] = operador
    return get_object_or_404(
        ProgramacionUnidad.objects.select_related(
            'programacion_remolque',
            'programacion_remolque__venta',
            'programacion_remolque__venta__destino',
            'programacion_remolque__remolque',
            'programacion_remolque__remolque_1',
            'programacion_remolque__remolque_2',
            'programacion_remolque_1',
            'programacion_remolque_1__venta',
            'programacion_remolque_1__venta__destino',
            'programacion_remolque_1__remolque',
            'programacion_remolque_1__remolque_1',
            'programacion_remolque_1__remolque_2',
            'unidad',
            'dolly',
            'operador',
        ),
        **filtros,
    )


def viaje_activo_operador(operador):
    if not operador:
        return None
    return (
        ProgramacionUnidad.objects.filter(
            operador=operador,
            estado__in=ProgramacionUnidad.estados_activos(),
        )
        .select_related('unidad', 'programacion_remolque', 'programacion_remolque__venta', 'programacion_remolque__venta__destino')
        .order_by('-fecha_programacion')
        .first()
    )


def distancia_metros(lat1, lon1, lat2, lon2):
    radio_tierra = 6371000
    lat1, lon1, lat2, lon2 = map(float, (lat1, lon1, lat2, lon2))
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return radio_tierra * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def parada_autorizada_para_punto(ruta, latitud, longitud):
    if not ruta:
        return None
    for parada in ruta.paradas.all():
        distancia = distancia_metros(latitud, longitud, parada.latitud, parada.longitud)
        if distancia <= parada.radio_metros:
            return parada
    return None


def ultimo_gps_operador(operador):
    if not operador:
        return None
    return UbicacionOperador.objects.filter(operador=operador).first()


def crear_notificacion_monitoreo(titulo, mensaje, operador=None, horas=8):
    NotificacionERP.objects.create(
        modulo_destino='Monitoreo',
        operador_destino=operador,
        titulo=titulo,
        mensaje=mensaje,
        tipo='Monitoreo',
        fecha_expiracion=timezone.now() + timedelta(hours=horas),
    )


def coordenadas_evento_o_ultima_ubicacion(evento):
    if evento.latitud is not None and evento.longitud is not None:
        return evento.latitud, evento.longitud
    ubicacion = ultimo_gps_operador(evento.operador)
    if ubicacion:
        return ubicacion.latitud, ubicacion.longitud
    return None, None


def crear_evento_monitoreo_desde_bitacora(evento, titulo, mensaje, tipo_monitoreo):
    ruta = getattr(evento.programacion_unidad, 'ruta_monitoreo', None)
    latitud, longitud = coordenadas_evento_o_ultima_ubicacion(evento)
    EventoMonitoreo.objects.create(
        ruta=ruta,
        programacion_unidad=evento.programacion_unidad,
        operador=evento.operador,
        tipo_evento=tipo_monitoreo,
        latitud=latitud,
        longitud=longitud,
        mensaje=mensaje,
    )
    crear_notificacion_monitoreo(titulo, mensaje)


def registrar_punto_monitoreo(operador, programacion, ruta, latitud, longitud):
    reciente = EventoMonitoreo.objects.filter(
        ruta=ruta,
        operador=operador,
        tipo_evento=EventoMonitoreo.TipoEvento.UBICACION,
        fecha_creacion__gte=timezone.now() - timedelta(minutes=5),
    ).order_by('-fecha_creacion').first()
    if reciente:
        distancia = distancia_metros(latitud, longitud, reciente.latitud, reciente.longitud) if reciente.latitud and reciente.longitud else 0
        if distancia < 250:
            return
    EventoMonitoreo.objects.create(
        ruta=ruta,
        programacion_unidad=programacion,
        operador=operador,
        tipo_evento=EventoMonitoreo.TipoEvento.UBICACION,
        latitud=latitud,
        longitud=longitud,
        mensaje='Punto GPS reportado desde Portal de Operadores.',
    )


def evaluar_monitoreo_operador(operador, programacion, latitud, longitud, ubicacion_previa):
    if not operador or not programacion:
        return
    ruta = getattr(programacion, 'ruta_monitoreo', None)
    if not ruta or not ruta.activa:
        return
    if not ubicacion_previa:
        registrar_punto_monitoreo(operador, programacion, ruta, latitud, longitud)
        return
    minutos = (timezone.now() - ubicacion_previa.fecha_actualizacion).total_seconds() / 60
    distancia = distancia_metros(latitud, longitud, ubicacion_previa.latitud, ubicacion_previa.longitud)
    registrar_punto_monitoreo(operador, programacion, ruta, latitud, longitud)
    parada = parada_autorizada_para_punto(ruta, latitud, longitud)
    if parada and minutos >= min(parada.tiempo_autorizado_min, 10) and distancia <= 120:
        reciente = EventoMonitoreo.objects.filter(
            ruta=ruta,
            operador=operador,
            tipo_evento=EventoMonitoreo.TipoEvento.PARADA_AUTORIZADA,
            fecha_creacion__gte=timezone.now() - timedelta(minutes=10),
        ).exists()
        if not reciente:
            EventoMonitoreo.objects.create(
                ruta=ruta,
                programacion_unidad=programacion,
                operador=operador,
                tipo_evento=EventoMonitoreo.TipoEvento.PARADA_AUTORIZADA,
                latitud=latitud,
                longitud=longitud,
                mensaje=f'{operador} lleva {int(minutos)} min detenido en parada autorizada: {parada.nombre}.',
            )
        return
    if parada or minutos < ruta.max_detencion_no_autorizada_min or distancia > 120:
        return
    reciente = EventoMonitoreo.objects.filter(
        ruta=ruta,
        operador=operador,
        tipo_evento=EventoMonitoreo.TipoEvento.DETENCION_NO_AUTORIZADA,
        fecha_creacion__gte=timezone.now() - timedelta(minutes=10),
    ).exists()
    if reciente:
        return
    mensaje = ruta.mensaje_detencion_no_autorizada
    EventoMonitoreo.objects.create(
        ruta=ruta,
        programacion_unidad=programacion,
        operador=operador,
        tipo_evento=EventoMonitoreo.TipoEvento.DETENCION_NO_AUTORIZADA,
        latitud=latitud,
        longitud=longitud,
        mensaje=mensaje,
    )
    crear_notificacion_monitoreo(
        'Detencion no autorizada',
        f'{operador} lleva {int(minutos)} min detenido fuera de parada autorizada. {mensaje}',
    )
    crear_notificacion_monitoreo('Aviso de Monitoreo', mensaje, operador=operador, horas=2)


@login_required(login_url='operador_login')
def operador_ubicacion_actualizar(request):
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'Metodo no permitido.'}, status=405)
    operador = require_operador_portal(request.user)
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
        latitud = Decimal(str(payload.get('latitud')))
        longitud = Decimal(str(payload.get('longitud')))
        precision = payload.get('precision')
    except (TypeError, ValueError, json.JSONDecodeError):
        return JsonResponse({'ok': False, 'error': 'Ubicacion invalida.'}, status=400)
    if latitud < Decimal('-90') or latitud > Decimal('90') or longitud < Decimal('-180') or longitud > Decimal('180'):
        return JsonResponse({'ok': False, 'error': 'Coordenadas fuera de rango.'}, status=400)
    ubicacion_previa = UbicacionOperador.objects.filter(operador=operador).first()
    viaje_activo = viaje_activo_operador(operador)
    evaluar_monitoreo_operador(operador, viaje_activo, latitud, longitud, ubicacion_previa)
    ubicacion, _creada = UbicacionOperador.objects.get_or_create(
        operador=operador,
        defaults={
            'latitud': latitud,
            'longitud': longitud,
        },
    )
    ubicacion.latitud = latitud
    ubicacion.longitud = longitud
    ubicacion.precision_metros = Decimal(str(precision)) if precision not in (None, '') else None
    ubicacion.programacion_unidad = viaje_activo
    ubicacion.url_origen = str(payload.get('url') or '')[:220]
    ubicacion.fuente = 'Portal Operador'
    ubicacion.save()
    return JsonResponse({'ok': True, 'fecha': ubicacion.fecha_actualizacion.isoformat()})


@login_required(login_url='operador_login')
def operador_notificacion_enterado(request, pk):
    if request.method != 'POST':
        return redirect('operador_inicio')
    operador = require_operador_portal(request.user)
    notificacion = get_object_or_404(NotificacionERP, pk=pk, activa=True)
    if operador and notificacion.operador_destino_id != operador.pk:
        raise PermissionDenied('Esta notificacion no corresponde a tu usuario.')

    notificacion.activa = False
    notificacion.save(update_fields=['activa'])

    operador_nombre = operador.nombre if operador else request.user.get_username()
    modulo_respuesta = notificacion.modulo_destino
    if modulo_respuesta in MODULOS_MENSAJE_OPERADOR:
        NotificacionERP.objects.create(
            modulo_destino=modulo_respuesta,
            titulo='Enterado del operador',
            mensaje=(
                f'{operador_nombre} confirmo enterado del mensaje: '
                f'"{notificacion.titulo}". Respuesta automatica desde Portal Operadores.'
            ),
            tipo='Respuesta operador',
            creado_por=request.user,
            fecha_expiracion=timezone.now() + timedelta(hours=12),
        )
        messages.success(request, 'Enterado enviado correctamente.')
    else:
        messages.success(request, 'Mensaje marcado como enterado.')
    return redirect(request.POST.get('next') or 'operador_inicio')


@login_required(login_url='login')
def operadores_mapa(request):
    require_groups(request.user, ['ProgramaciÃ³n', 'Programacion', 'Vigilancia', 'Consulta / DirecciÃ³n', 'Consulta / Direccion'])
    ubicaciones = list(
        UbicacionOperador.objects.select_related(
            'operador',
            'programacion_unidad',
            'programacion_unidad__unidad',
            'programacion_unidad__programacion_remolque',
            'programacion_unidad__programacion_remolque__venta',
            'programacion_unidad__programacion_remolque__venta__destino',
        )
    )
    filas = []
    for ubicacion in ubicaciones:
        programacion = ubicacion.programacion_unidad
        programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1 if programacion else None
        venta = programacion_remolque.venta if programacion_remolque else None
        destino = venta.destino if venta and venta.destino else ''
        filas.append({
            'operador': str(ubicacion.operador),
            'unidad': str(programacion.unidad) if programacion and programacion.unidad else '',
            'destino': str(destino) if destino else '',
            'estado': programacion.estado if programacion else 'Sin viaje activo',
            'latitud': float(ubicacion.latitud),
            'longitud': float(ubicacion.longitud),
            'precision': str(ubicacion.precision_metros or ''),
            'fecha': timezone.localtime(ubicacion.fecha_actualizacion).strftime('%Y-%m-%d %H:%M'),
            'maps_url': f'https://www.google.com/maps?q={ubicacion.latitud},{ubicacion.longitud}',
        })
    return render(request, 'core/operadores/mapa.html', {
        'ubicaciones': filas,
        'ubicaciones_json': json.dumps(filas),
    })


@login_required(login_url='login')
def monitoreo_lista(request):
    require_groups(request.user, ['Monitoreo', 'Programación', 'Consulta / Dirección'])
    ubicaciones = UbicacionOperador.objects.select_related(
        'operador',
        'programacion_unidad',
        'programacion_unidad__unidad',
        'programacion_unidad__ruta_monitoreo',
        'programacion_unidad__programacion_remolque',
        'programacion_unidad__programacion_remolque__venta',
        'programacion_unidad__programacion_remolque__venta__destino',
    )
    filas = []
    for ubicacion in ubicaciones:
        programacion = ubicacion.programacion_unidad
        ruta = getattr(programacion, 'ruta_monitoreo', None) if programacion else None
        programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1 if programacion else None
        venta = programacion_remolque.venta if programacion_remolque else None
        destino = venta.destino if venta and venta.destino else ''
        filas.append({
            'operador': str(ubicacion.operador),
            'unidad': str(programacion.unidad) if programacion and programacion.unidad else '',
            'destino': str(destino) if destino else '',
            'estado': programacion.estado if programacion else 'Sin viaje activo',
            'latitud': float(ubicacion.latitud),
            'longitud': float(ubicacion.longitud),
            'fecha': timezone.localtime(ubicacion.fecha_actualizacion).strftime('%Y-%m-%d %H:%M'),
            'maps_url': f'https://www.google.com/maps?q={ubicacion.latitud},{ubicacion.longitud}',
            'ruta': ruta.nombre if ruta else '',
            'ruta_url': ruta.url_google_maps if ruta else '',
        })
    rutas = RutaMonitoreo.objects.select_related(
        'programacion_unidad',
        'programacion_unidad__unidad',
        'programacion_unidad__operador',
        'programacion_recolecta',
        'programacion_recolecta__unidad',
        'programacion_recolecta__operador',
        'programacion_huamantla',
        'programacion_huamantla__unidad',
        'programacion_huamantla__operador',
    ).prefetch_related('paradas').order_by('-fecha_actualizacion')
    rutas_por_programacion = {}
    for ruta in rutas:
        if ruta.programacion_unidad_id:
            rutas_por_programacion[('reparto', ruta.programacion_unidad_id)] = ruta
        elif ruta.programacion_recolecta_id:
            rutas_por_programacion[('recolecta', ruta.programacion_recolecta_id)] = ruta
        elif ruta.programacion_huamantla_id:
            rutas_por_programacion[('huamantla', ruta.programacion_huamantla_id)] = ruta

    def fila_programacion(tipo, programacion, viaje, detalle=''):
        ruta = rutas_por_programacion.get((tipo, programacion.pk))
        return {
            'tipo': tipo,
            'programacion': programacion,
            'ruta': ruta,
            'viaje': viaje,
            'detalle': detalle,
            'operador': programacion.operador,
            'unidad': programacion.unidad,
            'estado': getattr(programacion, 'estado', getattr(programacion, 'estado_operativo', '')),
        }

    programaciones_reparto = []
    if modulo_empresa_activo(ConfiguracionModuloEmpresa.Modulo.PROGRAMACION_UNIDADES):
        reparto_qs = ProgramacionUnidad.objects.select_related(
            'unidad',
            'operador',
            'programacion_remolque',
            'programacion_remolque__venta',
            'programacion_remolque__venta__destino',
            'programacion_remolque_1',
            'programacion_remolque_1__venta',
            'programacion_remolque_1__venta__destino',
        ).filter(estado__in=ProgramacionUnidad.estados_activos()).order_by('-fecha_programacion')
        for programacion in reparto_qs:
            programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
            venta = programacion_remolque.venta if programacion_remolque else None
            destino = venta.destino if venta and venta.destino else ''
            programaciones_reparto.append(fila_programacion('reparto', programacion, str(programacion), str(destino)))

    programaciones_recolecta = []
    if modulo_empresa_activo(ConfiguracionModuloEmpresa.Modulo.RECOLECTA):
        programaciones_recolecta = [
            fila_programacion(
                'recolecta',
                programacion,
                f'Recolecta seccion {programacion.seccion}',
                programacion.carga_para_granja,
            )
            for programacion in ProgramacionRecolecta.objects.select_related('unidad', 'remolque', 'dolly', 'operador')
            .filter(estado_operativo__in=ProgramacionRecolecta.estados_activos())
            .order_by('-fecha_programacion')
        ]

    programaciones_huamantla = []
    if modulo_empresa_activo(ConfiguracionModuloEmpresa.Modulo.HUAMANTLA):
        programaciones_huamantla = [
            fila_programacion(
                'huamantla',
                programacion,
                f'Huamantla {programacion.tipo_viaje}',
                str(programacion.destino or programacion.tipo_operacion),
            )
            for programacion in ProgramacionHuamantla.objects.select_related('destino', 'unidad', 'remolque_1', 'remolque_2', 'dolly', 'operador')
            .filter(estado_operativo__in=ProgramacionHuamantla.estados_activos())
            .order_by('-fecha_programacion')
        ]
    eventos = EventoMonitoreo.objects.select_related('ruta', 'operador', 'programacion_unidad')[:30]
    eventos_mapa = []
    for evento in eventos:
        if evento.latitud is None or evento.longitud is None:
            continue
        eventos_mapa.append({
            'tipo': evento.tipo_evento,
            'operador': str(evento.operador or ''),
            'ruta': str(evento.ruta or ''),
            'latitud': float(evento.latitud),
            'longitud': float(evento.longitud),
            'fecha': timezone.localtime(evento.fecha_creacion).strftime('%Y-%m-%d %H:%M'),
            'mensaje': evento.mensaje,
        })
    return render(request, 'core/monitoreo/lista.html', {
        'ubicaciones': filas,
        'ubicaciones_json': json.dumps(filas),
        'eventos_json': json.dumps(eventos_mapa),
        'rutas': rutas,
        'programaciones_reparto': programaciones_reparto,
        'programaciones_recolecta': programaciones_recolecta,
        'programaciones_huamantla': programaciones_huamantla,
        'eventos': eventos,
    })


@login_required(login_url='login')
def monitoreo_ruta_nueva(request):
    require_groups(request.user, ['Monitoreo', 'Programación'])
    form = RutaMonitoreoForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        ruta = form.save(commit=False)
        ruta.creado_por = request.user
        ruta.save()
        messages.success(request, 'Ruta de monitoreo guardada correctamente.')
        return redirect('monitoreo_lista')
    return render(request, 'core/monitoreo/ruta_form.html', {'form': form, 'titulo': 'Nueva ruta de monitoreo'})


@login_required(login_url='login')
def monitoreo_ruta_editar(request, pk):
    require_groups(request.user, ['Monitoreo', 'Programación'])
    ruta = get_object_or_404(RutaMonitoreo, pk=pk)
    form = RutaMonitoreoForm(request.POST or None, instance=ruta)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Ruta de monitoreo actualizada correctamente.')
        return redirect('monitoreo_lista')
    return render(request, 'core/monitoreo/ruta_form.html', {'form': form, 'ruta': ruta, 'titulo': 'Editar ruta de monitoreo'})


def obtener_programacion_monitoreo(tipo, programacion_id):
    if tipo == 'reparto':
        return get_object_or_404(ProgramacionUnidad, pk=programacion_id), {'programacion_unidad': programacion_id}
    if tipo == 'recolecta':
        return get_object_or_404(ProgramacionRecolecta, pk=programacion_id), {'programacion_recolecta': programacion_id}
    if tipo == 'huamantla':
        return get_object_or_404(ProgramacionHuamantla, pk=programacion_id), {'programacion_huamantla': programacion_id}
    raise PermissionDenied('Tipo de programacion no disponible para monitoreo.')


@login_required(login_url='login')
def monitoreo_ruta_programacion(request, tipo, programacion_id):
    require_groups(request.user, ['Monitoreo', 'ProgramaciÃ³n'])
    programacion, filtros = obtener_programacion_monitoreo(tipo, programacion_id)
    ruta, creada = RutaMonitoreo.objects.get_or_create(
        **filtros,
        defaults={
            'nombre': str(getattr(programacion, 'operador', '') or programacion),
            'creado_por': request.user,
        },
    )
    if creada:
        messages.success(request, 'Ruta creada para la programacion. Captura el link de Google Maps y sus paradas.')
    return redirect('monitoreo_ruta_editar', pk=ruta.pk)


@login_required(login_url='login')
def monitoreo_parada_nueva(request, ruta_id):
    require_groups(request.user, ['Monitoreo', 'Programación'])
    ruta = get_object_or_404(RutaMonitoreo, pk=ruta_id)
    form = ParadaAutorizadaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        parada = form.save(commit=False)
        parada.ruta = ruta
        parada.save()
        messages.success(request, 'Parada autorizada agregada correctamente.')
        return redirect('monitoreo_ruta_editar', pk=ruta.pk)
    return render(request, 'core/monitoreo/parada_form.html', {'form': form, 'ruta': ruta, 'titulo': 'Nueva parada autorizada'})


@login_required(login_url='login')
def monitoreo_enviar_ruta(request, pk):
    require_groups(request.user, ['Monitoreo', 'Programación'])
    ruta = get_object_or_404(
        RutaMonitoreo.objects.select_related(
            'programacion_unidad__operador',
            'programacion_recolecta__operador',
            'programacion_huamantla__operador',
        ),
        pk=pk,
    )
    operador = ruta.operador
    if not operador:
        messages.error(request, 'La ruta no tiene operador asignado.')
        return redirect('monitoreo_lista')
    mensaje = 'Monitoreo te envio la ruta autorizada.'
    if ruta.url_google_maps:
        mensaje += f' Abrela aqui: {ruta.url_google_maps}'
    if ruta.instrucciones:
        mensaje += f' Indicaciones: {ruta.instrucciones}'
    NotificacionERP.objects.create(
        modulo_destino='Monitoreo',
        operador_destino=operador,
        titulo='Ruta autorizada',
        mensaje=mensaje,
        tipo='Monitoreo',
        creado_por=request.user,
        fecha_expiracion=timezone.now() + timedelta(hours=24),
    )
    EventoMonitoreo.objects.create(
        ruta=ruta,
        programacion_unidad=ruta.programacion_unidad,
        operador=operador,
        tipo_evento=EventoMonitoreo.TipoEvento.MENSAJE_OPERADOR,
        mensaje=mensaje,
    )
    messages.success(request, 'Ruta enviada al Portal de Operadores.')
    return redirect('monitoreo_lista')


def require_fiscal_access(user, readonly=False):
    grupos = ['Facturacion', 'Facturación', 'Carta Porte', 'ProgramaciÃ³n', 'Consulta / DirecciÃ³n']
    if readonly:
        grupos.append('Vigilancia')
    require_groups(user, grupos)


@login_required(login_url='login')
def carta_porte_lista(request):
    require_fiscal_access(request.user, readonly=True)
    cartas = CartaPorte.objects.select_related('programacion_unidad', 'programacion_unidad__unidad', 'programacion_unidad__operador', 'cliente_fiscal', 'destino')
    return render(request, 'core/carta_porte/lista.html', {'cartas': cartas})


@login_required(login_url='login')
def carta_porte_nueva(request):
    require_fiscal_access(request.user)
    form = CartaPorteForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        carta = form.save(commit=False)
        carta.usuario_genero = request.user
        carta.save()
        crear_bitacora_fiscal('Creacion Carta Porte', user=request.user, carta_porte=carta)
        messages.success(request, 'Carta Porte creada correctamente.')
        return redirect('carta_porte_detalle', pk=carta.pk)
    return render(request, 'core/carta_porte/form.html', {'form': form, 'titulo': 'Nueva Carta Porte'})


@login_required(login_url='login')
def carta_porte_desde_viaje(request, pk):
    require_fiscal_access(request.user)
    programacion = get_object_or_404(query_programaciones_completas(), pk=pk)
    carta = obtener_o_crear_carta_porte(programacion, user=request.user)
    messages.success(request, 'Carta Porte abierta desde el viaje programado.')
    return redirect('carta_porte_detalle', pk=carta.pk)


@login_required(login_url='login')
def carta_porte_detalle(request, pk):
    require_fiscal_access(request.user, readonly=True)
    carta = get_object_or_404(
        CartaPorte.objects.select_related('programacion_unidad', 'cliente_fiscal', 'destino').prefetch_related('mercancias', 'ubicaciones', 'bitacora'),
        pk=pk,
    )
    factura = carta.facturas.first()
    return render(request, 'core/carta_porte/detalle.html', {
        'carta': carta,
        'factura': factura,
        'faltantes': carta.validar_datos_requeridos(),
        'timbrado_configurado': timbrado_configurado(),
    })


@login_required(login_url='login')
def carta_porte_editar(request, pk):
    require_fiscal_access(request.user)
    carta = get_object_or_404(CartaPorte, pk=pk)
    form = CartaPorteForm(request.POST or None, request.FILES or None, instance=carta)
    mercancia_form = CartaPorteMercanciaForm(request.POST or None, prefix='mercancia')
    ubicacion_form = CartaPorteUbicacionForm(request.POST or None, prefix='ubicacion')
    if request.method == 'POST':
        if 'guardar_carta' in request.POST and form.is_valid():
            anterior = carta.estado
            carta = form.save()
            crear_bitacora_fiscal('Edicion Carta Porte', user=request.user, carta_porte=carta, antes=anterior, despues=carta.estado)
            messages.success(request, 'Carta Porte actualizada correctamente.')
            return redirect('carta_porte_detalle', pk=carta.pk)
        if 'agregar_mercancia' in request.POST and mercancia_form.is_valid():
            mercancia = mercancia_form.save(commit=False)
            mercancia.carta_porte = carta
            mercancia.save()
            crear_bitacora_fiscal('Mercancia agregada Carta Porte', user=request.user, carta_porte=carta)
            messages.success(request, 'Mercancia agregada correctamente.')
            return redirect('carta_porte_editar', pk=carta.pk)
        if 'agregar_ubicacion' in request.POST and ubicacion_form.is_valid():
            ubicacion = ubicacion_form.save(commit=False)
            ubicacion.carta_porte = carta
            ubicacion.save()
            crear_bitacora_fiscal('Ubicacion agregada Carta Porte', user=request.user, carta_porte=carta)
            messages.success(request, 'Ubicacion agregada correctamente.')
            return redirect('carta_porte_editar', pk=carta.pk)
    return render(request, 'core/carta_porte/form.html', {
        'form': form,
        'mercancia_form': mercancia_form,
        'ubicacion_form': ubicacion_form,
        'carta': carta,
        'titulo': 'Editar Carta Porte',
    })


@login_required(login_url='login')
def carta_porte_validar(request, pk):
    require_fiscal_access(request.user)
    carta = get_object_or_404(CartaPorte, pk=pk)
    faltantes = carta.validar_datos_requeridos()
    if faltantes:
        carta.estado = CartaPorte.Estado.PENDIENTE_INFORMACION
        carta.save(update_fields=['estado', 'fecha_actualizacion'])
        crear_bitacora_fiscal('Validacion Carta Porte con faltantes', user=request.user, carta_porte=carta, observaciones='; '.join(faltantes))
        messages.warning(request, 'Carta Porte incompleta: ' + '; '.join(faltantes))
    else:
        carta.marcar_validada(user=request.user)
        crear_bitacora_fiscal('Validacion Carta Porte', user=request.user, carta_porte=carta, despues=carta.estado)
        messages.success(request, 'Carta Porte validada internamente.')
    return redirect('carta_porte_detalle', pk=carta.pk)


@login_required(login_url='login')
def carta_porte_generar(request, pk):
    require_fiscal_access(request.user)
    carta = get_object_or_404(CartaPorte, pk=pk)
    if not timbrado_configurado():
        carta.estado = CartaPorte.Estado.PENDIENTE_TIMBRADO
        carta.error_timbrado = 'Timbrado no configurado. Configure proveedor fiscal/PAC.'
        carta.save(update_fields=['estado', 'error_timbrado', 'fecha_actualizacion'])
        crear_bitacora_fiscal('Timbrado Carta Porte pendiente', user=request.user, carta_porte=carta, observaciones=carta.error_timbrado)
        messages.warning(request, carta.error_timbrado)
        return redirect('carta_porte_detalle', pk=carta.pk)
    messages.warning(request, 'Integracion PAC pendiente de implementar en FASE 3.')
    return redirect('carta_porte_detalle', pk=carta.pk)


@login_required(login_url='login')
def carta_porte_pdf(request, pk):
    require_fiscal_access(request.user, readonly=True)
    carta = get_object_or_404(CartaPorte, pk=pk)
    if carta.pdf:
        return redirect(carta.pdf.url)
    return HttpResponse(f'Documento preliminar, no fiscal\nCarta Porte: {carta}\nEstado: {carta.estado}', content_type='text/plain')


@login_required(login_url='login')
def carta_porte_xml(request, pk):
    require_fiscal_access(request.user, readonly=True)
    carta = get_object_or_404(CartaPorte, pk=pk)
    if carta.xml:
        return redirect(carta.xml.url)
    return HttpResponse(f'<CartaPorte preliminar="true" fiscal="false" id="{carta.pk}" estado="{carta.estado}" />', content_type='application/xml')


@login_required(login_url='login')
def carta_porte_cancelar(request, pk):
    require_fiscal_access(request.user)
    carta = get_object_or_404(CartaPorte, pk=pk)
    carta.estado = CartaPorte.Estado.CANCELADA
    carta.save(update_fields=['estado', 'fecha_actualizacion'])
    crear_bitacora_fiscal('Cancelacion Carta Porte', user=request.user, carta_porte=carta)
    messages.success(request, 'Carta Porte cancelada.')
    return redirect('carta_porte_detalle', pk=carta.pk)


@login_required(login_url='login')
def facturacion_lista(request):
    require_fiscal_access(request.user, readonly=True)
    facturas = Factura.objects.select_related('programacion_unidad', 'programacion_unidad__unidad', 'programacion_unidad__operador', 'cliente_fiscal', 'carta_porte')
    return render(request, 'core/facturacion/lista.html', {'facturas': facturas})


@login_required(login_url='login')
def facturacion_catalogos(request):
    require_fiscal_access(request.user, readonly=True)
    tarjetas = [
        {'titulo': 'Sello digital', 'descripcion': 'Certificados CSD, llave privada, vigencias y estatus.', 'url': reverse('sellos_digitales_lista')},
        {'titulo': 'Folios', 'descripcion': 'Series, folios y complemento de timbrado por documento.', 'url': reverse('folios_fiscales_lista')},
        {'titulo': 'Clientes', 'descripcion': 'Datos fiscales, domicilio, formatos, procesos y contactos.', 'url': reverse('clientes_fiscales_lista')},
        {'titulo': 'Concepto de facturacion', 'descripcion': 'Base para conceptos de factura por viaje o servicio.', 'url': reverse('facturacion_lista')},
        {'titulo': 'Parametros de configuracion', 'descripcion': 'Empresa, PAC, correo y reglas fiscales.', 'url': reverse('parametros_generales')},
    ]
    return render(request, 'core/facturacion/catalogos.html', {'tarjetas': tarjetas})


@login_required(login_url='login')
def sellos_digitales_lista(request):
    require_fiscal_access(request.user, readonly=True)
    sellos = CertificadoSelloDigital.objects.select_related('empresa', 'creado_por')
    return render(request, 'core/facturacion/sellos_lista.html', {'sellos': sellos})


@login_required(login_url='login')
def sello_digital_form(request, pk=None):
    require_fiscal_access(request.user)
    sello = get_object_or_404(CertificadoSelloDigital, pk=pk) if pk else None
    form = CertificadoSelloDigitalForm(request.POST or None, request.FILES or None, instance=sello)
    if request.method == 'POST' and form.is_valid():
        sello = form.save(commit=False)
        if not sello.creado_por_id:
            sello.creado_por = request.user
        sello.save()
        messages.success(request, 'Certificado de sello digital guardado.')
        return redirect('sellos_digitales_lista')
    return render(request, 'core/facturacion/sello_form.html', {
        'form': form,
        'titulo': 'Modificar sello digital' if sello else 'Agregar sello digital',
    })


@login_required(login_url='login')
def folios_fiscales_lista(request):
    require_fiscal_access(request.user, readonly=True)
    folios = FolioFiscalERP.objects.select_related('empresa')
    return render(request, 'core/facturacion/folios_lista.html', {'folios': folios})


@login_required(login_url='login')
def folio_fiscal_form(request, pk=None):
    require_fiscal_access(request.user)
    folio = get_object_or_404(FolioFiscalERP, pk=pk) if pk else None
    form = FolioFiscalERPForm(request.POST or None, instance=folio)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Folio fiscal guardado.')
        return redirect('folios_fiscales_lista')
    return render(request, 'core/facturacion/folio_form.html', {
        'form': form,
        'titulo': 'Configurar folio/timbrado' if folio else 'Agregar folio fiscal',
    })


@login_required(login_url='login')
def clientes_fiscales_lista(request):
    require_fiscal_access(request.user, readonly=True)
    consulta = request.GET.get('q', '').strip()
    clientes = ClienteFiscal.objects.all()
    if consulta:
        clientes = clientes.filter(
            Q(razon_social__icontains=consulta)
            | Q(nombre_comercial__icontains=consulta)
            | Q(rfc__icontains=consulta)
            | Q(numero_cliente__icontains=consulta)
        )
    return render(request, 'core/facturacion/clientes_lista.html', {
        'clientes': clientes,
        'consulta': consulta,
    })


@login_required(login_url='login')
def cliente_fiscal_form(request, pk=None):
    require_fiscal_access(request.user)
    cliente = get_object_or_404(ClienteFiscal, pk=pk) if pk else None
    FormatoFormSet = inlineformset_factory(
        ClienteFiscal,
        ClienteFiscalFormato,
        form=ClienteFiscalFormatoForm,
        extra=1,
        can_delete=True,
    )
    ContactoFormSet = inlineformset_factory(
        ClienteFiscal,
        ClienteFiscalContacto,
        form=ClienteFiscalContactoForm,
        extra=1,
        can_delete=True,
    )
    form = ClienteFiscalForm(request.POST or None, request.FILES or None, instance=cliente)
    formatos_formset = FormatoFormSet(request.POST or None, instance=cliente, prefix='formatos')
    contactos_formset = ContactoFormSet(request.POST or None, instance=cliente, prefix='contactos')
    if request.method == 'POST' and form.is_valid() and formatos_formset.is_valid() and contactos_formset.is_valid():
        cliente = form.save()
        formatos_formset.instance = cliente
        contactos_formset.instance = cliente
        formatos_formset.save()
        contactos_formset.save()
        messages.success(request, 'Cliente fiscal guardado.')
        return redirect('clientes_fiscales_lista')
    return render(request, 'core/facturacion/cliente_form.html', {
        'form': form,
        'formatos_formset': formatos_formset,
        'contactos_formset': contactos_formset,
        'cliente': cliente,
        'titulo': 'Modificar cliente' if cliente else 'Agregar cliente',
    })


def cobranza_facturas_filtradas(request):
    facturas = Factura.objects.select_related('cliente_fiscal', 'programacion_unidad', 'carta_porte').order_by('-fecha_creacion')
    desde = request.GET.get('desde')
    hasta = request.GET.get('hasta')
    documento = request.GET.get('documento')
    moneda = request.GET.get('moneda')
    estado = request.GET.get('estado')
    cliente = request.GET.get('cliente')
    if desde:
        facturas = facturas.filter(fecha_creacion__date__gte=desde)
    if hasta:
        facturas = facturas.filter(fecha_creacion__date__lte=hasta)
    if documento:
        facturas = facturas.filter(Q(folio_interno__icontains=documento) | Q(uuid__icontains=documento))
    if moneda:
        facturas = facturas.filter(moneda=moneda)
    if estado:
        facturas = facturas.filter(estado=estado)
    if cliente:
        facturas = facturas.filter(Q(razon_social__icontains=cliente) | Q(cliente_fiscal__razon_social__icontains=cliente) | Q(rfc_cliente__icontains=cliente))
    return facturas


def saldo_factura_cobranza(factura):
    pagos = factura.pagos_cobranza.exclude(estado=PagoAbonoCobranza.Estado.CANCELADO).aggregate(total=Sum('importe'))['total'] or Decimal('0')
    notas = factura.notas_credito.exclude(estado=NotaCreditoCobranza.Estado.CANCELADA).aggregate(total=Sum('importe'))['total'] or Decimal('0')
    return factura.total - pagos - notas


@login_required(login_url='login')
def cobranza_lista(request):
    require_fiscal_access(request.user, readonly=True)
    facturas = cobranza_facturas_filtradas(request)
    filas = []
    for factura in facturas[:300]:
        filas.append({
            'factura': factura,
            'pagos': factura.pagos_cobranza.exclude(estado=PagoAbonoCobranza.Estado.CANCELADO).aggregate(total=Sum('importe'))['total'] or Decimal('0'),
            'notas': factura.notas_credito.exclude(estado=NotaCreditoCobranza.Estado.CANCELADA).aggregate(total=Sum('importe'))['total'] or Decimal('0'),
            'saldo': saldo_factura_cobranza(factura),
        })
    return render(request, 'core/cobranza/lista.html', {
        'filas': filas,
        'clientes': ClienteFiscal.objects.filter(activo=True).order_by('razon_social')[:200],
        'estados_factura': Factura.Estado.choices,
        'filtros': request.GET,
    })


@login_required(login_url='login')
def cobranza_pago_nuevo(request, factura_id=None):
    require_fiscal_access(request.user)
    initial = {}
    if factura_id:
        factura = get_object_or_404(Factura.objects.select_related('cliente_fiscal'), pk=factura_id)
        initial = {
            'factura': factura,
            'cliente': factura.cliente_fiscal,
            'moneda': factura.moneda,
            'importe': saldo_factura_cobranza(factura),
        }
    form = PagoAbonoCobranzaForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        pago = form.save(commit=False)
        pago.usuario_registro = request.user
        pago.save()
        messages.success(request, 'Pago/abono registrado.')
        return redirect('cobranza_lista')
    return render(request, 'core/cobranza/form.html', {'form': form, 'titulo': 'Registrar pago/abono'})


@login_required(login_url='login')
def cobranza_notas_credito(request):
    require_fiscal_access(request.user, readonly=True)
    notas = NotaCreditoCobranza.objects.select_related('factura', 'cliente')
    return render(request, 'core/cobranza/notas_credito.html', {'notas': notas})


@login_required(login_url='login')
def cobranza_nota_credito_nueva(request, factura_id=None):
    require_fiscal_access(request.user)
    initial = {}
    if factura_id:
        factura = get_object_or_404(Factura.objects.select_related('cliente_fiscal'), pk=factura_id)
        initial = {'factura': factura, 'cliente': factura.cliente_fiscal, 'importe': saldo_factura_cobranza(factura)}
    form = NotaCreditoCobranzaForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        nota = form.save(commit=False)
        nota.usuario_registro = request.user
        nota.save()
        messages.success(request, 'Nota de credito registrada.')
        return redirect('cobranza_notas_credito')
    return render(request, 'core/cobranza/form.html', {'form': form, 'titulo': 'Registrar nota de credito'})


@login_required(login_url='login')
def cobranza_contra_recibos(request):
    require_fiscal_access(request.user, readonly=True)
    recibos = ContraReciboCliente.objects.select_related('cliente').prefetch_related('facturas')
    return render(request, 'core/cobranza/contra_recibos.html', {'recibos': recibos})


@login_required(login_url='login')
def cobranza_contra_recibo_nuevo(request):
    require_fiscal_access(request.user)
    form = ContraReciboClienteForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        recibo = form.save(commit=False)
        recibo.usuario_registro = request.user
        recibo.save()
        form.save_m2m()
        messages.success(request, 'Contra recibo registrado.')
        return redirect('cobranza_contra_recibos')
    return render(request, 'core/cobranza/form.html', {'form': form, 'titulo': 'Registrar contra recibo'})


@login_required(login_url='login')
def cobranza_estados_cuenta(request):
    require_fiscal_access(request.user, readonly=True)
    envios = EstadoCuentaEnvio.objects.select_related('cliente')
    return render(request, 'core/cobranza/estados_cuenta.html', {'envios': envios})


@login_required(login_url='login')
def cobranza_estado_cuenta_nuevo(request):
    require_fiscal_access(request.user)
    form = EstadoCuentaEnvioForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        envio = form.save(commit=False)
        envio.usuario_registro = request.user
        envio.save()
        messages.success(request, 'Estado de cuenta registrado.')
        return redirect('cobranza_estados_cuenta')
    return render(request, 'core/cobranza/form.html', {'form': form, 'titulo': 'Enviar/registrar estado de cuenta'})


@login_required(login_url='login')
def facturacion_nueva(request):
    require_fiscal_access(request.user)
    form = FacturaForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        factura = form.save(commit=False)
        factura.usuario_genero = request.user
        factura.save()
        crear_bitacora_fiscal('Creacion factura', user=request.user, factura=factura)
        messages.success(request, 'Factura creada correctamente.')
        return redirect('facturacion_detalle', pk=factura.pk)
    return render(request, 'core/facturacion/form.html', {'form': form, 'titulo': 'Nueva factura'})


@login_required(login_url='login')
def facturacion_desde_viaje(request, pk):
    require_fiscal_access(request.user)
    programacion = get_object_or_404(query_programaciones_completas(), pk=pk)
    factura = obtener_o_crear_factura(programacion, user=request.user)
    messages.success(request, 'Factura abierta desde el viaje programado.')
    return redirect('facturacion_detalle', pk=factura.pk)


@login_required(login_url='login')
def facturacion_detalle(request, pk):
    require_fiscal_access(request.user, readonly=True)
    factura = get_object_or_404(
        Factura.objects.select_related('programacion_unidad', 'cliente_fiscal', 'carta_porte').prefetch_related('conceptos', 'bitacora'),
        pk=pk,
    )
    return render(request, 'core/facturacion/detalle.html', {
        'factura': factura,
        'faltantes': factura.validar_datos_requeridos(),
        'timbrado_configurado': timbrado_configurado(),
    })


@login_required(login_url='login')
def facturacion_editar(request, pk):
    require_fiscal_access(request.user)
    factura = get_object_or_404(Factura, pk=pk)
    form = FacturaForm(request.POST or None, request.FILES or None, instance=factura)
    concepto_form = FacturaConceptoForm(request.POST or None, prefix='concepto')
    if request.method == 'POST':
        if 'guardar_factura' in request.POST and form.is_valid():
            anterior = factura.estado
            factura = form.save()
            crear_bitacora_fiscal('Edicion factura', user=request.user, factura=factura, antes=anterior, despues=factura.estado)
            messages.success(request, 'Factura actualizada correctamente.')
            return redirect('facturacion_detalle', pk=factura.pk)
        if 'agregar_concepto' in request.POST and concepto_form.is_valid():
            concepto = concepto_form.save(commit=False)
            concepto.factura = factura
            concepto.save()
            crear_bitacora_fiscal('Concepto agregado factura', user=request.user, factura=factura)
            messages.success(request, 'Concepto agregado correctamente.')
            return redirect('facturacion_editar', pk=factura.pk)
    return render(request, 'core/facturacion/form.html', {
        'form': form,
        'concepto_form': concepto_form,
        'factura': factura,
        'titulo': 'Editar factura',
    })


@login_required(login_url='login')
def facturacion_validar(request, pk):
    require_fiscal_access(request.user)
    factura = get_object_or_404(Factura, pk=pk)
    faltantes = factura.validar_datos_requeridos()
    if faltantes:
        factura.estado = Factura.Estado.PENDIENTE_INFORMACION
        factura.save(update_fields=['estado', 'fecha_actualizacion'])
        crear_bitacora_fiscal('Validacion factura con faltantes', user=request.user, factura=factura, observaciones='; '.join(faltantes))
        messages.warning(request, 'Factura incompleta: ' + '; '.join(faltantes))
    else:
        factura.estado = Factura.Estado.VALIDADA
        factura.usuario_valido = request.user
        factura.save(update_fields=['estado', 'usuario_valido', 'fecha_actualizacion'])
        crear_bitacora_fiscal('Validacion factura', user=request.user, factura=factura, despues=factura.estado)
        messages.success(request, 'Factura validada internamente.')
    return redirect('facturacion_detalle', pk=factura.pk)


@login_required(login_url='login')
def facturacion_timbrar(request, pk):
    require_fiscal_access(request.user)
    factura = get_object_or_404(Factura, pk=pk)
    if not timbrado_configurado():
        factura.estado = Factura.Estado.PENDIENTE_TIMBRADO
        factura.error_timbrado = 'Timbrado no configurado. Configure proveedor fiscal/PAC.'
        factura.save(update_fields=['estado', 'error_timbrado', 'fecha_actualizacion'])
        crear_bitacora_fiscal('Timbrado factura pendiente', user=request.user, factura=factura, observaciones=factura.error_timbrado)
        messages.warning(request, factura.error_timbrado)
        return redirect('facturacion_detalle', pk=factura.pk)
    messages.warning(request, 'Integracion PAC pendiente de implementar en FASE 3.')
    return redirect('facturacion_detalle', pk=factura.pk)


@login_required(login_url='login')
def facturacion_pdf(request, pk):
    require_fiscal_access(request.user, readonly=True)
    factura = get_object_or_404(Factura, pk=pk)
    if factura.pdf:
        return redirect(factura.pdf.url)
    return HttpResponse(f'Documento preliminar, no fiscal\nFactura: {factura}\nTotal: {factura.total}', content_type='text/plain')


@login_required(login_url='login')
def facturacion_xml(request, pk):
    require_fiscal_access(request.user, readonly=True)
    factura = get_object_or_404(Factura, pk=pk)
    if factura.xml:
        return redirect(factura.xml.url)
    return HttpResponse(f'<Factura preliminar="true" fiscal="false" id="{factura.pk}" estado="{factura.estado}" total="{factura.total}" />', content_type='application/xml')


@login_required(login_url='login')
def facturacion_cancelar(request, pk):
    require_fiscal_access(request.user)
    factura = get_object_or_404(Factura, pk=pk)
    factura.estado = Factura.Estado.CANCELADA
    factura.save(update_fields=['estado', 'fecha_actualizacion'])
    crear_bitacora_fiscal('Cancelacion factura', user=request.user, factura=factura)
    messages.success(request, 'Factura cancelada.')
    return redirect('facturacion_detalle', pk=factura.pk)


@login_required(login_url='login')
def vigilancia_autorizar_salida_documental(request, pk):
    require_permission(request.user, 'core.can_autorizar_salida_sin_documentos')
    programacion = get_object_or_404(query_programaciones_completas(), pk=pk)
    form = AutorizacionDocumentalSalidaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        autorizacion = form.save(commit=False)
        autorizacion.programacion_unidad = programacion
        autorizacion.usuario_autoriza = request.user
        autorizacion.save()
        crear_bitacora_fiscal('Autorizacion excepcional de salida', user=request.user, observaciones=autorizacion.motivo)
        messages.success(request, 'Salida autorizada excepcionalmente por documentacion fiscal.')
        return redirect('vigilancia_detalle', pk=programacion.pk)
    return render(request, 'core/vigilancia/autorizacion_documental.html', {
        'form': form,
        'programacion': programacion,
        'estado_documental': estado_documental_programacion(programacion),
    })


def recolecta_operador_or_404(user, pk):
    operador = require_operador_portal(user)
    filtros = {'pk': pk}
    if operador:
        filtros['operador'] = operador
    return get_object_or_404(
        ProgramacionRecolecta.objects.select_related('remolque', 'unidad', 'dolly', 'operador'),
        **filtros,
    )


def huamantla_operador_or_404(user, pk):
    operador = require_operador_portal(user)
    filtros = {'pk': pk}
    if operador:
        filtros['operador'] = operador
    return get_object_or_404(
        ProgramacionHuamantla.objects.select_related(
            'destino',
            'unidad',
            'remolque_1',
            'remolque_2',
            'dolly',
            'operador',
        ),
        **filtros,
    )


def aviso_operador_or_404(user, pk):
    programacion = programacion_operador_or_404(user, pk)
    return get_object_or_404(
        AvisoViajeOperador.objects.select_related(
            'programacion_unidad',
            'programacion_unidad__unidad',
            'programacion_unidad__dolly',
            'programacion_unidad__operador',
            'operador',
        ),
        programacion_unidad=programacion,
        operador=programacion.operador,
    )


def aviso_recolecta_operador_or_404(user, pk):
    programacion = recolecta_operador_or_404(user, pk)
    return get_object_or_404(
        AvisoViajeOperador.objects.select_related(
            'programacion_recolecta',
            'programacion_recolecta__unidad',
            'programacion_recolecta__remolque',
            'programacion_recolecta__operador',
            'operador',
        ),
        programacion_recolecta=programacion,
        operador=programacion.operador,
    )


def aviso_huamantla_operador_or_404(user, pk):
    programacion = huamantla_operador_or_404(user, pk)
    return get_object_or_404(
        AvisoViajeOperador.objects.select_related(
            'programacion_huamantla',
            'programacion_huamantla__destino',
            'programacion_huamantla__unidad',
            'programacion_huamantla__remolque_1',
            'programacion_huamantla__remolque_2',
            'programacion_huamantla__dolly',
            'programacion_huamantla__operador',
            'operador',
        ),
        programacion_huamantla=programacion,
        operador=programacion.operador,
    )


def viaje_cerrado_para_operador(programacion):
    registro = getattr(programacion, 'registro_vigilancia', None)
    return (
        programacion.estado == ProgramacionUnidad.Estado.CERRADO
        or bool(registro and registro.regreso_confirmado)
    )


def huamantla_cerrada_para_operador(programacion):
    registro = getattr(programacion, 'registro_vigilancia', None)
    return (
        programacion.estado_operativo == ProgramacionHuamantla.EstadoOperativo.CERRADO
        or bool(registro and registro.regreso_confirmado)
    )


def bloquear_edicion_operador_si_cerrado(request, programacion):
    if viaje_cerrado_para_operador(programacion):
        messages.warning(request, 'Este viaje ya fue cerrado por Vigilancia. Solo puedes consultarlo.')
        return True
    return False


def datos_programacion_operador(programacion):
    programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
    venta = programacion_remolque.venta if programacion_remolque else None
    registro_vigilancia = getattr(programacion, 'registro_vigilancia', None)
    try:
        checklist = programacion.checklist_preoperativo
    except ChecklistPreoperativo.DoesNotExist:
        checklist = None
    return {
        'programacion': programacion,
        'programacion_remolque': programacion_remolque,
        'venta': venta,
        'vigilancia': registro_vigilancia,
        'viaje_cerrado': viaje_cerrado_para_operador(programacion),
        'checklist': checklist,
        'eventos_bitacora': programacion.bitacora_operador.count(),
    }


def whatsapp_url(aviso):
    if not aviso:
        return ''
    telefono = limpiar_telefono_whatsapp(aviso.telefono_destino)
    if not telefono:
        return ''
    return f'https://wa.me/{telefono}?text={quote(aviso.mensaje_generado)}'


def limpiar_telefono_whatsapp(telefono):
    return ''.join(caracter for caracter in (telefono or '') if caracter.isdigit())


def obtener_telefono_operador(operador):
    for campo in ('telefono', 'celular', 'numero_telefono', 'telefono_operador', 'tel'):
        if hasattr(operador, campo):
            valor = getattr(operador, campo) or ''
            if valor:
                return valor
    return ''


def enviar_whatsapp_operador(aviso):
    telefono = limpiar_telefono_whatsapp(aviso.telefono_destino)
    if not telefono:
        aviso.error_whatsapp = 'Sin teléfono del operador.'
        return False
    if not getattr(settings, 'WHATSAPP_API_ENABLED', False):
        aviso.error_whatsapp = 'WhatsApp no configurado.'
        return False
    aviso.whatsapp_enviado = True
    aviso.fecha_envio_whatsapp = timezone.now()
    aviso.respuesta_whatsapp = 'Envío WhatsApp preparado. Integra aquí el proveedor configurado.'
    aviso.error_whatsapp = ''
    return True


def enviar_sms_operador(aviso):
    telefono = limpiar_telefono_whatsapp(aviso.telefono_destino)
    if not telefono:
        aviso.error_sms = 'Sin teléfono del operador.'
        return False
    if not getattr(settings, 'SMS_API_ENABLED', False):
        aviso.error_sms = 'SMS no configurado.'
        return False
    aviso.sms_enviado = True
    aviso.fecha_envio_sms = timezone.now()
    aviso.respuesta_sms = 'Envío SMS preparado. Integra aquí el proveedor configurado.'
    aviso.error_sms = ''
    return True


def intentar_envio_aviso_operador(aviso):
    if not aviso.telefono_destino:
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.SIN_TELEFONO
        aviso.metodo_envio = AvisoViajeOperador.MetodoEnvio.NO_ENVIADO
        aviso.error_envio = 'Sin teléfono del operador. Mensaje generado para envío manual.'
        return aviso

    if enviar_whatsapp_operador(aviso):
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.WHATSAPP_ENVIADO
        aviso.metodo_envio = AvisoViajeOperador.MetodoEnvio.WHATSAPP
        aviso.fecha_envio = aviso.fecha_envio_whatsapp
        aviso.error_envio = ''
        return aviso

    if enviar_sms_operador(aviso):
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.SMS_ENVIADO
        aviso.metodo_envio = AvisoViajeOperador.MetodoEnvio.SMS
        aviso.fecha_envio = aviso.fecha_envio_sms
        aviso.error_envio = ''
        return aviso

    aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.MENSAJE_GENERADO
    aviso.metodo_envio = AvisoViajeOperador.MetodoEnvio.MANUAL
    aviso.error_envio = '; '.join(
        mensaje for mensaje in (aviso.error_whatsapp, aviso.error_sms) if mensaje
    ) or 'Mensaje generado para envío manual.'
    return aviso


def generar_o_actualizar_aviso_operador(programacion, request=None, creado_por=None, regenerar_codigo=False):
    if not programacion.operador_id:
        return None
    if programacion.estado in (ProgramacionUnidad.Estado.CERRADO, ProgramacionUnidad.Estado.CANCELADO):
        try:
            return programacion.aviso_operador
        except AvisoViajeOperador.DoesNotExist:
            return None

    aviso, creado = AvisoViajeOperador.objects.get_or_create(
        programacion_unidad=programacion,
        defaults={
            'operador': programacion.operador,
            'creado_por': creado_por,
        },
    )
    operador_cambio = aviso.operador_id != programacion.operador_id
    if operador_cambio:
        aviso.observaciones = (aviso.observaciones + '\n' if aviso.observaciones else '') + 'Aviso actualizado por cambio de operador.'
        aviso.operador = programacion.operador
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.REASIGNADO
        aviso.generar_codigo()
    elif regenerar_codigo:
        aviso.generar_codigo()

    aviso.telefono_destino = obtener_telefono_operador(programacion.operador) or aviso.telefono_destino or ''
    if not aviso.creado_por_id and creado_por:
        aviso.creado_por = creado_por

    portal_url = ''
    if request:
        portal_url = request.build_absolute_uri(reverse('operador_viaje_detalle', args=[programacion.pk]))
    aviso.mensaje_generado = aviso.generar_mensaje(portal_url=portal_url)
    aviso.mensaje_sms = aviso.generar_mensaje_sms(portal_url=portal_url)
    aviso.enviado_automaticamente = True
    if aviso.respuesta_operador == AvisoViajeOperador.RespuestaOperador.PENDIENTE:
        intentar_envio_aviso_operador(aviso)
    aviso.save()
    return aviso


def generar_o_actualizar_aviso_recolecta(programacion, request=None, creado_por=None, regenerar_codigo=False):
    if not programacion.operador_id:
        return None
    if programacion.estado_operativo in (
        ProgramacionRecolecta.EstadoOperativo.CERRADO,
        ProgramacionRecolecta.EstadoOperativo.CANCELADO,
    ):
        try:
            return programacion.aviso_operador
        except AvisoViajeOperador.DoesNotExist:
            return None

    aviso, creado = AvisoViajeOperador.objects.get_or_create(
        programacion_recolecta=programacion,
        defaults={
            'operador': programacion.operador,
            'creado_por': creado_por,
        },
    )
    operador_cambio = aviso.operador_id != programacion.operador_id
    if operador_cambio:
        aviso.observaciones = (aviso.observaciones + '\n' if aviso.observaciones else '') + 'Aviso actualizado por cambio de operador en recolecta.'
        aviso.operador = programacion.operador
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.REASIGNADO
        aviso.generar_codigo()
    elif regenerar_codigo:
        aviso.generar_codigo()

    aviso.telefono_destino = obtener_telefono_operador(programacion.operador) or aviso.telefono_destino or ''
    if not aviso.creado_por_id and creado_por:
        aviso.creado_por = creado_por

    portal_url = ''
    if request:
        portal_url = request.build_absolute_uri(reverse('operador_recolecta_detalle', args=[programacion.pk]))
    aviso.mensaje_generado = aviso.generar_mensaje(portal_url=portal_url)
    aviso.mensaje_sms = aviso.generar_mensaje_sms(portal_url=portal_url)
    aviso.enviado_automaticamente = True
    if aviso.respuesta_operador == AvisoViajeOperador.RespuestaOperador.PENDIENTE:
        intentar_envio_aviso_operador(aviso)
    aviso.save()
    return aviso


def generar_o_actualizar_aviso_huamantla(programacion, request=None, creado_por=None, regenerar_codigo=False):
    if not programacion.operador_id:
        return None
    if programacion.estado_operativo in (
        ProgramacionHuamantla.EstadoOperativo.CERRADO,
        ProgramacionHuamantla.EstadoOperativo.CANCELADO,
    ):
        try:
            return programacion.aviso_operador
        except AvisoViajeOperador.DoesNotExist:
            return None

    aviso, creado = AvisoViajeOperador.objects.get_or_create(
        programacion_huamantla=programacion,
        defaults={
            'operador': programacion.operador,
            'creado_por': creado_por,
        },
    )
    operador_cambio = aviso.operador_id != programacion.operador_id
    if operador_cambio:
        aviso.observaciones = (aviso.observaciones + '\n' if aviso.observaciones else '') + 'Aviso actualizado por cambio de operador en Huamantla.'
        aviso.operador = programacion.operador
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.REASIGNADO
        aviso.generar_codigo()
    elif regenerar_codigo:
        aviso.generar_codigo()

    aviso.telefono_destino = obtener_telefono_operador(programacion.operador) or aviso.telefono_destino or ''
    if not aviso.creado_por_id and creado_por:
        aviso.creado_por = creado_por

    portal_url = ''
    if request:
        portal_url = request.build_absolute_uri(reverse('operador_huamantla_detalle', args=[programacion.pk]))
    aviso.mensaje_generado = aviso.generar_mensaje(portal_url=portal_url)
    aviso.mensaje_sms = aviso.generar_mensaje_sms(portal_url=portal_url)
    aviso.enviado_automaticamente = True
    if aviso.respuesta_operador == AvisoViajeOperador.RespuestaOperador.PENDIENTE:
        intentar_envio_aviso_operador(aviso)
    aviso.save()
    return aviso


def aviso_info(aviso):
    if not aviso:
        return {
            'aviso_texto': 'No generado',
            'respuesta_texto': 'Pendiente de respuesta',
            'respuesta_estado': 'pendiente',
            'respuesta_badge_class': 'status-warning',
            'respuesta_row_class': 'row-aviso-pendiente',
            'metodo_envio': 'No enviado',
            'codigo_texto': 'No verificado',
            'autorizado_salida': 'No',
            'whatsapp_texto': 'Sin mensaje',
            'whatsapp_url': '',
        }
    actualizar_aviso_vencido(aviso)
    respuesta = aviso.respuesta_operador or 'Pendiente'
    respuesta_estado = 'pendiente'
    respuesta_badge_class = 'status-warning'
    respuesta_row_class = 'row-aviso-pendiente'
    if aviso.respuesta_operador == AvisoViajeOperador.RespuestaOperador.ACEPTADO:
        respuesta = 'Aceptado'
        respuesta_estado = 'aceptado'
        respuesta_badge_class = 'status-success'
        respuesta_row_class = 'row-aviso-aceptado'
    elif aviso.respuesta_operador == AvisoViajeOperador.RespuestaOperador.RECHAZADO:
        respuesta = 'Rechazado'
        respuesta_estado = 'rechazado'
        respuesta_badge_class = 'status-danger'
        respuesta_row_class = 'row-aviso-rechazado'

    aviso_texto = aviso.estado_aviso or 'No generado'
    whatsapp_texto = 'Abrir WhatsApp' if aviso.telefono_destino else 'Sin teléfono'

    return {
        'aviso_texto': aviso_texto,
        'respuesta_texto': respuesta,
        'respuesta_estado': respuesta_estado,
        'respuesta_badge_class': respuesta_badge_class,
        'respuesta_row_class': respuesta_row_class,
        'metodo_envio': aviso.metodo_envio,
        'codigo_texto': 'Verificado' if aviso.codigo_verificado else 'No verificado',
        'autorizado_salida': 'Sí' if aviso.autorizado_para_salida() else 'No',
        'whatsapp_texto': whatsapp_texto,
        'whatsapp_url': whatsapp_url(aviso),
    }


def vigilancia_info(registro):
    if not registro:
        return {
            'salida_texto': 'No',
            'salida_badge_class': 'status-warning',
            'regreso_texto': 'No',
            'regreso_badge_class': 'status-warning',
            'estado_texto': 'Pendiente de salida',
            'estado_badge_class': 'status-warning',
            'fecha_salida': '',
            'fecha_regreso': '',
        }
    if registro.regreso_confirmado:
        estado_texto = 'Regreso confirmado'
        estado_badge_class = 'status-success'
    elif registro.salida_confirmada:
        estado_texto = 'En viaje'
        estado_badge_class = 'status-warning'
    else:
        estado_texto = 'Pendiente de salida'
        estado_badge_class = 'status-warning'
    return {
        'salida_texto': 'Si' if registro.salida_confirmada else 'No',
        'salida_badge_class': 'status-success' if registro.salida_confirmada else 'status-warning',
        'regreso_texto': 'Si' if registro.regreso_confirmado else 'No',
        'regreso_badge_class': 'status-success' if registro.regreso_confirmado else 'status-warning',
        'estado_texto': estado_texto,
        'estado_badge_class': estado_badge_class,
        'fecha_salida': registro.fecha_salida,
        'fecha_regreso': registro.fecha_regreso,
    }


def actualizar_aviso_vencido(aviso):
    if not aviso or aviso.codigo_verificado:
        return False
    if aviso.respuesta_operador != AvisoViajeOperador.RespuestaOperador.PENDIENTE:
        return False
    fecha_base = aviso.fecha_generacion_codigo or aviso.fecha_envio or aviso.fecha_actualizacion
    if not fecha_base:
        return False
    if timezone.now() - fecha_base <= timedelta(minutes=5):
        return False
    ahora = timezone.now()
    aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.RECHAZADO
    aviso.respuesta_operador = AvisoViajeOperador.RespuestaOperador.RECHAZADO
    aviso.fecha_respuesta = ahora
    aviso.fecha_rechazo = ahora
    aviso.motivo_rechazo = 'No acepto el viaje dentro de 5 minutos.'
    aviso.error_envio = 'Aviso vencido: el operador no acepto el viaje en 5 minutos.'
    aviso.save(update_fields=[
        'estado_aviso',
        'respuesta_operador',
        'fecha_respuesta',
        'fecha_rechazo',
        'motivo_rechazo',
        'error_envio',
        'fecha_actualizacion',
    ])
    return True


CHECKLIST_PREOPERATIVO_BASE = [
    ('Documentos', 'Tarjeta de circulación unidad', True),
    ('Documentos', 'Póliza de seguro', True),
    ('Documentos', 'Permiso correspondiente', True),
    ('Documentos', 'Licencia del operador', True),
    ('Unidad', 'Niveles de aceite', True),
    ('Unidad', 'Nivel de anticongelante', True),
    ('Unidad', 'Fugas visibles', True),
    ('Unidad', 'Luces delanteras y traseras', True),
    ('Unidad', 'Direccionales e intermitentes', True),
    ('Unidad', 'Frenos y presión de aire', True),
    ('Unidad', 'Llantas y birlos', True),
    ('Unidad', 'Quinta rueda', True),
    ('Remolque 1', 'Llantas y birlos', True),
    ('Remolque 1', 'Luces', True),
    ('Remolque 1', 'Frenos y mangueras', True),
    ('Remolque 1', 'Puertas y sellos', True),
    ('Remolque 1', 'Caja sin daños visibles', False),
    ('Remolque 2', 'Llantas y birlos si aplica', True),
    ('Remolque 2', 'Luces si aplica', True),
    ('Dolly', 'Llantas, perno, mangueras y frenos si aplica', True),
    ('Seguridad', 'Extintor', True),
    ('Seguridad', 'Triángulos reflejantes', True),
    ('Seguridad', 'Chaleco reflejante', False),
    ('Limpieza', 'Unidad limpia', False),
    ('Limpieza', 'Remolque limpio', False),
    ('Evidencia fotográfica', 'Foto frente de unidad', False),
    ('Evidencia fotográfica', 'Foto remolque 1', False),
    ('Evidencia fotográfica', 'Foto sobre de viaje', False),
]


CHECKLIST_PREOPERATIVO_BASE = [
    ('Documentacion', 'Tarjeta de circulacion de unidad', True),
    ('Documentacion', 'Tarjeta de circulacion de remolque 1', True),
    ('Documentacion', 'Tarjeta de circulacion de remolque 2 si aplica', True),
    ('Documentacion', 'Documentos del dolly si aplica', True),
    ('Documentacion', 'Seguro / poliza', True),
    ('Documentacion', 'Carta porte o documentacion del viaje', True),
    ('Documentacion', 'Sobre de viaje', False),
    ('Documentacion', 'Documentos del producto si aplica', False),
    ('Revision mecanica visual rapida', 'Unidad sin fugas visibles', False),
    ('Revision mecanica visual rapida', 'Luces funcionando', True),
    ('Revision mecanica visual rapida', 'Direccionales funcionando', False),
    ('Revision mecanica visual rapida', 'Frenos aparentan estar bien', True),
    ('Revision mecanica visual rapida', 'Llantas en buen estado', True),
    ('Revision mecanica visual rapida', 'Birlos completos a la vista', False),
    ('Revision mecanica visual rapida', 'Espejos y parabrisas bien', False),
    ('Revision mecanica visual rapida', 'Enganche / quinta rueda correcto', True),
    ('Revision mecanica visual rapida', 'Remolque 1 en buen estado visual', False),
    ('Revision mecanica visual rapida', 'Remolque 2 en buen estado visual si aplica', False),
    ('Revision mecanica visual rapida', 'Dolly en buen estado visual si aplica', False),
    ('Revision mecanica visual rapida', 'Mangueras conectadas correctamente', False),
    ('Revision mecanica visual rapida', 'Llanta auxiliar presente', False),
    ('Revision mecanica visual rapida', 'Extintor y triangulos presentes', False),
    ('Revision mecanica visual rapida', 'Unidad y caja limpias', False),
]


def obtener_o_crear_checklist(programacion):
    checklist, creado = ChecklistPreoperativo.objects.get_or_create(
        programacion_unidad=programacion,
        defaults={'operador': programacion.operador},
    )
    conceptos_actuales = set(checklist.detalles.values_list('concepto', flat=True))
    detalles = [
        ChecklistPreoperativoDetalle(
            checklist=checklist,
            categoria=categoria,
            concepto=concepto,
            es_critico=es_critico,
        )
        for categoria, concepto, es_critico in CHECKLIST_PREOPERATIVO_BASE
        if concepto not in conceptos_actuales
    ]
    if detalles:
        ChecklistPreoperativoDetalle.objects.bulk_create(detalles)
    return checklist


def obtener_o_crear_checklist_recolecta(programacion):
    checklist, creado = ChecklistPreoperativo.objects.get_or_create(
        programacion_recolecta=programacion,
        defaults={'operador': programacion.operador},
    )
    conceptos_actuales = set(checklist.detalles.values_list('concepto', flat=True))
    detalles = [
        ChecklistPreoperativoDetalle(
            checklist=checklist,
            categoria=categoria,
            concepto=concepto,
            es_critico=es_critico,
        )
        for categoria, concepto, es_critico in CHECKLIST_PREOPERATIVO_BASE
        if concepto not in conceptos_actuales
    ]
    if detalles:
        ChecklistPreoperativoDetalle.objects.bulk_create(detalles)
    return checklist


def obtener_o_crear_checklist_huamantla(programacion):
    checklist, creado = ChecklistPreoperativo.objects.get_or_create(
        programacion_huamantla=programacion,
        defaults={'operador': programacion.operador},
    )
    conceptos_actuales = set(checklist.detalles.values_list('concepto', flat=True))
    detalles = [
        ChecklistPreoperativoDetalle(
            checklist=checklist,
            categoria=categoria,
            concepto=concepto,
            es_critico=es_critico,
        )
        for categoria, concepto, es_critico in CHECKLIST_PREOPERATIVO_BASE
        if concepto not in conceptos_actuales
    ]
    if detalles:
        ChecklistPreoperativoDetalle.objects.bulk_create(detalles)
    return checklist


def detalles_checklist_rapido(checklist):
    conceptos = [concepto for _categoria, concepto, _es_critico in CHECKLIST_PREOPERATIVO_BASE]
    detalles = list(checklist.detalles.filter(concepto__in=conceptos))
    orden = {concepto: indice for indice, concepto in enumerate(conceptos)}
    return sorted(detalles, key=lambda detalle: orden.get(detalle.concepto, 999))


def formset_checklist_rapido(checklist, post=None, files=None):
    DetalleFormSet = modelformset_factory(
        ChecklistPreoperativoDetalle,
        form=ChecklistPreoperativoDetalleForm,
        extra=0,
    )
    return DetalleFormSet(
        post,
        files,
        queryset=ChecklistPreoperativoDetalle.objects.filter(
            pk__in=[detalle.pk for detalle in detalles_checklist_rapido(checklist)]
        ).order_by('categoria', 'id'),
    )


def _obtener_o_crear_checklist_legacy(programacion):
    checklist, creado = ChecklistPreoperativo.objects.get_or_create(
        programacion_unidad=programacion,
        defaults={'operador': programacion.operador},
    )
    if creado or not checklist.detalles.exists():
        detalles = [
            ChecklistPreoperativoDetalle(
                checklist=checklist,
                categoria=categoria,
                concepto=concepto,
                es_critico=es_critico,
            )
            for categoria, concepto, es_critico in CHECKLIST_PREOPERATIVO_BASE
        ]
        ChecklistPreoperativoDetalle.objects.bulk_create(detalles)
    return checklist


def checklist_permiso_salida(checklist):
    return checklist.estado_checklist != ChecklistPreoperativo.EstadoChecklist.RECHAZADO or checklist.autorizado_excepcion


def aviso_autorizado_para_salida(programacion):
    try:
        aviso = programacion.aviso_operador
    except AvisoViajeOperador.DoesNotExist:
        return False, 'No se generó aviso al operador.'
    if aviso.autorizado_para_salida():
        return True, ''
    if aviso.respuesta_operador == AvisoViajeOperador.RespuestaOperador.RECHAZADO:
        return False, 'El operador rechazó el viaje. No se puede dar salida.'
    return False, 'El operador aún no confirma el viaje con código de verificación. No se puede dar salida.'


@login_required(login_url='operador_login')
def operador_inicio(request):
    operador = operador_de_usuario(request.user)
    if request.user.is_superuser:
        return redirect('operador_mis_viajes')
    if not operador:
        return render(request, 'core/operador/sin_operador.html')

    programaciones = ProgramacionUnidad.objects.select_related(
        'programacion_remolque',
        'programacion_remolque__venta',
        'programacion_remolque__venta__destino',
        'unidad',
        'dolly',
        'operador',
        'aviso_operador',
    ).filter(operador=operador).order_by('-fecha_programacion')
    recolectas = ProgramacionRecolecta.objects.select_related(
        'remolque',
        'unidad',
        'dolly',
        'operador',
        'aviso_operador',
    ).filter(operador=operador).order_by('-fecha_programacion')
    huamantlas = ProgramacionHuamantla.objects.select_related(
        'destino',
        'unidad',
        'remolque_1',
        'remolque_2',
        'dolly',
        'operador',
        'aviso_operador',
    ).filter(operador=operador).order_by('-fecha_programacion')
    viaje_actual = programaciones.filter(
        estado__in=[
            ProgramacionUnidad.Estado.PROGRAMADO,
            ProgramacionUnidad.Estado.EN_VIAJE,
        ]
    ).first()
    recolecta_actual = recolectas.filter(
        estado_operativo__in=ProgramacionRecolecta.estados_activos()
    ).first()
    huamantla_actual = huamantlas.filter(
        estado_operativo__in=ProgramacionHuamantla.estados_activos()
    ).first()
    aviso_actual = None
    checklist_actual = None
    programacion_remolque = None
    venta = None
    if viaje_actual:
        try:
            aviso_actual = viaje_actual.aviso_operador
        except AvisoViajeOperador.DoesNotExist:
            aviso_actual = None
        try:
            checklist_actual = viaje_actual.checklist_preoperativo
        except ChecklistPreoperativo.DoesNotExist:
            checklist_actual = None
        programacion_remolque = viaje_actual.programacion_remolque or viaje_actual.programacion_remolque_1
        venta = programacion_remolque.venta if programacion_remolque else None
    ruta_monitoreo = getattr(viaje_actual, 'ruta_monitoreo', None) if viaje_actual else None

    estado_operador = disponibilidad.obtener_estado_disponibilidad_operador(operador)
    alertas_pronostico = PronosticoUnidad.objects.filter(
        operador_notificado=operador,
        activo=True,
        atendido=False,
    ).select_related('unidad').order_by('-fecha_creacion')
    documentos_diesel_pendientes = CargaDiesel.objects.filter(
        operador=operador,
        documentos_entregados=True,
        estado_documentos_operador__in=[
            CargaDiesel.EstadoDocumentosOperador.PENDIENTE,
            CargaDiesel.EstadoDocumentosOperador.ACEPTADO,
        ],
    ).select_related('unidad', 'destino', 'documentos_remolque_1', 'documentos_remolque_2', 'documentos_dolly').order_by('-fecha_hora')
    return render(request, 'core/operador/inicio.html', {
        'operador': operador,
        'viaje_actual': viaje_actual,
        'recolecta_actual': recolecta_actual,
        'huamantla_actual': huamantla_actual,
        'aviso_actual': aviso_actual,
        'aviso_visual': aviso_info(aviso_actual),
        'checklist_actual': checklist_actual,
        'alertas_pronostico': alertas_pronostico,
        'documentos_diesel_pendientes': documentos_diesel_pendientes,
        'programacion_remolque': programacion_remolque,
        'ruta_monitoreo': ruta_monitoreo,
        'venta': venta,
        'viajes_realizados': programaciones.filter(estado=ProgramacionUnidad.Estado.CERRADO).count(),
        'liquidaciones_pendientes': estado_operador.get('liquidaciones_pendientes', 0),
    })


@login_required(login_url='operador_login')
def operador_mis_viajes(request):
    operador = operador_de_usuario(request.user)
    if not request.user.is_superuser and not operador:
        return render(request, 'core/operador/sin_operador.html')
    programaciones = ProgramacionUnidad.objects.select_related(
        'programacion_remolque',
        'programacion_remolque__venta',
        'programacion_remolque__venta__destino',
        'unidad',
        'dolly',
        'operador',
        'aviso_operador',
    )
    if operador:
        programaciones = programaciones.filter(operador=operador)
    else:
        programaciones = programaciones.filter(operador__isnull=False)
    programaciones = programaciones.order_by('-fecha_programacion')
    viajes = []
    for programacion in programaciones:
        try:
            aviso = programacion.aviso_operador
        except AvisoViajeOperador.DoesNotExist:
            aviso = None
        viajes.append({
            'programacion': programacion,
            'aviso': aviso,
            'aviso_visual': aviso_info(aviso),
            'programacion_remolque': programacion.programacion_remolque or programacion.programacion_remolque_1,
            'viaje_cerrado': viaje_cerrado_para_operador(programacion),
        })
    recolectas_qs = ProgramacionRecolecta.objects.select_related(
        'remolque',
        'unidad',
        'operador',
        'aviso_operador',
    )
    if operador:
        recolectas_qs = recolectas_qs.filter(operador=operador)
    else:
        recolectas_qs = recolectas_qs.filter(operador__isnull=False)
    recolectas = []
    for recolecta in recolectas_qs.order_by('-fecha_programacion'):
        try:
            aviso = recolecta.aviso_operador
        except AvisoViajeOperador.DoesNotExist:
            aviso = None
        registro = getattr(recolecta, 'registro_vigilancia', None)
        recolectas.append({
            'programacion': recolecta,
            'aviso': aviso,
            'aviso_visual': aviso_info(aviso),
            'cerrada': recolecta.estado_operativo == ProgramacionRecolecta.EstadoOperativo.CERRADO or bool(registro and registro.regreso_confirmado),
        })
    huamantlas_qs = ProgramacionHuamantla.objects.select_related(
        'destino',
        'remolque_1',
        'remolque_2',
        'dolly',
        'unidad',
        'operador',
        'aviso_operador',
    )
    if operador:
        huamantlas_qs = huamantlas_qs.filter(operador=operador)
    else:
        huamantlas_qs = huamantlas_qs.filter(operador__isnull=False)
    huamantlas = []
    for huamantla in huamantlas_qs.order_by('-fecha_programacion'):
        try:
            aviso = huamantla.aviso_operador
        except AvisoViajeOperador.DoesNotExist:
            aviso = None
        huamantlas.append({
            'programacion': huamantla,
            'aviso': aviso,
            'aviso_visual': aviso_info(aviso),
            'cerrada': huamantla_cerrada_para_operador(huamantla),
        })
    return render(request, 'core/operador/mis_viajes.html', {
        'operador': operador,
        'es_admin_portal': request.user.is_superuser,
        'viajes': viajes,
        'recolectas': recolectas,
        'huamantlas': huamantlas,
    })


@login_required(login_url='operador_login')
def operador_recolecta_detalle(request, pk):
    programacion = recolecta_operador_or_404(request.user, pk)
    try:
        aviso = programacion.aviso_operador
    except AvisoViajeOperador.DoesNotExist:
        aviso = None
    try:
        checklist = programacion.checklist_preoperativo
    except ChecklistPreoperativo.DoesNotExist:
        checklist = None
    registro = getattr(programacion, 'registro_vigilancia', None)
    cerrada = programacion.estado_operativo == ProgramacionRecolecta.EstadoOperativo.CERRADO or bool(registro and registro.regreso_confirmado)
    return render(request, 'core/operador/recolecta_detalle.html', {
        'programacion': programacion,
        'aviso': aviso,
        'aviso_visual': aviso_info(aviso),
        'checklist': checklist,
        'vigilancia': registro,
        'cerrada': cerrada,
    })


@login_required(login_url='operador_login')
def operador_recolecta_verificar(request, pk):
    aviso = aviso_recolecta_operador_or_404(request.user, pk)
    form = CodigoVerificacionOperadorForm(request.POST or None, aviso=aviso)
    if request.method == 'POST' and form.is_valid():
        aviso.codigo_usado = True
        aviso.codigo_verificado = True
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.CODIGO_VERIFICADO
        aviso.fecha_validacion_codigo = timezone.now()
        aviso.save(update_fields=['codigo_usado', 'codigo_verificado', 'estado_aviso', 'fecha_validacion_codigo', 'fecha_actualizacion'])
        messages.success(request, 'Codigo verificado correctamente.')
        return redirect('operador_recolecta_detalle', pk=pk)
    return render(request, 'core/operador/verificar.html', {'aviso': aviso, 'form': form})


@login_required(login_url='operador_login')
def operador_recolecta_aceptar(request, pk):
    aviso = aviso_recolecta_operador_or_404(request.user, pk)
    if not aviso.codigo_verificado:
        messages.warning(request, 'Primero debes verificar el codigo de la recolecta.')
        return redirect('operador_recolecta_verificar', pk=pk)
    form = AceptarViajeOperadorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        ahora = timezone.now()
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.ACEPTADO
        aviso.respuesta_operador = AvisoViajeOperador.RespuestaOperador.ACEPTADO
        aviso.fecha_respuesta = ahora
        aviso.fecha_aceptacion = ahora
        aviso.latitud_respuesta = form.cleaned_data.get('latitud')
        aviso.longitud_respuesta = form.cleaned_data.get('longitud')
        aviso.save()
        messages.success(request, 'Recolecta aceptada. Continua con el checklist.')
        return redirect('operador_recolecta_detalle', pk=pk)
    return render(request, 'core/operador/aceptar.html', {'aviso': aviso, 'form': form})


@login_required(login_url='operador_login')
def operador_recolecta_rechazar(request, pk):
    aviso = aviso_recolecta_operador_or_404(request.user, pk)
    if not aviso.codigo_verificado:
        messages.warning(request, 'Primero debes verificar el codigo de la recolecta.')
        return redirect('operador_recolecta_verificar', pk=pk)
    form = RechazarViajeOperadorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        ahora = timezone.now()
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.RECHAZADO
        aviso.respuesta_operador = AvisoViajeOperador.RespuestaOperador.RECHAZADO
        aviso.fecha_respuesta = ahora
        aviso.fecha_rechazo = ahora
        aviso.motivo_rechazo = form.cleaned_data.get('motivo') or ''
        aviso.latitud_respuesta = form.cleaned_data.get('latitud')
        aviso.longitud_respuesta = form.cleaned_data.get('longitud')
        aviso.save()
        messages.warning(request, 'Recolecta rechazada. Programacion podra reasignar operador.')
        return redirect('operador_recolecta_detalle', pk=pk)
    return render(request, 'core/operador/rechazar.html', {'aviso': aviso, 'form': form})


@login_required(login_url='operador_login')
def operador_recolecta_checklist(request, pk):
    programacion = recolecta_operador_or_404(request.user, pk)
    aviso = aviso_recolecta_operador_or_404(request.user, pk)
    if aviso.respuesta_operador != AvisoViajeOperador.RespuestaOperador.ACEPTADO:
        messages.warning(request, 'Primero debes aceptar la recolecta.')
        return redirect('operador_recolecta_detalle', pk=pk)
    checklist = obtener_o_crear_checklist_recolecta(programacion)
    form = ChecklistPreoperativoForm(request.POST or None, instance=checklist)
    formset = formset_checklist_rapido(checklist, request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        checklist = form.save(commit=False)
        checklist.operador = programacion.operador
        checklist.programacion_recolecta = programacion
        checklist.fecha_fin = timezone.now()
        checklist.save()
        detalles = formset.save()
        checklist.recalcular_estado()
        checklist.save(update_fields=['estado_checklist', 'fecha_fin', 'kilometraje_unidad', 'observaciones_generales', 'latitud', 'longitud'])
        messages.success(request, 'Checklist de recolecta guardado correctamente.')
        return redirect('operador_recolecta_detalle', pk=pk)
    return render(request, 'core/operador/checklist.html', {
        'programacion': programacion,
        'checklist': checklist,
        'form': form,
        'formset': formset,
        'volver_url': reverse('operador_recolecta_detalle', args=[programacion.pk]),
    })


@login_required(login_url='operador_login')
def operador_huamantla_detalle(request, pk):
    programacion = huamantla_operador_or_404(request.user, pk)
    try:
        aviso = programacion.aviso_operador
    except AvisoViajeOperador.DoesNotExist:
        aviso = None
    try:
        checklist = programacion.checklist_preoperativo
    except ChecklistPreoperativo.DoesNotExist:
        checklist = None
    registro = getattr(programacion, 'registro_vigilancia', None)
    return render(request, 'core/operador/huamantla_detalle.html', {
        'programacion': programacion,
        'aviso': aviso,
        'aviso_visual': aviso_info(aviso),
        'checklist': checklist,
        'vigilancia': registro,
        'cerrada': huamantla_cerrada_para_operador(programacion),
    })


@login_required(login_url='operador_login')
def operador_huamantla_verificar(request, pk):
    aviso = aviso_huamantla_operador_or_404(request.user, pk)
    form = CodigoVerificacionOperadorForm(request.POST or None, aviso=aviso)
    if request.method == 'POST' and form.is_valid():
        aviso.codigo_usado = True
        aviso.codigo_verificado = True
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.CODIGO_VERIFICADO
        aviso.fecha_validacion_codigo = timezone.now()
        aviso.save(update_fields=['codigo_usado', 'codigo_verificado', 'estado_aviso', 'fecha_validacion_codigo', 'fecha_actualizacion'])
        messages.success(request, 'Codigo verificado correctamente.')
        return redirect('operador_huamantla_detalle', pk=pk)
    return render(request, 'core/operador/verificar.html', {'aviso': aviso, 'form': form})


@login_required(login_url='operador_login')
def operador_huamantla_aceptar(request, pk):
    aviso = aviso_huamantla_operador_or_404(request.user, pk)
    if not aviso.codigo_verificado:
        messages.warning(request, 'Primero debes verificar el codigo de Huamantla.')
        return redirect('operador_huamantla_verificar', pk=pk)
    form = AceptarViajeOperadorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        ahora = timezone.now()
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.ACEPTADO
        aviso.respuesta_operador = AvisoViajeOperador.RespuestaOperador.ACEPTADO
        aviso.fecha_respuesta = ahora
        aviso.fecha_aceptacion = ahora
        aviso.latitud_respuesta = form.cleaned_data.get('latitud')
        aviso.longitud_respuesta = form.cleaned_data.get('longitud')
        aviso.save()
        messages.success(request, 'Programacion Huamantla aceptada. Continua con el checklist.')
        return redirect('operador_huamantla_detalle', pk=pk)
    return render(request, 'core/operador/aceptar.html', {'aviso': aviso, 'form': form})


@login_required(login_url='operador_login')
def operador_huamantla_rechazar(request, pk):
    aviso = aviso_huamantla_operador_or_404(request.user, pk)
    if not aviso.codigo_verificado:
        messages.warning(request, 'Primero debes verificar el codigo de Huamantla.')
        return redirect('operador_huamantla_verificar', pk=pk)
    form = RechazarViajeOperadorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        ahora = timezone.now()
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.RECHAZADO
        aviso.respuesta_operador = AvisoViajeOperador.RespuestaOperador.RECHAZADO
        aviso.fecha_respuesta = ahora
        aviso.fecha_rechazo = ahora
        aviso.motivo_rechazo = form.cleaned_data.get('motivo') or ''
        aviso.latitud_respuesta = form.cleaned_data.get('latitud')
        aviso.longitud_respuesta = form.cleaned_data.get('longitud')
        aviso.save()
        messages.warning(request, 'Programacion Huamantla rechazada. Programacion podra reasignar operador.')
        return redirect('operador_huamantla_detalle', pk=pk)
    return render(request, 'core/operador/rechazar.html', {'aviso': aviso, 'form': form})


@login_required(login_url='operador_login')
def operador_huamantla_checklist(request, pk):
    programacion = huamantla_operador_or_404(request.user, pk)
    aviso = aviso_huamantla_operador_or_404(request.user, pk)
    if aviso.respuesta_operador != AvisoViajeOperador.RespuestaOperador.ACEPTADO:
        messages.warning(request, 'Primero debes aceptar la programacion Huamantla.')
        return redirect('operador_huamantla_detalle', pk=pk)
    checklist = obtener_o_crear_checklist_huamantla(programacion)
    form = ChecklistPreoperativoForm(request.POST or None, instance=checklist)
    formset = formset_checklist_rapido(checklist, request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        checklist = form.save(commit=False)
        checklist.operador = programacion.operador
        checklist.programacion_huamantla = programacion
        checklist.fecha_fin = timezone.now()
        checklist.save()
        formset.save()
        checklist.recalcular_estado()
        checklist.save(update_fields=['estado_checklist', 'fecha_fin', 'kilometraje_unidad', 'observaciones_generales', 'latitud', 'longitud'])
        messages.success(request, 'Checklist de Huamantla guardado correctamente.')
        return redirect('operador_huamantla_detalle', pk=pk)
    return render(request, 'core/operador/checklist.html', {
        'programacion': programacion,
        'checklist': checklist,
        'form': form,
        'formset': formset,
        'volver_url': reverse('operador_huamantla_detalle', args=[programacion.pk]),
    })


@login_required(login_url='operador_login')
def operador_mi_informacion(request):
    operador = operador_de_usuario(request.user)
    if not operador:
        return render(request, 'core/operador/sin_operador.html')
    form = OperadorPortalForm(request.POST or None, request.FILES or None, instance=operador)
    if request.method == 'POST' and form.is_valid():
        operador = form.save(commit=False)
        operador.datos_actualizados_por_operador = True
        operador.fecha_actualizacion_operador = timezone.now()
        operador.documentos_pendientes_revision = True
        operador.revisado_por_admin = False
        operador.save()
        messages.success(request, 'Tu información se actualizó y quedó pendiente de revisión por Admin.')
        return redirect('operador_mi_informacion')
    return render(request, 'core/operador/mi_informacion.html', {
        'operador': operador,
        'form': form,
    })


@login_required(login_url='operador_login')
def operador_viaje_detalle(request, pk):
    programacion = programacion_operador_or_404(request.user, pk)
    try:
        aviso = programacion.aviso_operador
    except AvisoViajeOperador.DoesNotExist:
        aviso = None
    contexto = datos_programacion_operador(programacion)
    contexto.update({
        'aviso': aviso,
        'aviso_visual': aviso_info(aviso),
        'whatsapp_url': whatsapp_url(aviso) if aviso else '',
        'puede_generar_aviso': request.user.is_superuser or user_in_group(request.user, 'Programación'),
    })
    return render(request, 'core/operador/viaje_detalle.html', contexto)


@login_required(login_url='operador_login')
def operador_viaje_verificar(request, pk):
    aviso = aviso_operador_or_404(request.user, pk)
    if bloquear_edicion_operador_si_cerrado(request, aviso.programacion_unidad):
        return redirect('operador_viaje_detalle', pk=pk)
    form = CodigoVerificacionOperadorForm(request.POST or None, aviso=aviso)
    if request.method == 'POST' and form.is_valid():
        aviso.codigo_usado = True
        aviso.codigo_verificado = True
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.CODIGO_VERIFICADO
        aviso.fecha_validacion_codigo = timezone.now()
        aviso.save(update_fields=['codigo_usado', 'codigo_verificado', 'estado_aviso', 'fecha_validacion_codigo', 'fecha_actualizacion'])
        messages.success(request, 'Código verificado correctamente.')
        return redirect('operador_viaje_detalle', pk=pk)
    return render(request, 'core/operador/verificar.html', {
        'aviso': aviso,
        'form': form,
    })


@login_required(login_url='operador_login')
def operador_viaje_aceptar(request, pk):
    aviso = aviso_operador_or_404(request.user, pk)
    if bloquear_edicion_operador_si_cerrado(request, aviso.programacion_unidad):
        return redirect('operador_viaje_detalle', pk=pk)
    if not aviso.codigo_verificado:
        messages.warning(request, 'Primero debes verificar el código del viaje.')
        return redirect('operador_viaje_verificar', pk=pk)
    form = AceptarViajeOperadorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        ahora = timezone.now()
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.ACEPTADO
        aviso.respuesta_operador = AvisoViajeOperador.RespuestaOperador.ACEPTADO
        aviso.fecha_respuesta = ahora
        aviso.fecha_aceptacion = ahora
        aviso.latitud_respuesta = form.cleaned_data.get('latitud')
        aviso.longitud_respuesta = form.cleaned_data.get('longitud')
        aviso.save(update_fields=[
            'estado_aviso',
            'respuesta_operador',
            'fecha_respuesta',
            'fecha_aceptacion',
            'latitud_respuesta',
            'longitud_respuesta',
            'fecha_actualizacion',
        ])
        messages.success(request, 'Viaje aceptado correctamente.')
        return redirect('operador_viaje_detalle', pk=pk)
    return render(request, 'core/operador/aceptar.html', {
        'aviso': aviso,
        'form': form,
    })


@login_required(login_url='operador_login')
def operador_viaje_rechazar(request, pk):
    aviso = aviso_operador_or_404(request.user, pk)
    if bloquear_edicion_operador_si_cerrado(request, aviso.programacion_unidad):
        return redirect('operador_viaje_detalle', pk=pk)
    if not aviso.codigo_verificado:
        messages.warning(request, 'Primero debes verificar el código del viaje.')
        return redirect('operador_viaje_verificar', pk=pk)
    form = RechazarViajeOperadorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        ahora = timezone.now()
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.RECHAZADO
        aviso.respuesta_operador = AvisoViajeOperador.RespuestaOperador.RECHAZADO
        aviso.fecha_respuesta = ahora
        aviso.fecha_rechazo = ahora
        aviso.motivo_rechazo = form.cleaned_data['motivo']
        aviso.latitud_respuesta = form.cleaned_data.get('latitud')
        aviso.longitud_respuesta = form.cleaned_data.get('longitud')
        aviso.save(update_fields=[
            'estado_aviso',
            'respuesta_operador',
            'fecha_respuesta',
            'fecha_rechazo',
            'motivo_rechazo',
            'latitud_respuesta',
            'longitud_respuesta',
            'fecha_actualizacion',
        ])
        messages.success(request, 'Respuesta de rechazo guardada. Programación podrá reasignar el viaje.')
        return redirect('operador_viaje_detalle', pk=pk)
    return render(request, 'core/operador/rechazar.html', {
        'aviso': aviso,
        'form': form,
    })


@login_required(login_url='operador_login')
def operador_viaje_checklist(request, pk):
    programacion = programacion_operador_or_404(request.user, pk)
    if bloquear_edicion_operador_si_cerrado(request, programacion):
        return redirect('operador_viaje_detalle', pk=pk)
    aviso = aviso_operador_or_404(request.user, pk)
    if not aviso.codigo_verificado or aviso.respuesta_operador != AvisoViajeOperador.RespuestaOperador.ACEPTADO:
        messages.warning(request, 'Primero debes confirmar el viaje con tu código de verificación y aceptarlo.')
        return redirect('operador_viaje_detalle', pk=pk)

    checklist = obtener_o_crear_checklist(programacion)
    form = ChecklistPreoperativoForm(request.POST or None, instance=checklist)
    formset = formset_checklist_rapido(
        checklist,
        request.POST or None,
        request.FILES or None,
    )
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        checklist = form.save(commit=False)
        checklist.fecha_fin = timezone.now()
        checklist.save()
        formset.save()
        checklist.recalcular_estado()
        checklist.save(update_fields=['estado_checklist', 'fecha_fin', 'latitud', 'longitud', 'kilometraje_unidad', 'observaciones_generales'])
        if checklist.detalles.filter(foto__isnull=False).exclude(foto='').exists():
            flujo_evidencia_operador_liquidaciones(programacion, usuario=request.user, origen='Checklist operador', objeto=checklist)
        detalles_alerta = list(checklist.detalles.filter(Q(ok=False) | ~Q(observaciones='')))
        if detalles_alerta or checklist.estado_checklist in (
            ChecklistPreoperativo.EstadoChecklist.OBSERVACIONES,
            ChecklistPreoperativo.EstadoChecklist.RECHAZADO,
        ):
            mensaje_detalles = '; '.join(
                f'{detalle.concepto}: {detalle.observaciones or "Reportado en checklist"}'
                for detalle in detalles_alerta
            )
            detalles_mecanicos = [
                detalle for detalle in detalles_alerta
                if 'mecan' in detalle.categoria.lower() or 'mecan' in detalle.concepto.lower()
            ]
            if detalles_mecanicos:
                mensaje_detalles = '; '.join(
                    f'{detalle.concepto}: {detalle.observaciones or "Reportado en checklist"}'
                    for detalle in detalles_mecanicos
                )
                PronosticoUnidad.objects.get_or_create(
                    unidad=programacion.unidad,
                    checklist_origen=checklist,
                    tipo_alerta=PronosticoUnidad.TipoAlerta.CHECKLIST,
                    defaults={
                        'mensaje': mensaje_detalles,
                        'operador_notificado': programacion.operador,
                        'km_reportado': checklist.kilometraje_unidad,
                        'usuario_creo': request.user,
                    },
                )
        BitacoraViajeOperador.objects.get_or_create(
            programacion_unidad=programacion,
            operador=programacion.operador,
            tipo_evento=BitacoraViajeOperador.TipoEvento.CHECKLIST_TERMINADO,
            defaults={
                'latitud': checklist.latitud,
                'longitud': checklist.longitud,
                'observaciones': f'Resultado checklist: {checklist.estado_checklist}',
            },
        )
        messages.success(request, 'Checklist guardado correctamente.')
        return redirect('operador_viaje_detalle', pk=pk)

    return render(request, 'core/operador/checklist.html', {
        'programacion': programacion,
        'aviso': aviso,
        'checklist': checklist,
        'form': form,
        'formset': formset,
    })


@login_required(login_url='operador_login')
def operador_viaje_salida_central(request, pk):
    programacion = programacion_operador_or_404(request.user, pk)
    if bloquear_edicion_operador_si_cerrado(request, programacion):
        return redirect('operador_viaje_detalle', pk=pk)
    aviso = aviso_operador_or_404(request.user, pk)
    if not aviso.codigo_verificado or aviso.respuesta_operador != AvisoViajeOperador.RespuestaOperador.ACEPTADO:
        messages.warning(request, 'Primero debes confirmar el viaje con tu código de verificación y aceptarlo.')
        return redirect('operador_viaje_detalle', pk=pk)
    try:
        checklist = programacion.checklist_preoperativo
    except ChecklistPreoperativo.DoesNotExist:
        checklist = None
    if not checklist or not checklist_permiso_salida(checklist):
        messages.warning(request, 'No se puede notificar salida: falta checklist aprobado o autorizado.')
        return redirect('operador_viaje_checklist', pk=pk)

    form = BitacoraSalidaCentralForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        evento = form.save(commit=False)
        evento.programacion_unidad = programacion
        evento.operador = programacion.operador
        evento.tipo_evento = BitacoraViajeOperador.TipoEvento.SALIDA_CENTRAL
        evento.save()
        if evento.foto:
            flujo_evidencia_operador_liquidaciones(programacion, usuario=request.user, origen='Salida central operador', objeto=evento)
        messages.success(request, 'Salida de central registrada como apoyo para Vigilancia.')
        return redirect('operador_viaje_detalle', pk=pk)
    return render(request, 'core/operador/salida_central.html', {
        'programacion': programacion,
        'checklist': checklist,
        'form': form,
    })


@login_required(login_url='operador_login')
def operador_viaje_bitacora(request, pk):
    programacion = programacion_operador_or_404(request.user, pk)
    eventos = list(BitacoraViajeOperador.objects.filter(programacion_unidad=programacion).order_by('fecha_hora'))
    anterior = None
    for evento in eventos:
        if anterior:
            minutos = int((evento.fecha_hora - anterior.fecha_hora).total_seconds() // 60)
            horas, resto = divmod(max(minutos, 0), 60)
            evento.tiempo_desde_anterior = f'{horas} h {resto} min' if horas else f'{resto} min'
        else:
            evento.tiempo_desde_anterior = 'Inicio'
        anterior = evento
    return render(request, 'core/operador/bitacora.html', {
        'programacion': programacion,
        'eventos': eventos,
        'viaje_cerrado': viaje_cerrado_para_operador(programacion),
    })


@login_required(login_url='operador_login')
def operador_viaje_bitacora_nuevo(request, pk, tipo_evento):
    programacion = programacion_operador_or_404(request.user, pk)
    if bloquear_edicion_operador_si_cerrado(request, programacion):
        return redirect('operador_viaje_bitacora', pk=pk)
    tipos_permitidos = {
        'iniciar': (BitacoraViajeOperador.TipoEvento.SALIDA_CENTRAL, 'Iniciar viaje'),
        'parada': (BitacoraViajeOperador.TipoEvento.PARADA, 'Detencion / descanso'),
        'cliente': (BitacoraViajeOperador.TipoEvento.LLEGADA_CLIENTE, 'Llegada a cliente'),
        'salida_cliente': (BitacoraViajeOperador.TipoEvento.RETORNO, 'Salida de cliente'),
        'evaluacion': (BitacoraViajeOperador.TipoEvento.LLEGADA_CLIENTE, 'Evaluacion de servicio'),
    }
    if tipo_evento not in tipos_permitidos:
        raise PermissionDenied('Evento no disponible.')
    tipo, titulo = tipos_permitidos[tipo_evento]
    eventos_un_toque = {
        'iniciar': 'Inicio de viaje registrado por operador.',
        'cliente': 'Llegada con cliente registrada por operador.',
        'salida_cliente': 'Salida de cliente registrada por operador.',
    }
    if request.method == 'GET' and tipo_evento in eventos_un_toque:
        evento_existente = BitacoraViajeOperador.objects.filter(
            programacion_unidad=programacion,
            tipo_evento=tipo,
            observaciones=eventos_un_toque[tipo_evento],
        ).first()
        if evento_existente:
            messages.info(request, f'{titulo} ya estaba registrado. No se duplico el horario.')
            return redirect('operador_viaje_bitacora', pk=pk)
        evento = BitacoraViajeOperador.objects.create(
            programacion_unidad=programacion,
            operador=programacion.operador,
            tipo_evento=tipo,
            observaciones=eventos_un_toque[tipo_evento],
        )
        if tipo_evento == 'iniciar' and programacion.estado == ProgramacionUnidad.Estado.PROGRAMADO:
            programacion.estado = ProgramacionUnidad.Estado.EN_VIAJE
            programacion.save(update_fields=['estado'])
            crear_evento_monitoreo_desde_bitacora(
                evento,
                'Viaje iniciado',
                f'{programacion.operador} inicio viaje en unidad {programacion.unidad}.',
                EventoMonitoreo.TipoEvento.INICIO_VIAJE,
            )
        elif tipo_evento == 'cliente':
            crear_evento_monitoreo_desde_bitacora(
                evento,
                'Llegada con cliente',
                f'{programacion.operador} registro llegada con cliente en unidad {programacion.unidad}.',
                EventoMonitoreo.TipoEvento.LLEGADA_CLIENTE,
            )
        elif tipo_evento == 'salida_cliente':
            crear_evento_monitoreo_desde_bitacora(
                evento,
                'Salida de cliente',
                f'{programacion.operador} registro salida de cliente en unidad {programacion.unidad}.',
                EventoMonitoreo.TipoEvento.SALIDA_CLIENTE,
            )
        messages.success(request, f'{titulo} registrado correctamente.')
        return redirect('operador_viaje_bitacora', pk=pk)
    form = OperadorBitacoraNormaForm(request.POST or None, request.FILES or None, tipo_evento=tipo_evento)
    if request.method == 'POST' and form.is_valid():
        evento = form.save(commit=False)
        evento.programacion_unidad = programacion
        evento.operador = programacion.operador
        evento.tipo_evento = tipo
        evento.observaciones = form.observaciones_completas()
        evento.save()
        if evento.foto:
            flujo_evidencia_operador_liquidaciones(programacion, usuario=request.user, origen='Bitacora operador', objeto=evento)
        if tipo_evento == 'parada':
            motivo = evento.motivo or 'Sin motivo capturado'
            crear_evento_monitoreo_desde_bitacora(
                evento,
                'Detencion reportada por operador',
                f'{programacion.operador} reporto detencion: {motivo}. {evento.observaciones}',
                EventoMonitoreo.TipoEvento.DETENCION_OPERADOR,
            )
        messages.success(request, 'Evento registrado correctamente.')
        return redirect('operador_viaje_bitacora', pk=pk)
    return render(request, 'core/operador/bitacora_form.html', {
        'programacion': programacion,
        'form': form,
        'titulo': titulo,
    })


@login_required(login_url='operador_login')
def operador_viaje_gasto_nuevo(request, pk):
    programacion = programacion_operador_or_404(request.user, pk)
    if bloquear_edicion_operador_si_cerrado(request, programacion):
        return redirect('operador_viaje_bitacora', pk=pk)
    liquidacion, _creada = LiquidacionViaje.objects.get_or_create(
        programacion_unidad=programacion,
        defaults={
            'operador': programacion.operador,
            'usuario_creo': request.user,
        },
    )
    form = GastoViajeOperadorForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        gasto = form.save(commit=False)
        gasto.liquidacion = liquidacion
        gasto.usuario_creo = request.user
        gasto.estatus_gasto = GastoViaje.EstatusGasto.PENDIENTE
        gasto.save()
        if gasto.comprobante:
            flujo_evidencia_operador_liquidaciones(programacion, usuario=request.user, origen='Comprobante de gasto operador', objeto=gasto)
        messages.success(request, 'Gasto registrado y pendiente de revision.')
        return redirect('operador_viaje_bitacora', pk=pk)
    return render(request, 'core/operador/gasto_form.html', {
        'programacion': programacion,
        'form': form,
    })


@login_required(login_url='operador_login')
def operador_diesel_documentos_aceptar(request, pk):
    operador = operador_de_usuario(request.user)
    carga = get_object_or_404(CargaDiesel, pk=pk, operador=operador)
    if request.method == 'POST':
        carga.estado_documentos_operador = CargaDiesel.EstadoDocumentosOperador.ACEPTADO
        carga.documentos_entregados = True
        carga.fecha_respuesta_documentos = timezone.now()
        if not carga.firma_recibido_operador:
            carga.firma_recibido_operador = operador.nombre
        carga.save(update_fields=[
            'estado_documentos_operador',
            'documentos_entregados',
            'fecha_respuesta_documentos',
            'firma_recibido_operador',
        ])
        actualizar_checklist_documentos_desde_diesel(carga)
        messages.success(request, 'Confirmaste la entrega de documentos.')
    return redirect('operador_inicio')


@login_required(login_url='operador_login')
def operador_diesel_documentos_rechazar(request, pk):
    operador = operador_de_usuario(request.user)
    carga = get_object_or_404(CargaDiesel, pk=pk, operador=operador)
    if request.method == 'POST':
        carga.estado_documentos_operador = CargaDiesel.EstadoDocumentosOperador.RECHAZADO
        carga.documentos_entregados = False
        carga.fecha_respuesta_documentos = timezone.now()
        carga.firma_recibido_operador = ''
        nota = 'Operador reporto: No me entregaron documentos, por eso no firme de recibido.'
        carga.observaciones = f'{carga.observaciones}\n{nota}'.strip()
        carga.save(update_fields=[
            'estado_documentos_operador',
            'documentos_entregados',
            'fecha_respuesta_documentos',
            'firma_recibido_operador',
            'observaciones',
        ])
        actualizar_checklist_documentos_desde_diesel(carga)
        messages.warning(request, 'Reportaste que no te entregaron documentos.')
    return redirect('operador_inicio')


@login_required(login_url='operador_login')
def operador_diesel_documentos_devolver(request, pk):
    operador = operador_de_usuario(request.user)
    carga = get_object_or_404(CargaDiesel, pk=pk, operador=operador)
    if request.method == 'POST':
        carga.estado_documentos_operador = CargaDiesel.EstadoDocumentosOperador.DEVUELTO
        carga.documentos_entregados = False
        carga.fecha_respuesta_documentos = timezone.now()
        carga.firma_recibido_operador = f'Devuelto por {operador.nombre}'
        nota = 'Operador reporto: Regrese documentos a Estacion Diesel.'
        carga.observaciones = f'{carga.observaciones}\n{nota}'.strip()
        carga.save(update_fields=[
            'estado_documentos_operador',
            'documentos_entregados',
            'fecha_respuesta_documentos',
            'firma_recibido_operador',
            'observaciones',
        ])
        actualizar_checklist_documentos_desde_diesel(carga)
        messages.success(request, 'Confirmaste que regresaste los documentos a Estacion Diesel.')
    return redirect('operador_inicio')


@login_required(login_url='login')
def operador_aviso_whatsapp(request, pk):
    require_groups(request.user, ['Programación'])
    programacion = get_object_or_404(ProgramacionUnidad.objects.select_related('operador'), pk=pk)
    if not programacion.operador_id:
        messages.error(request, 'Esta programación no tiene operador asignado.')
        return redirect('programacion_unidades_detalle', pk=pk)
    aviso = generar_o_actualizar_aviso_operador(programacion, request=request, creado_por=request.user)
    if not aviso:
        messages.error(request, 'No se pudo generar aviso para este viaje. Revisa que no esté Cerrado o Cancelado.')
        return redirect('programacion_unidades_detalle', pk=pk)
    return render(request, 'core/operador/aviso_whatsapp.html', {
        'aviso': aviso,
        'programacion': programacion,
        'aviso_visual': aviso_info(aviso),
        'whatsapp_url': whatsapp_url(aviso),
    })


def require_disponibilidad_access(user):
    require_groups(user, ['Programación', 'Supervisor', 'Consulta / Dirección'])


def filtrar_filas_disponibilidad(filas, estado=None):
    query = ''
    filtradas = list(filas)
    if estado == 'disponibles':
        filtradas = [fila for fila in filtradas if fila.get('disponible')]
    elif estado == 'no-disponibles':
        filtradas = [fila for fila in filtradas if not fila.get('disponible')]
    return filtradas, query


def aplicar_filtros_get(filas, request):
    query = request.GET.get('q', '').strip().lower()
    tipo = request.GET.get('tipo', '').strip().lower()
    tipo_extra = request.GET.get('tipo_extra', '').strip().lower()
    area = request.GET.get('area', '').strip().lower()
    estatus = request.GET.get('estatus', '').strip().lower()
    color = request.GET.get('color', '').strip()
    bloqueado = request.GET.get('bloqueado')
    recolecta = request.GET.get('recolecta')
    pendientes = request.GET.get('pendientes')

    filtradas = list(filas)
    if query:
        filtradas = [
            fila for fila in filtradas
            if query in str(fila.get('identificador', '')).lower()
            or query in str(fila.get('placa', '')).lower()
            or query in str(fila.get('motivo', '')).lower()
        ]
    if tipo:
        filtradas = [fila for fila in filtradas if tipo in str(fila.get('tipo', '')).lower()]
    if tipo_extra:
        filtradas = [fila for fila in filtradas if tipo_extra in str(fila.get('tipo_extra', '')).lower()]
    if area:
        filtradas = [fila for fila in filtradas if area in str(fila.get('area_actual', '')).lower()]
    if estatus:
        filtradas = [fila for fila in filtradas if estatus in str(fila.get('estatus', '')).lower()]
    if color:
        filtradas = [fila for fila in filtradas if fila.get('color') == color]
    if bloqueado:
        filtradas = [fila for fila in filtradas if fila.get('bloqueado')]
    if recolecta:
        filtradas = [
            fila for fila in filtradas
            if fila.get('color') == 'success' and fila.get('disponible')
        ]
    if pendientes is not None:
        try:
            cantidad = int(pendientes)
        except (TypeError, ValueError):
            cantidad = None
        if cantidad == 0:
            filtradas = [fila for fila in filtradas if fila.get('liquidaciones_pendientes') == 0]
        elif cantidad == 1:
            filtradas = [fila for fila in filtradas if fila.get('liquidaciones_pendientes') == 1]
        elif cantidad == 2:
            filtradas = [fila for fila in filtradas if fila.get('liquidaciones_pendientes', 0) >= 2]
    return filtradas


def contexto_disponibilidad(titulo, filas):
    return {
        'titulo': titulo,
        'filas': filas,
        'total': len(filas),
    }


@login_required(login_url='login')
def disponibilidad_inicio(request):
    require_disponibilidad_access(request.user)
    tarjetas = dashboard_disponibilidad()
    return render(request, 'core/disponibilidad/inicio.html', {'tarjetas': tarjetas})


@login_required(login_url='login')
def disponibilidad_remolques(request, estado=None):
    require_disponibilidad_access(request.user)
    filas, _query = filtrar_filas_disponibilidad(disponibilidad.filas_remolques(), estado=estado)
    filas = aplicar_filtros_get(filas, request)
    titulo = 'Remolques'
    if estado == 'disponibles':
        titulo = 'Remolques disponibles'
    elif estado == 'no-disponibles':
        titulo = 'Remolques no disponibles'
    return render(request, 'core/disponibilidad/recurso_lista.html', contexto_disponibilidad(titulo, filas))


@login_required(login_url='login')
def disponibilidad_unidades(request, estado=None):
    require_disponibilidad_access(request.user)
    filas, _query = filtrar_filas_disponibilidad(disponibilidad.filas_unidades(), estado=estado)
    filas = aplicar_filtros_get(filas, request)
    titulo = 'Unidades'
    if estado == 'disponibles':
        titulo = 'Unidades disponibles'
    elif estado == 'no-disponibles':
        titulo = 'Unidades no disponibles'
    return render(request, 'core/disponibilidad/recurso_lista.html', contexto_disponibilidad(titulo, filas))


@login_required(login_url='login')
def disponibilidad_dollys(request, estado=None):
    require_disponibilidad_access(request.user)
    filas, _query = filtrar_filas_disponibilidad(disponibilidad.filas_dollys(), estado=estado)
    filas = aplicar_filtros_get(filas, request)
    titulo = 'Dollys'
    if estado == 'disponibles':
        titulo = 'Dollys disponibles'
    elif estado == 'no-disponibles':
        titulo = 'Dollys no disponibles'
    return render(request, 'core/disponibilidad/recurso_lista.html', contexto_disponibilidad(titulo, filas))


@login_required(login_url='login')
def disponibilidad_operadores(request, estado=None):
    require_disponibilidad_access(request.user)
    filas, _query = filtrar_filas_disponibilidad(disponibilidad.filas_operadores(), estado=estado)
    filas = aplicar_filtros_get(filas, request)
    titulo = 'Operadores'
    if estado == 'disponibles':
        titulo = 'Operadores disponibles'
    elif estado == 'no-disponibles':
        titulo = 'Operadores no disponibles'
    return render(request, 'core/disponibilidad/recurso_lista.html', contexto_disponibilidad(titulo, filas))


@login_required(login_url='login')
def disponibilidad_almacenes(request):
    require_disponibilidad_access(request.user)
    filas = aplicar_filtros_get(disponibilidad.filas_almacenes(), request)
    return render(request, 'core/disponibilidad/recurso_lista.html', contexto_disponibilidad('Disponibilidad de almacenes', filas))


DISPONIBILIDAD_COLUMNS = [
    ('tipo_recurso', 'Tipo de recurso'),
    ('identificador', 'Número económico / nombre'),
    ('tipo', 'Tipo'),
    ('tipo_extra', 'Tipo extra'),
    ('placa', 'Placa'),
    ('disponible_texto', 'Disponible'),
    ('disponible_fisicamente_texto', 'Disponible físicamente'),
    ('liquidaciones_pendientes', 'Liquidaciones pendientes'),
    ('puede_salir_texto', 'Puede salir'),
    ('color_texto', 'Color'),
    ('area_actual', 'Área actual'),
    ('estatus', 'Estatus'),
    ('motivo', 'Motivo no disponibilidad'),
    ('hora_estimada_liberacion', 'Hora estimada liberación'),
    ('ultimo_usuario', 'Último usuario'),
    ('ultima_actualizacion', 'Última actualización'),
    ('observaciones', 'Observaciones'),
]


@login_required(login_url='login')
def disponibilidad_exportar(request):
    require_disponibilidad_access(request.user)
    rows = []
    for fila in disponibilidad.filas_todas_disponibilidad():
        export_row = dict(fila)
        export_row['disponible_texto'] = 'Sí' if fila.get('disponible') else 'No'
        export_row['disponible_fisicamente_texto'] = 'Sí' if fila.get('disponible_fisicamente', fila.get('disponible')) else 'No'
        export_row['puede_salir_texto'] = 'Sí' if fila.get('puede_salir', fila.get('disponible')) else 'No'
        export_row['ultimo_usuario'] = str(fila.get('ultimo_usuario') or '')
        rows.append(export_row)
    return excel_response('disponibilidad.xlsx', DISPONIBILIDAD_COLUMNS, rows)


@login_required(login_url='login')
def ventas_lista(request):
    require_groups(request.user, ['Ventas', 'Almacén de huevo', 'Programación', 'Consulta / Dirección'])
    ventas = Venta.objects.select_related('destino')
    puede_editar = user_in_group(request.user, 'Ventas')
    return render(request, 'core/ventas/lista.html', {'ventas': ventas, 'puede_editar': puede_editar})


@login_required(login_url='login')
def ventas_nueva(request):
    require_groups(request.user, ['Ventas'])
    form = VentaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        venta = form.save()
        messages.success(request, 'Venta guardada correctamente.')
        return redirect('ventas_detalle', pk=venta.pk)
    return render(request, 'core/ventas/form.html', {'form': form, 'titulo': 'Nueva venta'})


@login_required(login_url='login')
def ventas_editar(request, pk):
    require_groups(request.user, ['Ventas'])
    venta = get_object_or_404(Venta, pk=pk)
    form = VentaForm(request.POST or None, instance=venta)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Venta actualizada correctamente.')
        return redirect('ventas_detalle', pk=venta.pk)
    return render(request, 'core/ventas/form.html', {'form': form, 'titulo': 'Editar venta'})


@login_required(login_url='login')
def ventas_detalle(request, pk):
    require_groups(request.user, ['Ventas', 'Almacén de huevo', 'Programación', 'Consulta / Dirección'])
    venta = get_object_or_404(Venta.objects.select_related('destino'), pk=pk)
    return render(request, 'core/ventas/detalle.html', {'venta': venta, 'puede_editar': user_in_group(request.user, 'Ventas')})


@login_required(login_url='login')
def ventas_exportar(request):
    require_groups(request.user, ['Ventas', 'Almacén de huevo', 'Programación', 'Consulta / Dirección'])
    rows = [{'fecha': v.fecha, 'prioridad': v.prioridad, 'destino': v.destino.destino, 'cliente': v.cliente, 'numero_cajas': v.numero_cajas, 'piezas': v.piezas, 'peso': v.peso, 'tipo_producto': v.tipo_producto, 'descripcion_producto': v.descripcion_producto, 'comentarios': v.comentarios} for v in Venta.objects.select_related('destino')]
    return excel_response('ventas.xlsx', VENTA_COLUMNS, rows)


@login_required(login_url='login')
def ventas_importar(request):
    require_groups(request.user, ['Ventas'])
    if request.method == 'POST' and request.FILES.get('archivo'):
        creadas, errores = 0, []
        for index, row in enumerate(read_excel_rows(request.FILES['archivo']), start=2):
            destino = Destino.objects.filter(destino=row.get('destino')).first()
            if not destino:
                errores.append(f"Fila {index}: destino no encontrado: {row.get('destino')}")
                continue
            form = VentaForm({'fecha': row.get('fecha'), 'prioridad': row.get('prioridad'), 'destino': destino.pk, 'cliente': row.get('cliente'), 'numero_cajas': row.get('cajas'), 'piezas': row.get('piezas') or '', 'peso': row.get('peso') or '', 'tipo_producto': row.get('tipo producto') or '', 'descripcion_producto': row.get('descripción producto') or row.get('descripcion producto'), 'comentarios': row.get('observaciones') or ''})
            if form.is_valid():
                form.save()
                creadas += 1
            else:
                errores.append(f'Fila {index}: {form.errors.as_text()}')
        for error in errores[:10]:
            messages.error(request, error)
        messages.success(request, f'Importación terminada. Ventas creadas: {creadas}.')
        return redirect('ventas_lista')
    return render(request, 'core/ventas/importar.html')


@login_required(login_url='login')
def programacion_remolques_lista(request):
    require_groups(request.user, ['Almacén de huevo', 'Programación', 'Consulta / Dirección'])
    ventas_sin_programar = Venta.objects.exclude(programacionremolque__isnull=False).select_related('destino')
    programaciones = ProgramacionRemolque.objects.select_related('venta', 'venta__destino', 'remolque_1', 'remolque_2')
    return render(request, 'core/programacion_remolques/lista.html', {'programaciones': programaciones, 'ventas_sin_programar': ventas_sin_programar, 'puede_editar': user_in_group(request.user, 'Almacén de huevo')})


@login_required(login_url='login')
def programacion_remolques_nueva(request):
    require_groups(request.user, ['Almacén de huevo'])
    form = ProgramacionRemolqueForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        programacion = form.save()
        messages.success(request, 'Programación de remolque guardada correctamente.')
        return redirect('programacion_remolques_detalle', pk=programacion.pk)
    return render(request, 'core/programacion_remolques/form.html', {'form': form, 'titulo': 'Nueva programación remolque'})


@login_required(login_url='login')
def programacion_remolques_desde_venta(request, pk):
    require_groups(request.user, ['Almacén de huevo'])
    venta = get_object_or_404(Venta.objects.select_related('destino'), pk=pk)
    form = ProgramacionRemolqueForm(request.POST or None, initial={'venta': venta})
    form.fields.pop('venta', None)
    if request.method == 'POST' and form.is_valid():
        programacion = form.save(commit=False)
        programacion.venta = venta
        programacion.save()
        messages.success(request, 'Programación de remolque guardada correctamente.')
        return redirect('programacion_remolques_detalle', pk=programacion.pk)
    return render(request, 'core/programacion_remolques/form.html', {'form': form, 'venta': venta, 'titulo': 'Programar remolque desde venta'})


@login_required(login_url='login')
def programacion_remolques_editar(request, pk):
    require_groups(request.user, ['Almacén de huevo'])
    programacion = get_object_or_404(ProgramacionRemolque, pk=pk)
    form = ProgramacionRemolqueForm(request.POST or None, instance=programacion)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Programación de remolque actualizada correctamente.')
        return redirect('programacion_remolques_detalle', pk=programacion.pk)
    return render(request, 'core/programacion_remolques/form.html', {'form': form, 'programacion': programacion, 'titulo': 'Editar programación remolque'})


@login_required(login_url='login')
def programacion_remolques_detalle(request, pk):
    require_groups(request.user, ['Almacén de huevo', 'Programación', 'Consulta / Dirección'])
    programacion = get_object_or_404(ProgramacionRemolque.objects.select_related('venta', 'venta__destino', 'remolque_1', 'remolque_2'), pk=pk)
    return render(request, 'core/programacion_remolques/detalle.html', {'programacion': programacion, 'puede_editar': user_in_group(request.user, 'Almacén de huevo')})


@login_required(login_url='login')
def programacion_remolques_exportar(request):
    require_groups(request.user, ['Almacén de huevo', 'Programación', 'Consulta / Dirección'])
    rows = []
    for p in ProgramacionRemolque.objects.select_related('venta', 'venta__destino', 'remolque_1', 'remolque_2', 'remolque'):
        rows.append({'venta_id': p.venta_id, 'venta_cliente': p.venta.cliente, 'venta_destino': p.venta.destino.destino, 'remolque_1': p.remolque_1 or p.remolque or '', 'remolque_2': p.remolque_2 or '', 'numero_remision': p.numero_remision, 'numero_pedido': p.numero_pedido, 'numero_guia': p.numero_guia, 'numero_vale_salida': p.numero_vale_salida, 'observaciones_almacen': p.observaciones_almacen})
    return excel_response('programacion_remolques.xlsx', PROGRAMACION_REMOLQUE_COLUMNS, rows)


@login_required(login_url='login')
def programacion_remolques_importar(request):
    require_groups(request.user, ['Almacén de huevo'])
    if request.method == 'POST' and request.FILES.get('archivo'):
        creadas, errores = 0, []
        for index, row in enumerate(read_excel_rows(request.FILES['archivo']), start=2):
            venta = Venta.objects.filter(pk=row.get('venta id')).first()
            remolque_1 = Remolque.objects.filter(numero_economico=row.get('remolque 1')).first()
            remolque_2 = Remolque.objects.filter(numero_economico=row.get('remolque 2')).first() if row.get('remolque 2') else None
            if not venta:
                errores.append(f'Fila {index}: venta no encontrada.')
                continue
            form = ProgramacionRemolqueForm({
                'venta': venta.pk,
                'remolque_1': remolque_1.pk if remolque_1 else '',
                'remolque_2': remolque_2.pk if remolque_2 else '',
                'numero_remision': row.get('número remisión') or '',
                'numero_pedido': row.get('número pedido') or '',
                'numero_guia': row.get('número guía') or '',
                'numero_vale_salida': row.get('número vale salida') or '',
                'observaciones_almacen': row.get('observaciones almacén') or '',
            })
            if form.is_valid():
                form.save()
                creadas += 1
            else:
                errores.append(f'Fila {index}: {form.errors.as_text()}')
        for error in errores[:10]:
            messages.error(request, error)
        messages.success(request, f'Importación terminada. Programaciones creadas: {creadas}.')
        return redirect('programacion_remolques_lista')
    return render(request, 'core/programacion_remolques/importar.html')


@login_required(login_url='login')
def programacion_unidades_lista(request):
    require_groups(request.user, ['Programación', 'Consulta / Dirección'])
    pendientes = list(ProgramacionRemolque.objects.exclude(programaciones_unidad_principales__isnull=False).select_related('venta', 'venta__destino', 'remolque_1', 'remolque_2'))
    programaciones = ProgramacionUnidad.objects.select_related(
        'programacion_remolque',
        'programacion_remolque__venta',
        'programacion_remolque__venta__destino',
        'unidad',
        'dolly',
        'operador',
        'aviso_operador',
        'carta_porte',
        'factura',
    )
    vigilancia_resumen = {
        'programadas': 0,
        'en_viaje': 0,
        'regresadas': 0,
        'sin_salida': 0,
    }
    for programacion in programaciones:
        try:
            aviso = programacion.aviso_operador
        except AvisoViajeOperador.DoesNotExist:
            aviso = None
        programacion.aviso_visual = aviso_info(aviso)
        try:
            registro = programacion.registro_vigilancia
        except RegistroVigilancia.DoesNotExist:
            registro = None
        programacion.vigilancia_visual = vigilancia_info(registro)
        programacion.estado_documental = estado_documental_programacion(programacion)
        vigilancia_resumen['programadas'] += 1
        if registro and registro.regreso_confirmado:
            vigilancia_resumen['regresadas'] += 1
        elif registro and registro.salida_confirmada:
            vigilancia_resumen['en_viaje'] += 1
        else:
            vigilancia_resumen['sin_salida'] += 1
    recomendaciones = recomendaciones_pendientes_programacion_unidades(pendientes)
    pendientes_viables = 0
    for pendiente in pendientes:
        pendiente.recomendacion_ia = recomendaciones.get(pendiente.pk)
        if (
            pendiente.recomendacion_ia
            and pendiente.recomendacion_ia['unidades']
            and pendiente.recomendacion_ia['operadores']
            and len(pendiente.recomendacion_ia['alertas']) == 0
        ):
            pendientes_viables += 1
    return render(request, 'core/programacion_unidades/lista.html', {
        'programaciones': programaciones,
        'pendientes': pendientes,
        'recomendaciones_ia': recomendaciones,
        'pendientes_viables_ia': pendientes_viables,
        'vigilancia_resumen': vigilancia_resumen,
        'puede_editar': user_in_group(request.user, 'Programación'),
    })


@login_required(login_url='login')
def programacion_unidades_nueva(request):
    require_groups(request.user, ['Programación'])
    form = ProgramacionUnidadForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        programacion = form.save()
        generar_o_actualizar_aviso_operador(programacion, request=request, creado_por=request.user)
        messages.success(request, 'Programación de unidad guardada correctamente.')
        return redirect('programacion_unidades_detalle', pk=programacion.pk)
    return render(request, 'core/programacion_unidades/form.html', {
        'form': form,
        'titulo': 'Nueva programación unidad y operador',
        'jefe_trafico_mensajes': ['Jefe de trafico: selecciona una venta con remolque asignado para darte recomendaciones completas.'],
    })


@login_required(login_url='login')
def programacion_unidades_desde_remolque(request, pk):
    require_groups(request.user, ['Programación'])
    pr = get_object_or_404(
        ProgramacionRemolque.objects.select_related(
            'venta',
            'venta__destino',
            'remolque',
            'remolque_1',
            'remolque_2',
        ),
        pk=pk,
    )
    programacion_base = ProgramacionUnidad(programacion_remolque=pr, programacion_remolque_1=pr)
    form = ProgramacionUnidadForm(request.POST or None, instance=programacion_base)
    form.fields.pop('programacion_remolque', None)
    if request.method == 'POST' and form.is_valid():
        programacion = form.save(commit=False)
        programacion.programacion_remolque = pr
        programacion.programacion_remolque_1 = pr
        programacion.save()
        generar_o_actualizar_aviso_operador(programacion, request=request, creado_por=request.user)
        messages.success(request, 'Programación de unidad guardada correctamente.')
        return redirect('programacion_unidades_detalle', pk=programacion.pk)
    recomendacion_ia = recomendacion_ia_para_programacion_remolque(pr)
    return render(request, 'core/programacion_unidades/form.html', {
        'form': form,
        'programacion_remolque': pr,
        'titulo': 'Programar unidad desde remolques',
        'recomendacion_ia': recomendacion_ia,
        'jefe_trafico_mensajes': recomendacion_ia['mensajes'],
    })


@login_required(login_url='login')
def programacion_unidades_aplicar_ia(request, pk):
    require_groups(request.user, ['ProgramaciÃ³n'])
    pr = get_object_or_404(
        ProgramacionRemolque.objects.select_related(
            'venta',
            'venta__destino',
            'remolque',
            'remolque_1',
            'remolque_2',
        ),
        pk=pk,
    )
    ya_programada = ProgramacionUnidad.objects.filter(
        Q(programacion_remolque=pr) | Q(programacion_remolque_1=pr) | Q(programacion_remolque_2=pr)
    ).first()
    if ya_programada:
        messages.warning(request, 'Esta venta con remolque ya tiene programaciÃ³n de unidad.')
        return redirect('programacion_unidades_detalle', pk=ya_programada.pk)
    if request.method != 'POST':
        return redirect('programacion_unidades_desde_remolque', pk=pr.pk)

    recomendacion = recomendacion_ia_para_programacion_remolque(pr)
    try:
        programacion = crear_programacion_desde_recomendacion_ia(pr, recomendacion)
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages) if hasattr(exc, 'messages') else str(exc))
        return redirect('programacion_unidades_desde_remolque', pk=pr.pk)

    aviso = generar_o_actualizar_aviso_operador(programacion, request=request, creado_por=request.user)
    if aviso:
        if aviso.telefono_destino:
            messages.success(
                request,
                'La IA programÃ³ el viaje y generÃ³ el aviso al operador. Revisa el estado de envÃ­o en el detalle.',
            )
        else:
            messages.warning(
                request,
                'La IA programÃ³ el viaje, pero el operador no tiene telÃ©fono. El mensaje quedÃ³ generado para envÃ­o manual.',
            )
    else:
        messages.warning(request, 'La IA programÃ³ el viaje, pero no pudo generar aviso al operador.')
    return redirect('programacion_unidades_detalle', pk=programacion.pk)


@login_required(login_url='login')
def programacion_unidades_aplicar_ia_pendientes(request):
    require_groups(request.user, ['ProgramaciÃ³n'])
    if request.method != 'POST':
        return redirect('programacion_unidades_lista')

    pendientes = ProgramacionRemolque.objects.filter(
        programaciones_unidad_principales__isnull=True,
        programaciones_unidad_como_remolque_1__isnull=True,
        programaciones_unidad_como_remolque_2__isnull=True,
    ).select_related('venta', 'venta__destino', 'remolque', 'remolque_1', 'remolque_2')
    creadas = 0
    avisos = 0
    errores = []
    for pr in pendientes:
        recomendacion = recomendacion_ia_para_programacion_remolque(pr)
        if recomendacion['alertas']:
            errores.append(f'{pr.venta}: ' + '; '.join(recomendacion['alertas']))
            continue
        try:
            programacion = crear_programacion_desde_recomendacion_ia(pr, recomendacion)
            creadas += 1
        except ValidationError as exc:
            errores.append(f'{pr.venta}: ' + ('; '.join(exc.messages) if hasattr(exc, 'messages') else str(exc)))
            continue
        aviso = generar_o_actualizar_aviso_operador(programacion, request=request, creado_por=request.user)
        if aviso:
            avisos += 1

    if creadas:
        messages.success(request, f'La IA programo {creadas} viaje(s) viable(s) y genero {avisos} aviso(s) al operador para revision.')
    if errores:
        for error in errores[:8]:
            messages.warning(request, error)
    if not creadas and not errores:
        messages.info(request, 'No hay ventas pendientes viables para programar con IA.')
    return redirect('programacion_unidades_lista')


@login_required(login_url='login')
def programacion_unidades_editar(request, pk):
    require_groups(request.user, ['Programación'])
    programacion = get_object_or_404(ProgramacionUnidad, pk=pk)
    form = ProgramacionUnidadForm(request.POST or None, instance=programacion)
    if request.method == 'POST' and form.is_valid():
        programacion = form.save()
        generar_o_actualizar_aviso_operador(programacion, request=request, creado_por=request.user)
        messages.success(request, 'Programación de unidad actualizada correctamente.')
        return redirect('programacion_unidades_detalle', pk=programacion.pk)
    pr = programacion.programacion_remolque or programacion.programacion_remolque_1
    recomendacion_ia = recomendacion_ia_para_programacion_remolque(pr) if pr else None
    return render(request, 'core/programacion_unidades/form.html', {
        'form': form,
        'programacion': programacion,
        'titulo': 'Editar programación unidad y operador',
        'recomendacion_ia': recomendacion_ia,
        'jefe_trafico_mensajes': recomendacion_ia['mensajes'] if recomendacion_ia else mensaje_jefe_trafico_programacion(programacion=programacion),
    })


@login_required(login_url='login')
def programacion_unidades_detalle(request, pk):
    require_groups(request.user, ['Programación', 'Consulta / Dirección'])
    programacion = get_object_or_404(ProgramacionUnidad.objects.select_related('programacion_remolque', 'programacion_remolque__venta', 'programacion_remolque__venta__destino', 'programacion_remolque__remolque_1', 'programacion_remolque__remolque_2', 'unidad', 'dolly', 'operador', 'aviso_operador'), pk=pk)
    cargas_diesel = CargaDiesel.objects.filter(programacion_unidad=programacion).select_related(
        'unidad',
        'operador',
        'destino',
        'documentos_remolque_1',
        'documentos_remolque_2',
        'documentos_dolly',
        'usuario_registro',
    ).order_by('-fecha_hora')
    try:
        aviso = programacion.aviso_operador
    except AvisoViajeOperador.DoesNotExist:
        aviso = None
    try:
        registro_vigilancia = programacion.registro_vigilancia
    except RegistroVigilancia.DoesNotExist:
        registro_vigilancia = None
    return render(request, 'core/programacion_unidades/detalle.html', {
        'programacion': programacion,
        'aviso': aviso,
        'aviso_visual': aviso_info(aviso),
        'registro_vigilancia': registro_vigilancia,
        'vigilancia_visual': vigilancia_info(registro_vigilancia),
        'cargas_diesel': cargas_diesel,
        'puede_editar': user_in_group(request.user, 'Programación'),
    })


@login_required(login_url='login')
def programacion_unidades_exportar(request):
    require_groups(request.user, ['Programación', 'Consulta / Dirección'])
    rows = []
    for p in ProgramacionUnidad.objects.select_related('programacion_remolque', 'programacion_remolque__venta', 'programacion_remolque__venta__destino', 'programacion_remolque__remolque_1', 'programacion_remolque__remolque_2', 'unidad', 'dolly', 'operador'):
        pr = p.programacion_remolque or p.programacion_remolque_1
        venta = pr.venta if pr else None
        rows.append({'programacion_remolque_id': pr.pk if pr else '', 'cliente': venta.cliente if venta else '', 'destino': venta.destino.destino if venta else '', 'remolque_1': pr.remolque_1 or pr.remolque if pr else '', 'remolque_2': pr.remolque_2 if pr else '', 'unidad': p.unidad, 'dolly': p.dolly or '', 'operador': p.operador or '', 'tipo_viaje': p.tipo_viaje, 'numero_vale_cena': p.numero_vale_cena, 'observaciones_programacion': p.observaciones_programacion, 'estado': p.estado})
    return excel_response('programacion_unidades_operadores.xlsx', PROGRAMACION_UNIDAD_COLUMNS, rows)


@login_required(login_url='login')
def programacion_unidades_importar(request):
    require_groups(request.user, ['Programación'])
    if request.method == 'POST' and request.FILES.get('archivo'):
        creadas, errores = 0, []
        for index, row in enumerate(read_excel_rows(request.FILES['archivo']), start=2):
            pr = ProgramacionRemolque.objects.filter(pk=row.get('programación remolque id')).first()
            unidad = Unidad.objects.filter(numero_economico=row.get('unidad')).first()
            dolly = Dolly.objects.filter(numero_economico=row.get('dolly')).first() if row.get('dolly') else None
            operador = Operador.objects.filter(nombre=row.get('operador')).first()
            if not pr or not unidad or not operador:
                errores.append(f'Fila {index}: faltan programación remolque, unidad u operador válidos.')
                continue
            form = ProgramacionUnidadForm({
                'programacion_remolque': pr.pk,
                'unidad': unidad.pk,
                'dolly': dolly.pk if dolly else '',
                'operador': operador.pk,
                'tipo_viaje': row.get('tipo viaje'),
                'numero_vale_cena': row.get('número vale cena') or '',
                'observaciones_programacion': row.get('observaciones programación') or '',
                'estado': row.get('estado') or 'Programado',
            })
            if form.is_valid():
                form.save()
                creadas += 1
            else:
                errores.append(f'Fila {index}: {form.errors.as_text()}')
        for error in errores[:10]:
            messages.error(request, error)
        messages.success(request, f'Importación terminada. Programaciones creadas: {creadas}.')
        return redirect('programacion_unidades_lista')
    return render(request, 'core/programacion_unidades/importar.html')


@login_required(login_url='login')
def programacion_recolecta_lista(request):
    require_groups(request.user, ['Supervisor', 'Consulta / Dirección'])
    programaciones = ProgramacionRecolecta.objects.select_related('remolque', 'unidad', 'dolly', 'operador')
    movimientos = sorted(movimientos_actuales_preparados(), key=lambda movimiento: (movimiento.area, movimiento.remolque.numero_economico))
    for movimiento in movimientos:
        estado_remolque = disponibilidad.obtener_disponibilidad_remolque(movimiento.remolque)
        movimiento.color_estado = estado_remolque['color']
        movimiento.color_texto = estado_remolque['color_texto']
        movimiento.tomable_recolecta = estado_remolque['disponible'] and estado_remolque['color'] == 'success'
    puede_editar = user_in_group(request.user, 'Supervisor')
    return render(request, 'core/programacion_recolecta/lista.html', {
        'programaciones': programaciones,
        'movimientos': movimientos,
        'puede_editar': puede_editar,
    })


@login_required(login_url='login')
def programacion_recolecta_nueva(request):
    require_groups(request.user, ['Supervisor'])
    form = ProgramacionRecolectaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        programacion = form.save()
        messages.success(request, 'Programación recolecta guardada correctamente.')
        generar_o_actualizar_aviso_recolecta(programacion, request=request, creado_por=request.user)
        return redirect('programacion_recolecta_detalle', pk=programacion.pk)
    return render(request, 'core/programacion_recolecta/form.html', {
        'form': form,
        'titulo': 'Nueva programación recolecta',
    })


@login_required(login_url='login')
def programacion_recolecta_tomar(request, remolque_id):
    require_groups(request.user, ['Supervisor'])
    remolque = get_object_or_404(Remolque, pk=remolque_id)
    movimiento = movimiento_actual_de_remolque(remolque)
    estado_remolque = disponibilidad.obtener_disponibilidad_remolque(remolque)
    if not movimiento or not estado_remolque['disponible'] or estado_remolque['color'] != 'success':
        messages.error(request, 'Solo puedes tomar remolques en verde y disponibles para recolecta.')
        return redirect('programacion_recolecta_lista')
    form = ProgramacionRecolectaForm(request.POST or None, initial={'remolque': remolque})
    if request.method == 'POST' and form.is_valid():
        programacion = form.save()
        messages.success(request, 'Remolque tomado para recolecta correctamente.')
        generar_o_actualizar_aviso_recolecta(programacion, request=request, creado_por=request.user)
        return redirect('programacion_recolecta_detalle', pk=programacion.pk)
    return render(request, 'core/programacion_recolecta/form.html', {
        'form': form,
        'titulo': f'Tomar para recolecta: {remolque.numero_economico}',
    })


@login_required(login_url='login')
def programacion_recolecta_asignar_area(request, pk=None):
    require_groups(request.user, ['Supervisor'])
    movimiento_base = None
    if pk:
        movimiento_base = get_object_or_404(MovimientoAlmacenRemolque.objects.select_related('remolque'), pk=pk)

    initial = {}
    if movimiento_base:
        initial = {
            'remolque': movimiento_base.remolque,
            'area': movimiento_base.area,
            'estatus': movimiento_base.estatus,
            'hora_estimada_liberacion': movimiento_base.hora_estimada_liberacion,
            'observaciones': movimiento_base.observaciones,
        }

    form = MovimientoAlmacenSupervisorForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        movimiento = form.save(commit=False)
        if movimiento_base and movimiento.remolque_id == movimiento_base.remolque_id:
            movimiento.fecha_asignacion = movimiento_base.fecha_asignacion
        movimiento.supervisor_asigno = request.user
        movimiento.usuario = request.user
        movimiento.save()
        messages.success(request, 'Asignación de área guardada correctamente.')
        return redirect('programacion_recolecta_lista')

    return render(request, 'core/programacion_recolecta/asignacion_form.html', {
        'form': form,
        'titulo': 'Asignar remolque a área' if not movimiento_base else 'Editar asignación de área',
    })


def normalizar_excel_texto(valor):
    if valor is None:
        return ''
    return str(valor).strip()


def opcion_movimiento_por_texto(valor, choices):
    texto = normalizar_excel_texto(valor).lower()
    for value, label in choices:
        if texto in (str(value).lower(), str(label).lower()):
            return value
    return ''


def remolque_por_texto(valor):
    texto = normalizar_excel_texto(valor)
    if not texto:
        return None
    numero = texto.split(' - ')[0].strip()
    return (
        Remolque.objects.filter(numero_economico__iexact=numero).first()
        or Remolque.objects.filter(numero_economico__iexact=texto).first()
    )


def hora_excel_para_formulario(valor):
    if not valor:
        return ''
    if hasattr(valor, 'strftime'):
        return valor.strftime('%H:%M')
    return normalizar_excel_texto(valor)


def datos_movimiento_almacen(movimiento):
    return {
        'remolque': str(movimiento.remolque),
        'area': movimiento.area,
        'estatus': movimiento.estatus,
        'hora_estimada_liberacion': formato_hora(movimiento.hora_estimada_liberacion),
        'observaciones': movimiento.observaciones,
        'ultimo_usuario': movimiento.usuario or movimiento.supervisor_asigno or '',
        'ultima_actualizacion': movimiento.fecha_hora,
    }


@login_required(login_url='login')
def programacion_recolecta_asignaciones_exportar(request):
    require_groups(request.user, ['Supervisor', 'Consulta / Dirección'])
    movimientos = sorted(
        movimientos_actuales_preparados(),
        key=lambda movimiento: (movimiento.area, movimiento.remolque.numero_economico),
    )
    return excel_response(
        'asignaciones_remolques_areas.xlsx',
        ASIGNACION_ALMACEN_RECOLECTA_COLUMNS,
        [datos_movimiento_almacen(movimiento) for movimiento in movimientos],
    )


@login_required(login_url='login')
def programacion_recolecta_asignaciones_importar(request):
    require_groups(request.user, ['Supervisor'])
    if request.method == 'POST' and request.FILES.get('archivo'):
        creados = 0
        errores = []
        for index, row in enumerate(read_excel_rows(request.FILES['archivo']), start=2):
            remolque = remolque_por_texto(row.get('remolque'))
            area = opcion_movimiento_por_texto(row.get('area'), MovimientoAlmacenRemolque.Area.choices)
            estatus = opcion_movimiento_por_texto(row.get('estatus'), MovimientoAlmacenRemolque.Estatus.choices)
            data = {
                'remolque': remolque.pk if remolque else '',
                'area': area,
                'estatus': estatus,
                'hora_estimada_liberacion': hora_excel_para_formulario(row.get('hora estimada liberacion')),
                'observaciones': normalizar_excel_texto(row.get('observaciones')),
            }
            form = MovimientoAlmacenSupervisorForm(data)
            if form.is_valid():
                movimiento = form.save(commit=False)
                movimiento.supervisor_asigno = request.user
                movimiento.usuario = request.user
                movimiento.save()
                creados += 1
            else:
                errores.append(f'Fila {index}: {form.errors.as_text()}')

        for error in errores[:10]:
            messages.error(request, error)
        messages.success(request, f'Importacion terminada. Movimientos creados: {creados}.')
        return redirect('programacion_recolecta_lista')

    return render(request, 'core/programacion_recolecta/asignacion_importar.html')


@login_required(login_url='login')
def programacion_recolecta_editar(request, pk):
    require_groups(request.user, ['Supervisor'])
    programacion = get_object_or_404(ProgramacionRecolecta, pk=pk)
    form = ProgramacionRecolectaForm(request.POST or None, instance=programacion)
    if request.method == 'POST' and form.is_valid():
        programacion = form.save()
        generar_o_actualizar_aviso_recolecta(programacion, request=request, creado_por=request.user)
        messages.success(request, 'Programación recolecta actualizada correctamente.')
        return redirect('programacion_recolecta_detalle', pk=programacion.pk)
    return render(request, 'core/programacion_recolecta/form.html', {
        'form': form,
        'titulo': 'Editar programación recolecta',
    })


@login_required(login_url='login')
def programacion_recolecta_detalle(request, pk):
    require_groups(request.user, ['Supervisor', 'Consulta / Dirección'])
    programacion = get_object_or_404(
        ProgramacionRecolecta.objects.select_related('remolque', 'unidad', 'dolly', 'operador'),
        pk=pk,
    )
    return render(request, 'core/programacion_recolecta/detalle.html', {
        'programacion': programacion,
        'aviso': getattr(programacion, 'aviso_operador', None),
        'aviso_visual': aviso_info(getattr(programacion, 'aviso_operador', None)),
        'puede_editar': user_in_group(request.user, 'Supervisor'),
    })


@login_required(login_url='login')
def programacion_recolecta_exportar(request):
    require_groups(request.user, ['Supervisor', 'Consulta / Dirección'])
    rows = []
    for programacion in ProgramacionRecolecta.objects.select_related('remolque', 'unidad', 'dolly', 'operador'):
        rows.append({
            'fecha_programacion': programacion.fecha_programacion,
            'seccion': programacion.seccion,
            'remolque': str(programacion.remolque),
            'carga_para_granja': programacion.carga_para_granja,
            'descripcion_carga_granja': programacion.descripcion_carga_granja or '',
            'unidad': str(programacion.unidad),
            'operador': str(programacion.operador),
            'estado_operativo': programacion.estado_operativo,
            'disponible': 'Sí' if programacion.remolque.disponible else 'No',
            'observaciones': programacion.observaciones,
        })
    return excel_response('programacion_recolecta.xlsx', PROGRAMACION_RECOLECTA_COLUMNS, rows)


@login_required(login_url='login')
def programacion_huamantla_lista(request):
    require_groups(request.user, ['ProgramaciÃ³n', 'Supervisor', 'Consulta / DirecciÃ³n'])
    programaciones = ProgramacionHuamantla.objects.select_related(
        'destino',
        'unidad',
        'remolque_1',
        'remolque_2',
        'dolly',
        'operador',
        'aviso_operador',
    ).order_by('-fecha_programacion')
    return render(request, 'core/programacion_huamantla/lista.html', {
        'programaciones': programaciones,
        'puede_editar': user_in_any_group(request.user, ['ProgramaciÃ³n', 'Supervisor']),
    })


@login_required(login_url='login')
def programacion_huamantla_nueva(request):
    require_groups(request.user, ['ProgramaciÃ³n', 'Supervisor'])
    form = ProgramacionHuamantlaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        programacion = form.save()
        generar_o_actualizar_aviso_huamantla(programacion, request=request, creado_por=request.user)
        messages.success(request, 'Programacion Huamantla guardada correctamente.')
        return redirect('programacion_huamantla_detalle', pk=programacion.pk)
    return render(request, 'core/programacion_huamantla/form.html', {
        'form': form,
        'titulo': 'Nueva programacion Huamantla',
    })


@login_required(login_url='login')
def programacion_huamantla_editar(request, pk):
    require_groups(request.user, ['ProgramaciÃ³n', 'Supervisor'])
    programacion = get_object_or_404(ProgramacionHuamantla, pk=pk)
    form = ProgramacionHuamantlaForm(request.POST or None, instance=programacion)
    if request.method == 'POST' and form.is_valid():
        programacion = form.save()
        generar_o_actualizar_aviso_huamantla(programacion, request=request, creado_por=request.user)
        messages.success(request, 'Programacion Huamantla actualizada correctamente.')
        return redirect('programacion_huamantla_detalle', pk=programacion.pk)
    return render(request, 'core/programacion_huamantla/form.html', {
        'form': form,
        'titulo': 'Editar programacion Huamantla',
    })


@login_required(login_url='login')
def programacion_huamantla_detalle(request, pk):
    require_groups(request.user, ['ProgramaciÃ³n', 'Supervisor', 'Consulta / DirecciÃ³n'])
    programacion = get_object_or_404(
        ProgramacionHuamantla.objects.select_related('destino', 'unidad', 'remolque_1', 'remolque_2', 'dolly', 'operador'),
        pk=pk,
    )
    aviso = getattr(programacion, 'aviso_operador', None)
    return render(request, 'core/programacion_huamantla/detalle.html', {
        'programacion': programacion,
        'aviso': aviso,
        'aviso_visual': aviso_info(aviso),
        'puede_editar': user_in_any_group(request.user, ['ProgramaciÃ³n', 'Supervisor']),
    })


@login_required(login_url='login')
def programacion_huamantla_exportar(request):
    require_groups(request.user, ['ProgramaciÃ³n', 'Supervisor', 'Consulta / DirecciÃ³n'])
    rows = []
    for programacion in ProgramacionHuamantla.objects.select_related('destino', 'unidad', 'remolque_1', 'remolque_2', 'dolly', 'operador'):
        rows.append({
            'fecha_programacion': programacion.fecha_programacion,
            'tipo_operacion': programacion.tipo_operacion,
            'tipo_viaje': programacion.tipo_viaje,
            'destino': str(programacion.destino or ''),
            'unidad': str(programacion.unidad),
            'remolque_1': str(programacion.remolque_1),
            'remolque_2': str(programacion.remolque_2 or ''),
            'dolly': str(programacion.dolly or ''),
            'operador': str(programacion.operador),
            'carga_salida': programacion.carga_salida,
            'carga_retorno': programacion.carga_retorno,
            'descripcion_carga': programacion.descripcion_carga,
            'estado_operativo': programacion.estado_operativo,
            'observaciones': programacion.observaciones,
        })
    columns = [
        ('fecha_programacion', 'Fecha'),
        ('tipo_operacion', 'Tipo operacion'),
        ('tipo_viaje', 'Tipo viaje'),
        ('destino', 'Destino'),
        ('unidad', 'Unidad'),
        ('remolque_1', 'Tolva / remolque 1'),
        ('remolque_2', 'Tolva / remolque 2'),
        ('dolly', 'Dolly'),
        ('operador', 'Operador'),
        ('carga_salida', 'Carga salida'),
        ('carga_retorno', 'Carga retorno'),
        ('descripcion_carga', 'Descripcion carga'),
        ('estado_operativo', 'Estado operativo'),
        ('observaciones', 'Observaciones'),
    ]
    return excel_response('programacion_huamantla.xlsx', columns, rows)


def require_gastos_access(user, readonly=False):
    grupos = ['Gastos y Liquidaciones', 'Consulta / Dirección']
    if readonly:
        grupos.append('Programación')
    require_groups(user, grupos)


def puede_editar_gastos(user):
    return user.is_superuser or user_in_group(user, 'Gastos y Liquidaciones')


def liquidacion_para_programacion(programacion, usuario=None):
    liquidacion, creada = LiquidacionViaje.objects.get_or_create(
        programacion_unidad=programacion,
        defaults={
            'operador': programacion.operador,
            'usuario_creo': usuario if usuario and usuario.is_authenticated else None,
        },
    )
    if creada:
        liquidacion.recalcular_y_guardar(usuario=usuario if usuario and usuario.is_authenticated else None)
    return liquidacion


def liquidacion_color_texto(liquidacion):
    return {
        LiquidacionViaje.ColorEstado.VERDE: 'Verde',
        LiquidacionViaje.ColorEstado.AMARILLO: 'Amarillo',
        LiquidacionViaje.ColorEstado.ROJO: 'Rojo',
    }.get(liquidacion.color_estado, liquidacion.color_estado)


def preparar_liquidacion_viaje(programacion, request=None):
    liquidacion = liquidacion_para_programacion(programacion, usuario=request.user if request else None)
    programacion.registro_vigilancia_seguro = registro_vigilancia(programacion)
    programacion.liquidacion_viaje_segura = liquidacion
    programacion.liquidacion_color_texto = liquidacion_color_texto(liquidacion)
    programacion.estado_documental = estado_documental_programacion(programacion)
    return programacion


@login_required(login_url='login')
def gastos_liquidaciones_lista(request):
    require_gastos_access(request.user, readonly=True)
    programaciones = [
        preparar_liquidacion_viaje(programacion, request=request)
        for programacion in query_programaciones_completas()
    ]
    return render(request, 'core/gastos_liquidaciones/lista.html', {
        'programaciones': programaciones,
        'puede_editar': puede_editar_gastos(request.user),
    })


@login_required(login_url='login')
def gastos_liquidaciones_detalle(request, pk):
    require_gastos_access(request.user, readonly=True)
    programacion = preparar_liquidacion_viaje(get_object_or_404(query_programaciones_completas(), pk=pk), request=request)
    liquidacion = programacion.liquidacion_viaje_segura
    form = LiquidacionViajeForm(request.POST or None, instance=liquidacion)
    if request.method == 'POST':
        require_gastos_access(request.user)
        if form.is_valid():
            liquidacion = form.save()
            liquidacion.recalcular_y_guardar(usuario=request.user)
            messages.success(request, 'Liquidación actualizada correctamente.')
            return redirect('gastos_liquidaciones_detalle', pk=programacion.pk)
    return render(request, 'core/gastos_liquidaciones/detalle.html', {
        'programacion': programacion,
        'liquidacion': liquidacion,
        'form': form,
        'puede_editar': puede_editar_gastos(request.user),
        'estado_operador': disponibilidad.obtener_estado_liquidacion_operador(programacion.operador) if programacion.operador_id else None,
    })


def guardar_form_movimiento_liquidacion(request, programacion_id, form_class, template, titulo, instance=None):
    require_gastos_access(request.user)
    programacion = get_object_or_404(query_programaciones_completas(), pk=programacion_id)
    liquidacion = liquidacion_para_programacion(programacion, usuario=request.user)
    form = form_class(request.POST or None, request.FILES or None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        objeto = form.save(commit=False)
        objeto.liquidacion = liquidacion
        if not objeto.usuario_creo_id:
            objeto.usuario_creo = request.user
        objeto.save()
        messages.success(request, 'Registro guardado correctamente.')
        return redirect('gastos_liquidaciones_detalle', pk=programacion.pk)
    return render(request, template, {
        'form': form,
        'programacion': programacion,
        'liquidacion': liquidacion,
        'titulo': titulo,
    })


@login_required(login_url='login')
def gastos_liquidaciones_agregar_gasto(request, pk):
    return guardar_form_movimiento_liquidacion(
        request,
        pk,
        GastoViajeForm,
        'core/gastos_liquidaciones/form.html',
        'Agregar gasto',
    )


@login_required(login_url='login')
def gastos_liquidaciones_editar_gasto(request, pk, gasto_id):
    gasto = get_object_or_404(GastoViaje, pk=gasto_id, liquidacion__programacion_unidad_id=pk)
    return guardar_form_movimiento_liquidacion(
        request,
        pk,
        GastoViajeForm,
        'core/gastos_liquidaciones/form.html',
        'Editar gasto',
        instance=gasto,
    )


@login_required(login_url='login')
def gastos_liquidaciones_eliminar_gasto(request, pk, gasto_id):
    require_gastos_access(request.user)
    gasto = get_object_or_404(GastoViaje, pk=gasto_id, liquidacion__programacion_unidad_id=pk)
    liquidacion = gasto.liquidacion
    if request.method == 'POST':
        gasto.delete()
        liquidacion.recalcular_y_guardar(usuario=request.user)
        messages.success(request, 'Gasto eliminado correctamente.')
        return redirect('gastos_liquidaciones_detalle', pk=pk)
    return render(request, 'core/gastos_liquidaciones/confirmar_eliminar_gasto.html', {
        'gasto': gasto,
        'programacion_id': pk,
    })


@login_required(login_url='login')
def gastos_liquidaciones_agregar_descuento(request, pk):
    return guardar_form_movimiento_liquidacion(
        request,
        pk,
        DescuentoLiquidacionForm,
        'core/gastos_liquidaciones/form.html',
        'Agregar descuento',
    )


@login_required(login_url='login')
def gastos_liquidaciones_agregar_bono(request, pk):
    return guardar_form_movimiento_liquidacion(
        request,
        pk,
        BonoLiquidacionForm,
        'core/gastos_liquidaciones/form.html',
        'Agregar bono',
    )


@login_required(login_url='login')
def gastos_liquidaciones_saldar(request, pk):
    require_gastos_access(request.user)
    programacion = get_object_or_404(query_programaciones_completas(), pk=pk)
    liquidacion = liquidacion_para_programacion(programacion, usuario=request.user)
    form = SaldarLiquidacionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        liquidacion.total_comprobado += form.cleaned_data['monto']
        if form.cleaned_data.get('observaciones'):
            liquidacion.observaciones = f"{liquidacion.observaciones}\n{form.cleaned_data['observaciones']}".strip()
        liquidacion.recalcular_y_guardar(usuario=request.user)
        messages.success(request, 'Saldo registrado correctamente.')
        return redirect('gastos_liquidaciones_detalle', pk=pk)
    return render(request, 'core/gastos_liquidaciones/form.html', {
        'form': form,
        'programacion': programacion,
        'liquidacion': liquidacion,
        'titulo': 'Saldar liquidación',
    })


@login_required(login_url='login')
def gastos_liquidaciones_cerrar(request, pk):
    require_gastos_access(request.user)
    programacion = get_object_or_404(query_programaciones_completas(), pk=pk)
    liquidacion = liquidacion_para_programacion(programacion, usuario=request.user)
    liquidacion.recalcular_y_guardar(usuario=request.user)
    if liquidacion.cerrado_economico:
        flujo_liquidacion_cerrada_nomina(liquidacion, usuario=request.user)
        messages.success(request, 'Viaje liquidado.')
    else:
        messages.error(request, 'No se puede cerrar en verde porque aún hay saldo, revisión o diferencias.')
    return redirect('gastos_liquidaciones_detalle', pk=pk)


@login_required(login_url='login')
def gastos_liquidaciones_reabrir(request, pk):
    require_gastos_access(request.user)
    programacion = get_object_or_404(query_programaciones_completas(), pk=pk)
    liquidacion = liquidacion_para_programacion(programacion, usuario=request.user)
    liquidacion.estado_liquidacion = LiquidacionViaje.EstadoLiquidacion.REABIERTO
    liquidacion.color_estado = LiquidacionViaje.ColorEstado.ROJO
    liquidacion.cerrado_economico = False
    liquidacion.fecha_saldado = None
    liquidacion.usuario_saldo = None
    liquidacion.save(update_fields=['estado_liquidacion', 'color_estado', 'cerrado_economico', 'fecha_saldado', 'usuario_saldo'])
    messages.success(request, 'Liquidación reabierta correctamente.')
    return redirect('gastos_liquidaciones_detalle', pk=pk)


GASTOS_LIQUIDACIONES_COLUMNS = [
    ('fecha_viaje', 'Fecha viaje'),
    ('cliente', 'Cliente'),
    ('destino', 'Destino'),
    ('operador', 'Operador'),
    ('unidad', 'Unidad'),
    ('remolque_1', 'Remolque 1'),
    ('remolque_2', 'Remolque 2'),
    ('dolly', 'Dolly'),
    ('tipo_viaje', 'Tipo viaje'),
    ('estado_operativo', 'Estado operativo'),
    ('fecha_salida', 'Fecha salida'),
    ('fecha_regreso', 'Fecha regreso'),
    ('estado_liquidacion', 'Estado liquidación'),
    ('color_liquidacion', 'Color liquidación'),
    ('conceptos_gastos', 'Conceptos de gastos'),
    ('total_gastos', 'Total gastos'),
    ('total_descuentos', 'Total descuentos'),
    ('total_bonos', 'Total bonos'),
    ('anticipo_entregado', 'Anticipo entregado'),
    ('total_comprobado', 'Total comprobado'),
    ('factura_estado', 'Estado factura'),
    ('factura_folio', 'Folio factura'),
    ('factura_uuid', 'UUID factura'),
    ('total_facturado', 'Total facturado'),
    ('carta_porte_estado', 'Estado Carta Porte'),
    ('carta_porte_folio', 'Folio Carta Porte'),
    ('carta_porte_uuid', 'UUID Carta Porte'),
    ('saldo_pendiente', 'Saldo pendiente'),
    ('cerrado_economico', 'Cerrado económico'),
    ('usuario_saldo', 'Usuario que liquidó'),
    ('fecha_saldado', 'Fecha liquidación'),
    ('observaciones', 'Observaciones'),
]


@login_required(login_url='login')
def gastos_liquidaciones_exportar(request):
    require_gastos_access(request.user, readonly=True)
    rows = []
    for programacion in query_programaciones_completas():
        programacion = preparar_liquidacion_viaje(programacion, request=request)
        liquidacion = programacion.liquidacion_viaje_segura
        datos = datos_historico(programacion)
        registro = programacion.registro_vigilancia_seguro
        estado_doc = programacion.estado_documental
        factura = estado_doc['factura']
        carta = estado_doc['carta']
        rows.append({
            'fecha_viaje': datos['fecha'],
            'cliente': datos['cliente'],
            'destino': datos['destino'],
            'operador': datos['operador'],
            'unidad': datos['unidad'],
            'remolque_1': datos['remolque_1'],
            'remolque_2': datos['remolque_2'],
            'dolly': datos['dolly'],
            'tipo_viaje': datos['tipo_viaje'],
            'estado_operativo': programacion.estado,
            'fecha_salida': registro.fecha_salida if registro else '',
            'fecha_regreso': registro.fecha_regreso if registro else '',
            'estado_liquidacion': liquidacion.estado_liquidacion,
            'color_liquidacion': liquidacion_color_texto(liquidacion),
            'conceptos_gastos': ', '.join(liquidacion.gastos.values_list('concepto', flat=True)),
            'total_gastos': liquidacion.total_gastos,
            'total_descuentos': liquidacion.total_descuentos,
            'total_bonos': liquidacion.total_bonos,
            'anticipo_entregado': liquidacion.anticipo_entregado,
            'total_comprobado': liquidacion.total_comprobado,
            'factura_estado': factura.estado if factura else 'Pendiente',
            'factura_folio': factura.folio_interno if factura else '',
            'factura_uuid': factura.uuid if factura else '',
            'total_facturado': factura.total if factura else '',
            'carta_porte_estado': carta.estado if carta else 'Pendiente',
            'carta_porte_folio': carta.folio if carta else '',
            'carta_porte_uuid': carta.uuid if carta else '',
            'saldo_pendiente': liquidacion.saldo_pendiente,
            'cerrado_economico': 'Sí' if liquidacion.cerrado_economico else 'No',
            'usuario_saldo': liquidacion.usuario_saldo,
            'fecha_saldado': liquidacion.fecha_saldado,
            'observaciones': liquidacion.observaciones,
        })
    return excel_response('gastos_liquidaciones.xlsx', GASTOS_LIQUIDACIONES_COLUMNS, rows)


@login_required(login_url='login')
def historico_lista(request):
    require_groups(request.user, ['Programación', 'Consulta / Dirección'])
    programaciones = ProgramacionUnidad.objects.select_related(
        'programacion_remolque',
        'programacion_remolque__venta',
        'programacion_remolque__venta__destino',
        'programacion_remolque__remolque',
        'programacion_remolque__remolque_1',
        'programacion_remolque__remolque_2',
        'programacion_remolque_1',
        'programacion_remolque_1__venta',
        'programacion_remolque_1__venta__destino',
        'programacion_remolque_1__remolque',
        'programacion_remolque_1__remolque_1',
        'programacion_remolque_1__remolque_2',
        'unidad',
        'dolly',
        'operador',
        'registro_vigilancia',
        'carta_porte',
        'factura',
    )
    programaciones = adjuntar_estado_documental(adjuntar_estado_liquidacion(adjuntar_registro_vigilancia(programaciones)))
    return render(request, 'core/historico/lista.html', {'programaciones': programaciones})


@login_required(login_url='login')
def historico_detalle(request, pk):
    require_groups(request.user, ['Programación', 'Consulta / Dirección'])
    programacion = get_object_or_404(
        ProgramacionUnidad.objects.select_related(
            'programacion_remolque',
            'programacion_remolque__venta',
            'programacion_remolque__venta__destino',
            'programacion_remolque__remolque',
            'programacion_remolque__remolque_1',
            'programacion_remolque__remolque_2',
            'programacion_remolque_1',
            'programacion_remolque_1__venta',
            'programacion_remolque_1__venta__destino',
            'programacion_remolque_1__remolque',
            'programacion_remolque_1__remolque_1',
            'programacion_remolque_1__remolque_2',
            'unidad',
            'dolly',
            'operador',
            'registro_vigilancia',
            'carta_porte',
            'factura',
        ),
        pk=pk,
    )
    programacion.registro_vigilancia_seguro = registro_vigilancia(programacion)
    programacion.liquidacion_viaje_segura = liquidacion_para_programacion(programacion, usuario=request.user)
    programacion.liquidacion_color_texto = liquidacion_color_texto(programacion.liquidacion_viaje_segura)
    programacion.estado_liquidacion_operador = disponibilidad.obtener_estado_liquidacion_operador(programacion.operador) if programacion.operador_id else None
    programacion.estado_documental = estado_documental_programacion(programacion)
    return render(request, 'core/historico/detalle.html', {'programacion': programacion})


@login_required(login_url='login')
def historico_exportar(request):
    require_groups(request.user, ['Programación', 'Consulta / Dirección'])
    programaciones = ProgramacionUnidad.objects.select_related(
        'programacion_remolque',
        'programacion_remolque__venta',
        'programacion_remolque__venta__destino',
        'programacion_remolque__remolque',
        'programacion_remolque__remolque_1',
        'programacion_remolque__remolque_2',
        'programacion_remolque_1',
        'programacion_remolque_1__venta',
        'programacion_remolque_1__venta__destino',
        'programacion_remolque_1__remolque',
        'programacion_remolque_1__remolque_1',
        'programacion_remolque_1__remolque_2',
        'unidad',
        'dolly',
        'operador',
    )
    return excel_response('historico_viajes.xlsx', HISTORICO_COLUMNS, [datos_historico(p) for p in programaciones])


@login_required(login_url='login')
def nivel_servicio_lista(request):
    require_groups(request.user, ['ProgramaciÃ³n', 'Consulta / DirecciÃ³n'])
    filas = [datos_nivel_servicio(programacion) for programacion in query_programaciones_completas()]
    resumen = {
        'total': len(filas),
        'cumplidos': sum(1 for fila in filas if fila['estado_general'] == 'cumple'),
        'no_cumplidos': sum(1 for fila in filas if fila['estado_general'] == 'no_cumple'),
        'pendientes': sum(1 for fila in filas if fila['estado_general'] == 'pendiente'),
    }
    resumen['porcentaje'] = 0 if resumen['total'] == 0 else round((resumen['cumplidos'] / resumen['total']) * 100, 1)
    return render(request, 'core/nivel_servicio/lista.html', {
        'filas': filas,
        'resumen': resumen,
    })


def resumen_pronostico_unidad(unidad):
    ultima_programacion = ProgramacionUnidad.objects.filter(unidad=unidad).order_by('-fecha_programacion').first()
    ultimo_checklist = None
    detalles_checklist = []
    if ultima_programacion:
        try:
            ultimo_checklist = ultima_programacion.checklist_preoperativo
        except ChecklistPreoperativo.DoesNotExist:
            ultimo_checklist = None
    if ultimo_checklist:
        detalles_checklist = list(
            ultimo_checklist.detalles.filter(
                Q(ok=False) | ~Q(observaciones=''),
                categoria__icontains='mecan',
            ).order_by('categoria', 'concepto')
        )
    alertas = list(PronosticoUnidad.objects.filter(unidad=unidad, activo=True, atendido=False).select_related('operador_notificado'))
    for alerta in alertas:
        telefono = limpiar_telefono_whatsapp(alerta.operador_notificado.telefono) if alerta.operador_notificado else ''
        alerta.whatsapp_url = ''
        if telefono:
            mensaje = f'Alerta unidad {alerta.unidad}: {alerta.tipo_alerta}. {alerta.mensaje}'
            if alerta.fecha_limite:
                mensaje = f'{mensaje} Fecha limite: {alerta.fecha_limite}.'
            alerta.whatsapp_url = f'https://wa.me/{telefono}?text={quote(mensaje)}'
    alerta_bloqueante = next((alerta for alerta in alertas if alerta.bloquea_unidad), None)
    return {
        'unidad': unidad,
        'estado_disponibilidad': disponibilidad.obtener_estado_disponibilidad_unidad(unidad),
        'ultima_programacion': ultima_programacion,
        'ultimo_checklist': ultimo_checklist,
        'detalles_checklist': detalles_checklist,
        'alertas': alertas,
        'alerta_bloqueante': alerta_bloqueante,
    }


@login_required(login_url='login')
def pronosticos_lista(request):
    require_groups(request.user, ['ProgramaciÃ³n', 'Consulta / DirecciÃ³n'])
    unidades = Unidad.objects.all()
    filas = [resumen_pronostico_unidad(unidad) for unidad in unidades]
    incidentes_golpes = CargaDiesel.objects.filter(
        Q(tiene_golpes=True)
        | Q(golpes_unidad=True)
        | Q(golpes_remolque=True)
        | Q(golpes_dolly=True)
    ).select_related(
        'unidad',
        'operador',
        'destino',
        'documentos_remolque_1',
        'documentos_remolque_2',
        'documentos_dolly',
        'usuario_registro',
    ).order_by('-fecha_hora')[:50]
    resumen = {
        'unidades': len(filas),
        'alertas_activas': PronosticoUnidad.objects.filter(activo=True, atendido=False).count(),
        'bloqueadas': sum(1 for fila in filas if fila['alerta_bloqueante']),
        'sin_km': sum(1 for fila in filas if not fila['ultimo_checklist'] or fila['ultimo_checklist'].kilometraje_unidad is None),
        'incidentes_golpes': len(incidentes_golpes),
    }
    return render(request, 'core/pronosticos/lista.html', {
        'filas': filas,
        'resumen': resumen,
        'puede_editar': user_in_group(request.user, 'ProgramaciÃ³n'),
    })


@login_required(login_url='login')
def pronosticos_nuevo(request):
    require_groups(request.user, ['ProgramaciÃ³n'])
    initial = {}
    if request.GET.get('unidad'):
        initial['unidad'] = request.GET.get('unidad')
    form = PronosticoUnidadForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        pronostico = form.save(commit=False)
        if not pronostico.operador_notificado_id:
            viaje_unidad = ProgramacionUnidad.objects.filter(
                unidad=pronostico.unidad,
                estado__in=ProgramacionUnidad.estados_activos(),
                operador__isnull=False,
            ).select_related('operador').order_by('-fecha_programacion').first()
            if viaje_unidad:
                pronostico.operador_notificado = viaje_unidad.operador
        pronostico.usuario_creo = request.user
        pronostico.save()
        messages.success(request, 'Alarma de pronostico registrada correctamente.')
        return redirect('pronosticos_lista')
    return render(request, 'core/pronosticos/form.html', {
        'form': form,
        'titulo': 'Nueva alarma de pronostico',
    })


@login_required(login_url='login')
def pronosticos_atender(request, pk):
    require_groups(request.user, ['ProgramaciÃ³n'])
    pronostico = get_object_or_404(PronosticoUnidad, pk=pk)
    if request.method == 'POST':
        pronostico.marcar_atendido(request.user)
        messages.success(request, 'Alarma marcada como atendida.')
        return redirect('pronosticos_lista')
    return render(request, 'core/pronosticos/atender.html', {'pronostico': pronostico})


def actualizar_checklist_documentos_desde_diesel(carga):
    if not carga.programacion_unidad_id:
        return
    try:
        checklist = carga.programacion_unidad.checklist_preoperativo
    except ChecklistPreoperativo.DoesNotExist:
        return
    detalles = checklist.detalles.filter(categoria__icontains='document')
    if not detalles.exists():
        return
    if carga.documentos_entregados and carga.estado_documentos_operador == CargaDiesel.EstadoDocumentosOperador.PENDIENTE:
        return
    documentos = []
    if carga.carpeta_documentos:
        documentos.append(f'Carpeta / sobre: {carga.carpeta_documentos}')
    if carga.documentos_unidad:
        documentos.append('Unidad / Torton')
    if carga.documentos_remolque_1:
        documentos.append(f'Remolque 1: {carga.documentos_remolque_1}')
    if carga.documentos_remolque_2:
        documentos.append(f'Remolque 2: {carga.documentos_remolque_2}')
    if carga.documentos_dolly:
        documentos.append(f'Dolly: {carga.documentos_dolly}')
    documentos_texto = ', '.join(documentos) if documentos else 'Sin detalle de documentos'
    for detalle in detalles:
        detalle.ok = carga.estado_documentos_operador in (
            CargaDiesel.EstadoDocumentosOperador.ACEPTADO,
            CargaDiesel.EstadoDocumentosOperador.DEVUELTO,
        )
        if detalle.ok:
            if carga.estado_documentos_operador == CargaDiesel.EstadoDocumentosOperador.DEVUELTO:
                detalle.observaciones = f'Documentos devueltos a Estacion Diesel por operador: {documentos_texto}.'
            else:
                detalle.observaciones = f'Documentos entregados en Estacion Diesel: {documentos_texto}. Confirmado por operador.'
        else:
            detalle.observaciones = 'Estacion Diesel reporta documentos no entregados. Sugerencia: entregar documentos originales y retornarlos.'
        detalle.save(update_fields=['ok', 'observaciones'])
    checklist.recalcular_estado()
    checklist.save(update_fields=['estado_checklist'])


@login_required(login_url='login')
def estacion_diesel_lista(request):
    require_groups(request.user, ['Estacion Diesel', 'Consulta / DirecciÃ³n'])
    cargas = CargaDiesel.objects.select_related(
        'unidad',
        'operador',
        'destino',
        'programacion_unidad',
        'usuario_registro',
    )
    viajes_programados = query_programaciones_completas().filter(
        estado__in=ProgramacionUnidad.estados_activos(),
        unidad__isnull=False,
        operador__isnull=False,
    ).order_by('-fecha_programacion')
    llegadas_vigilancia = RegistroVigilancia.objects.filter(
        regreso_confirmado=True,
    ).select_related(
        'programacion_unidad',
        'programacion_unidad__unidad',
        'programacion_unidad__operador',
        'programacion_unidad__programacion_remolque',
        'programacion_unidad__programacion_remolque__venta',
        'programacion_unidad__programacion_remolque__venta__destino',
    ).order_by('-fecha_regreso')
    return render(request, 'core/estacion_diesel/lista.html', {
        'cargas': cargas,
        'viajes_programados': viajes_programados,
        'llegadas_vigilancia': llegadas_vigilancia,
        'puede_editar': user_in_group(request.user, 'Estacion Diesel'),
    })


@login_required(login_url='login')
def estacion_diesel_nueva(request):
    require_groups(request.user, ['Estacion Diesel'])
    initial = {}
    programacion = None
    programacion_id = request.GET.get('programacion')
    if programacion_id:
        programacion = get_object_or_404(query_programaciones_completas(), pk=programacion_id)
        programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
        venta = programacion_remolque.venta if programacion_remolque else None
        remolque_1 = None
        remolque_2 = None
        if programacion_remolque:
            remolque_1 = programacion_remolque.remolque_1 or programacion_remolque.remolque
            remolque_2 = programacion_remolque.remolque_2
        initial = {
            'programacion_unidad': programacion,
            'unidad': programacion.unidad,
            'operador': programacion.operador,
            'destino': venta.destino if venta and venta.destino else None,
            'km_anterior': programacion.unidad.kilometraje_actual if programacion.unidad else None,
            'tipo_movimiento': request.GET.get('movimiento') or CargaDiesel.TipoMovimiento.SALIDA,
            'documentos_unidad': bool(programacion.unidad),
            'documentos_remolque_1': remolque_1,
            'documentos_remolque_2': remolque_2,
            'documentos_dolly': programacion.dolly,
        }
    form = CargaDieselForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        carga = form.save(commit=False)
        if carga.programacion_unidad_id:
            programacion = carga.programacion_unidad
            programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
            venta = programacion_remolque.venta if programacion_remolque else None
            carga.unidad = programacion.unidad
            carga.operador = programacion.operador
            if venta and venta.destino:
                carga.destino = venta.destino
            if carga.km_anterior is None and carga.unidad:
                carga.km_anterior = carga.unidad.kilometraje_actual
        carga.usuario_registro = request.user
        carga.save()
        actualizar_checklist_documentos_desde_diesel(carga)
        flujo_carga_diesel_capturada(carga, usuario=request.user)
        messages.success(request, 'Carga Diesel registrada correctamente.')
        return redirect('estacion_diesel_lista')
    historial_cargas = CargaDiesel.objects.none()
    if programacion and programacion.unidad_id:
        historial_cargas = CargaDiesel.objects.filter(unidad=programacion.unidad).order_by('-fecha_hora')[:8]
    return render(request, 'core/estacion_diesel/form.html', {
        'form': form,
        'titulo': 'Nueva carga Diesel',
        'unidades': Unidad.objects.all(),
        'programacion': programacion,
        'historial_cargas': historial_cargas,
    })


@login_required(login_url='login')
def gestoria_lista(request):
    require_groups(request.user, ['Estacion Diesel', 'Programación', 'Consulta / Dirección'])
    cargas = CargaDiesel.objects.filter(
        Q(documentos_entregados=True)
        | Q(documentos_unidad=True)
        | Q(documentos_remolque_1__isnull=False)
        | Q(documentos_remolque_2__isnull=False)
        | Q(documentos_dolly__isnull=False)
        | Q(estado_documentos_operador=CargaDiesel.EstadoDocumentosOperador.RECHAZADO)
    ).select_related(
        'programacion_unidad',
        'programacion_unidad__programacion_remolque',
        'programacion_unidad__programacion_remolque__venta',
        'programacion_unidad__programacion_remolque__venta__destino',
        'unidad',
        'operador',
        'destino',
        'documentos_remolque_1',
        'documentos_remolque_2',
        'documentos_dolly',
        'usuario_registro',
    ).order_by('-fecha_hora')
    return render(request, 'core/gestoria/lista.html', {'cargas': cargas})


def datos_ecm(registro):
    return {
        'id': registro.pk,
        'fecha': registro.fecha,
        'programacion_unidad_id': registro.programacion_unidad_id or '',
        'unidad': str(registro.unidad) if registro.unidad else '',
        'operador': str(registro.operador) if registro.operador else '',
        'destino': str(registro.destino) if registro.destino else '',
        'km_recorridos_lectura': registro.km_recorridos_lectura,
        'litros_consumidos_lectura': registro.litros_consumidos_lectura,
        'kms_acumulados_odometro': registro.kms_acumulados_odometro,
        'rendimiento_lectura': registro.rendimiento_lectura,
        'max_rpm': registro.max_rpm,
        'cantidad_frenadas': registro.cantidad_frenadas,
        'velocidad_maxima': registro.velocidad_maxima,
        'frenadas_panico': registro.frenadas_panico,
        'tiempo_exceso_velocidad': formato_duracion(registro.tiempo_exceso_velocidad),
        'porcentaje_tiempo_exceso_velocidad': registro.porcentaje_tiempo_exceso_velocidad,
        'observaciones': registro.observaciones,
    }


def ecm_para_carga(carga):
    if carga.programacion_unidad_id:
        return RegistroECM.objects.filter(
            programacion_unidad=carga.programacion_unidad,
        ).order_by('-fecha', '-fecha_creacion').first()
    qs = RegistroECM.objects.filter(unidad=carga.unidad).order_by('-fecha', '-fecha_creacion')
    return qs.filter(fecha__lte=carga.fecha_hora.date()).first() or qs.first()


def sincronizar_rendimiento_desde_fuentes(rendimiento, carga, guardar=True):
    cambios = []
    registro_ecm = ecm_para_carga(carga)
    kms_diesel = Decimal(carga.km_recorridos) if carga.km_recorridos is not None else None
    litros_diesel = carga.litros_cargados
    if rendimiento.registro_ecm_id != (registro_ecm.pk if registro_ecm else None):
        rendimiento.registro_ecm = registro_ecm
        cambios.append('registro_ecm')
    if rendimiento.kms_recorridos_fisico != kms_diesel:
        rendimiento.kms_recorridos_fisico = kms_diesel
        cambios.append('kms_recorridos_fisico')
    if rendimiento.litros_consumidos_fisico != litros_diesel:
        rendimiento.litros_consumidos_fisico = litros_diesel
        cambios.append('litros_consumidos_fisico')
    if guardar and cambios and rendimiento.pk:
        if 'descuento_nomina' not in cambios:
            cambios.append('descuento_nomina')
        cambios.append('fecha_actualizacion')
        rendimiento.save(update_fields=cambios)
    return rendimiento


def rendimiento_para_carga(carga):
    rendimiento, _creado = RendimientoDiesel.objects.get_or_create(
        carga_diesel=carga,
        defaults={
            'registro_ecm': ecm_para_carga(carga),
            'kms_recorridos_fisico': carga.km_recorridos,
            'litros_consumidos_fisico': carga.litros_cargados,
        },
    )
    return sincronizar_rendimiento_desde_fuentes(rendimiento, carga)


def sincronizar_rendimientos_por_ecm(registro):
    if not registro.programacion_unidad_id:
        return 0
    cargas = CargaDiesel.objects.filter(
        programacion_unidad=registro.programacion_unidad,
    ).select_related('unidad', 'operador', 'destino', 'programacion_unidad')
    for carga in cargas:
        rendimiento_para_carga(carga)
    return cargas.count()


def usuario_flujo(user):
    return user if user and getattr(user, 'is_authenticated', False) else None


def objeto_flujo(objeto):
    if not objeto:
        return '', None
    return objeto.__class__.__name__, getattr(objeto, 'pk', None)


def obtener_flujo_modulo(nombre, modulo_origen, evento, modulo_destino, accion, usuario=None):
    flujo, _creado = FlujoModuloIA.objects.get_or_create(
        nombre=nombre,
        defaults={
            'descripcion': accion,
            'modulo_origen': modulo_origen,
            'evento_disparador': evento,
            'modulo_destino': modulo_destino,
            'accion': accion,
            'creado_por': usuario_flujo(usuario),
        },
    )
    return flujo


def registrar_bitacora_flujo(nombre, modulo_origen, evento, modulo_destino, accion, objeto=None, mensaje='', usuario=None, datos=None, estado=None):
    flujo = obtener_flujo_modulo(nombre, modulo_origen, evento, modulo_destino, accion, usuario=usuario)
    objeto_modelo, objeto_id = objeto_flujo(objeto)
    return BitacoraFlujoModuloIA.objects.create(
        flujo=flujo,
        evento=evento,
        modulo_origen=modulo_origen,
        modulo_destino=modulo_destino,
        objeto_modelo=objeto_modelo,
        objeto_id=objeto_id,
        mensaje=mensaje or accion,
        estado=estado or BitacoraFlujoModuloIA.Estado.EJECUTADO,
        datos=datos or {},
        usuario=usuario_flujo(usuario),
    )


def notificar_flujo(modulo_destino, titulo, mensaje, usuario=None, horas=12):
    return NotificacionERP.objects.create(
        modulo_destino=modulo_destino,
        titulo=titulo,
        mensaje=mensaje,
        tipo='Flujo IA',
        creado_por=usuario_flujo(usuario),
        fecha_expiracion=timezone.now() + timedelta(hours=horas),
    )


def descripcion_programacion_flujo(programacion):
    if not programacion:
        return 'viaje sin programacion'
    programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
    venta = programacion_remolque.venta if programacion_remolque else None
    cliente = venta.cliente if venta else 'Sin venta'
    destino = venta.destino if venta and venta.destino else 'Sin destino'
    unidad = programacion.unidad or 'Sin unidad'
    operador = programacion.operador or 'Sin operador'
    return f'{cliente} - {destino} | {unidad} | {operador}'


def flujo_vigilancia_salida(programacion, registro, usuario=None):
    mensaje = f'Vigilancia confirmo salida: {descripcion_programacion_flujo(programacion)}.'
    notificar_flujo('Estacion Diesel', 'Salida confirmada por Vigilancia', mensaje, usuario=usuario)
    registrar_bitacora_flujo(
        'Vigilancia salida -> Estacion Diesel',
        'Vigilancia',
        'vigilancia_salida_confirmada',
        'Estacion Diesel',
        'Avisar a Estacion Diesel cuando Vigilancia confirma salida.',
        objeto=registro,
        mensaje=mensaje,
        usuario=usuario,
        datos={'programacion_id': programacion.pk},
    )


def flujo_carga_diesel_capturada(carga, usuario=None):
    rendimiento = rendimiento_para_carga(carga)
    cambios = []
    if not rendimiento.usuario_registro_id and usuario_flujo(usuario):
        rendimiento.usuario_registro = usuario
        cambios.append('usuario_registro')
    if rendimiento.kms_recorridos_fisico is None and carga.km_recorridos is not None:
        rendimiento.kms_recorridos_fisico = Decimal(carga.km_recorridos)
        cambios.append('kms_recorridos_fisico')
    if rendimiento.litros_consumidos_fisico is None and carga.litros_cargados is not None:
        rendimiento.litros_consumidos_fisico = carga.litros_cargados
        cambios.append('litros_consumidos_fisico')
    if cambios:
        cambios.append('fecha_actualizacion')
        rendimiento.save(update_fields=cambios)
    mensaje = f'Estacion Diesel capturo carga y alimento Rendimiento: {descripcion_programacion_flujo(carga.programacion_unidad)}.'
    notificar_flujo('Rendimiento', 'Carga Diesel lista para rendimiento', mensaje, usuario=usuario)
    registrar_bitacora_flujo(
        'Estacion Diesel carga -> Rendimiento',
        'Estacion Diesel',
        'diesel_carga_capturada',
        'Rendimiento',
        'Crear o actualizar el rendimiento cuando Estacion Diesel captura una carga.',
        objeto=carga,
        mensaje=mensaje,
        usuario=usuario,
        datos={'rendimiento_id': rendimiento.pk, 'litros_cargados': str(carga.litros_cargados or '')},
    )
    return rendimiento


def flujo_rendimiento_bajo_mantenimiento(rendimiento, usuario=None):
    valor = rendimiento.rendimiento_fisico
    if valor is None or valor >= Decimal('2.00'):
        return None
    carga = rendimiento.carga_diesel
    mensaje = (
        f'Bajo rendimiento detectado ({valor:.2f} km/l): '
        f'{descripcion_programacion_flujo(carga.programacion_unidad)}.'
    )
    if not AlertaIA.objects.filter(modulo='Mantenimiento', mensaje=mensaje, atendida=False).exists():
        AlertaIA.objects.create(
            modulo='Mantenimiento',
            responsable='Mantenimiento',
            prioridad=AlertaIA.Prioridad.ALTA,
            mensaje=mensaje,
            usuario_creo=usuario_flujo(usuario),
        )
    notificar_flujo('Mantenimiento', 'Alerta por bajo rendimiento', mensaje, usuario=usuario, horas=24)
    registrar_bitacora_flujo(
        'Rendimiento bajo -> Mantenimiento',
        'Rendimiento',
        'rendimiento_bajo_detectado',
        'Mantenimiento',
        'Generar alerta a Mantenimiento cuando Rendimiento detecta bajo rendimiento.',
        objeto=rendimiento,
        mensaje=mensaje,
        usuario=usuario,
        datos={'rendimiento_km_l': str(valor), 'carga_id': carga.pk},
    )
    return mensaje


def flujo_evidencia_operador_liquidaciones(programacion, usuario=None, origen='Portal operador', objeto=None):
    liquidacion = liquidacion_para_programacion(programacion, usuario=usuario)
    mensaje = f'Operador subio evidencia desde {origen}; Liquidaciones ya tiene el viaje relacionado: {descripcion_programacion_flujo(programacion)}.'
    notificar_flujo('Gastos y Liquidaciones', 'Evidencia de operador recibida', mensaje, usuario=usuario)
    registrar_bitacora_flujo(
        'Operador evidencia -> Liquidaciones',
        'Portal Operador',
        'operador_evidencia_subida',
        'Gastos y Liquidaciones',
        'Relacionar evidencia del operador con la liquidacion del viaje.',
        objeto=objeto or liquidacion,
        mensaje=mensaje,
        usuario=usuario,
        datos={'programacion_id': programacion.pk, 'liquidacion_id': liquidacion.pk, 'origen': origen},
    )
    return liquidacion


def flujo_liquidacion_cerrada_nomina(liquidacion, usuario=None):
    programacion = liquidacion.programacion_unidad
    if not programacion or not programacion.operador_id:
        return None
    fecha_base = (programacion.fecha_programacion or timezone.now()).date()
    inicio = fecha_base - timedelta(days=fecha_base.weekday())
    fin = inicio + timedelta(days=6)
    actualizar_nominas_semana(inicio, fin, usuario=usuario_flujo(usuario))
    mensaje = f'Liquidacion cerrada y Nomina semanal actualizada: {descripcion_programacion_flujo(programacion)}.'
    notificar_flujo('Nominas', 'Liquidacion alimenta Nomina', mensaje, usuario=usuario, horas=24)
    registrar_bitacora_flujo(
        'Liquidaciones cierre -> Nomina',
        'Gastos y Liquidaciones',
        'liquidacion_viaje_cerrada',
        'Nominas',
        'Actualizar Nomina cuando Liquidaciones cierra un viaje.',
        objeto=liquidacion,
        mensaje=mensaje,
        usuario=usuario,
        datos={'programacion_id': programacion.pk, 'semana_inicio': inicio.isoformat(), 'semana_fin': fin.isoformat()},
    )
    return inicio, fin


def datos_rendimiento(carga):
    rendimiento = rendimiento_para_carga(carga)
    ecm = rendimiento.registro_ecm
    programacion = carga.programacion_unidad
    datos = datos_historico(programacion) if programacion else {}
    return {
        'origen': 'diesel',
        'carga_id': carga.pk,
        'programacion_id': carga.programacion_unidad_id,
        'fecha': carga.fecha_hora,
        'unidad': str(carga.unidad) if carga.unidad else '',
        'operador': str(carga.operador) if carga.operador else '',
        'destino': str(carga.destino) if carga.destino else '',
        'tipo_viaje': datos.get('tipo_viaje', ''),
        'litros_cargados': carga.litros_cargados,
        'km_anterior': carga.km_anterior,
        'km_actual': carga.km_actual,
        'km_recorridos': carga.km_recorridos,
        'litros_foraneos': rendimiento.litros_foraneos,
        'ticket_foraneo': rendimiento.ticket_foraneo,
        'litros_totales_fisico': rendimiento.litros_totales_fisico,
        'km_recorridos_lectura': ecm.km_recorridos_lectura if ecm else '',
        'litros_consumidos_lectura': ecm.litros_consumidos_lectura if ecm else '',
        'kms_acumulados_odometro': ecm.kms_acumulados_odometro if ecm else '',
        'rendimiento_lectura': ecm.rendimiento_lectura if ecm else '',
        'kms_recorridos_fisico': rendimiento.kms_recorridos_fisico,
        'litros_consumidos_fisico': rendimiento.litros_consumidos_fisico,
        'rendimiento_fisico': rendimiento.rendimiento_fisico,
        'diferencia_kms_lectura_fisico': rendimiento.diferencia_kms_lectura_fisico,
        'diferencia_litros_lectura_fisico': rendimiento.diferencia_litros_lectura_fisico,
        'tolerancia_litros': rendimiento.tolerancia_litros,
        'tolerancia_porcentaje': rendimiento.tolerancia_porcentaje,
        'tolerancia_litros_total': rendimiento.tolerancia_litros_total,
        'litros_faltantes_cobrables': rendimiento.litros_faltantes_cobrables,
        'precio_combustible_litro': rendimiento.precio_combustible_litro,
        'descuento_nomina': rendimiento.descuento_nomina,
        'premio_nomina': rendimiento.premio_nomina,
        'max_rpm': ecm.max_rpm if ecm else '',
        'cantidad_frenadas': ecm.cantidad_frenadas if ecm else '',
        'velocidad_maxima': ecm.velocidad_maxima if ecm else '',
        'frenadas_panico': ecm.frenadas_panico if ecm else '',
        'tiempo_exceso_velocidad': formato_duracion(ecm.tiempo_exceso_velocidad) if ecm else '',
        'porcentaje_tiempo_exceso_velocidad': ecm.porcentaje_tiempo_exceso_velocidad if ecm else '',
        'rendimiento': rendimiento,
        'ecm': ecm,
    }


def datos_rendimiento_programacion(programacion):
    datos = datos_historico(programacion)
    ecm = RegistroECM.objects.filter(programacion_unidad=programacion).order_by('-fecha', '-fecha_creacion').first()
    return {
        'origen': 'programacion',
        'carga_id': None,
        'programacion_id': programacion.pk,
        'fecha': programacion.fecha_programacion,
        'unidad': str(programacion.unidad) if programacion.unidad else '',
        'operador': str(programacion.operador) if programacion.operador else '',
        'destino': datos.get('destino', ''),
        'tipo_viaje': programacion.tipo_viaje,
        'litros_cargados': '',
        'km_anterior': programacion.unidad.kilometraje_actual if programacion.unidad else '',
        'km_actual': '',
        'km_recorridos': '',
        'litros_foraneos': '',
        'ticket_foraneo': '',
        'litros_totales_fisico': '',
        'km_recorridos_lectura': ecm.km_recorridos_lectura if ecm else '',
        'litros_consumidos_lectura': ecm.litros_consumidos_lectura if ecm else '',
        'kms_acumulados_odometro': ecm.kms_acumulados_odometro if ecm else '',
        'rendimiento_lectura': ecm.rendimiento_lectura if ecm else '',
        'kms_recorridos_fisico': '',
        'litros_consumidos_fisico': '',
        'rendimiento_fisico': '',
        'diferencia_kms_lectura_fisico': '',
        'diferencia_litros_lectura_fisico': '',
        'tolerancia_litros': '',
        'tolerancia_porcentaje': '',
        'tolerancia_litros_total': '',
        'litros_faltantes_cobrables': '',
        'precio_combustible_litro': '',
        'descuento_nomina': '',
        'premio_nomina': '',
        'max_rpm': ecm.max_rpm if ecm else '',
        'cantidad_frenadas': ecm.cantidad_frenadas if ecm else '',
        'velocidad_maxima': ecm.velocidad_maxima if ecm else '',
        'frenadas_panico': ecm.frenadas_panico if ecm else '',
        'tiempo_exceso_velocidad': formato_duracion(ecm.tiempo_exceso_velocidad) if ecm else '',
        'porcentaje_tiempo_exceso_velocidad': ecm.porcentaje_tiempo_exceso_velocidad if ecm else '',
        'rendimiento': None,
        'ecm': ecm,
    }


@login_required(login_url='login')
def ecm_lista(request):
    require_groups(request.user, ['ECM', 'Rendimiento', 'Consulta / Dirección'])
    registros = RegistroECM.objects.select_related('programacion_unidad', 'unidad', 'operador', 'destino').order_by('-fecha', '-fecha_creacion')
    programaciones_con_ecm = RegistroECM.objects.exclude(programacion_unidad__isnull=True).values_list('programacion_unidad_id', flat=True)
    viajes_programados = query_programaciones_completas().filter(
        estado__in=ProgramacionUnidad.estados_activos(),
        unidad__isnull=False,
    ).exclude(pk__in=programaciones_con_ecm).order_by('-fecha_programacion')
    return render(request, 'core/ecm/lista.html', {
        'registros': registros,
        'viajes_programados': viajes_programados,
        'puede_editar': user_in_any_group(request.user, ['ECM', 'Rendimiento']),
    })


@login_required(login_url='login')
def ecm_nuevo(request):
    require_groups(request.user, ['ECM', 'Rendimiento'])
    initial = {}
    programacion = None
    programacion_id = request.GET.get('programacion')
    if programacion_id:
        programacion = get_object_or_404(query_programaciones_completas(), pk=programacion_id)
        programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
        venta = programacion_remolque.venta if programacion_remolque else None
        initial = {
            'programacion_unidad': programacion,
            'unidad': programacion.unidad,
            'operador': programacion.operador,
            'destino': venta.destino if venta and venta.destino else None,
            'fecha': timezone.localdate(),
        }
    form = RegistroECMForm(request.POST or None, initial=initial, bloquear_viaje=bool(programacion))
    if request.method == 'POST' and form.is_valid():
        registro = form.save(commit=False)
        registro.usuario_registro = request.user
        registro.save()
        sincronizar_rendimientos_por_ecm(registro)
        messages.success(request, 'Registro ECM guardado correctamente.')
        return redirect('ecm_lista')
    return render(request, 'core/ecm/form.html', {'form': form, 'titulo': 'Nuevo registro ECM', 'programacion': programacion})


@login_required(login_url='login')
def ecm_editar(request, pk):
    require_groups(request.user, ['ECM', 'Rendimiento'])
    registro = get_object_or_404(RegistroECM, pk=pk)
    form = RegistroECMForm(request.POST or None, instance=registro, bloquear_viaje=bool(registro.programacion_unidad_id))
    if request.method == 'POST' and form.is_valid():
        registro = form.save(commit=False)
        if not registro.usuario_registro_id:
            registro.usuario_registro = request.user
        registro.save()
        sincronizar_rendimientos_por_ecm(registro)
        messages.success(request, 'Registro ECM actualizado correctamente.')
        return redirect('ecm_lista')
    return render(request, 'core/ecm/form.html', {'form': form, 'titulo': 'Editar registro ECM'})


@login_required(login_url='login')
def ecm_exportar(request):
    require_groups(request.user, ['ECM', 'Rendimiento', 'Consulta / Dirección'])
    registros = RegistroECM.objects.select_related('programacion_unidad', 'unidad', 'operador', 'destino')
    return excel_response('ecm.xlsx', ECM_COLUMNS, [datos_ecm(registro) for registro in registros])


@login_required(login_url='login')
def ecm_importar(request):
    require_groups(request.user, ['ECM', 'Rendimiento'])
    if request.method == 'POST' and request.FILES.get('archivo'):
        creados, actualizados, errores = 0, 0, []
        for index, row in enumerate(read_excel_rows(request.FILES['archivo']), start=2):
            programacion = ProgramacionUnidad.objects.filter(pk=row.get('programacion unidad id')).first() if row.get('programacion unidad id') else None
            unidad = Unidad.objects.filter(numero_economico=row.get('unidad')).first()
            operador = Operador.objects.filter(nombre=row.get('operador')).first() if row.get('operador') else None
            destino = Destino.objects.filter(destino=row.get('destino')).first() if row.get('destino') else None
            instance = RegistroECM.objects.filter(pk=row.get('id')).first() if row.get('id') else None
            form = RegistroECMForm({
                'fecha': row.get('fecha'),
                'programacion_unidad': programacion.pk if programacion else '',
                'unidad': unidad.pk if unidad else '',
                'operador': operador.pk if operador else '',
                'destino': destino.pk if destino else '',
                'km_recorridos_lectura': row.get('kms. recorridos lectura') or '',
                'litros_consumidos_lectura': row.get('litros consumidos lectura') or '',
                'kms_acumulados_odometro': row.get('kms acum. odometro') or '',
                'max_rpm': row.get('max rpm') or '',
                'cantidad_frenadas': row.get('cantidad de frenadas') or '',
                'velocidad_maxima': row.get('velocidad maxima') or '',
                'frenadas_panico': row.get('frenadas de panico') or '',
                'tiempo_exceso_velocidad': row.get('tiempo de exceso de velocidad') or '',
                'porcentaje_tiempo_exceso_velocidad': row.get('% tiempo exc. vel.') or '',
                'observaciones': row.get('observaciones') or '',
            }, instance=instance)
            if form.is_valid():
                registro = form.save(commit=False)
                if not registro.usuario_registro_id:
                    registro.usuario_registro = request.user
                registro.save()
                sincronizar_rendimientos_por_ecm(registro)
                if instance:
                    actualizados += 1
                else:
                    creados += 1
            else:
                errores.append(f'Fila {index}: {form.errors.as_text()}')
        for error in errores[:10]:
            messages.error(request, error)
        messages.success(request, f'Importacion ECM terminada. Creados: {creados}. Actualizados: {actualizados}.')
        return redirect('ecm_lista')
    return render(request, 'core/ecm/importar.html')


@login_required(login_url='login')
def rendimiento_lista(request):
    require_groups(request.user, ['Rendimiento', 'Consulta / Dirección'])
    cargas = list(CargaDiesel.objects.select_related(
        'unidad',
        'operador',
        'destino',
        'programacion_unidad',
        'programacion_unidad__programacion_remolque',
        'programacion_unidad__programacion_remolque__venta',
        'programacion_unidad__programacion_remolque__venta__destino',
    ).order_by('-fecha_hora'))
    filas = [datos_rendimiento(carga) for carga in cargas]
    programaciones_con_carga = [carga.programacion_unidad_id for carga in cargas if carga.programacion_unidad_id]
    programaciones_pendientes = query_programaciones_completas().filter(
        estado__in=ProgramacionUnidad.estados_activos(),
        unidad__isnull=False,
    ).exclude(pk__in=programaciones_con_carga).order_by('-fecha_programacion')
    filas = [datos_rendimiento_programacion(programacion) for programacion in programaciones_pendientes] + filas
    return render(request, 'core/rendimiento/lista.html', {
        'filas': filas,
        'puede_editar': user_in_group(request.user, 'Rendimiento'),
    })


@login_required(login_url='login')
def rendimiento_editar(request, pk):
    require_groups(request.user, ['Rendimiento'])
    carga = get_object_or_404(CargaDiesel.objects.select_related('unidad', 'operador', 'destino', 'programacion_unidad'), pk=pk)
    rendimiento = rendimiento_para_carga(carga)
    form = RendimientoDieselForm(request.POST or None, instance=rendimiento, carga_diesel=carga)
    if request.method == 'POST' and form.is_valid():
        rendimiento = form.save(commit=False)
        rendimiento.carga_diesel = carga
        sincronizar_rendimiento_desde_fuentes(rendimiento, carga, guardar=False)
        if not rendimiento.usuario_registro_id:
            rendimiento.usuario_registro = request.user
        rendimiento.save()
        flujo_rendimiento_bajo_mantenimiento(rendimiento, usuario=request.user)
        messages.success(request, 'Rendimiento actualizado correctamente.')
        return redirect('rendimiento_lista')
    historial = RendimientoDiesel.objects.select_related(
        'carga_diesel',
        'carga_diesel__unidad',
        'carga_diesel__operador',
        'carga_diesel__destino',
        'registro_ecm',
    ).filter(
        Q(carga_diesel__unidad=carga.unidad) | Q(carga_diesel__operador=carga.operador),
    ).exclude(pk=rendimiento.pk).order_by('-carga_diesel__fecha_hora')[:12]
    return render(request, 'core/rendimiento/form.html', {
        'form': form,
        'carga': carga,
        'rendimiento': rendimiento,
        'ecm': rendimiento.registro_ecm,
        'historial': historial,
        'titulo': 'Editar rendimiento',
    })


@login_required(login_url='login')
def rendimiento_exportar(request):
    require_groups(request.user, ['Rendimiento', 'Consulta / Dirección'])
    cargas = list(CargaDiesel.objects.select_related('unidad', 'operador', 'destino', 'programacion_unidad'))
    filas = [datos_rendimiento(carga) for carga in cargas]
    programaciones_con_carga = [carga.programacion_unidad_id for carga in cargas if carga.programacion_unidad_id]
    programaciones_pendientes = query_programaciones_completas().filter(
        estado__in=ProgramacionUnidad.estados_activos(),
        unidad__isnull=False,
    ).exclude(pk__in=programaciones_con_carga)
    filas = [datos_rendimiento_programacion(programacion) for programacion in programaciones_pendientes] + filas
    return excel_response('rendimiento.xlsx', RENDIMIENTO_COLUMNS, filas)


NOMINA_COLUMNS = [
    ('semana_inicio', 'Semana inicio'),
    ('semana_fin', 'Semana fin'),
    ('operador', 'Operador'),
    ('total_viajes', 'Viajes realizados'),
    ('total_asistencias', 'Asistencias'),
    ('total_faltas_revision', 'Dias por revisar'),
    ('motivo_revision', 'Motivo asistencia/falta'),
    ('total_costo_viajes', 'Costo viajes semana'),
    ('pago_dia', 'Pago del dia'),
    ('pago_viajes', 'Pago por viajes'),
    ('descuentos_rendimiento', 'Descuentos rendimiento'),
    ('premio_rendimiento', 'Premio buen rendimiento'),
    ('otros_descuentos', 'Otros descuentos'),
    ('bonos', 'Bonos'),
    ('total_nomina', 'Total nomina'),
    ('observaciones', 'Observaciones'),
]


def rango_semana(valor=None):
    hoy = timezone.localdate()
    if valor:
        try:
            hoy = timezone.datetime.strptime(valor, '%Y-%m-%d').date()
        except ValueError:
            pass
    inicio = hoy - timedelta(days=hoy.weekday())
    fin = inicio + timedelta(days=6)
    return inicio, fin


def programaciones_nomina(operador, inicio, fin):
    return query_programaciones_completas().filter(
        operador=operador,
        fecha_programacion__date__gte=inicio,
        fecha_programacion__date__lte=fin,
        aviso_operador__respuesta_operador=AvisoViajeOperador.RespuestaOperador.ACEPTADO,
    ).exclude(estado=ProgramacionUnidad.Estado.CANCELADO)


def costo_destino_programacion(programacion):
    programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
    venta = programacion_remolque.venta if programacion_remolque else None
    destino = venta.destino if venta else None
    return destino.costo_viaje if destino and destino.costo_viaje is not None else Decimal('0')


def dias_revision_operador(operador):
    tiene_activo = ProgramacionUnidad.objects.filter(
        operador=operador,
        estado__in=ProgramacionUnidad.estados_activos(),
    ).exists()
    if tiene_activo:
        return 0
    ultimo_cerrado = ProgramacionUnidad.objects.filter(
        operador=operador,
        estado=ProgramacionUnidad.Estado.CERRADO,
    ).order_by('-fecha_programacion').first()
    if not ultimo_cerrado:
        return 0
    if ultimo_cerrado.fecha_programacion < timezone.now() - timedelta(hours=24):
        return 1
    return 0


def dias_asistencia_operador(operador, inicio, fin, programaciones):
    dias = {
        programacion.fecha_programacion.date()
        for programacion in programaciones
        if programacion.fecha_programacion
    }
    dias.update(
        RegistroAsistenciaOperador.objects.filter(
            operador=operador,
            fecha__gte=inicio,
            fecha__lte=fin,
            valida_nomina=True,
        ).values_list('fecha', flat=True)
    )
    return dias


def calcular_nomina_operador(operador, inicio, fin):
    programaciones = list(programaciones_nomina(operador, inicio, fin))
    viajes_realizados = [programacion for programacion in programaciones if programacion.estado == ProgramacionUnidad.Estado.CERRADO]
    dias_asistencia = dias_asistencia_operador(operador, inicio, fin, programaciones)
    total_costo = sum((costo_destino_programacion(programacion) for programacion in viajes_realizados), Decimal('0'))
    rendimientos = RendimientoDiesel.objects.filter(
        carga_diesel__programacion_unidad__in=viajes_realizados,
    )
    descuentos_rendimiento = sum(
        (getattr(rendimiento, 'descuento_nomina', Decimal('0')) or Decimal('0') for rendimiento in rendimientos),
        Decimal('0'),
    )
    premio_rendimiento = sum(
        (getattr(rendimiento, 'premio_nomina', Decimal('0')) or Decimal('0') for rendimiento in rendimientos),
        Decimal('0'),
    )
    return {
        'total_viajes': len(viajes_realizados),
        'total_asistencias': len(dias_asistencia),
        'total_faltas_revision': 0,
        'total_costo_viajes': total_costo,
        'pago_dia': operador.pago_dia_nomina or Decimal('0'),
        'pago_viajes': total_costo,
        'descuentos_rendimiento': descuentos_rendimiento,
        'premio_rendimiento': premio_rendimiento,
        'programaciones': programaciones,
        'viajes_realizados': viajes_realizados,
        'dias_asistencia': dias_asistencia,
    }


def actualizar_nominas_semana(inicio, fin, usuario=None):
    for operador in Operador.objects.order_by('nombre'):
        calculo = calcular_nomina_operador(operador, inicio, fin)
        datos_calculo = {
            clave: valor
            for clave, valor in calculo.items()
            if clave not in ('programaciones', 'viajes_realizados', 'dias_asistencia')
        }
        nomina, creado = NominaOperador.objects.get_or_create(
            operador=operador,
            semana_inicio=inicio,
            defaults={
                'semana_fin': fin,
                **datos_calculo,
            },
        )
        nomina.semana_fin = fin
        nomina.total_viajes = calculo['total_viajes']
        nomina.total_asistencias = calculo['total_asistencias']
        nomina.total_faltas_revision = calculo['total_faltas_revision']
        nomina.total_costo_viajes = calculo['total_costo_viajes']
        nomina.pago_dia = calculo['pago_dia']
        nomina.pago_viajes = calculo['pago_viajes']
        nomina.descuentos_rendimiento = calculo['descuentos_rendimiento']
        nomina.premio_rendimiento = calculo['premio_rendimiento']
        for idx in range(1, 11):
            setattr(nomina, f'viaje_{idx}', '')
        for idx, programacion in enumerate(calculo['viajes_realizados'][:10], start=1):
            programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
            venta = programacion_remolque.venta if programacion_remolque else None
            if venta and venta.destino_id:
                setattr(nomina, f'viaje_{idx}', str(venta.destino_id))
        campos_asistencia = {
            0: 'asistencia_lunes',
            1: 'asistencia_martes_1',
            2: 'asistencia_miercoles_1',
            3: 'asistencia_jueves',
            4: 'asistencia_viernes',
            5: 'asistencia_sabado',
            6: 'asistencia_domingo',
        }
        for campo in campos_asistencia.values():
            setattr(nomina, campo, '')
        for dia_asistencia in calculo['dias_asistencia']:
            campo = campos_asistencia.get(dia_asistencia.weekday())
            if campo:
                setattr(nomina, campo, 'X')
        if usuario and not nomina.usuario_actualizo_id:
            nomina.usuario_actualizo = usuario
        nomina.save()


def datos_nomina(nomina):
    return {
        'semana_inicio': nomina.semana_inicio,
        'semana_fin': nomina.semana_fin,
        'operador': nomina.operador,
        'total_viajes': nomina.total_viajes,
        'total_asistencias': nomina.total_asistencias,
        'total_faltas_revision': nomina.total_faltas_revision,
        'motivo_revision': nomina.motivo_revision,
        'total_costo_viajes': nomina.total_costo_viajes,
        'pago_dia': nomina.pago_dia,
        'pago_viajes': nomina.pago_viajes,
        'descuentos_rendimiento': nomina.descuentos_rendimiento,
        'premio_rendimiento': nomina.premio_rendimiento,
        'otros_descuentos': nomina.otros_descuentos,
        'bonos': nomina.bonos,
        'total_nomina': nomina.total_nomina,
        'observaciones': nomina.observaciones,
    }


def valor_decimal_excel(valor):
    if valor in (None, ''):
        return Decimal('0')
    try:
        return Decimal(str(valor).replace(',', ''))
    except Exception:
        return Decimal('0')


def semana_desde_texto(texto, respaldo=None):
    match = re.search(r'SEMANA\s+(\d{1,2})\s+(\d{4})', str(texto or ''), re.IGNORECASE)
    if not match:
        return respaldo or rango_semana()[0]
    semana = int(match.group(1))
    anio = int(match.group(2))
    try:
        return date.fromisocalendar(anio, semana, 1)
    except ValueError:
        return respaldo or rango_semana()[0]


def configurar_hoja_nomina(ws):
    widths = {
        'A': 3, 'B': 8, 'C': 36, 'D': 7, 'E': 11, 'F': 7, 'G': 11,
        'H': 7, 'I': 11, 'J': 7, 'K': 11, 'L': 7, 'M': 11, 'N': 7,
        'O': 11, 'P': 7, 'Q': 11, 'R': 7, 'S': 11, 'T': 7, 'U': 11,
        'V': 7, 'W': 11, 'X': 12, 'Y': 11, 'Z': 11, 'AA': 11,
        'AB': 12, 'AC': 14, 'AD': 12, 'AE': 12, 'AF': 12,
        'AG': 5, 'AH': 5, 'AI': 5, 'AJ': 5, 'AK': 5, 'AL': 5,
        'AM': 5, 'AN': 7,
    }
    for col, width in widths.items():
        ws.column_dimensions[col].width = width


def crear_hoja_costos(workbook, nombre='Hoja1'):
    ws = workbook.create_sheet(nombre)
    ws.append([])
    ws.append([])
    ws.append(['COSTO DE VIAJES 2025'])
    ws.append(['NUM', 'CIUDAD', 'KILOMETROS/ VIAJE REDONDO', 'GRADIENTE ', 'COSTO DEL VIAJE GRADIENTE  Y KM.'])
    for destino in Destino.objects.order_by('destino'):
        ws.append([
            destino.pk,
            destino.destino,
            destino.kilometros,
            '',
            destino.costo_viaje or 0,
        ])
    for cell in ws[4]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill('solid', fgColor='FFC000')
        cell.alignment = Alignment(horizontal='center', wrap_text=True)
    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 36
    ws.column_dimensions['C'].width = 14
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 16
    return ws


def crear_hoja_catalogo_destinos(workbook, nombre):
    ws = workbook.create_sheet(nombre)
    ws.append(['CIUDAD', 'KILOMETROS/ VIAJE REDONDO', 'GRADIENTE ', 'COSTO DEL VIAJE GRADIENTE  Y KM.'])
    for destino in Destino.objects.order_by('destino'):
        ws.append([destino.destino, destino.kilometros, '', destino.costo_viaje or 0])
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill('solid', fgColor='FFC000')
        cell.alignment = Alignment(horizontal='center', wrap_text=True)
    ws.column_dimensions['A'].width = 36
    ws.column_dimensions['B'].width = 14
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 16
    return ws


def viajes_excel_desde_nomina(nomina):
    return [
        nomina.viaje_1, nomina.viaje_2, nomina.viaje_3, nomina.viaje_4, nomina.viaje_5,
        nomina.viaje_6, nomina.viaje_7, nomina.viaje_8, nomina.viaje_9, nomina.viaje_10,
    ]


def nominas_excel_response(nominas, inicio, fin):
    workbook = Workbook()
    workbook.remove(workbook.active)
    crear_hoja_costos(workbook, 'Hoja1')
    ws = workbook.create_sheet('Hoja2')
    configurar_hoja_nomina(ws)
    crear_hoja_catalogo_destinos(workbook, 'TRAILER 2026')
    crear_hoja_catalogo_destinos(workbook, 'TORTON 2026')

    header_row = 6
    data_start = 7
    ws.cell(header_row, 3, f'SEMANA {inicio.isocalendar().week:02d} {inicio.year}')
    ws.cell(header_row, 4, f'LUNES {inicio.strftime("%d-%m-%Y")}')
    headers = {
        25: 'CONO', 26: 'PREMIO', 27: 'ESTANCIA', 28: 'RECOLECCION',
        29: 'TOTAL DIAS TRABAJADOS', 30: 'TOTAL INGRESO', 31: 'Diesel - Casetas',
        32: 'Total ', 33: 'M', 34: 'M', 35: 'J', 36: 'V', 37: 'S',
        38: 'D', 39: 'L', 40: 'TOTAL',
    }
    for col, value in headers.items():
        ws.cell(header_row, col, value)
    ws.merge_cells(start_row=header_row, start_column=4, end_row=header_row, end_column=24)

    yellow = PatternFill('solid', fgColor='FFC000')
    blue = PatternFill('solid', fgColor='5B9BD5')
    green = PatternFill('solid', fgColor='C6E0B4')
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin'),
    )
    for cell in ws[header_row]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal='center', wrap_text=True)
        if cell.column >= 25:
            cell.fill = yellow

    for row_index, nomina in enumerate(nominas, start=data_start):
        ws.cell(row_index, 2, nomina.numero_empleado)
        ws.cell(row_index, 3, str(nomina.operador))
        viaje_cols = [4, 6, 8, 10, 12, 14, 16, 18, 20, 22]
        importe_cols = [5, 7, 9, 11, 13, 15, 17, 19, 21, 23]
        for viaje, col_codigo, col_importe in zip(viajes_excel_desde_nomina(nomina), viaje_cols, importe_cols):
            ws.cell(row_index, col_codigo, viaje or 0)
            ws.cell(row_index, col_importe, f'=IFERROR(VLOOKUP({ws.cell(row_index, col_codigo).coordinate},Hoja1!$A:$E,5,FALSE),0)')
        ws.cell(row_index, 24, f'=SUM(E{row_index},G{row_index},I{row_index},K{row_index},M{row_index},O{row_index},Q{row_index},S{row_index},U{row_index},W{row_index})')
        ws.cell(row_index, 25, nomina.cono)
        ws.cell(row_index, 26, nomina.premio or nomina.premio_rendimiento)
        ws.cell(row_index, 27, nomina.estancia)
        ws.cell(row_index, 28, nomina.recoleccion)
        ws.cell(row_index, 29, f'=COUNTIF(AG{row_index}:AM{row_index},"X")*412')
        ws.cell(row_index, 30, f'=X{row_index}+Y{row_index}+Z{row_index}+(AA{row_index}*167)+(AB{row_index}*167)+AC{row_index}')
        ws.cell(row_index, 31, nomina.diesel_casetas + nomina.descuentos_rendimiento + nomina.otros_descuentos)
        ws.cell(row_index, 32, f'=AD{row_index}-AE{row_index}')
        for value, col in zip([
            nomina.asistencia_martes_1,
            nomina.asistencia_miercoles_1,
            nomina.asistencia_jueves,
            nomina.asistencia_viernes,
            nomina.asistencia_sabado,
            nomina.asistencia_domingo,
            nomina.asistencia_lunes,
        ], range(33, 40)):
            ws.cell(row_index, col, value)
        ws.cell(row_index, 40, f'=COUNTIF(AG{row_index}:AM{row_index},"X")')
        for col in range(2, 41):
            cell = ws.cell(row_index, col)
            cell.border = border
            if col in viaje_cols:
                cell.font = Font(color='FFFF0000')
            if col in importe_cols + [24, 25, 26, 29, 30, 31, 32]:
                cell.number_format = '#,##0.00'
            if col >= 33:
                cell.alignment = Alignment(horizontal='center')

    for row in range(header_row, data_start + len(nominas)):
        for col in range(2, 41):
            ws.cell(row, col).border = border
    for col in range(25, 41):
        ws.cell(header_row, col).fill = yellow
    for col in [30, 32]:
        ws.cell(header_row, col).fill = green
    for col in range(33, 41):
        ws.cell(header_row, col).fill = blue

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="nomina_reparto_semana_{inicio.isocalendar().week:02d}_{inicio.year}.xlsx"'
    workbook.save(response)
    return response


@login_required(login_url='login')
def nominas_lista(request):
    require_groups(request.user, ['Nominas', 'Consulta / Dirección'])
    inicio, fin = rango_semana(request.GET.get('semana'))
    if user_in_any_group(request.user, ['Nominas']):
        actualizar_nominas_semana(inicio, fin, usuario=request.user)
    elif request.method == 'POST':
        require_groups(request.user, ['Nominas'])
        actualizar_nominas_semana(inicio, fin, usuario=request.user)
        messages.success(request, 'Nomina semanal actualizada con la informacion disponible.')
        return redirect(f'{reverse("nominas_lista")}?semana={inicio.isoformat()}')
    nominas = NominaOperador.objects.select_related('operador').filter(
        semana_inicio=inicio,
    ).order_by('operador__nombre')
    total_general = sum((nomina.total_nomina for nomina in nominas), Decimal('0'))
    return render(request, 'core/nominas/lista.html', {
        'nominas': nominas,
        'inicio': inicio,
        'fin': fin,
        'total_general': total_general,
        'puede_editar': user_in_any_group(request.user, ['Nominas']),
    })


@login_required(login_url='login')
def nominas_editar(request, pk):
    require_groups(request.user, ['Nominas'])
    nomina = get_object_or_404(NominaOperador.objects.select_related('operador'), pk=pk)
    form = NominaOperadorForm(request.POST or None, instance=nomina)
    if request.method == 'POST' and form.is_valid():
        nomina = form.save(commit=False)
        nomina.usuario_actualizo = request.user
        nomina.save()
        messages.success(request, 'Nomina actualizada correctamente.')
        return redirect(f'{reverse("nominas_lista")}?semana={nomina.semana_inicio.isoformat()}')
    return render(request, 'core/nominas/form.html', {'form': form, 'nomina': nomina})


@login_required(login_url='login')
def nominas_exportar(request):
    require_groups(request.user, ['Nominas', 'Consulta / Dirección'])
    inicio, fin = rango_semana(request.GET.get('semana'))
    nominas = NominaOperador.objects.select_related('operador').filter(semana_inicio=inicio)
    return nominas_excel_response(nominas, inicio, fin)


@login_required(login_url='login')
def nominas_importar(request):
    require_groups(request.user, ['Nominas'])
    if request.method == 'POST' and request.FILES.get('archivo'):
        workbook = load_workbook(request.FILES['archivo'], data_only=True)
        if 'Hoja2' not in workbook.sheetnames:
            messages.error(request, 'El archivo no tiene la hoja Hoja2 de nomina.')
            return redirect('nominas_importar')
        costos = {}
        if 'Hoja1' in workbook.sheetnames:
            hoja_costos = workbook['Hoja1']
            for row in hoja_costos.iter_rows(min_row=5, values_only=True):
                if row and row[0] not in (None, ''):
                    costos[str(row[0]).strip()] = valor_decimal_excel(row[4] if len(row) > 4 else 0)
        ws = workbook['Hoja2']
        semana_inicio_actual = rango_semana()[0]
        creados = 0
        actualizados = 0
        campos_viaje = ['viaje_1', 'viaje_2', 'viaje_3', 'viaje_4', 'viaje_5', 'viaje_6', 'viaje_7', 'viaje_8', 'viaje_9', 'viaje_10']
        columnas_viaje = [4, 6, 8, 10, 12, 14, 16, 18, 20, 22]
        campos_asistencia = [
            'asistencia_martes_1',
            'asistencia_miercoles_1',
            'asistencia_jueves',
            'asistencia_viernes',
            'asistencia_sabado',
            'asistencia_domingo',
            'asistencia_lunes',
        ]
        for row in range(1, ws.max_row + 1):
            texto_semana = ws.cell(row, 3).value
            if texto_semana and 'SEMANA' in str(texto_semana).upper():
                semana_inicio_actual = semana_desde_texto(texto_semana, respaldo=semana_inicio_actual)
                continue
            nombre = ws.cell(row, 3).value
            if not nombre or 'SEMANA' in str(nombre).upper():
                continue
            if not ws.cell(row, 2).value and not nombre:
                continue
            nombre_operador = str(nombre).strip()
            operador = Operador.objects.filter(nombre__iexact=nombre_operador).first()
            if not operador:
                operador = Operador.objects.create(nombre=nombre_operador)
            semana_fin = semana_inicio_actual + timedelta(days=6)
            nomina, creado = NominaOperador.objects.get_or_create(
                operador=operador,
                semana_inicio=semana_inicio_actual,
                defaults={'semana_fin': semana_fin},
            )
            nomina.semana_fin = semana_fin
            nomina.numero_empleado = str(ws.cell(row, 2).value or '').strip()
            total_viajes = 0
            total_costo = Decimal('0')
            for campo, col in zip(campos_viaje, columnas_viaje):
                codigo = ws.cell(row, col).value
                codigo_texto = str(codigo).strip() if codigo not in (None, '') else ''
                setattr(nomina, campo, codigo_texto if codigo_texto != '0' else '')
                if codigo_texto and codigo_texto != '0':
                    total_viajes += 1
                    total_costo += costos.get(codigo_texto, valor_decimal_excel(ws.cell(row, col + 1).value))
            nomina.total_viajes = total_viajes
            nomina.total_costo_viajes = total_costo
            nomina.pago_viajes = total_costo
            nomina.cono = valor_decimal_excel(ws.cell(row, 25).value)
            nomina.premio = valor_decimal_excel(ws.cell(row, 26).value)
            nomina.estancia = valor_decimal_excel(ws.cell(row, 27).value)
            nomina.recoleccion = valor_decimal_excel(ws.cell(row, 28).value)
            nomina.diesel_casetas = valor_decimal_excel(ws.cell(row, 31).value)
            nomina.pago_dia = Decimal('412')
            for campo, col in zip(campos_asistencia, range(33, 40)):
                setattr(nomina, campo, str(ws.cell(row, col).value or '').strip())
            nomina.total_asistencias = sum(1 for campo in campos_asistencia if getattr(nomina, campo).upper() == 'X')
            nomina.observaciones = nomina.observaciones or 'Importado desde formato NOMINA REPARTO.'
            nomina.usuario_actualizo = request.user
            nomina.save()
            if creado:
                creados += 1
            else:
                actualizados += 1
        messages.success(request, f'Importacion terminada. Creados: {creados}. Actualizados: {actualizados}.')
        return redirect('nominas_lista')
    return render(request, 'core/nominas/importar.html')


@login_required(login_url='login')
def incidentes_lista(request):
    require_groups(request.user, ['Estacion Diesel', 'Consulta / DirecciÃƒÂ³n'])
    incidentes = CargaDiesel.objects.filter(
        Q(tiene_golpes=True)
        | Q(golpes_unidad=True)
        | Q(golpes_remolque=True)
        | Q(golpes_dolly=True)
    ).select_related(
        'unidad',
        'operador',
        'destino',
        'documentos_remolque_1',
        'documentos_remolque_2',
        'documentos_dolly',
        'usuario_registro',
    )
    return render(request, 'core/incidentes/lista.html', {'incidentes': incidentes})


def categoria_destino_programacion_remolque(programacion_remolque):
    venta = programacion_remolque.venta if programacion_remolque else None
    destino = venta.destino if venta else None
    return destino.tipo_viaje if destino else ''


def conteo_semanal_operador(operador):
    hoy = timezone.localdate()
    inicio = hoy - timedelta(days=hoy.weekday())
    fin = inicio + timedelta(days=6)
    programaciones = query_programaciones_completas().filter(
        operador=operador,
        fecha_programacion__date__gte=inicio,
        fecha_programacion__date__lte=fin,
    ).exclude(estado=ProgramacionUnidad.Estado.CANCELADO)
    conteo = {'Chico': 0, 'Mediano': 0, 'Grande': 0}
    for programacion in programaciones:
        programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
        categoria = categoria_destino_programacion_remolque(programacion_remolque)
        if categoria in conteo:
            conteo[categoria] += 1
    return conteo


def operador_cumple_balance_semanal(operador, categoria):
    limites = {'Chico': 3, 'Mediano': 1, 'Grande': 1}
    if categoria not in limites:
        return True, 'Sin regla semanal para este destino'
    conteo = conteo_semanal_operador(operador)
    if conteo[categoria] >= limites[categoria]:
        return False, f'Ya tiene {conteo[categoria]} viaje(s) {categoria} esta semana'
    return True, f'Disponible para {categoria}: {conteo[categoria]} de {limites[categoria]}'


def unidades_compatibles_ia(tipo_viaje):
    filas = disponibilidad.filas_unidades()
    unidades = []
    for fila in filas:
        unidad = fila['recurso']
        if not fila['disponible']:
            continue
        if tipo_viaje == ProgramacionUnidad.TipoViaje.FULL and not unidad.permiso_full:
            continue
        if tipo_viaje == ProgramacionUnidad.TipoViaje.SENCILLO and not unidad.permiso_federal:
            continue
        if tipo_viaje == ProgramacionUnidad.TipoViaje.TORTON and unidad.tipo_unidad != Unidad.TipoUnidad.TORTON:
            continue
        unidades.append(unidad)
    return unidades[:8]


def operadores_compatibles_ia(tipo_viaje, categoria):
    filas = disponibilidad.filas_operadores()
    operadores = []
    for fila in filas:
        operador = fila['recurso']
        if not fila['disponible']:
            continue
        if operador.bloqueado or not operador.licencia_federal or not operador.medico_actualizado or not operador.licencia_estatal:
            continue
        if tipo_viaje == ProgramacionUnidad.TipoViaje.FULL and operador.tipo_licencia and 'federal' not in operador.tipo_licencia.lower():
            continue
        cumple_balance, motivo_balance = operador_cumple_balance_semanal(operador, categoria)
        if not cumple_balance:
            continue
        operadores.append({'operador': operador, 'motivo': motivo_balance})
    return operadores[:8]


def dollys_compatibles_ia(tipo_viaje):
    if tipo_viaje != ProgramacionUnidad.TipoViaje.FULL:
        return []
    return [fila['recurso'] for fila in disponibilidad.filas_dollys() if fila['disponible']][:8]


def tipo_viaje_sugerido_ia(programacion_remolque):
    if programacion_remolque.remolque_2:
        return ProgramacionUnidad.TipoViaje.FULL
    return ProgramacionUnidad.TipoViaje.SENCILLO


def venta_de_programacion_remolque(programacion_remolque):
    return programacion_remolque.venta if programacion_remolque else None


def ingreso_semanal_operador(operador):
    hoy = timezone.localdate()
    inicio = hoy - timedelta(days=hoy.weekday())
    fin = inicio + timedelta(days=6)
    return NominaOperador.objects.filter(
        operador=operador,
        semana_inicio=inicio,
        semana_fin=fin,
    ).first()


def rango_nomina_semanal():
    nominas = NominaOperador.objects.filter(
        semana_inicio=timezone.localdate() - timedelta(days=timezone.localdate().weekday())
    )
    valores = [nomina.total_nomina for nomina in nominas if nomina.total_nomina is not None]
    if not valores:
        return None
    return {
        'min': min(valores),
        'max': max(valores),
        'promedio': sum(valores, Decimal('0')) / Decimal(len(valores)),
    }


def mensaje_jefe_trafico_programacion(programacion_remolque=None, programacion=None):
    mensajes = []
    pr = programacion_remolque or (programacion.programacion_remolque if programacion else None) or (programacion.programacion_remolque_1 if programacion else None)
    venta = venta_de_programacion_remolque(pr)
    if pr:
        tipo_sugerido = tipo_viaje_sugerido_ia(pr)
        categoria = categoria_destino_programacion_remolque(pr)
        mensajes.append(f'Jefe de trafico: esta venta apunta a viaje {tipo_sugerido}. Destino categoria {categoria or "sin categoria"}.')
        if tipo_sugerido == ProgramacionUnidad.TipoViaje.FULL:
            mensajes.append('Para Full exige unidad con permiso Full, dos remolques y un dolly disponible.')
        elif tipo_sugerido == ProgramacionUnidad.TipoViaje.SENCILLO:
            mensajes.append('Para Sencillo exige unidad con permiso federal y un solo remolque, sin dolly.')
    if venta and venta.destino and not venta.destino.costo_viaje:
        mensajes.append('Destino sin costo de viaje: Nominas no podra calcular correctamente ese pago.')
    return mensajes


def resumen_venta_ia(programacion_remolque):
    venta = venta_de_programacion_remolque(programacion_remolque)
    if not venta:
        return 'Sin venta relacionada'
    partes = [
        f'Cliente {venta.cliente or "sin cliente"}',
        f'Destino {venta.destino or "sin destino"}',
        f'Cajas {venta.numero_cajas or 0}',
    ]
    if venta.tipo_producto:
        partes.append(f'Producto {venta.tipo_producto}')
    if venta.prioridad:
        partes.append(f'Prioridad {venta.prioridad}')
    return ' | '.join(partes)


def motivos_unidad_ia(unidad, tipo_viaje):
    motivos = []
    estado = disponibilidad.obtener_estado_disponibilidad_unidad(unidad)
    motivos.append(estado.get('motivo') or 'Disponible para programacion')
    if tipo_viaje == ProgramacionUnidad.TipoViaje.FULL:
        motivos.append('Cumple permiso Full' if unidad.permiso_full else 'No cumple permiso Full')
    elif tipo_viaje == ProgramacionUnidad.TipoViaje.SENCILLO:
        motivos.append('Cumple permiso federal' if unidad.permiso_federal else 'No cumple permiso federal')
    elif tipo_viaje == ProgramacionUnidad.TipoViaje.TORTON:
        motivos.append('Es Torton' if unidad.tipo_unidad == Unidad.TipoUnidad.TORTON else 'No es Torton')
    alertas = PronosticoUnidad.objects.filter(unidad=unidad, activo=True, atendido=False)[:3]
    if alertas:
        motivos.append('Tiene alerta de pronostico activa: ' + ', '.join(alerta.tipo_alerta for alerta in alertas))
    return motivos


def motivos_operador_ia(operador, categoria):
    motivos = []
    estado = disponibilidad.obtener_estado_disponibilidad_operador(operador)
    motivos.append(estado.get('motivo') or 'Operador disponible')
    if operador.bloqueado:
        motivos.append('Esta bloqueado')
    else:
        motivos.append('No esta bloqueado')
    if operador.licencia_federal and operador.medico_actualizado and operador.licencia_estatal:
        motivos.append('Documentos base completos')
    else:
        motivos.append('Tiene documentos pendientes')
    cumple_balance, motivo_balance = operador_cumple_balance_semanal(operador, categoria)
    motivos.append(motivo_balance)
    nomina = ingreso_semanal_operador(operador)
    motivos.append(f'Nomina semanal actual: {nomina.total_nomina if nomina else Decimal("0")}')
    return motivos


def pasos_jefe_trafico_ia(programacion_remolque, recomendacion):
    venta = venta_de_programacion_remolque(programacion_remolque)
    destino = venta.destino if venta else None
    tipo_viaje = recomendacion['tipo_viaje']
    categoria = recomendacion['categoria'] or 'sin categoria'
    unidad = recomendacion['unidades'][0] if recomendacion['unidades'] else None
    operador_item = recomendacion['operadores'][0] if recomendacion['operadores'] else None
    operador = operador_item['operador'] if operador_item else None
    dolly = recomendacion['dollys'][0] if recomendacion['dollys'] else None
    pasos = [
        {
            'titulo': '1. Venta y prioridad',
            'estado': 'Base',
            'detalle': resumen_venta_ia(programacion_remolque),
        },
        {
            'titulo': '2. Remolques ya asignados',
            'estado': 'Almacen',
            'detalle': (
                f'Remolque 1: {programacion_remolque.remolque_1 or programacion_remolque.remolque or "sin remolque"} | '
                f'Remolque 2: {programacion_remolque.remolque_2 or "no aplica"}. '
                f'Con esto sugiero viaje {tipo_viaje}.'
            ),
        },
        {
            'titulo': '3. Tipo de viaje',
            'estado': 'Regla',
            'detalle': (
                'Full requiere 2 remolques, dolly y unidad con permiso Full. '
                'Sencillo requiere 1 remolque, sin dolly y unidad con permiso federal. '
                f'Para esta venta queda {tipo_viaje}.'
            ),
        },
    ]
    if destino:
        pasos.append({
            'titulo': '4. Destino y nomina',
            'estado': 'Pago',
            'detalle': (
                f'Categoria {categoria}. Costo del viaje: {destino.costo_viaje or Decimal("0")}. '
                'Este costo alimenta Nominas automaticamente desde Historico/Programacion.'
            ),
        })
    if unidad:
        pasos.append({
            'titulo': '5. Unidad sugerida',
            'estado': 'Disponible',
            'detalle': f'{unidad}. ' + ' | '.join(motivos_unidad_ia(unidad, tipo_viaje)),
        })
    else:
        pasos.append({
            'titulo': '5. Unidad sugerida',
            'estado': 'Alerta',
            'detalle': 'No encontre unidad compatible disponible. Revisa documentos, permisos, disponibilidad, vigilancia, pronosticos o viajes activos.',
        })
    if tipo_viaje == ProgramacionUnidad.TipoViaje.FULL:
        pasos.append({
            'titulo': '6. Dolly',
            'estado': 'Disponible' if dolly else 'Alerta',
            'detalle': f'Dolly sugerido: {dolly}' if dolly else 'No hay dolly disponible para armar Full.',
        })
    else:
        pasos.append({
            'titulo': '6. Dolly',
            'estado': 'No aplica',
            'detalle': 'No se debe asignar dolly para viaje Sencillo o Torton.',
        })
    if operador:
        pasos.append({
            'titulo': '7. Operador sugerido',
            'estado': 'Disponible',
            'detalle': f'{operador}. ' + ' | '.join(motivos_operador_ia(operador, categoria)),
        })
    else:
        pasos.append({
            'titulo': '7. Operador sugerido',
            'estado': 'Alerta',
            'detalle': 'No encontre operador compatible disponible. Revisa bloqueo, documentos, liquidaciones, descanso, aceptacion de viajes y balance semanal.',
        })
    pasos.append({
        'titulo': '8. Decision del jefe de trafico IA',
        'estado': 'Sugerencia' if unidad and operador and (tipo_viaje != ProgramacionUnidad.TipoViaje.FULL or dolly) else 'Revisar',
        'detalle': (
            f'Programa {tipo_viaje} con unidad {unidad or "por definir"}, '
            f'operador {operador or "por definir"}'
            f'{", dolly " + str(dolly) if dolly else ""}. '
            'La recomendacion no guarda cambios; solo te guia antes de programar.'
        ),
    })
    return pasos


def recomendacion_ia_para_programacion_remolque(programacion_remolque):
    tipo_viaje = tipo_viaje_sugerido_ia(programacion_remolque)
    categoria = categoria_destino_programacion_remolque(programacion_remolque)
    operadores = operadores_compatibles_ia(tipo_viaje, categoria)
    rango_nomina = rango_nomina_semanal()
    for item in operadores:
        nomina = ingreso_semanal_operador(item['operador'])
        item['nomina'] = nomina.total_nomina if nomina else Decimal('0')
        if rango_nomina:
            if item['nomina'] > rango_nomina['promedio']:
                item['motivo_nomina'] = 'Ya va arriba del promedio semanal; revisa si conviene balancear con otro operador.'
            else:
                item['motivo_nomina'] = 'Buena opcion para balancear sueldo semanal.'
        else:
            item['motivo_nomina'] = 'Sin referencia de nomina semanal todavia.'
    unidades = unidades_compatibles_ia(tipo_viaje)
    dollys = dollys_compatibles_ia(tipo_viaje)
    alertas = []
    if not unidades:
        alertas.append('No hay unidades compatibles disponibles')
    if not operadores:
        alertas.append('No hay operadores compatibles disponibles')
    if tipo_viaje == ProgramacionUnidad.TipoViaje.FULL and not dollys:
        alertas.append('No hay dollys disponibles para viaje Full')
    recomendacion = {
        'programacion_remolque': programacion_remolque,
        'venta': programacion_remolque.venta,
        'mensajes': mensaje_jefe_trafico_programacion(programacion_remolque=programacion_remolque),
        'tipo_viaje': tipo_viaje,
        'categoria': categoria,
        'unidades': unidades,
        'operadores': operadores,
        'dollys': dollys,
        'alertas': alertas,
    }
    recomendacion['pasos'] = pasos_jefe_trafico_ia(programacion_remolque, recomendacion)
    return recomendacion


def recomendaciones_pendientes_programacion_unidades(pendientes):
    return {
        pendiente.pk: recomendacion_ia_para_programacion_remolque(pendiente)
        for pendiente in pendientes
    }


def recomendaciones_programacion_ia():
    pendientes = ProgramacionRemolque.objects.select_related(
        'venta',
        'venta__destino',
        'remolque',
        'remolque_1',
        'remolque_2',
    ).filter(
        programaciones_unidad_principales__isnull=True,
        programaciones_unidad_como_remolque_1__isnull=True,
        programaciones_unidad_como_remolque_2__isnull=True,
    ).order_by('venta__fecha', 'venta__prioridad')[:20]
    recomendaciones = []
    for programacion_remolque in pendientes:
        recomendaciones.append(recomendacion_ia_para_programacion_remolque(programacion_remolque))
    return recomendaciones


def primera_recomendacion_viable_ia(recomendacion):
    unidad = recomendacion['unidades'][0] if recomendacion['unidades'] else None
    operador_item = recomendacion['operadores'][0] if recomendacion['operadores'] else None
    operador = operador_item['operador'] if operador_item else None
    dolly = None
    if recomendacion['tipo_viaje'] == ProgramacionUnidad.TipoViaje.FULL:
        dolly = recomendacion['dollys'][0] if recomendacion['dollys'] else None
    return unidad, operador, dolly


def crear_programacion_desde_recomendacion_ia(programacion_remolque, recomendacion):
    unidad, operador, dolly = primera_recomendacion_viable_ia(recomendacion)
    if not unidad:
        raise ValidationError('La IA no encontro unidad compatible disponible.')
    if not operador:
        raise ValidationError('La IA no encontro operador compatible disponible.')
    if recomendacion['tipo_viaje'] == ProgramacionUnidad.TipoViaje.FULL and not dolly:
        raise ValidationError('La IA sugirio Full, pero no hay dolly disponible.')

    programacion = ProgramacionUnidad(
        programacion_remolque=programacion_remolque,
        programacion_remolque_1=programacion_remolque,
        unidad=unidad,
        operador=operador,
        dolly=dolly,
        tipo_viaje=recomendacion['tipo_viaje'],
        estado=ProgramacionUnidad.Estado.PROGRAMADO,
        observaciones_programacion=(
            'Programacion creada desde sugerencia IA Jefe de trafico. '
            + ' | '.join(recomendacion.get('mensajes', []))
        )[:2000],
    )
    programacion.save()
    return programacion


def alertas_ia_calculadas():
    alertas = []
    for operador in Operador.objects.filter(bloqueado=True):
        alertas.append({
            'modulo': 'Operadores',
            'responsable': 'Programación',
            'prioridad': 'Alta',
            'mensaje': f'Operador bloqueado: {operador.nombre}. No debe asignarse a viaje.',
        })
    for operador in Operador.objects.filter(Q(licencia_federal=False) | Q(medico_actualizado=False) | Q(licencia_estatal=False)):
        alertas.append({
            'modulo': 'Operadores',
            'responsable': 'Programación',
            'prioridad': 'Alta',
            'mensaje': f'Operador con documentos incompletos: {operador.nombre}.',
        })
    for unidad in Unidad.objects.filter(Q(placa='') | Q(permiso_federal=False)):
        alertas.append({
            'modulo': 'Unidades',
            'responsable': 'Programación',
            'prioridad': 'Media',
            'mensaje': f'Unidad con datos/documentos por revisar: {unidad}.',
        })
    for recomendacion in recomendaciones_programacion_ia():
        for mensaje in recomendacion['alertas']:
            alertas.append({
                'modulo': 'Programación Unidades y Operadores',
                'responsable': 'Programación',
                'prioridad': 'Alta',
                'mensaje': f'{mensaje} para venta {recomendacion["venta"]}.',
            })
    return alertas[:50]


def guardar_alertas_ia(alertas, usuario):
    creadas = 0
    for alerta in alertas:
        existe = AlertaIA.objects.filter(
            modulo=alerta['modulo'],
            mensaje=alerta['mensaje'],
            atendida=False,
        ).exists()
        if not existe:
            AlertaIA.objects.create(
                modulo=alerta['modulo'],
                responsable=alerta['responsable'],
                prioridad=alerta['prioridad'],
                mensaje=alerta['mensaje'],
                usuario_creo=usuario,
            )
            creadas += 1
    return creadas


def resultados_busqueda_ia(consulta):
    if not consulta:
        return []
    return [
        {'modulo': 'Ventas', 'resultados': Venta.objects.filter(Q(cliente__icontains=consulta) | Q(descripcion_producto__icontains=consulta))[:10]},
        {'modulo': 'Operadores', 'resultados': Operador.objects.filter(nombre__icontains=consulta)[:10]},
        {'modulo': 'Unidades', 'resultados': Unidad.objects.filter(Q(numero_economico__icontains=consulta) | Q(placa__icontains=consulta))[:10]},
        {'modulo': 'Remolques', 'resultados': Remolque.objects.filter(Q(numero_economico__icontains=consulta) | Q(placa__icontains=consulta))[:10]},
        {'modulo': 'Destinos', 'resultados': Destino.objects.filter(destino__icontains=consulta)[:10]},
    ]


@login_required(login_url='login')
def inteligencia_artificial_lista(request):
    require_groups(request.user, ['Inteligencia Artificial', 'Programación', 'Consulta / Dirección'])
    recomendaciones = recomendaciones_programacion_ia()
    alertas_calculadas = alertas_ia_calculadas()
    if request.method == 'POST':
        require_groups(request.user, ['Inteligencia Artificial', 'Programación'])
        creadas = guardar_alertas_ia(alertas_calculadas, request.user)
        messages.success(request, f'Alertas generadas: {creadas}.')
        return redirect('inteligencia_artificial_lista')
    consulta = request.GET.get('q', '').strip()
    resumen = {
        'ventas_pendientes': len(recomendaciones),
        'alertas_calculadas': len(alertas_calculadas),
        'alertas_activas': AlertaIA.objects.filter(atendida=False).count(),
        'viajes_activos': ProgramacionUnidad.objects.filter(estado__in=ProgramacionUnidad.estados_activos()).count(),
    }
    return render(request, 'core/inteligencia_artificial/lista.html', {
        'recomendaciones': recomendaciones,
        'alertas_calculadas': alertas_calculadas,
        'alertas_guardadas': AlertaIA.objects.filter(atendida=False)[:20],
        'resultados_busqueda': resultados_busqueda_ia(consulta),
        'consulta': consulta,
        'resumen': resumen,
    })


@login_required(login_url='login')
def vigilancia_lista(request):
    require_groups(request.user, ['Vigilancia', 'Consulta / Dirección'])
    programaciones = adjuntar_registro_vigilancia(query_programaciones_completas())
    recolectas = []
    if modulo_empresa_activo(ConfiguracionModuloEmpresa.Modulo.RECOLECTA):
        recolectas = ProgramacionRecolecta.objects.select_related('remolque', 'unidad', 'dolly', 'operador').order_by('-fecha_programacion')
    for recolecta in recolectas:
        recolecta.registro_vigilancia_seguro = getattr(recolecta, 'registro_vigilancia', None)
    huamantlas = []
    if modulo_empresa_activo(ConfiguracionModuloEmpresa.Modulo.HUAMANTLA):
        huamantlas = ProgramacionHuamantla.objects.select_related('destino', 'remolque_1', 'remolque_2', 'unidad', 'dolly', 'operador').order_by('-fecha_programacion')
    for huamantla in huamantlas:
        huamantla.registro_vigilancia_seguro = getattr(huamantla, 'registro_vigilancia', None)
    return render(request, 'core/vigilancia/lista.html', {
        'programaciones': programaciones,
        'recolectas': recolectas,
        'huamantlas': huamantlas,
    })


@login_required(login_url='login')
def vigilancia_detalle(request, pk):
    require_groups(request.user, ['Vigilancia', 'Consulta / Dirección'])
    programacion = get_object_or_404(query_programaciones_completas(), pk=pk)
    programacion.registro_vigilancia_seguro = registro_vigilancia(programacion)
    autorizado_salida, motivo_bloqueo = aviso_autorizado_para_salida(programacion)
    estado_documental = estado_documental_programacion(programacion)
    if autorizado_salida and not estado_documental['autorizado']:
        autorizado_salida = False
        pendientes_bloqueantes = estado_documental.get('bloqueantes') or estado_documental['faltantes']
        motivo_bloqueo = 'No se puede dar salida. Falta documentacion fiscal: ' + '; '.join(pendientes_bloqueantes)
    return render(request, 'core/vigilancia/detalle.html', {
        'programacion': programacion,
        'registro': programacion.registro_vigilancia_seguro,
        'puede_confirmar': user_in_group(request.user, 'Vigilancia'),
        'autorizado_salida': autorizado_salida,
        'motivo_bloqueo_salida': motivo_bloqueo,
        'estado_documental': estado_documental,
    })


def aviso_recolecta_autorizado_para_salida(programacion):
    try:
        aviso = programacion.aviso_operador
    except AvisoViajeOperador.DoesNotExist:
        return False, 'No se genero aviso al operador de recolecta.'
    if aviso.autorizado_para_salida():
        return True, ''
    if aviso.respuesta_operador == AvisoViajeOperador.RespuestaOperador.RECHAZADO:
        return False, 'El operador rechazo la recolecta. No se puede dar salida.'
    return False, 'El operador aun no confirma la recolecta con codigo de verificacion.'


def aviso_huamantla_autorizado_para_salida(programacion):
    try:
        aviso = programacion.aviso_operador
    except AvisoViajeOperador.DoesNotExist:
        return False, 'No se genero aviso al operador de Huamantla.'
    if aviso.autorizado_para_salida():
        return True, ''
    if aviso.respuesta_operador == AvisoViajeOperador.RespuestaOperador.RECHAZADO:
        return False, 'El operador rechazo la programacion Huamantla. No se puede dar salida.'
    return False, 'El operador aun no confirma Huamantla con codigo de verificacion.'


@login_required(login_url='login')
def vigilancia_recolecta_detalle(request, pk):
    require_groups(request.user, ['Vigilancia', 'Consulta / DirecciÃ³n'])
    programacion = get_object_or_404(
        ProgramacionRecolecta.objects.select_related('remolque', 'unidad', 'dolly', 'operador'),
        pk=pk,
    )
    registro, _creado = RegistroVigilancia.objects.get_or_create(programacion_recolecta=programacion)
    autorizado_salida, motivo_bloqueo = aviso_recolecta_autorizado_para_salida(programacion)
    return render(request, 'core/vigilancia/recolecta_detalle.html', {
        'programacion': programacion,
        'registro': registro,
        'puede_confirmar': user_in_group(request.user, 'Vigilancia'),
        'autorizado_salida': autorizado_salida,
        'motivo_bloqueo_salida': motivo_bloqueo,
    })


@login_required(login_url='login')
def vigilancia_recolecta_salida(request, pk):
    require_groups(request.user, ['Vigilancia'])
    programacion = get_object_or_404(ProgramacionRecolecta, pk=pk)
    autorizado, motivo_bloqueo = aviso_recolecta_autorizado_para_salida(programacion)
    if not autorizado:
        messages.error(request, motivo_bloqueo)
        return redirect('vigilancia_recolecta_detalle', pk=programacion.pk)
    registro, _creado = RegistroVigilancia.objects.get_or_create(programacion_recolecta=programacion)
    form = RegistroVigilanciaSalidaForm(request.POST or None, instance=registro, programacion=programacion)
    if request.method == 'POST' and form.is_valid():
        registro = form.save(commit=False)
        registro.programacion_recolecta = programacion
        registro.salida_confirmada = True
        registro.fecha_salida = registro.fecha_salida or timezone.now()
        registro.save()
        programacion.estado_operativo = ProgramacionRecolecta.EstadoOperativo.EN_PROCESO
        programacion.save()
        messages.success(request, 'Salida de recolecta confirmada correctamente.')
        return redirect('vigilancia_recolecta_detalle', pk=programacion.pk)
    return render(request, 'core/vigilancia/recolecta_form.html', {
        'form': form,
        'programacion': programacion,
        'registro': registro,
        'titulo': 'Confirmar salida de recolecta',
    })


@login_required(login_url='login')
def vigilancia_recolecta_regreso(request, pk):
    require_groups(request.user, ['Vigilancia'])
    programacion = get_object_or_404(ProgramacionRecolecta, pk=pk)
    registro, _creado = RegistroVigilancia.objects.get_or_create(programacion_recolecta=programacion)
    form = RegistroVigilanciaRegresoForm(request.POST or None, instance=registro, programacion=programacion)
    if request.method == 'POST' and form.is_valid():
        registro = form.save(commit=False)
        registro.programacion_recolecta = programacion
        registro.regreso_confirmado = True
        registro.fecha_regreso = registro.fecha_regreso or timezone.now()
        registro.save()
        programacion.estado_operativo = ProgramacionRecolecta.EstadoOperativo.CERRADO
        programacion.save()
        messages.success(request, 'Regreso de recolecta confirmado correctamente.')
        return redirect('vigilancia_recolecta_detalle', pk=programacion.pk)
    return render(request, 'core/vigilancia/recolecta_form.html', {
        'form': form,
        'programacion': programacion,
        'registro': registro,
        'titulo': 'Confirmar regreso de recolecta',
    })


@login_required(login_url='login')
def vigilancia_huamantla_detalle(request, pk):
    require_groups(request.user, ['Vigilancia', 'Consulta / DirecciÃ³n'])
    programacion = get_object_or_404(
        ProgramacionHuamantla.objects.select_related('destino', 'unidad', 'remolque_1', 'remolque_2', 'dolly', 'operador'),
        pk=pk,
    )
    registro, _creado = RegistroVigilancia.objects.get_or_create(programacion_huamantla=programacion)
    autorizado_salida, motivo_bloqueo = aviso_huamantla_autorizado_para_salida(programacion)
    return render(request, 'core/vigilancia/huamantla_detalle.html', {
        'programacion': programacion,
        'registro': registro,
        'puede_confirmar': user_in_group(request.user, 'Vigilancia'),
        'autorizado_salida': autorizado_salida,
        'motivo_bloqueo_salida': motivo_bloqueo,
    })


@login_required(login_url='login')
def vigilancia_huamantla_salida(request, pk):
    require_groups(request.user, ['Vigilancia'])
    programacion = get_object_or_404(ProgramacionHuamantla, pk=pk)
    autorizado, motivo_bloqueo = aviso_huamantla_autorizado_para_salida(programacion)
    if not autorizado:
        messages.error(request, motivo_bloqueo)
        return redirect('vigilancia_huamantla_detalle', pk=programacion.pk)
    registro, _creado = RegistroVigilancia.objects.get_or_create(programacion_huamantla=programacion)
    form = RegistroVigilanciaSalidaForm(request.POST or None, instance=registro, programacion=programacion)
    if request.method == 'POST' and form.is_valid():
        registro = form.save(commit=False)
        registro.programacion_huamantla = programacion
        registro.salida_confirmada = True
        registro.fecha_salida = registro.fecha_salida or timezone.now()
        registro.save()
        programacion.estado_operativo = ProgramacionHuamantla.EstadoOperativo.EN_PROCESO
        programacion.save()
        messages.success(request, 'Salida Huamantla confirmada correctamente.')
        return redirect('vigilancia_huamantla_detalle', pk=programacion.pk)
    return render(request, 'core/vigilancia/recolecta_form.html', {
        'form': form,
        'programacion': programacion,
        'registro': registro,
        'titulo': 'Confirmar salida Huamantla',
    })


@login_required(login_url='login')
def vigilancia_huamantla_regreso(request, pk):
    require_groups(request.user, ['Vigilancia'])
    programacion = get_object_or_404(ProgramacionHuamantla, pk=pk)
    registro, _creado = RegistroVigilancia.objects.get_or_create(programacion_huamantla=programacion)
    form = RegistroVigilanciaRegresoForm(request.POST or None, instance=registro, programacion=programacion)
    if request.method == 'POST' and form.is_valid():
        registro = form.save(commit=False)
        registro.programacion_huamantla = programacion
        registro.regreso_confirmado = True
        registro.fecha_regreso = registro.fecha_regreso or timezone.now()
        registro.save()
        programacion.estado_operativo = ProgramacionHuamantla.EstadoOperativo.CERRADO
        programacion.save()
        messages.success(request, 'Regreso Huamantla confirmado correctamente.')
        return redirect('vigilancia_huamantla_detalle', pk=programacion.pk)
    return render(request, 'core/vigilancia/recolecta_form.html', {
        'form': form,
        'programacion': programacion,
        'registro': registro,
        'titulo': 'Confirmar regreso Huamantla',
    })


@login_required(login_url='login')
def vigilancia_salida(request, pk):
    require_groups(request.user, ['Vigilancia'])
    programacion = get_object_or_404(query_programaciones_completas(), pk=pk)
    autorizado, motivo_bloqueo = aviso_autorizado_para_salida(programacion)
    estado_documental = estado_documental_programacion(programacion)
    if autorizado and not estado_documental['autorizado']:
        autorizado = False
        motivo_bloqueo = 'No se puede dar salida. Falta documentacion fiscal: ' + '; '.join(estado_documental['faltantes'])
    if not autorizado:
        messages.error(request, motivo_bloqueo)
        return redirect('vigilancia_detalle', pk=programacion.pk)
    registro, _creado = RegistroVigilancia.objects.get_or_create(programacion_unidad=programacion)
    form = RegistroVigilanciaSalidaForm(request.POST or None, instance=registro, programacion=programacion)
    if request.method == 'POST' and form.is_valid():
        registro = form.save(commit=False)
        registro.programacion_unidad = programacion
        registro.salida_confirmada = True
        registro.fecha_salida = registro.fecha_salida or timezone.now()
        registro.save()
        programacion.estado = ProgramacionUnidad.Estado.EN_VIAJE
        programacion.save()
        flujo_vigilancia_salida(programacion, registro, usuario=request.user)
        messages.success(request, 'Salida confirmada correctamente.')
        return redirect('vigilancia_detalle', pk=programacion.pk)
    return render(request, 'core/vigilancia/form.html', {
        'form': form,
        'programacion': programacion,
        'registro': registro,
        'titulo': 'Confirmar salida',
    })


@login_required(login_url='login')
def vigilancia_regreso(request, pk):
    require_groups(request.user, ['Vigilancia'])
    programacion = get_object_or_404(query_programaciones_completas(), pk=pk)
    registro, _creado = RegistroVigilancia.objects.get_or_create(programacion_unidad=programacion)
    form = RegistroVigilanciaRegresoForm(request.POST or None, instance=registro, programacion=programacion)
    if request.method == 'POST' and form.is_valid():
        registro = form.save(commit=False)
        registro.programacion_unidad = programacion
        registro.regreso_confirmado = True
        registro.fecha_regreso = registro.fecha_regreso or timezone.now()
        registro.save()
        programacion.estado = ProgramacionUnidad.Estado.CERRADO
        programacion.save()
        marcar_no_regresados_como_ocupados(programacion, registro)
        messages.success(request, 'Regreso confirmado correctamente.')
        return redirect('vigilancia_detalle', pk=programacion.pk)
    return render(request, 'core/vigilancia/form.html', {
        'form': form,
        'programacion': programacion,
        'registro': registro,
        'titulo': 'Confirmar regreso',
    })


def marcar_no_regresados_como_ocupados(programacion, registro):
    programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
    recursos = [
        (programacion.unidad, registro.regreso_unidad),
        (programacion.dolly, registro.regreso_dolly),
        (programacion.operador, registro.regreso_operador),
    ]

    if programacion_remolque:
        remolque_1 = programacion_remolque.remolque_1 or programacion_remolque.remolque
        recursos.extend([
            (remolque_1, registro.regreso_remolque_1),
            (programacion_remolque.remolque_2, registro.regreso_remolque_2),
        ])

    for recurso, regreso in recursos:
        if recurso and not regreso and hasattr(recurso, 'disponible'):
            recurso.disponible = False
            recurso.save(update_fields=['disponible'])


@login_required(login_url='login')
def vigilancia_exportar(request):
    require_groups(request.user, ['Vigilancia', 'Consulta / Dirección'])
    return excel_response(
        'vigilancia.xlsx',
        VIGILANCIA_COLUMNS,
        [datos_vigilancia(programacion) for programacion in query_programaciones_completas()],
    )


@login_required(login_url='login')
def almacenes_inicio(request):
    areas = areas_visibles_para_usuario(request.user, readonly=True)
    if not areas:
        raise PermissionDenied('No tienes permiso para acceder a este módulo.')
    return render(request, 'core/almacenes/inicio.html', {'areas': areas})


@login_required(login_url='login')
def almacen_area_lista(request, area):
    area_config = AREAS_ALMACEN.get(area)
    if not area_config:
        raise PermissionDenied('Área no disponible.')
    require_area_access(request.user, area_config, readonly=True)
    movimientos = [
        movimiento
        for movimiento in movimientos_actuales_preparados()
        if movimiento.area == area_config['nombre']
    ]
    incidencias_huevo = []
    if area == 'almacen-huevo':
        incidencias_huevo = CargaDiesel.objects.filter(
            Q(trae_producto_devolucion=True) | Q(tablones_faltantes=True)
        ).select_related(
            'programacion_unidad',
            'programacion_unidad__unidad',
            'programacion_unidad__operador',
            'programacion_unidad__dolly',
            'programacion_unidad__programacion_remolque',
            'programacion_unidad__programacion_remolque__venta',
            'programacion_unidad__programacion_remolque__venta__destino',
            'programacion_unidad__programacion_remolque__remolque',
            'programacion_unidad__programacion_remolque__remolque_1',
            'programacion_unidad__programacion_remolque__remolque_2',
            'unidad',
            'operador',
            'destino',
        ).order_by('-fecha_hora')
    puede_editar = user_can_access_area(request.user, area_config, readonly=False)
    return render(request, 'core/almacenes/lista.html', {
        'area_slug': area,
        'area': area_config,
        'movimientos': movimientos,
        'incidencias_huevo': incidencias_huevo,
        'puede_editar': puede_editar,
    })


@login_required(login_url='login')
def almacen_area_nuevo(request, area):
    area_config = AREAS_ALMACEN.get(area)
    if not area_config:
        raise PermissionDenied('Área no disponible.')
    require_area_access(request.user, area_config)
    messages.info(request, 'Los remolques se asignan desde Programación Recolecta / Supervisor. Aquí solo puedes actualizar remolques ya asignados a tu área.')
    return redirect('almacen_area_lista', area=area)


@login_required(login_url='login')
def almacen_area_actualizar(request, area, pk):
    area_config = AREAS_ALMACEN.get(area)
    if not area_config:
        raise PermissionDenied('Área no disponible.')
    require_area_access(request.user, area_config)
    movimiento_base = get_object_or_404(
        MovimientoAlmacenRemolque.objects.select_related('remolque', 'supervisor_asigno'),
        pk=pk,
        area=area_config['nombre'],
    )
    movimiento_actual = movimiento_actual_de_remolque(movimiento_base.remolque)
    if not movimiento_actual or movimiento_actual.pk != movimiento_base.pk:
        messages.error(request, 'Este movimiento ya no es la asignación actual del remolque.')
        return redirect('almacen_area_lista', area=area)

    form = MovimientoAlmacenAreaForm(request.POST or None, area=area_config['nombre'], instance=movimiento_base)
    if request.method == 'POST' and form.is_valid():
        movimiento = form.save(commit=False)
        movimiento.pk = None
        movimiento.remolque = movimiento_base.remolque
        movimiento.area = area_config['nombre']
        movimiento.supervisor_asigno = movimiento_base.supervisor_asigno
        movimiento.fecha_asignacion = movimiento_base.fecha_asignacion
        movimiento.usuario = request.user
        movimiento.save()
        messages.success(request, 'Estatus actualizado correctamente.')
        return redirect('almacen_area_lista', area=area)
    return render(request, 'core/almacenes/form.html', {
        'form': form,
        'area_slug': area,
        'area': area_config,
        'movimiento': movimiento_base,
        'titulo': f"Actualizar estatus: {movimiento_base.remolque}",
    })


@login_required(login_url='login')
def catalogo_lista(request, catalogo):
    config = CATALOGOS.get(catalogo)
    if not config:
        raise PermissionDenied('Catálogo no disponible.')
    require_permission(request.user, catalog_permission(config, 'view'))
    query = request.GET.get('q', '').strip()
    objetos = config['model'].objects.all()
    if query:
        objetos = [obj for obj in objetos if query.lower() in str(obj).lower()]
    permisos = catalog_permissions_for_user(request.user, config)
    return render(request, 'core/catalogos/lista.html', {'config': config, 'objetos': objetos, 'catalogo': catalogo, 'permisos': permisos, 'query': query})


@login_required(login_url='login')
def catalogo_detalle(request, catalogo, pk):
    config = CATALOGOS.get(catalogo)
    if not config:
        raise PermissionDenied('Catálogo no disponible.')
    require_permission(request.user, catalog_permission(config, 'view'))
    objeto = get_object_or_404(config['model'], pk=pk)
    return render(request, 'core/catalogos/detalle.html', {'config': config, 'objeto': objeto, 'catalogo': catalogo, 'permisos': catalog_permissions_for_user(request.user, config)})


@login_required(login_url='login')
def catalogo_nuevo(request, catalogo):
    config = CATALOGOS.get(catalogo)
    if not config:
        raise PermissionDenied('Catálogo no disponible.')
    require_permission(request.user, catalog_permission(config, 'add'))
    form = config['form'](request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        objeto = form.save()
        messages.success(request, 'Registro guardado correctamente.')
        return redirect('catalogo_detalle', catalogo=catalogo, pk=objeto.pk)
    return render(request, 'core/catalogos/form.html', {'config': config, 'form': form, 'catalogo': catalogo, 'titulo': f"Nuevo: {config['titulo']}"})


@login_required(login_url='login')
def catalogo_editar(request, catalogo, pk):
    config = CATALOGOS.get(catalogo)
    if not config:
        raise PermissionDenied('Catálogo no disponible.')
    require_permission(request.user, catalog_permission(config, 'change'))
    objeto = get_object_or_404(config['model'], pk=pk)
    form = config['form'](request.POST or None, request.FILES or None, instance=objeto)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Registro actualizado correctamente.')
        return redirect('catalogo_detalle', catalogo=catalogo, pk=objeto.pk)
    return render(request, 'core/catalogos/form.html', {'config': config, 'form': form, 'catalogo': catalogo, 'titulo': f"Editar: {config['titulo']}"})


@login_required(login_url='login')
def catalogo_eliminar(request, catalogo, pk):
    config = CATALOGOS.get(catalogo)
    if not config:
        raise PermissionDenied('Catálogo no disponible.')
    require_permission(request.user, catalog_permission(config, 'delete'))
    objeto = get_object_or_404(config['model'], pk=pk)
    if request.method == 'POST':
        try:
            objeto.delete()
            messages.success(request, 'Registro eliminado correctamente.')
        except ProtectedError:
            messages.error(request, 'No se puede eliminar porque este registro ya está relacionado con otros movimientos.')
        return redirect('catalogo_lista', catalogo=catalogo)
    return render(request, 'core/catalogos/confirmar_eliminar.html', {'config': config, 'objeto': objeto, 'catalogo': catalogo})


@login_required(login_url='login')
def catalogo_exportar(request, catalogo):
    config = CATALOGOS.get(catalogo)
    if not config:
        raise PermissionDenied('Catálogo no disponible.')
    require_permission(request.user, catalog_permission(config, 'view'))
    rows = []
    for objeto in config['model'].objects.all():
        rows.append({field: getattr(objeto, field, '') for field, _label in config['fields']})
    return excel_response(f'{catalogo}.xlsx', config['fields'], rows)


@login_required(login_url='login')
def catalogo_importar(request, catalogo):
    config = CATALOGOS.get(catalogo)
    if not config:
        raise PermissionDenied('Catálogo no disponible.')
    require_permission(request.user, catalog_permission(config, 'add'))
    puede_actualizar = request.user.has_perm(catalog_permission(config, 'change'))
    if request.method == 'POST' and request.FILES.get('archivo'):
        creados, actualizados, errores = 0, 0, []
        label_to_field = {label.lower(): field for field, label in config['fields']}
        key_fields = {
            'destinos': 'destino',
            'remolques': 'numero_economico',
            'unidades': 'numero_economico',
            'dollys': 'numero_economico',
            'operadores': 'nombre',
        }
        key_field = key_fields.get(catalogo)

        for index, row in enumerate(read_excel_rows(request.FILES['archivo']), start=2):
            data = {}
            for label, value in row.items():
                field = label_to_field.get(label)
                if field:
                    data[field] = value

            instance = None
            if key_field and data.get(key_field):
                instance = config['model'].objects.filter(**{key_field: data[key_field]}).first()

            if instance and not puede_actualizar:
                errores.append(f'Fila {index}: no tienes permiso para actualizar registros existentes.')
                continue

            form = config['form'](data, instance=instance)
            if form.is_valid():
                objeto = form.save()
                if instance:
                    actualizados += 1
                else:
                    creados += 1
            else:
                errores.append(f'Fila {index}: {form.errors.as_text()}')

        for error in errores[:10]:
            messages.error(request, error)
        messages.success(request, f'Importación terminada. Creados: {creados}. Actualizados: {actualizados}.')
        return redirect('catalogo_lista', catalogo=catalogo)
    return render(request, 'core/catalogos/importar.html', {'config': config, 'catalogo': catalogo})


@login_required(login_url='login')
def catalogo_bloquear(request, catalogo, pk):
    config = CATALOGOS.get(catalogo)
    if not config or not config.get('block_permission'):
        raise PermissionDenied('Acción no disponible.')
    require_permission(request.user, config['block_permission'])
    objeto = get_object_or_404(config['model'], pk=pk)
    if config.get('blocked_field'):
        setattr(objeto, config['blocked_field'], True)
    if config.get('availability_field'):
        setattr(objeto, config['availability_field'], False)
    objeto.save()
    messages.success(request, 'Registro bloqueado correctamente.')
    return redirect('catalogo_detalle', catalogo=catalogo, pk=objeto.pk)


@login_required(login_url='login')
def catalogo_desbloquear(request, catalogo, pk):
    config = CATALOGOS.get(catalogo)
    if not config or not config.get('unblock_permission'):
        raise PermissionDenied('Acción no disponible.')
    require_permission(request.user, config['unblock_permission'])
    objeto = get_object_or_404(config['model'], pk=pk)
    if config.get('blocked_field'):
        setattr(objeto, config['blocked_field'], False)
    objeto.save()
    messages.success(request, 'Registro desbloqueado correctamente.')
    return redirect('catalogo_detalle', catalogo=catalogo, pk=objeto.pk)


@login_required(login_url='login')
def catalogo_cancelar(request, catalogo, pk):
    config = CATALOGOS.get(catalogo)
    if not config or not config.get('cancel_permission'):
        raise PermissionDenied('Acción no disponible.')
    require_permission(request.user, config['cancel_permission'])
    objeto = get_object_or_404(config['model'], pk=pk)
    if config.get('availability_field'):
        setattr(objeto, config['availability_field'], False)
        objeto.save()
        messages.success(request, 'Registro cancelado correctamente.')
    else:
        messages.info(request, 'Este catálogo no tiene un campo de disponibilidad para cancelar.')
    return redirect('catalogo_detalle', catalogo=catalogo, pk=objeto.pk)

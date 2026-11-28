from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.utils import timezone
from django.utils.html import format_html
from django.http import JsonResponse
from django.urls import path, reverse
from django.shortcuts import redirect, render
from urllib.parse import quote
import secrets
import string
from datetime import timedelta
from import_export.admin import ExportMixin, ImportExportModelAdmin

from . import disponibilidad
from .forms import (
    ProgramacionHuamantlaForm,
    ProgramacionRecolectaForm,
    ProgramacionRemolqueForm,
    ProgramacionUnidadForm,
    estado_disponibilidad,
    liberar_recursos_programacion,
    remolques_disponibles_para_viaje,
)
from .models import (
    AlertaIA,
    AutorizacionDocumentalSalida,
    AvisoViajeOperador,
    AvisoInicioERP,
    AvisoInicioERPLeido,
    BitacoraFiscalDocumento,
    BitacoraViajeOperador,
    BonoLiquidacion,
    CargaDiesel,
    CanalWhatsAppIA,
    CartaPorte,
    CartaPorteMercancia,
    CartaPorteUbicacion,
    BitacoraFlujoModuloIA,
    BitacoraConectorExternoIA,
    CertificadoSelloDigital,
    ChecklistPreoperativo,
    ChecklistPreoperativoDetalle,
    ConectorExternoIA,
    ConsultaAdminIA,
    ConfiguracionModuloEmpresa,
    ConfiguracionPortalOperador,
    CuentaCorreoERP,
    ClienteFiscal,
    ClienteFiscalContacto,
    ClienteFiscalFormato,
    ContraReciboCliente,
    DescuentoLiquidacion,
    Destino,
    Dolly,
    Empresa,
    EmpresaLogo,
    EstadoERP,
    EstadoCuentaEnvio,
    EventoMonitoreo,
    Factura,
    FacturaConcepto,
    FolioFiscalERP,
    GastoViaje,
    CasoOperacionIA,
    FlujoModuloIA,
    GrupoOperacionIA,
    HistoricoViaje,
    LiquidacionOperador,
    LiquidacionViaje,
    MemoERP,
    MemoERPAtencion,
    MovimientoAlmacenRemolque,
    NominaOperador,
    NotaCreditoCobranza,
    NotificacionERP,
    MensajeWhatsAppIA,
    Operador,
    ParadaAutorizada,
    PaisERP,
    PagoAbonoCobranza,
    PlantillaCorreoERP,
    ProductoMercancia,
    PropuestaModuloIA,
    ProgramacionHuamantla,
    ProgramacionRecolecta,
    ProgramacionRemolque,
    ProgramacionUnidad,
    PronosticoUnidad,
    RegistroECM,
    RegistroAsistenciaOperador,
    RegistroVigilancia,
    Remolque,
    RendimientoDiesel,
    RutaMonitoreo,
    TipoCambioDiario,
    UbicacionOperador,
    Unidad,
    Venta,
)
from .resources import (
    DestinoResource,
    DollyResource,
    HistoricoViajeResource,
    NominaOperadorResource,
    OperadorResource,
    ProgramacionRemolqueResource,
    ProgramacionUnidadResource,
    RegistroECMResource,
    RemolqueResource,
    RendimientoDieselResource,
    UnidadResource,
    VentaResource,
)


def limpiar_telefono_whatsapp(telefono):
    return ''.join(caracter for caracter in (telefono or '') if caracter.isdigit())


def whatsapp_url_admin(aviso):
    if not aviso:
        return ''
    telefono = limpiar_telefono_whatsapp(aviso.telefono_destino)
    if not telefono:
        return ''
    return f'https://wa.me/{telefono}?text={quote(aviso.mensaje_generado)}'


def generar_o_actualizar_aviso_admin(programacion, request):
    if not programacion.operador_id:
        return None
    if programacion.estado in (ProgramacionUnidad.Estado.CERRADO, ProgramacionUnidad.Estado.CANCELADO):
        try:
            return programacion.aviso_operador
        except AvisoViajeOperador.DoesNotExist:
            return None
    aviso, _ = AvisoViajeOperador.objects.get_or_create(
        programacion_unidad=programacion,
        defaults={
            'operador': programacion.operador,
            'creado_por': request.user,
        },
    )
    if aviso.operador_id != programacion.operador_id:
        aviso.observaciones = (aviso.observaciones + '\n' if aviso.observaciones else '') + 'Aviso actualizado por cambio de operador.'
        aviso.operador = programacion.operador
        aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.REASIGNADO
        aviso.generar_codigo()
    aviso.telefono_destino = programacion.operador.telefono or aviso.telefono_destino or ''
    if not aviso.creado_por_id:
        aviso.creado_por = request.user
    portal_url = request.build_absolute_uri(reverse('operador_viaje_detalle', args=[programacion.pk]))
    aviso.mensaje_generado = aviso.generar_mensaje(portal_url=portal_url)
    aviso.mensaje_sms = aviso.generar_mensaje_sms(portal_url=portal_url)
    aviso.enviado_automaticamente = True
    if aviso.respuesta_operador == AvisoViajeOperador.RespuestaOperador.PENDIENTE:
        if not aviso.telefono_destino:
            aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.SIN_TELEFONO
            aviso.metodo_envio = AvisoViajeOperador.MetodoEnvio.NO_ENVIADO
            aviso.error_envio = 'Sin teléfono del operador. Mensaje generado para envío manual.'
        else:
            aviso.estado_aviso = AvisoViajeOperador.EstadoAviso.MENSAJE_GENERADO
            aviso.metodo_envio = AvisoViajeOperador.MetodoEnvio.MANUAL
            aviso.error_whatsapp = 'WhatsApp no configurado.'
            aviso.error_sms = 'SMS no configurado.'
            aviso.error_envio = 'WhatsApp no configurado.; SMS no configurado.'
    aviso.save()
    return aviso


def resumen_operativo_admin_ia():
    return {
        'ventas_pendientes': Venta.objects.count(),
        'programaciones_remolque': ProgramacionRemolque.objects.count(),
        'programaciones_unidad_activas': ProgramacionUnidad.objects.filter(
            estado__in=ProgramacionUnidad.estados_activos()
        ).count(),
        'unidades_disponibles': sum(1 for fila in disponibilidad.filas_unidades() if fila['disponible']),
        'remolques_disponibles': sum(1 for fila in disponibilidad.filas_remolques() if fila['disponible']),
        'dollys_disponibles': sum(1 for fila in disponibilidad.filas_dollys() if fila['disponible']),
        'operadores_disponibles': sum(1 for fila in disponibilidad.filas_operadores() if fila['disponible']),
        'operadores_bloqueados': Operador.objects.filter(bloqueado=True).count(),
    }


def valor_comando_ia(texto, claves):
    texto = texto or ''
    for clave in claves:
        marcador = f'{clave}='
        if marcador in texto:
            resto = texto.split(marcador, 1)[1]
            for separador in ('\n', ';', ','):
                resto = resto.split(separador, 1)[0]
            return resto.strip().strip('"').strip("'")
        marcador = f'{clave}:'
        if marcador in texto:
            resto = texto.split(marcador, 1)[1]
            for separador in ('\n', ';', ','):
                resto = resto.split(separador, 1)[0]
            return resto.strip().strip('"').strip("'")
    return ''


def password_temporal_ia(longitud=10):
    alfabeto = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alfabeto) for _ in range(longitud))


def grupo_por_nombre_ia(nombre):
    if not nombre:
        return None
    return Group.objects.filter(name__iexact=nombre.strip()).first()


def permiso_por_codigo_ia(codigo):
    if not codigo:
        return None
    codigo = codigo.strip()
    if '.' in codigo:
        app_label, codename = codigo.split('.', 1)
        return Permission.objects.filter(content_type__app_label=app_label, codename=codename).first()
    return Permission.objects.filter(codename=codigo).first()


def texto_correo_usuario_ia(user, password):
    return (
        f'Hola {user.get_full_name() or user.username},\n\n'
        'Se creo/actualizo tu usuario para el ERP Transporte.\n\n'
        f'Usuario: {user.username}\n'
        f'Contrasena temporal: {password}\n\n'
        'Por seguridad cambia tu contrasena al entrar por primera vez.\n'
        'Si no puedes entrar, avisa al administrador.'
    )


def modulo_normalizado_ia(texto):
    mapa = {
        'rendimiento': 'Rendimiento',
        'rendimientos': 'Rendimiento',
        'ecm': 'ECM',
        'nomina': 'Nominas',
        'nominas': 'Nominas',
        'ventas': 'Ventas',
        'venta': 'Ventas',
        'programacion': 'Programacion Unidades y Operadores',
        'programacion unidades': 'Programacion Unidades y Operadores',
        'programacion remolques': 'Programacion Remolques',
        'monitoreo': 'Monitoreo',
        'vigilancia': 'Vigilancia',
        'almacenes': 'Almacenes',
        'almacen': 'Almacenes',
        'estacion diesel': 'Estacion Diesel',
        'operadores': 'Operadores',
        'operador': 'Operadores',
        'gestoria': 'Gestoria',
        'pronosticos': 'Pronosticos',
        'incidentes': 'Incidentes',
        'destinos': 'Destinos',
        'unidades': 'Unidades',
        'remolques': 'Remolques',
        'dollys': 'Dollys',
    }
    texto = (texto or '').lower()
    for clave, valor in mapa.items():
        if clave in texto:
            return valor
    return ''


MODULOS_MENSAJE_OPERADOR = {
    'Rendimiento',
    'Pronosticos',
    'Programacion Unidades y Operadores',
    'Monitoreo',
}


def crear_notificacion_temporal_ia(request, pregunta):
    bajo = (pregunta or '').lower()
    if 'enviar mensaje' not in bajo and 'mandar mensaje' not in bajo and 'notificar' not in bajo:
        return None
    mensaje = ''
    for separador in (':', 'mensaje=', 'mensaje:'):
        if separador in pregunta:
            mensaje = pregunta.split(separador, 1)[1].strip()
            break
    if not mensaje:
        mensaje = pregunta
    operador_destino = None
    operador_nombre = valor_comando_ia(pregunta, ('operador',))
    if operador_nombre:
        operador_destino = Operador.objects.filter(nombre__icontains=operador_nombre).first()
    modulo = modulo_normalizado_ia(pregunta)
    if operador_destino:
        if not modulo:
            return (
                'Para enviar mensaje a un operador necesito saber desde que modulo sale.\n\n'
                'Modulos permitidos: Rendimiento, Pronosticos, Programacion Unidades y Operadores, Monitoreo.\n'
                'Ejemplo: enviar mensaje operador=ALBERTO modulo rendimiento: Favor de revisar rendimiento'
            )
        if modulo not in MODULOS_MENSAJE_OPERADOR:
            return (
                'No se envio el mensaje. El Portal de Operadores solo acepta mensajes desde:\n'
                '- Rendimiento\n'
                '- Pronosticos\n'
                '- Programacion Unidades y Operadores\n'
                '- Monitoreo\n\n'
                f'Modulo detectado: {modulo}'
            )
    if not modulo and not operador_destino:
        return (
            'Para enviar una notificacion necesito modulo u operador.\n\n'
            'Ejemplos:\n'
            'enviar mensaje al modulo rendimiento: Revisar rendimiento de R-01\n'
            'enviar mensaje operador=ALBERTO modulo programacion: Favor de confirmar viaje'
        )
    fecha_expiracion = timezone.now() + timedelta(minutes=3)
    notificacion = NotificacionERP.objects.create(
        modulo_destino=modulo,
        operador_destino=operador_destino,
        titulo='Mensaje IA Admin',
        mensaje=mensaje,
        tipo='Sirena',
        creado_por=request.user,
        fecha_expiracion=fecha_expiracion,
    )
    destino = operador_destino.nombre if operador_destino else modulo
    return (
        'ACCION EJECUTADA: notificacion enviada.\n\n'
        f'Destino: {destino}\n'
        f'Mensaje: {notificacion.mensaje}\n'
        'Duracion en pantalla: 3 minutos.\n'
        'Se vera como alerta tipo sirena en el modulo correspondiente.'
    )


ALIAS_MODULOS_EMPRESA_IA = {
    'ventas': ConfiguracionModuloEmpresa.Modulo.VENTAS,
    'venta': ConfiguracionModuloEmpresa.Modulo.VENTAS,
    'programacion remolques': ConfiguracionModuloEmpresa.Modulo.PROGRAMACION_REMOLQUES,
    'programacion de remolques': ConfiguracionModuloEmpresa.Modulo.PROGRAMACION_REMOLQUES,
    'programacion unidades': ConfiguracionModuloEmpresa.Modulo.PROGRAMACION_UNIDADES,
    'programacion de unidades': ConfiguracionModuloEmpresa.Modulo.PROGRAMACION_UNIDADES,
    'programacion unidades y operadores': ConfiguracionModuloEmpresa.Modulo.PROGRAMACION_UNIDADES,
    'reparto': ConfiguracionModuloEmpresa.Modulo.PROGRAMACION_UNIDADES,
    'recolecta': ConfiguracionModuloEmpresa.Modulo.RECOLECTA,
    'recoleccion': ConfiguracionModuloEmpresa.Modulo.RECOLECTA,
    'recolección': ConfiguracionModuloEmpresa.Modulo.RECOLECTA,
    'huamantla': ConfiguracionModuloEmpresa.Modulo.HUAMANTLA,
    'almacenes': ConfiguracionModuloEmpresa.Modulo.ALMACENES,
    'almacen': ConfiguracionModuloEmpresa.Modulo.ALMACENES,
    'almacén': ConfiguracionModuloEmpresa.Modulo.ALMACENES,
    'disponibilidad': ConfiguracionModuloEmpresa.Modulo.DISPONIBILIDAD,
    'vigilancia': ConfiguracionModuloEmpresa.Modulo.VIGILANCIA,
    'portal operadores': ConfiguracionModuloEmpresa.Modulo.PORTAL_OPERADORES,
    'portal de operadores': ConfiguracionModuloEmpresa.Modulo.PORTAL_OPERADORES,
    'monitoreo': ConfiguracionModuloEmpresa.Modulo.MONITOREO,
    'carta porte': ConfiguracionModuloEmpresa.Modulo.CARTA_PORTE,
    'carta-porte': ConfiguracionModuloEmpresa.Modulo.CARTA_PORTE,
    'facturacion': ConfiguracionModuloEmpresa.Modulo.FACTURACION,
    'facturación': ConfiguracionModuloEmpresa.Modulo.FACTURACION,
    'gastos': ConfiguracionModuloEmpresa.Modulo.GASTOS_LIQUIDACIONES,
    'liquidaciones': ConfiguracionModuloEmpresa.Modulo.GASTOS_LIQUIDACIONES,
    'gastos y liquidaciones': ConfiguracionModuloEmpresa.Modulo.GASTOS_LIQUIDACIONES,
    'nominas': ConfiguracionModuloEmpresa.Modulo.NOMINAS,
    'nóminas': ConfiguracionModuloEmpresa.Modulo.NOMINAS,
    'diesel': ConfiguracionModuloEmpresa.Modulo.DIESEL,
    'ecm': ConfiguracionModuloEmpresa.Modulo.ECM,
    'ia admin': ConfiguracionModuloEmpresa.Modulo.IA_ADMIN,
    'inteligencia artificial': ConfiguracionModuloEmpresa.Modulo.IA_ADMIN,
    'historico': ConfiguracionModuloEmpresa.Modulo.HISTORICO,
    'histórico': ConfiguracionModuloEmpresa.Modulo.HISTORICO,
    'historico viajes': ConfiguracionModuloEmpresa.Modulo.HISTORICO,
    'nivel de servicio': ConfiguracionModuloEmpresa.Modulo.NIVEL_SERVICIO,
    'pronosticos': ConfiguracionModuloEmpresa.Modulo.PRONOSTICOS,
    'pronósticos': ConfiguracionModuloEmpresa.Modulo.PRONOSTICOS,
}


PERFIL_GMTRANSPORT_MODULOS = {
    ConfiguracionModuloEmpresa.Modulo.VENTAS: True,
    ConfiguracionModuloEmpresa.Modulo.PROGRAMACION_REMOLQUES: True,
    ConfiguracionModuloEmpresa.Modulo.PROGRAMACION_UNIDADES: True,
    ConfiguracionModuloEmpresa.Modulo.RECOLECTA: True,
    ConfiguracionModuloEmpresa.Modulo.HUAMANTLA: False,
    ConfiguracionModuloEmpresa.Modulo.ALMACENES: True,
    ConfiguracionModuloEmpresa.Modulo.DISPONIBILIDAD: True,
    ConfiguracionModuloEmpresa.Modulo.VIGILANCIA: True,
    ConfiguracionModuloEmpresa.Modulo.PORTAL_OPERADORES: True,
    ConfiguracionModuloEmpresa.Modulo.MONITOREO: True,
    ConfiguracionModuloEmpresa.Modulo.CARTA_PORTE: True,
    ConfiguracionModuloEmpresa.Modulo.FACTURACION: True,
    ConfiguracionModuloEmpresa.Modulo.GASTOS_LIQUIDACIONES: True,
    ConfiguracionModuloEmpresa.Modulo.HISTORICO: True,
    ConfiguracionModuloEmpresa.Modulo.IA_ADMIN: True,
}


def empresa_objetivo_configuracion_ia(pregunta):
    nombre = valor_comando_ia(pregunta, ('empresa', 'compania', 'compañia', 'cliente'))
    if nombre:
        empresa = Empresa.objects.filter(nombre__icontains=nombre).first()
        if not empresa:
            empresa = Empresa.objects.filter(nombre_comercial__icontains=nombre).first()
        if empresa:
            return empresa
    empresa = Empresa.objects.filter(activa=True).order_by('nombre').first()
    if empresa:
        return empresa
    return Empresa.objects.create(nombre='Empresa principal', nombre_comercial='Empresa principal')


def detectar_estado_modulo_ia(texto, alias):
    patrones_inactivo = (
        f'no usa {alias}',
        f'no usan {alias}',
        f'sin {alias}',
        f'desactiva {alias}',
        f'desactivar {alias}',
        f'apaga {alias}',
        f'apagar {alias}',
        f'ni {alias}',
        f'{alias} inactivo',
        f'{alias} desactivado',
    )
    if any(patron in texto for patron in patrones_inactivo):
        return False
    patrones_activo = (
        f'usa {alias}',
        f'usan {alias}',
        f'con {alias}',
        f'activa {alias}',
        f'activar {alias}',
        f'prende {alias}',
        f'prender {alias}',
        f'{alias} activo',
        f'{alias} activado',
    )
    if any(patron in texto for patron in patrones_activo):
        return True
    indice = texto.find(alias)
    if indice >= 0:
        separadores = [texto.rfind(separador, 0, indice) for separador in (',', ';', '.')]
        inicio_segmento = max(separadores) + 1
        segmento = texto[inicio_segmento:indice]
        if any(palabra in segmento for palabra in ('no usa', 'no usan', 'sin ', 'desactiva', 'desactivar', 'apaga', 'apagar')):
            return False
        if any(palabra in segmento for palabra in ('usa', 'usan', 'con ', 'activa', 'activar', 'prende', 'prender')):
            return True
    return None


def reglas_operativas_modulo_ia(texto, modulo, perfil_gmtransport=False):
    reglas = {}
    es_carta = modulo == ConfiguracionModuloEmpresa.Modulo.CARTA_PORTE
    es_factura = modulo == ConfiguracionModuloEmpresa.Modulo.FACTURACION
    if perfil_gmtransport and es_carta:
        reglas.update({
            'requiere_carta_porte': True,
            'obligatorio_para_salida': True,
            'bloquea_salida': True,
            'permite_excepcion': True,
            'usa_portal_operador': False,
        })
    if perfil_gmtransport and es_factura:
        reglas.update({
            'requiere_factura': True,
            'obligatorio_para_salida': True,
            'bloquea_salida': True,
            'permite_excepcion': True,
            'usa_portal_operador': False,
        })
    if perfil_gmtransport and modulo == ConfiguracionModuloEmpresa.Modulo.MONITOREO:
        reglas.update({'usa_gps': True, 'usa_portal_operador': True})
    if perfil_gmtransport and modulo == ConfiguracionModuloEmpresa.Modulo.PORTAL_OPERADORES:
        reglas.update({'usa_portal_operador': True})

    menciona_carta = 'carta porte' in texto or 'carta-porte' in texto
    menciona_factura = 'factura' in texto or 'facturacion' in texto or 'facturación' in texto
    if es_carta and menciona_carta:
        if any(frase in texto for frase in ('carta porte no requerida', 'carta porte opcional', 'no requiere carta porte', 'sin carta porte')):
            reglas.update({'requiere_carta_porte': False, 'obligatorio_para_salida': False, 'bloquea_salida': False})
        if any(frase in texto for frase in ('carta porte obligatoria', 'requiere carta porte', 'carta porte requerida')):
            reglas.update({'requiere_carta_porte': True, 'obligatorio_para_salida': True})
    if es_factura and menciona_factura:
        if any(frase in texto for frase in ('factura no requerida', 'facturacion no requerida', 'facturación no requerida', 'factura opcional', 'no requiere factura', 'sin factura')):
            reglas.update({'requiere_factura': False, 'obligatorio_para_salida': False, 'bloquea_salida': False})
        if any(frase in texto for frase in ('factura obligatoria', 'facturacion obligatoria', 'facturación obligatoria', 'requiere factura', 'factura requerida')):
            reglas.update({'requiere_factura': True, 'obligatorio_para_salida': True})
    if (es_carta and menciona_carta) or (es_factura and menciona_factura):
        if 'no bloquea salida' in texto or 'no bloquear salida' in texto:
            reglas['bloquea_salida'] = False
        elif 'bloquea salida' in texto or 'bloquear salida' in texto:
            reglas['bloquea_salida'] = True
        if 'sin excepcion' in texto or 'sin excepción' in texto or 'no permite excepcion' in texto or 'no permite excepción' in texto:
            reglas['permite_excepcion'] = False
        elif 'permite excepcion' in texto or 'permite excepción' in texto or 'con excepcion' in texto or 'con excepción' in texto:
            reglas['permite_excepcion'] = True
    return reglas


def configurar_modulos_empresa_ia(request, pregunta):
    texto = (pregunta or '').strip()
    bajo = texto.lower()
    perfil_gmtransport = 'gmtransport' in bajo or 'gm transport' in bajo
    palabras_configuracion = (
        'configura', 'configurar', 'reconfigura', 'empresa', 'modulo', 'modulos',
        'módulo', 'módulos', 'no usa', 'desactiva', 'activa', 'activar', 'apagar',
        'gmtransport', 'gm transport', 'obligatoria', 'obligatorio', 'bloquea salida',
        'no requerida', 'opcional',
    )
    if not any(palabra in bajo for palabra in palabras_configuracion):
        return None
    cambios = dict(PERFIL_GMTRANSPORT_MODULOS) if perfil_gmtransport else {}
    for alias, modulo in ALIAS_MODULOS_EMPRESA_IA.items():
        estado = detectar_estado_modulo_ia(bajo, alias)
        if estado is not None:
            cambios[modulo] = estado
    for modulo in (ConfiguracionModuloEmpresa.Modulo.CARTA_PORTE, ConfiguracionModuloEmpresa.Modulo.FACTURACION):
        if reglas_operativas_modulo_ia(bajo, modulo, perfil_gmtransport=perfil_gmtransport):
            cambios.setdefault(modulo, True)
    if not cambios:
        return None
    empresa = empresa_objetivo_configuracion_ia(texto)
    lineas = [
        'ACCION EJECUTADA: configuracion de modulos actualizada.',
        '',
        f'Empresa: {empresa}',
        '',
        'Cambios:',
    ]
    for modulo, activo in sorted(cambios.items()):
        config, _ = ConfiguracionModuloEmpresa.objects.get_or_create(
            empresa=empresa,
            modulo=modulo,
            defaults={
                'nombre_visible': dict(ConfiguracionModuloEmpresa.Modulo.choices).get(modulo, modulo),
                'actualizado_por': request.user,
            },
        )
        config.activo = activo
        reglas = reglas_operativas_modulo_ia(bajo, modulo, perfil_gmtransport=perfil_gmtransport)
        for campo, valor in reglas.items():
            setattr(config, campo, valor)
        config.actualizado_por = request.user
        config.save()
        estado = 'Activo' if activo else 'Inactivo'
        extras = []
        if reglas.get('obligatorio_para_salida'):
            extras.append('obligatorio para salida')
        if reglas.get('bloquea_salida'):
            extras.append('bloquea salida')
        if reglas.get('requiere_carta_porte'):
            extras.append('requiere Carta Porte')
        if reglas.get('requiere_factura'):
            extras.append('requiere factura')
        if reglas.get('usa_gps'):
            extras.append('usa GPS')
        detalle = f' ({", ".join(extras)})' if extras else ''
        lineas.append(f'- {config.get_modulo_display()}: {estado}{detalle}')
    lineas.extend([
        '',
        'Los modulos inactivos se ocultaran del dashboard operativo y de las secciones de monitoreo/vigilancia cuando aplique.',
        'Puedes volver a activarlos con: activa modulo Huamantla para empresa=Nombre.',
    ])
    return '\n'.join(lineas)


def reporte_rapido_ia(pregunta):
    bajo = (pregunta or '').lower()
    if 'reporte' not in bajo and 'consulta' not in bajo and 'quien capturo' not in bajo and 'usuario alimento' not in bajo:
        return None
    lineas = [
        'Reporte rapido del ERP:',
        '',
        f'- Ventas capturadas: {Venta.objects.count()}',
        f'- Programaciones de remolques: {ProgramacionRemolque.objects.count()}',
        f'- Programaciones de unidades: {ProgramacionUnidad.objects.count()}',
        f'- Viajes activos: {ProgramacionUnidad.objects.filter(estado__in=ProgramacionUnidad.estados_activos()).count()}',
        f'- Gastos de viaje: {GastoViaje.objects.count()}',
        f'- Cargas diesel: {CargaDiesel.objects.count()}',
        f'- Registros ECM: {RegistroECM.objects.count()}',
        f'- Notificaciones activas: {NotificacionERP.objects.filter(activa=True, fecha_expiracion__gt=timezone.now()).count()}',
        '',
        'Usuarios con actividad reciente:',
    ]
    usuarios = {}
    for carga in CargaDiesel.objects.select_related('usuario_registro').exclude(usuario_registro=None)[:50]:
        usuarios[carga.usuario_registro.username] = usuarios.get(carga.usuario_registro.username, 0) + 1
    for mov in MovimientoAlmacenRemolque.objects.select_related('usuario').exclude(usuario=None)[:50]:
        usuarios[mov.usuario.username] = usuarios.get(mov.usuario.username, 0) + 1
    for alerta in AlertaIA.objects.select_related('usuario_creo').exclude(usuario_creo=None)[:50]:
        usuarios[alerta.usuario_creo.username] = usuarios.get(alerta.usuario_creo.username, 0) + 1
    if usuarios:
        for usuario, cantidad in sorted(usuarios.items(), key=lambda item: item[1], reverse=True)[:10]:
            lineas.append(f'- {usuario}: {cantidad} movimientos/registros recientes detectados.')
    else:
        lineas.append('- Sin actividad reciente asociada a usuarios en los registros revisados.')
    lineas.extend([
        '',
        'Toma de decision:',
        '- Si necesitas medir productividad por usuario, conviene agregar auditoria por modulo en una siguiente fase.',
        '- Para decisiones operativas usa ventas pendientes, disponibilidad, aceptacion de operadores, diesel, ECM y nomina juntos.',
    ])
    return '\n'.join(lineas)


def respuesta_operativa_por_experiencia_ia(pregunta):
    bajo = (pregunta or '').lower()
    palabras_clave = [
        'seguridad vial', 'monitoreo', 'almacen', 'almacén', 'patios', 'medico', 'médico',
        'granja', 'cedis', 'accidente', 'ruta', 'operador', 'apoyo', 'que hago',
        'qué hago', 'responder', 'whatsapp',
    ]
    if not any(palabra in bajo for palabra in palabras_clave):
        return None
    casos = CasoOperacionIA.objects.select_related('grupo').filter(estado__in=[
        CasoOperacionIA.Estado.APROBADO,
        CasoOperacionIA.Estado.APRENDIDO,
    ])[:8]
    lineas = [
        'Respuesta sugerida como asistente operativo:',
        '',
        'Primero confirma datos base antes de responder:',
        '- Quien reporta y de que area.',
        '- Unidad, operador, destino y ubicacion actual.',
        '- Si hay riesgo de seguridad, accidente, salud o bloqueo operativo.',
        '- Si requiere accion de Programacion, Vigilancia, Almacen, Seguridad Vial o Patios.',
        '',
    ]
    if 'accidente' in bajo or 'seguridad vial' in bajo:
        lineas.extend([
            'Para Seguridad Vial / accidente:',
            '- Pide ubicacion exacta, fotos, unidad, operador y si hay lesionados.',
            '- Indica no mover la unidad si hay autoridad o lesionados, salvo riesgo mayor.',
            '- Notifica a Seguridad Vial y Programacion para bloquear operador/unidad si procede.',
            '- Registra el caso en Operadores y en Incidentes.',
            '',
        ])
    if 'monitoreo' in bajo or 'ruta' in bajo:
        lineas.extend([
            'Para Monitoreo / unidad en ruta:',
            '- Solicita ultima ubicacion y estatus: en marcha, detenido, cliente, regreso o central.',
            '- Revisa bitacora NOM-087 y vigilancia.',
            '- Si esta detenido, pide motivo y tiempo estimado.',
            '',
        ])
    if 'almacen' in bajo or 'almacén' in bajo or 'patios' in bajo:
        lineas.extend([
            'Para Almacen / Patios:',
            '- Confirma remolque, estatus, area, hora estimada de liberacion y observaciones.',
            '- Si esta cargado o en proceso, no debe aparecer disponible para programacion.',
            '',
        ])
    if 'medico' in bajo or 'médico' in bajo:
        lineas.extend([
            'Para Medicos / operador:',
            '- Si el operador no tiene medico actualizado, bloquear salida hasta regularizar.',
            '- Si hay incapacidad o condicion de salud, registrar motivo para nomina/asistencia.',
            '',
        ])
    if casos:
        lineas.append('Experiencia aprendida parecida:')
        for caso in casos:
            grupo = caso.grupo.nombre if caso.grupo else 'Sin grupo'
            lineas.append(f'- {grupo}: {caso.accion_recomendada or caso.respuesta_sugerida[:160]}')
        lineas.append('')
    lineas.extend([
        'Mensaje sugerido para contestar:',
        'Recibido. Confirmame unidad, operador, ubicacion actual, evidencia y si hay riesgo inmediato. Con eso valido en ERP disponibilidad, vigilancia, bitacora y responsable del siguiente paso.',
    ])
    return '\n'.join(lineas)


def aprender_caso_operacion_ia(request, pregunta):
    bajo = (pregunta or '').lower()
    if 'aprende caso' not in bajo and 'registrar caso' not in bajo and 'guardar experiencia' not in bajo:
        return None
    grupo_nombre = valor_comando_ia(pregunta, ('grupo',))
    mensaje = valor_comando_ia(pregunta, ('mensaje',))
    respuesta = valor_comando_ia(pregunta, ('respuesta',))
    accion = valor_comando_ia(pregunta, ('accion', 'acción'))
    if not grupo_nombre or not mensaje:
        return (
            'Para aprender un caso necesito grupo y mensaje.\n\n'
            'Ejemplo:\n'
            'aprende caso grupo=Seguridad Vial mensaje=Operador reporta accidente respuesta=Pedir ubicacion fotos y lesionados accion=Registrar incidente y bloquear unidad si procede'
        )
    grupo, _ = GrupoOperacionIA.objects.get_or_create(nombre=grupo_nombre)
    caso = CasoOperacionIA.objects.create(
        grupo=grupo,
        mensaje_recibido=mensaje,
        respuesta_sugerida=respuesta,
        accion_recomendada=accion,
        estado=CasoOperacionIA.Estado.APRENDIDO,
        usuario_registro=request.user,
    )
    return (
        'ACCION EJECUTADA: experiencia aprendida.\n\n'
        f'Grupo: {grupo.nombre}\n'
        f'Mensaje base: {caso.mensaje_recibido}\n'
        f'Respuesta sugerida: {caso.respuesta_sugerida or "-"}\n'
        f'Accion recomendada: {caso.accion_recomendada or "-"}'
    )


def es_solicitud_constructor_modulos_ia(pregunta):
    bajo = (pregunta or '').lower()
    disparadores = (
        'crea un modulo',
        'crear un modulo',
        'crea modulo',
        'crear modulo',
        'nuevo modulo',
        'modulo nuevo',
        'agrega una pestana',
        'agregar una pestana',
        'agrega pestana',
        'agregar pestana',
        'crear accion',
        'crea una accion',
        'haz una plantilla',
        'crear plantilla',
        'conecta este modulo',
        'conectar modulo',
        'conecta api',
        'conectar api',
        'jalar api',
        'jalar apis',
        'jala api',
        'jala apis',
        'integrar api',
        'integra api',
        'conectar sistema',
        'conecta sistema',
        'sincronizar sistema',
        'sincroniza sistema',
        'webhook',
        'endpoint',
        'configura portal operador',
        'configurar portal operador',
        'configura portal de operadores',
        'configurar portal de operadores',
        'configura app operador',
        'configurar app operador',
        'aplicacion de operadores',
        'aplicación de operadores',
        'portal operadores',
        'configura modulo',
        'configurar modulo',
        'necesito que en modulo',
        'necesito que el modulo',
        'en el modulo',
        'se pueda',
        'permite que',
        'permitir que',
    )
    disparadores_acentos = tuple(texto.replace('modulo', 'módulo').replace('pestana', 'pestaña') for texto in disparadores)
    if any(texto in bajo for texto in disparadores + disparadores_acentos):
        return True

    acciones = (
        'crea', 'crear', 'creame', 'hacer', 'haz', 'armar', 'arma', 'montar', 'monta',
        'generar', 'genera', 'agregar', 'agrega', 'anadir', 'anade', 'poner', 'pon', 'meter',
        'mete', 'incluir', 'incluye', 'configurar', 'configura', 'modificar', 'modifica',
        'cambiar', 'cambia', 'ajustar', 'ajusta', 'adaptar', 'adapta', 'personalizar',
        'personaliza', 'habilitar', 'habilita', 'activar', 'activa', 'permitir', 'permite',
        'quitar', 'quita', 'ocultar', 'oculta', 'desactivar', 'desactiva', 'conectar',
        'conecta', 'ligar', 'liga', 'relacionar', 'relaciona', 'integrar', 'integra',
        'sincronizar', 'sincroniza', 'jalar', 'jala', 'traer', 'trae',
    )
    objetos = (
        'modulo', 'módulo', 'apartado', 'seccion', 'sección', 'pantalla', 'vista', 'pagina',
        'página', 'pestana', 'pestaña', 'tab', 'campo', 'dato', 'columna', 'formulario',
        'forma', 'funcion', 'función', 'boton', 'botón', 'accion', 'acción', 'flujo',
        'proceso', 'regla', 'validacion', 'validación', 'permiso', 'reporte', 'excel',
        'exportacion', 'exportación', 'importacion', 'importación', 'plantilla',
        'checklist', 'evidencia', 'foto', 'archivo', 'ticket', 'documento',
        'api', 'apis', 'webhook', 'endpoint', 'sistema externo', 'conector', 'integracion',
        'sincronizacion',
    )
    modulos_existentes = (
        'rendimiento', 'diesel', 'diésel', 'portal operador', 'operadores', 'programacion',
        'programación', 'ventas', 'vigilancia', 'almacenes', 'nomina', 'nómina',
        'liquidaciones', 'gastos', 'ecm', 'gestoria', 'incidentes', 'disponibilidad',
    )
    return (
        any(accion in bajo for accion in acciones)
        and (any(objeto in bajo for objeto in objetos) or any(modulo in bajo for modulo in modulos_existentes))
    )


def nombre_modulo_desde_solicitud_ia(pregunta):
    texto = (pregunta or '').strip()
    bajo = texto.lower()
    patrones = (
        'modulo para',
        'módulo para',
        'modulo de',
        'módulo de',
        'modulo',
        'módulo',
        'pestana de',
        'pestaña de',
        'plantilla para',
        'accion para',
        'acción para',
    )
    for patron in patrones:
        if patron in bajo:
            inicio = bajo.find(patron) + len(patron)
            nombre = texto[inicio:].strip(' :.-"\'')
            for separador in ('\n', ';', ','):
                nombre = nombre.split(separador, 1)[0]
            if nombre:
                return nombre[:150].strip().capitalize()
    return 'Modulo configurable'


def es_solicitud_integracion_ia(pregunta):
    bajo = (pregunta or '').lower()
    palabras = (
        'api', 'apis', 'webhook', 'endpoint', 'conector', 'integracion', 'integrar',
        'sincronizar', 'sincronizacion', 'jalar datos', 'jalar informacion', 'traer datos',
        'sistema externo', 'otro sistema', 'conectar sistema', 'conecta sistema',
    )
    return any(palabra in bajo for palabra in palabras)


def sistema_externo_desde_solicitud_ia(pregunta):
    texto = (pregunta or '').strip()
    for clave in ('sistema', 'api', 'proveedor', 'plataforma', 'servicio'):
        valor = valor_comando_ia(texto, (clave,))
        if valor:
            for siguiente in (' url=', ' endpoint=', ' ruta=', ' metodo=', ' method=', ' auth=', ' frecuencia=', ' cada='):
                valor = valor.split(siguiente, 1)[0]
            return valor.strip()[:160]
    bajo = texto.lower()
    conocidos = (
        ('gps', 'GPS'),
        ('whatsapp', 'WhatsApp'),
        ('contabilidad', 'Sistema contable'),
        ('sat', 'SAT'),
        ('banco', 'Banco'),
        ('ecm', 'ECM externo'),
        ('diesel', 'Proveedor Diesel'),
        ('facturacion', 'Facturacion'),
        ('facturación', 'Facturacion'),
    )
    for palabra, nombre in conocidos:
        if palabra in bajo:
            return nombre
    return 'Sistema externo por definir'


def modulo_destino_integracion_ia(pregunta):
    bajo = (pregunta or '').lower()
    destinos = (
        ('rendimiento', 'Rendimiento'),
        ('diesel', 'Estacion Diesel'),
        ('vigilancia', 'Vigilancia'),
        ('mantenimiento', 'Mantenimiento'),
        ('liquidaciones', 'Gastos y Liquidaciones'),
        ('gastos', 'Gastos y Liquidaciones'),
        ('nomina', 'Nominas'),
        ('nómina', 'Nominas'),
        ('ventas', 'Ventas'),
        ('programacion', 'Programacion'),
        ('programación', 'Programacion'),
        ('operador', 'Portal Operador'),
    )
    for palabra, modulo in destinos:
        if palabra in bajo:
            return modulo
    return 'ERP General'


def crear_conector_externo_ia(request, pregunta, propuesta=None):
    sistema = sistema_externo_desde_solicitud_ia(pregunta)
    modulo_destino = modulo_destino_integracion_ia(pregunta)
    nombre = f'{sistema} -> {modulo_destino}'
    bajo = (pregunta or '').lower()
    tipo = ConectorExternoIA.TipoConexion.WEBHOOK if 'webhook' in bajo else ConectorExternoIA.TipoConexion.REST_API
    direccion = ConectorExternoIA.Direccion.BIDIRECCIONAL if 'bidireccional' in bajo else ConectorExternoIA.Direccion.ENTRADA
    conector, creado = ConectorExternoIA.objects.get_or_create(
        nombre=nombre,
        defaults={
            'sistema_externo': sistema,
            'tipo_conexion': tipo,
            'direccion': direccion,
            'modulo_destino': modulo_destino,
            'evento_disparador': 'integracion_externa_recibida',
            'url_base': valor_comando_ia(pregunta, ('url', 'base_url')),
            'endpoint_principal': valor_comando_ia(pregunta, ('endpoint', 'ruta')),
            'metodo_http': valor_comando_ia(pregunta, ('metodo', 'method')) or 'GET',
            'autenticacion': valor_comando_ia(pregunta, ('auth', 'autenticacion')) or 'Pendiente por seguridad',
            'mapeo_datos': {
                'estado': 'pendiente_de_mapear',
                'propuesta_id': propuesta.pk if propuesta else None,
                'solicitud': pregunta,
            },
            'reglas_validacion': {
                'no_activar_sin_prueba': True,
                'no_guardar_secretos_en_texto_libre': True,
                'requiere_revision_admin_maestro': True,
            },
            'frecuencia': valor_comando_ia(pregunta, ('frecuencia', 'cada')) or 'Manual hasta configurar',
            'observaciones': 'Creado por IA Admin como borrador. No ejecuta llamadas externas hasta activacion y prueba.',
            'creado_por': request.user,
        },
    )
    BitacoraConectorExternoIA.objects.create(
        conector=conector,
        evento='conector_borrador_creado' if creado else 'conector_borrador_reutilizado',
        estado=BitacoraConectorExternoIA.Estado.PENDIENTE,
        mensaje='La IA Admin preparo un conector externo pendiente de revision, secretos y prueba.',
        payload_entrada={'solicitud': pregunta, 'propuesta_id': propuesta.pk if propuesta else None},
        usuario=request.user,
    )
    FlujoModuloIA.objects.get_or_create(
        nombre=f'API {nombre}',
        defaults={
            'descripcion': 'Flujo base para alimentar el ERP desde un sistema externo.',
            'modulo_origen': sistema,
            'evento_disparador': 'integracion_externa_recibida',
            'modulo_destino': modulo_destino,
            'accion': 'Recibir, validar y mapear informacion externa antes de alimentar el modulo destino.',
            'requiere_aprobacion': True,
            'creado_por': request.user,
        },
    )
    return conector


def lista_texto_ia(items):
    return '\n'.join(f'- {item}' for item in items)


def crear_propuesta_modulo_ia(request, pregunta):
    if not es_solicitud_constructor_modulos_ia(pregunta):
        return None

    nombre = nombre_modulo_desde_solicitud_ia(pregunta)
    bajo = (pregunta or '').lower()
    es_pestana = 'pestana' in bajo or 'pestaña' in bajo
    es_plantilla = 'plantilla' in bajo or 'checklist' in bajo
    es_conexion = 'conecta' in bajo or 'conectar' in bajo
    es_integracion = es_solicitud_integracion_ia(pregunta)
    es_portal_operador = (
        'portal operador' in bajo
        or 'portal de operadores' in bajo
        or 'portal operadores' in bajo
        or 'app operador' in bajo
        or 'aplicacion de operadores' in bajo
        or 'aplicación de operadores' in bajo
    )
    es_rendimiento_diesel = (
        'rendimiento' in bajo
        and (
            'diesel' in bajo
            or 'externa' in bajo
            or 'externo' in bajo
            or 'foraneo' in bajo
            or 'ticket' in bajo
            or 'recarga' in bajo
            or 'carga' in bajo
        )
    )
    if es_portal_operador:
        nombre = 'Configuracion Portal Operadores'
    if es_rendimiento_diesel:
        nombre = 'Configuracion Rendimiento Diesel'
    if es_integracion:
        nombre = f'Integracion {sistema_externo_desde_solicitud_ia(pregunta)}'

    campos_base = [
        'folio interno',
        'fecha de registro',
        'estatus',
        'responsable',
        'observaciones',
    ]
    if 'llanta' in bajo:
        campos_base.extend(['unidad', 'posicion', 'marca', 'medida', 'profundidad', 'kilometraje'])
    elif 'diesel' in bajo or 'diésel' in bajo:
        campos_base.extend(['unidad', 'operador', 'litros', 'importe', 'kilometraje', 'estacion'])
    elif 'documento' in bajo:
        campos_base.extend(['operador o unidad', 'tipo de documento', 'fecha vencimiento', 'archivo'])
    elif 'mantenimiento' in bajo:
        campos_base.extend(['unidad', 'tipo de servicio', 'kilometraje', 'taller', 'costo estimado'])
    elif es_integracion:
        campos_base = [
            'sistema externo',
            'tipo de conexion',
            'url base',
            'endpoint principal',
            'metodo HTTP',
            'modulo destino',
            'evento disparador',
            'mapeo de datos',
            'reglas de validacion',
            'frecuencia de sincronizacion',
        ]
    elif 'incidencia' in bajo or 'siniestro' in bajo:
        campos_base.extend(['unidad', 'operador', 'ubicacion', 'tipo de evento', 'evidencia'])
    elif es_portal_operador:
        campos_base = [
            'empresa',
            'aceptar viaje',
            'validar codigo',
            'checklist preoperativo',
            'bitacora de viaje',
            'gastos de viaje',
            'documentos',
            'evidencias fotograficas',
            'confirmar salida',
            'confirmar llegada con cliente',
            'confirmar regreso',
        ]
    if es_rendimiento_diesel:
        campos_base = [
            'carga diesel base',
            'litros foraneos / externos',
            'ticket foraneo',
            'archivo o foto del ticket',
            'importe de recarga externa',
            'proveedor / estacion externa',
            'observaciones',
        ]

    acciones = ['crear registro', 'editar registro', 'cambiar estatus', 'exportar Excel']
    if es_plantilla:
        acciones.extend(['duplicar plantilla', 'marcar checklist completo'])
    if es_conexion or es_integracion:
        acciones.extend(['consultar datos relacionados', 'enviar a modulo conectado'])
    if es_portal_operador:
        acciones = [
            'activar o desactivar secciones del portal por empresa',
            'definir checklist obligatorio',
            'definir fotos y documentos obligatorios',
            'definir flujo de viaje del operador',
            'definir reglas para aceptar, rechazar, salir, llegar y regresar',
            'mantener bitacora de configuracion',
        ]
    if es_rendimiento_diesel:
        acciones = [
            'capturar litros externos por viaje o carga diesel',
            'capturar numero de ticket externo',
            'adjuntar foto o archivo del ticket',
            'sumar litros externos al rendimiento fisico',
            'marcar recargas externas pendientes de comprobar',
            'exportar rendimiento con diesel interno y externo',
        ]
    if es_integracion:
        acciones = [
            'crear conector externo inactivo',
            'definir mapeo de datos antes de activar',
            'validar payload de entrada',
            'registrar bitacora de sincronizacion',
            'alimentar modulo destino solo con datos aprobados',
            'notificar errores de integracion al Admin maestro',
        ]

    permisos = [
        f'view_{nombre.lower().replace(" ", "_")}',
        f'add_{nombre.lower().replace(" ", "_")}',
        f'change_{nombre.lower().replace(" ", "_")}',
        f'delete_{nombre.lower().replace(" ", "_")}',
        'can_approve_configuracion_ia',
    ]

    propuesta = PropuestaModuloIA.objects.create(
        solicitud_original=pregunta,
        nombre_modulo=nombre,
        descripcion='Propuesta generada por la IA Administradora. No ejecuta cambios hasta aprobacion.',
        objetivo=(
            'Configurar la aplicacion de operadores por empresa sin tocar el portal actual hasta que el administrador apruebe.'
            if es_portal_operador
            else (
                'Preparar una integracion externa revisable, con conector inactivo, mapeo pendiente y bitacora antes de activar llamadas reales.'
                if es_integracion
                else 'Convertir la solicitud en una estructura revisable para el ERP antes de crear codigo o configuracion real.'
            )
        ),
        usuarios_destino=lista_texto_ia(
            ['Admin maestro', 'Administrador de empresa', 'Operadores']
            if es_portal_operador
            else (
                ['Admin maestro', 'Administrador de empresa', 'Responsable de sistemas', 'Responsable del modulo destino']
                if es_integracion
                else ['Administrador', 'Responsable del area', 'Usuarios con permiso del modulo']
            )
        ),
        campos_requeridos=lista_texto_ia(campos_base),
        campos_opcionales=lista_texto_ia(
            [
                'foto de unidad obligatoria',
                'foto de remolque obligatoria',
                'foto de dolly obligatoria',
                'evidencia de entrega',
                'firma o nombre de quien recibe',
                'ubicacion GPS',
            ]
            if es_portal_operador
            else (
                ['headers permitidos', 'ejemplo de payload', 'campo llave externa', 'modo prueba', 'reintentos', 'webhook de respuesta']
                if es_integracion
                else ['archivo o foto', 'comentarios internos', 'fecha de cierre', 'usuario que autoriza']
            )
        ),
        pestanas=lista_texto_ia([
            'Configuracion general',
            'Checklist',
            'Evidencias y documentos',
            'Flujo del operador',
            'Bitacora',
        ] if es_portal_operador else ([
            'Configuracion API',
            'Mapeo de datos',
            'Pruebas y bitacora',
        ] if es_integracion else [
            'Datos generales',
            'Documentos y evidencias' if es_plantilla or 'documento' in bajo else 'Seguimiento',
            'Bitacora',
        ] if not es_pestana else ['Nueva pestana solicitada', 'Bitacora'])),
        acciones=lista_texto_ia(acciones),
        permisos=lista_texto_ia(permisos),
        conexiones=lista_texto_ia([
            'Empresas',
            'Operadores',
            'Programacion Unidades y Operadores',
            'Avisos WhatsApp/SMS',
            'Vigilancia',
            'Gastos y Liquidaciones',
        ] if es_portal_operador else ([
            sistema_externo_desde_solicitud_ia(pregunta),
            modulo_destino_integracion_ia(pregunta),
            'Flujos entre modulos IA',
            'Bitacora conectores externos IA',
            'Notificaciones ERP',
        ] if es_integracion else [
            'Operadores',
            'Unidades',
            'Viajes / Programacion',
            'Liquidaciones si afecta costos',
        ])),
        reportes=lista_texto_ia(
            ['configuraciones por empresa', 'acciones obligatorias por operador', 'cumplimiento de checklist', 'evidencias pendientes']
            if es_portal_operador
            else (
                ['sincronizaciones recibidas', 'errores de API', 'registros alimentados por modulo', 'conectores activos/inactivos']
                if es_integracion
                else ['lista filtrable', 'detalle individual', 'exportacion Excel', 'resumen por estatus']
            )
        ),
        reglas_validacion=lista_texto_ia([
            'no dejar salir si no acepta el viaje',
            'no dejar avanzar si falta codigo cuando este activo',
            'pedir fotos obligatorias segun empresa',
            'registrar usuario, fecha y empresa en cada cambio',
        ] if es_portal_operador else [
            'no activar sin URL, endpoint, autenticacion y prueba exitosa' if es_integracion else 'no permitir guardar sin campos obligatorios',
            'no guardar secretos o tokens en texto libre' if es_integracion else 'registrar usuario y fecha en cada cambio',
            'validar mapeo antes de alimentar modulos reales' if es_integracion else 'evitar duplicados por folio o recurso activo',
        ] if es_integracion else [
            'no permitir guardar sin campos obligatorios',
            'registrar usuario y fecha en cada cambio',
            'evitar duplicados por folio o recurso activo',
        ]),
        semaforos=lista_texto_ia(['verde: correcto', 'amarillo: requiere revision', 'rojo: bloqueado o vencido']),
        requiere_archivos=es_portal_operador or es_rendimiento_diesel or es_integracion or es_plantilla or 'foto' in bajo or 'documento' in bajo or 'ticket' in bajo,
        requiere_migracion=True,
        archivos_estimados=lista_texto_ia([
            'core/models.py',
            'core/admin.py',
            'core/templates/core/operador',
            'configuracion por empresa',
        ] if es_portal_operador else [
            'core/models.py',
            'core/admin.py',
            'core/forms.py',
            'core/views.py',
            'core/urls.py',
            'templates del sitio normal',
            'nueva migracion',
        ]),
        riesgos=lista_texto_ia([
            'requiere aprobacion antes de tocar codigo',
            'si se agregan modelos reales habra migracion',
            'debe respetar permisos y no modificar datos existentes',
            'el portal actual seguira igual hasta aplicar configuracion por empresa',
        ]),
        vista_previa=(
            f'Modulo: {nombre}\n'
            + (
                'Pantalla principal: configuracion del Portal de Operadores por empresa.\n'
                'Detalle: secciones activas, checklist, evidencias, flujo, validaciones y bitacora.\n'
                if es_portal_operador
                else (
                    'Pantalla principal: conector externo, mapeo de datos, pruebas y bitacora.\n'
                    'Detalle: URL, endpoint, autenticacion pendiente, modulo destino, reglas y errores.\n'
                    if es_integracion
                    else 'Pantalla principal: tabla con filtros por estatus, fecha y responsable.\n'
                    'Detalle: datos generales, evidencias, acciones permitidas y bitacora.\n'
                )
            )
            + 'Estado actual: propuesta pendiente de aprobacion.'
        ),
        usuario_solicito=request.user,
        bitacora=f'{timezone.now():%Y-%m-%d %H:%M} - Propuesta creada desde Asistente IA Admin por {request.user}.',
    )
    conector = crear_conector_externo_ia(request, pregunta, propuesta=propuesta) if es_integracion else None
    admin_url = reverse('admin:core_propuestamoduloia_change', args=[propuesta.pk])
    conector_url = reverse('admin:core_conectorexternoia_change', args=[conector.pk]) if conector else ''
    return (
        'PROPUESTA CREADA, SIN EJECUTAR CAMBIOS.\n\n'
        f'Propuesta: #{propuesta.pk} - {propuesta.nombre_modulo}\n'
        f'Estado: {propuesta.estado}\n\n'
        + (
            f'Conector externo borrador: #{conector.pk} - {conector.nombre}\n'
            f'Estado conector: {"Activo" if conector.activo else "Inactivo / pendiente de prueba"}\n'
            f'Abrir conector: {conector_url}\n\n'
            if conector
            else ''
        )
        +
        'Revise la estructura propuesta:\n'
        f'{propuesta.vista_previa}\n\n'
        'Antes de crear codigo real, el administrador debe abrir la propuesta, revisar campos, permisos, riesgos y aprobarla.\n'
        f'Abrir propuesta: {admin_url}'
    ), propuesta


def ejecutar_accion_admin_ia(request, tipo_consulta, pregunta):
    if not request.user.is_superuser:
        return None
    configuracion = configurar_modulos_empresa_ia(request, pregunta)
    if configuracion:
        return configuracion
    propuesta = crear_propuesta_modulo_ia(request, pregunta)
    if propuesta:
        return propuesta
    aprendizaje = aprender_caso_operacion_ia(request, pregunta)
    if aprendizaje:
        return aprendizaje
    notificacion = crear_notificacion_temporal_ia(request, pregunta)
    if notificacion:
        return notificacion
    reporte = reporte_rapido_ia(pregunta)
    if reporte:
        return reporte
    operativa = respuesta_operativa_por_experiencia_ia(pregunta)
    if operativa:
        return operativa
    texto = (pregunta or '').strip()
    bajo = texto.lower()
    User = get_user_model()
    quiere_usuario = 'usuario' in bajo or 'user' in bajo
    quiere_crear = any(palabra in bajo for palabra in ('crear', 'alta', 'generar'))
    quiere_quitar = any(palabra in bajo for palabra in ('quitar', 'remover', 'retirar'))
    quiere_dar = any(palabra in bajo for palabra in ('dar', 'asignar', 'poner', 'agregar'))

    if quiere_crear and quiere_usuario:
        username = valor_comando_ia(texto, ('usuario', 'username', 'user'))
        if not username:
            palabras = texto.split()
            if 'usuario' in bajo:
                try:
                    idx = [p.lower() for p in palabras].index('usuario')
                    username = palabras[idx + 1]
                except (ValueError, IndexError):
                    username = ''
        if not username:
            return (
                'Para crear un usuario necesito el nombre de usuario.\n\n'
                'Ejemplo:\n'
                'crear usuario usuario=ventas_1 nombre=Juan Perez correo=juan@empresa.com grupo=Ventas'
            )
        password = valor_comando_ia(texto, ('password', 'contrasena', 'contraseña')) or password_temporal_ia()
        correo = valor_comando_ia(texto, ('correo', 'email'))
        nombre = valor_comando_ia(texto, ('nombre', 'name'))
        grupo_nombre = valor_comando_ia(texto, ('grupo', 'group'))
        user, creado = User.objects.get_or_create(username=username)
        user.email = correo or user.email
        if nombre:
            partes = nombre.split()
            user.first_name = partes[0]
            user.last_name = ' '.join(partes[1:])
        user.is_active = True
        user.is_staff = 'sin staff' not in bajo
        user.is_superuser = False
        user.set_password(password)
        user.save()
        grupo = grupo_por_nombre_ia(grupo_nombre)
        grupo_msg = 'Sin grupo asignado.'
        if grupo:
            user.groups.add(grupo)
            grupo_msg = f'Grupo asignado: {grupo.name}.'
        elif grupo_nombre:
            grupo_msg = f'No encontre el grupo "{grupo_nombre}". El usuario quedo sin ese grupo.'
        return (
            'ACCION EJECUTADA: usuario creado/actualizado.\n\n'
            f'Usuario: {user.username}\n'
            f'Nombre: {user.get_full_name() or "-"}\n'
            f'Correo: {user.email or "-"}\n'
            f'Contrasena temporal: {password}\n'
            f'Activo: {user.is_active}\n'
            f'Staff/Admin Django: {user.is_staff}\n'
            f'Superusuario: {user.is_superuser}\n'
            f'{grupo_msg}\n\n'
            'Texto listo para enviar por correo:\n'
            f'{texto_correo_usuario_ia(user, password)}'
        )

    if quiere_usuario and 'grupo' in bajo and (quiere_dar or quiere_quitar):
        username = valor_comando_ia(texto, ('usuario', 'username', 'user'))
        grupo_nombre = valor_comando_ia(texto, ('grupo', 'group'))
        user = User.objects.filter(username=username).first()
        grupo = grupo_por_nombre_ia(grupo_nombre)
        if not user or not grupo:
            return (
                'No pude aplicar el grupo porque falta usuario o grupo valido.\n\n'
                'Ejemplo:\n'
                'asignar grupo usuario=ventas_1 grupo=Ventas\n'
                'quitar grupo usuario=ventas_1 grupo=Ventas'
            )
        if quiere_quitar:
            user.groups.remove(grupo)
            accion = 'quitado'
        else:
            user.groups.add(grupo)
            accion = 'asignado'
        return (
            f'ACCION EJECUTADA: grupo {accion}.\n\n'
            f'Usuario: {user.username}\n'
            f'Grupo: {grupo.name}\n'
            f'Grupos actuales: {", ".join(user.groups.values_list("name", flat=True)) or "Sin grupos"}'
        )

    if quiere_usuario and 'permiso' in bajo and (quiere_dar or quiere_quitar):
        username = valor_comando_ia(texto, ('usuario', 'username', 'user'))
        permiso_codigo = valor_comando_ia(texto, ('permiso', 'permission'))
        user = User.objects.filter(username=username).first()
        permiso = permiso_por_codigo_ia(permiso_codigo)
        if not user or not permiso:
            return (
                'No pude aplicar el permiso porque falta usuario o permiso valido.\n\n'
                'Usa permiso con formato app.codename.\n'
                'Ejemplo:\n'
                'dar permiso usuario=ventas_1 permiso=core.view_venta\n'
                'quitar permiso usuario=ventas_1 permiso=core.change_venta'
            )
        if quiere_quitar:
            user.user_permissions.remove(permiso)
            accion = 'quitado'
        else:
            user.user_permissions.add(permiso)
            accion = 'asignado'
        return (
            f'ACCION EJECUTADA: permiso {accion}.\n\n'
            f'Usuario: {user.username}\n'
            f'Permiso: {permiso.content_type.app_label}.{permiso.codename}\n'
            'Recomendacion: para ERP operativo es mas ordenado usar grupos antes que permisos sueltos.'
        )

    if quiere_usuario and any(palabra in bajo for palabra in ('desactivar', 'bloquear acceso', 'activar')):
        username = valor_comando_ia(texto, ('usuario', 'username', 'user'))
        user = User.objects.filter(username=username).first()
        if not user:
            return 'No encontre ese usuario. Ejemplo: desactivar usuario usuario=ventas_1'
        user.is_active = 'desactivar' not in bajo and 'bloquear acceso' not in bajo
        user.save(update_fields=['is_active'])
        return (
            'ACCION EJECUTADA: estado de usuario actualizado.\n\n'
            f'Usuario: {user.username}\n'
            f'Activo: {user.is_active}'
        )

    return None


def respuesta_asistente_admin_ia(tipo_consulta, pregunta):
    pregunta_normalizada = (pregunta or '').lower()
    User = get_user_model()
    resumen = resumen_operativo_admin_ia()
    grupos = Group.objects.count()
    usuarios_staff = User.objects.filter(is_staff=True, is_superuser=False).count()
    destinos_sin_costo = Destino.objects.filter(costo_viaje__isnull=True).count()
    operadores_docs = Operador.objects.filter(
        licencia_federal=True,
        medico_actualizado=True,
        licencia_estatal=True,
        bloqueado=False,
    ).count()
    pendientes_remolque = ProgramacionRemolque.objects.filter(
        programaciones_unidad_principales__isnull=True,
        programaciones_unidad_como_remolque_1__isnull=True,
        programaciones_unidad_como_remolque_2__isnull=True,
    ).count()
    lineas = [
        'Asistente IA Admin - lectura directiva del ERP:',
        '',
        f'- Ventas/programaciones con remolque pendientes de unidad: {pendientes_remolque}.',
        f'- Viajes activos: {resumen["programaciones_unidad_activas"]}.',
        f'- Unidades disponibles: {resumen["unidades_disponibles"]}. Remolques disponibles: {resumen["remolques_disponibles"]}. Dollys disponibles: {resumen["dollys_disponibles"]}.',
        f'- Operadores disponibles: {resumen["operadores_disponibles"]}. Operadores bloqueados: {resumen["operadores_bloqueados"]}.',
        f'- Operadores con documentos base completos y sin bloqueo: {operadores_docs}.',
        f'- Usuarios staff no superusuarios: {usuarios_staff}. Grupos creados: {grupos}.',
        f'- Destinos sin costo de viaje capturado: {destinos_sin_costo}.',
        '',
    ]
    acciones_prioridad = []
    if resumen['operadores_disponibles'] == 0:
        acciones_prioridad.append(
            'No hay operadores disponibles. Revisa operadores bloqueados, documentos, viajes activos y liquidaciones pendientes antes de programar mas viajes.'
        )
    if resumen['unidades_disponibles'] == 0:
        acciones_prioridad.append(
            'No hay unidades disponibles. Revisa disponibilidad, vigilancia, taller, recolecta y viajes activos.'
        )
    if resumen['remolques_disponibles'] == 0:
        acciones_prioridad.append(
            'No hay remolques disponibles. Revisa almacenes, vigilancia, recolecta y remolques ocupados.'
        )
    if pendientes_remolque:
        acciones_prioridad.append(
            f'Hay {pendientes_remolque} programacion(es) con remolque pendiente(s) de asignar unidad y operador.'
        )
    if destinos_sin_costo:
        acciones_prioridad.append(
            f'Hay {destinos_sin_costo} destino(s) sin costo de viaje. Completa esos costos para que nomina, liquidaciones y analisis sean confiables.'
        )
    if usuarios_staff == 0:
        acciones_prioridad.append(
            'No hay usuarios staff operativos. Si las areas van a entrar al Admin, crea usuarios staff sin superusuario y asigna grupos.'
        )
    if acciones_prioridad:
        lineas.extend([
            'Siguiente accion recomendada:',
            *[f'- {accion}' for accion in acciones_prioridad],
            '',
            'Nota IA:',
            '- Esto no bloquea crear propuestas de modulos nuevos; solo avisa que para operar y recomendar bien necesita catalogos y datos base completos.',
            '',
        ])
    if 'usuario' in pregunta_normalizada or 'grupo' in pregunta_normalizada or 'permiso' in pregunta_normalizada or tipo_consulta == ConsultaAdminIA.TipoConsulta.USUARIOS:
        lineas.extend([
            'Recomendacion de usuarios y permisos:',
            '- Mantener un solo superusuario administrador.',
            '- Los usuarios operativos deben estar activos, staff si entran al Admin, y sin superusuario.',
            '- Usa grupos por area: Ventas, Almacen de huevo, Programacion, Vigilancia, Direccion, Estacion Diesel, Gestoria e Inteligencia Artificial.',
            '- Si un usuario ve demasiado, revisa primero su grupo antes de tocar permisos individuales.',
            '- Para reconstruir grupos base usa el comando configurar_grupos_erp y despues asigna usuarios desde Admin.',
            '',
        ])
    if 'program' in pregunta_normalizada or 'unidad' in pregunta_normalizada or 'operador' in pregunta_normalizada or tipo_consulta == ConsultaAdminIA.TipoConsulta.PROGRAMACION:
        lineas.extend([
            'Recomendacion de programacion:',
            '- Primero programa desde Ventas y Programacion Remolques; no captures viajes desde Historico.',
            '- Para Sencillo: 1 unidad con permiso federal, 1 remolque, sin dolly.',
            '- Para Full: unidad con permiso Full, 2 remolques y 1 dolly.',
            '- No asignes operador bloqueado, sin documentos, con liquidaciones pendientes o que ya no convenga por balance semanal.',
            '- Revisa la IA de Programacion Unidades y Operadores para elegir con disponibilidad real.',
            '',
        ])
    if 'costo' in pregunta_normalizada or 'beneficio' in pregunta_normalizada or 'nomina' in pregunta_normalizada or 'rendimiento' in pregunta_normalizada or tipo_consulta == ConsultaAdminIA.TipoConsulta.COSTOS:
        lineas.extend([
            'Recomendacion costo-beneficio:',
            '- Completa costo del viaje en Destinos; de ahi sale Nomina y analisis semanal.',
            '- Cruza Rendimiento con Estacion Diesel y ECM para detectar unidades caras por bajo rendimiento.',
            '- Si un operador acumula mas ingreso que el promedio semanal, balancea viajes chicos/medianos/grandes con otro operador disponible.',
            '- Los descuentos o premios deben venir del modulo Rendimiento, no capturarse como ocurrencia en Nomina.',
            '',
        ])
    if 'operador' in pregunta_normalizada or tipo_consulta == ConsultaAdminIA.TipoConsulta.OPERADORES:
        lineas.extend([
            'Recomendacion operadores:',
            '- Mantén telefono, usuario relacionado y documentos al dia para que el portal funcione.',
            '- Un operador debe aceptar viaje para contar asistencia y activar seguimiento.',
            '- Si reporta checklist malo, accidente, liquidacion pendiente o bloqueo, Programacion debe buscar otra opcion.',
            '- Usa el portal del operador para gastos, checklist, bitacora y avisos; no dupliques datos a mano.',
            '',
        ])
    if 'mensaje' in pregunta_normalizada or 'notifica' in pregunta_normalizada:
        lineas.extend([
            'Mensajes y notificaciones:',
            '- Escribe el destinatario y el mensaje en esta pantalla para dejarlo registrado.',
            '- Para operadores, usa mensajes claros: que accion debe hacer, fecha limite y modulo donde debe responder.',
            '- Para usuarios de area, usa responsable, prioridad y seguimiento con Alertas IA.',
            '',
        ])
    lineas.extend([
        'Mi consejo directivo:',
        'No cambies el flujo por prisa. Alimenta bien catalogos, costos, documentos, diesel, ECM y bitacora; despues la IA podra recomendar mejor viajes, operadores, costos y riesgos.',
    ])
    return '\n'.join(lineas)


def asistente_ia_admin_view(request):
    User = get_user_model()
    es_compacto = request.GET.get('compact') == '1'
    if request.method == 'POST':
        pregunta = request.POST.get('pregunta', '').strip()
        tipo_consulta = request.POST.get('tipo_consulta') or ConsultaAdminIA.TipoConsulta.SISTEMA
        destinatario_usuario_id = request.POST.get('destinatario_usuario') or None
        destinatario_operador_id = request.POST.get('destinatario_operador') or None
        mensaje_destino = request.POST.get('mensaje_para_destinatario', '').strip()
        if not pregunta and not mensaje_destino:
            messages.error(request, 'Escribe una pregunta o un mensaje para guardar.')
            return redirect(f'{reverse("admin:asistente_ia_admin")}?compact=1' if es_compacto else 'admin:asistente_ia_admin')
        resultado_ia = ejecutar_accion_admin_ia(request, tipo_consulta, pregunta or mensaje_destino)
        propuesta_generada = None
        if isinstance(resultado_ia, tuple):
            respuesta, propuesta_generada = resultado_ia
        else:
            respuesta = resultado_ia
        if not respuesta:
            respuesta = respuesta_asistente_admin_ia(tipo_consulta, pregunta or mensaje_destino)
        consulta = ConsultaAdminIA.objects.create(
            tipo_consulta=tipo_consulta,
            pregunta=pregunta or 'Mensaje administrativo',
            respuesta=respuesta,
            destinatario_usuario_id=destinatario_usuario_id,
            destinatario_operador_id=destinatario_operador_id,
            mensaje_para_destinatario=mensaje_destino,
            usuario_creo=request.user,
        )
        if propuesta_generada:
            propuesta_generada.consulta = consulta
            propuesta_generada.save(update_fields=['consulta'])
        if mensaje_destino:
            responsable = ''
            if consulta.destinatario_operador_id:
                responsable = consulta.destinatario_operador.nombre
            elif consulta.destinatario_usuario_id:
                responsable = consulta.destinatario_usuario.username
            AlertaIA.objects.create(
                modulo='Asistente IA Admin',
                responsable=responsable,
                prioridad=AlertaIA.Prioridad.MEDIA,
                mensaje=mensaje_destino,
                usuario_creo=request.user,
            )
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({
                'ok': True,
                'pregunta': consulta.pregunta,
                'tipo_consulta': consulta.tipo_consulta,
                'respuesta': consulta.respuesta,
            })
        messages.success(request, 'Consulta IA guardada.')
        return redirect(f'{reverse("admin:asistente_ia_admin")}?compact=1' if es_compacto else 'admin:asistente_ia_admin')
    contexto = {
        'title': 'Asistente IA Admin',
        'tipos_consulta': ConsultaAdminIA.TipoConsulta.choices,
        'consultas': ConsultaAdminIA.objects.select_related(
            'usuario_creo',
            'destinatario_usuario',
            'destinatario_operador',
        )[:10],
        'usuarios': User.objects.order_by('username'),
        'operadores': Operador.objects.order_by('nombre'),
        'propuestas_modulos': PropuestaModuloIA.objects.select_related('usuario_solicito', 'usuario_aprobo')[:8],
        'resumen': resumen_operativo_admin_ia(),
        'compacto': es_compacto,
    }
    template = 'admin/asistente_ia_compacto.html' if contexto['compacto'] else 'admin/asistente_ia.html'
    return render(request, template, contexto)


@admin.register(EmpresaLogo)
class EmpresaLogoAdmin(admin.ModelAdmin):
    list_display = ('nombre_empresa', 'activo', 'fecha_creacion')
    search_fields = ('nombre_empresa',)
    list_filter = ('activo', 'fecha_creacion')
    ordering = ('-activo', 'nombre_empresa')


@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'nombre_comercial', 'rfc', 'regimen_fiscal', 'activa', 'administrador_maestro', 'fecha_creacion')
    search_fields = ('nombre', 'nombre_comercial', 'rfc', 'regimen_fiscal', 'administrador_maestro__username')
    list_filter = ('activa', 'timbrar_pruebas', 'usuarios_inactivos', 'fecha_creacion')
    filter_horizontal = ('usuarios',)
    readonly_fields = ('fecha_creacion',)
    ordering = ('nombre',)
    fieldsets = (
        ('Empresa', {
            'fields': ('nombre', 'nombre_comercial', 'rfc', 'registro_patronal', 'regimen_fiscal', 'retencion_iva', 'activa'),
        }),
        ('Domicilio fiscal', {
            'fields': ('pais', 'codigo_postal', 'estado', 'municipio', 'localidad', 'colonia', 'calle', 'numero_exterior', 'numero_interior', 'telefonos'),
        }),
        ('Timbrado / servicios web', {
            'fields': ('usuario_timbrado', 'password_timbrado', 'api_key_timbrado', 'timbrar_pruebas', 'varios_centros_imss'),
        }),
        ('Seguridad usuarios', {
            'fields': ('solicitar_cambio_password', 'dias_cambio_password', 'usuarios_inactivos'),
        }),
        ('Imagen corporativa', {
            'fields': ('logo', 'color_encabezado', 'color_pie_pagina'),
        }),
        ('Acceso', {
            'fields': ('administrador_maestro', 'usuarios', 'fecha_creacion'),
        }),
    )


@admin.register(PaisERP)
class PaisERPAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'moneda', 'origen_mercancia', 'activo')
    search_fields = ('codigo', 'nombre', 'moneda')
    list_filter = ('moneda', 'origen_mercancia', 'activo')
    ordering = ('codigo',)


@admin.register(EstadoERP)
class EstadoERPAdmin(admin.ModelAdmin):
    list_display = ('pais', 'codigo', 'nombre', 'abreviacion', 'activo')
    search_fields = ('pais__codigo', 'pais__nombre', 'codigo', 'nombre', 'abreviacion')
    list_filter = ('pais', 'activo')
    ordering = ('pais__codigo', 'codigo')


@admin.register(CuentaCorreoERP)
class CuentaCorreoERPAdmin(admin.ModelAdmin):
    list_display = ('empresa', 'tipo_cuenta', 'servidor', 'puerto', 'usuario', 'seguridad', 'activo', 'fecha_actualizacion')
    search_fields = ('empresa__nombre', 'tipo_cuenta', 'servidor', 'usuario', 'correo_respuesta')
    list_filter = ('tipo_cuenta', 'seguridad', 'activo')
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion', 'actualizado_por')
    ordering = ('empresa__nombre', 'tipo_cuenta')

    def save_model(self, request, obj, form, change):
        obj.actualizado_por = request.user
        super().save_model(request, obj, form, change)


@admin.register(PlantillaCorreoERP)
class PlantillaCorreoERPAdmin(admin.ModelAdmin):
    list_display = ('empresa', 'codigo', 'descripcion', 'tipo', 'activa', 'fecha_actualizacion')
    search_fields = ('empresa__nombre', 'codigo', 'descripcion', 'asunto', 'contenido_html')
    list_filter = ('tipo', 'activa')
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion', 'actualizado_por')
    ordering = ('empresa__nombre', 'codigo')

    def save_model(self, request, obj, form, change):
        obj.actualizado_por = request.user
        super().save_model(request, obj, form, change)


class MemoERPAtencionInline(admin.TabularInline):
    model = MemoERPAtencion
    extra = 0
    readonly_fields = ('fecha_atencion',)


@admin.register(MemoERP)
class MemoERPAdmin(admin.ModelAdmin):
    list_display = ('fecha_inicio', 'hora_inicio', 'solicitante', 'activa', 'creado_por', 'fecha_creacion')
    search_fields = ('descripcion', 'solicitante__username', 'creado_por__username')
    list_filter = ('activa', 'fecha_inicio')
    filter_horizontal = ('usuarios_destino',)
    readonly_fields = ('fecha_creacion', 'creado_por')
    inlines = [MemoERPAtencionInline]
    ordering = ('-fecha_inicio', '-fecha_creacion')

    def save_model(self, request, obj, form, change):
        if not obj.creado_por_id:
            obj.creado_por = request.user
        super().save_model(request, obj, form, change)


@admin.register(MemoERPAtencion)
class MemoERPAtencionAdmin(admin.ModelAdmin):
    list_display = ('memo', 'usuario', 'fecha_atencion')
    search_fields = ('memo__descripcion', 'usuario__username', 'comentarios')
    list_filter = ('fecha_atencion',)
    readonly_fields = ('fecha_atencion',)


@admin.register(ConfiguracionPortalOperador)
class ConfiguracionPortalOperadorAdmin(admin.ModelAdmin):
    list_display = (
        'empresa',
        'activo',
        'aceptar_viaje',
        'validar_codigo',
        'checklist_preoperativo',
        'bitacora_viaje',
        'gastos_viaje',
        'evidencias_fotos',
        'fecha_actualizacion',
    )
    search_fields = ('empresa__nombre', 'empresa__nombre_comercial', 'observaciones')
    list_filter = (
        'activo',
        'aceptar_viaje',
        'validar_codigo',
        'checklist_preoperativo',
        'bitacora_viaje',
        'gastos_viaje',
        'evidencias_fotos',
    )
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion', 'actualizado_por')
    fieldsets = (
        ('Empresa', {
            'fields': ('empresa', 'activo', 'observaciones'),
        }),
        ('Flujo del operador', {
            'fields': (
                'aceptar_viaje',
                'validar_codigo',
                'confirmar_salida',
                'confirmar_llegada_cliente',
                'confirmar_regreso',
                'permitir_rechazo_viaje',
            ),
        }),
        ('Secciones visibles', {
            'fields': (
                'checklist_preoperativo',
                'bitacora_viaje',
                'gastos_viaje',
                'evidencias_fotos',
                'documentos',
            ),
        }),
        ('Evidencias obligatorias', {
            'fields': (
                'requiere_foto_unidad',
                'requiere_foto_remolque',
                'requiere_foto_dolly',
                'requiere_evidencia_entrega',
            ),
        }),
        ('Configuracion avanzada', {
            'fields': ('checklist_config', 'evidencias_config', 'flujo_config', 'reglas_validacion'),
        }),
        ('Auditoria', {
            'fields': ('actualizado_por', 'fecha_creacion', 'fecha_actualizacion'),
        }),
    )
    ordering = ('empresa__nombre',)

    def save_model(self, request, obj, form, change):
        obj.actualizado_por = request.user
        super().save_model(request, obj, form, change)


@admin.register(ConfiguracionModuloEmpresa)
class ConfiguracionModuloEmpresaAdmin(admin.ModelAdmin):
    list_display = (
        'empresa',
        'modulo',
        'nombre_visible',
        'activo',
        'usa_portal_operador',
        'usa_gps',
        'requiere_carta_porte',
        'requiere_factura',
        'bloquea_salida',
        'fecha_actualizacion',
    )
    search_fields = ('empresa__nombre', 'empresa__nombre_comercial', 'modulo', 'nombre_visible', 'observaciones')
    list_filter = (
        'activo',
        'modulo',
        'usa_portal_operador',
        'usa_gps',
        'requiere_carta_porte',
        'requiere_factura',
        'bloquea_salida',
    )
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion', 'actualizado_por')
    ordering = ('empresa__nombre', 'orden', 'modulo')
    fieldsets = (
        ('Modulo', {
            'fields': ('empresa', 'modulo', 'nombre_visible', 'activo', 'orden'),
        }),
        ('Reglas operativas', {
            'fields': (
                'usa_portal_operador',
                'usa_gps',
                'requiere_carta_porte',
                'requiere_factura',
                'obligatorio_para_salida',
                'bloquea_salida',
                'permite_excepcion',
            ),
        }),
        ('Configuracion avanzada', {
            'fields': ('configuracion_json', 'observaciones'),
        }),
        ('Auditoria', {
            'fields': ('actualizado_por', 'fecha_creacion', 'fecha_actualizacion'),
        }),
    )

    def save_model(self, request, obj, form, change):
        obj.actualizado_por = request.user
        if not obj.nombre_visible:
            obj.nombre_visible = obj.get_modulo_display()
        super().save_model(request, obj, form, change)


class AlertaIAAdmin(admin.ModelAdmin):
    list_display = ('fecha_creacion', 'modulo', 'responsable', 'prioridad', 'atendida', 'mensaje_corto')
    search_fields = ('modulo', 'responsable', 'mensaje')
    list_filter = ('prioridad', 'atendida', 'modulo', 'fecha_creacion')
    readonly_fields = ('fecha_creacion',)
    ordering = ('atendida', '-fecha_creacion')

    @admin.display(description='Mensaje')
    def mensaje_corto(self, obj):
        return obj.mensaje[:100]


@admin.register(TipoCambioDiario)
class TipoCambioDiarioAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'moneda', 'tipo_cambio', 'fuente', 'capturado_por', 'fecha_creacion')
    search_fields = ('moneda', 'fuente', 'observaciones', 'capturado_por__username')
    list_filter = ('moneda', 'fecha')
    readonly_fields = ('fecha_creacion', 'capturado_por')
    ordering = ('-fecha', 'moneda')

    def save_model(self, request, obj, form, change):
        if not obj.capturado_por_id:
            obj.capturado_por = request.user
        super().save_model(request, obj, form, change)


@admin.register(AvisoInicioERP)
class AvisoInicioERPAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'tipo', 'activo', 'mostrar_desde', 'mostrar_hasta', 'modulo_destino', 'creado_por')
    search_fields = ('titulo', 'mensaje', 'modulo_destino')
    list_filter = ('activo', 'tipo', 'mostrar_desde', 'mostrar_hasta')
    readonly_fields = ('fecha_creacion', 'creado_por')
    ordering = ('-mostrar_desde', '-fecha_creacion')

    def save_model(self, request, obj, form, change):
        if not obj.creado_por_id:
            obj.creado_por = request.user
        super().save_model(request, obj, form, change)


@admin.register(AvisoInicioERPLeido)
class AvisoInicioERPLeidoAdmin(admin.ModelAdmin):
    list_display = ('aviso', 'usuario', 'no_volver_mostrar', 'fecha_lectura')
    search_fields = ('aviso__titulo', 'usuario__username')
    list_filter = ('no_volver_mostrar', 'fecha_lectura')
    readonly_fields = ('fecha_lectura',)
    ordering = ('-fecha_lectura',)


class ConsultaAdminIAAdmin(admin.ModelAdmin):
    list_display = (
        'fecha_creacion',
        'tipo_consulta',
        'usuario_creo',
        'destinatario_usuario',
        'destinatario_operador',
        'pregunta_corta',
    )
    search_fields = (
        'pregunta',
        'respuesta',
        'mensaje_para_destinatario',
        'usuario_creo__username',
        'destinatario_usuario__username',
        'destinatario_operador__nombre',
    )
    list_filter = ('tipo_consulta', 'fecha_creacion')
    readonly_fields = ('fecha_creacion', 'usuario_creo', 'respuesta')
    ordering = ('-fecha_creacion',)

    @admin.display(description='Pregunta')
    def pregunta_corta(self, obj):
        return obj.pregunta[:120]

    def save_model(self, request, obj, form, change):
        if not obj.usuario_creo_id:
            obj.usuario_creo = request.user
        if not obj.respuesta:
            obj.respuesta = respuesta_asistente_admin_ia(obj.tipo_consulta, obj.pregunta)
        super().save_model(request, obj, form, change)


@admin.register(PropuestaModuloIA)
class PropuestaModuloIAAdmin(admin.ModelAdmin):
    list_display = (
        'fecha_creacion',
        'nombre_modulo',
        'estado',
        'usuario_solicito',
        'usuario_aprobo',
        'fecha_decision',
        'requiere_migracion',
        'exportacion_excel',
    )
    search_fields = (
        'nombre_modulo',
        'solicitud_original',
        'descripcion',
        'objetivo',
        'campos_requeridos',
        'acciones',
        'conexiones',
        'bitacora',
    )
    list_filter = ('estado', 'requiere_migracion', 'exportacion_excel', 'fecha_creacion', 'fecha_decision')
    readonly_fields = (
        'fecha_creacion',
        'fecha_decision',
        'usuario_solicito',
        'usuario_aprobo',
        'consulta',
        'bitacora',
    )
    fieldsets = (
        ('Solicitud', {
            'fields': ('estado', 'solicitud_original', 'nombre_modulo', 'descripcion', 'objetivo', 'vista_previa'),
        }),
        ('Estructura propuesta', {
            'fields': (
                'usuarios_destino',
                'campos_requeridos',
                'campos_opcionales',
                'pestanas',
                'acciones',
                'permisos',
                'conexiones',
                'reportes',
                'reglas_validacion',
                'semaforos',
            ),
        }),
        ('Impacto tecnico', {
            'fields': (
                'exportacion_excel',
                'requiere_archivos',
                'requiere_migracion',
                'archivos_estimados',
                'riesgos',
            ),
        }),
        ('Bitacora y aprobacion', {
            'fields': ('consulta', 'usuario_solicito', 'usuario_aprobo', 'fecha_creacion', 'fecha_decision', 'bitacora'),
        }),
    )
    actions = ('aprobar_propuestas', 'rechazar_propuestas')
    ordering = ('-fecha_creacion',)

    @admin.action(description='Aprobar propuestas seleccionadas')
    def aprobar_propuestas(self, request, queryset):
        total = 0
        for propuesta in queryset.filter(estado=PropuestaModuloIA.Estado.PROPUESTA):
            propuesta.aprobar(request.user)
            flujo, _creado = FlujoModuloIA.objects.get_or_create(
                nombre=f'IA aprobada -> {propuesta.nombre_modulo}',
                defaults={
                    'descripcion': 'Flujo creado automaticamente al aprobar una propuesta de modulo IA.',
                    'modulo_origen': 'Asistente IA Admin',
                    'evento_disparador': 'ia_modulo_aprobado',
                    'modulo_destino': propuesta.nombre_modulo,
                    'accion': 'Registrar la aprobacion y dejar listo el flujo para conectar este modulo con otros procesos.',
                    'creado_por': request.user,
                },
            )
            BitacoraFlujoModuloIA.objects.create(
                flujo=flujo,
                evento='ia_modulo_aprobado',
                modulo_origen='Asistente IA Admin',
                modulo_destino=propuesta.nombre_modulo,
                objeto_modelo='PropuestaModuloIA',
                objeto_id=propuesta.pk,
                mensaje=f'Modulo aprobado por IA Admin: {propuesta.nombre_modulo}.',
                usuario=request.user,
                datos={'solicitud': propuesta.solicitud_original},
            )
            total += 1
        self.message_user(request, f'{total} propuesta(s) aprobada(s). Se creo el flujo base entre modulos.', messages.SUCCESS)

    @admin.action(description='Rechazar propuestas seleccionadas')
    def rechazar_propuestas(self, request, queryset):
        total = 0
        for propuesta in queryset.filter(estado=PropuestaModuloIA.Estado.PROPUESTA):
            propuesta.rechazar(request.user)
            total += 1
        self.message_user(request, f'{total} propuesta(s) rechazada(s).', messages.WARNING)

    def save_model(self, request, obj, form, change):
        if not obj.usuario_solicito_id:
            obj.usuario_solicito = request.user
        super().save_model(request, obj, form, change)


@admin.register(NotificacionERP)
class NotificacionERPAdmin(admin.ModelAdmin):
    list_display = (
        'fecha_creacion',
        'fecha_expiracion',
        'modulo_destino',
        'operador_destino',
        'titulo',
        'activa',
        'creado_por',
    )
    search_fields = ('modulo_destino', 'titulo', 'mensaje', 'operador_destino__nombre', 'creado_por__username')
    list_filter = ('activa', 'modulo_destino', 'fecha_creacion', 'fecha_expiracion')
    readonly_fields = ('fecha_creacion',)
    ordering = ('-fecha_creacion',)


@admin.register(FlujoModuloIA)
class FlujoModuloIAAdmin(admin.ModelAdmin):
    list_display = (
        'nombre',
        'modulo_origen',
        'evento_disparador',
        'modulo_destino',
        'activo',
        'requiere_aprobacion',
        'fecha_actualizacion',
    )
    search_fields = ('nombre', 'descripcion', 'modulo_origen', 'evento_disparador', 'modulo_destino', 'accion')
    list_filter = ('activo', 'requiere_aprobacion', 'modulo_origen', 'modulo_destino')
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion')
    ordering = ('modulo_origen', 'evento_disparador')


@admin.register(BitacoraFlujoModuloIA)
class BitacoraFlujoModuloIAAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'evento', 'modulo_origen', 'modulo_destino', 'estado', 'usuario')
    search_fields = ('evento', 'modulo_origen', 'modulo_destino', 'mensaje', 'objeto_modelo')
    list_filter = ('estado', 'evento', 'modulo_origen', 'modulo_destino', 'fecha')
    readonly_fields = ('fecha',)
    ordering = ('-fecha',)


@admin.register(ConectorExternoIA)
class ConectorExternoIAAdmin(admin.ModelAdmin):
    list_display = (
        'nombre',
        'sistema_externo',
        'tipo_conexion',
        'direccion',
        'modulo_destino',
        'activo',
        'probado',
        'fecha_actualizacion',
    )
    search_fields = ('nombre', 'sistema_externo', 'modulo_destino', 'endpoint_principal', 'observaciones')
    list_filter = ('activo', 'probado', 'tipo_conexion', 'direccion', 'modulo_destino', 'requiere_secretos')
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion')
    fieldsets = (
        ('Identidad', {
            'fields': ('nombre', 'sistema_externo', 'tipo_conexion', 'direccion', 'modulo_destino', 'evento_disparador'),
        }),
        ('Conexion', {
            'fields': ('url_base', 'endpoint_principal', 'metodo_http', 'autenticacion', 'requiere_secretos', 'frecuencia'),
        }),
        ('Mapeo y reglas', {
            'fields': ('mapeo_datos', 'reglas_validacion', 'observaciones'),
        }),
        ('Control', {
            'fields': ('activo', 'probado', 'creado_por', 'fecha_creacion', 'fecha_actualizacion'),
        }),
    )
    ordering = ('sistema_externo', 'modulo_destino', 'nombre')


@admin.register(BitacoraConectorExternoIA)
class BitacoraConectorExternoIAAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'conector', 'evento', 'estado', 'usuario')
    search_fields = ('conector__nombre', 'conector__sistema_externo', 'evento', 'mensaje')
    list_filter = ('estado', 'evento', 'fecha')
    readonly_fields = ('fecha',)
    ordering = ('-fecha',)


class GrupoOperacionIAAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'area', 'responsable', 'activo', 'fecha_creacion')
    search_fields = ('nombre', 'area', 'responsable', 'instrucciones')
    list_filter = ('activo', 'area')
    ordering = ('nombre',)


class CasoOperacionIAAdmin(admin.ModelAdmin):
    list_display = ('fecha_creacion', 'grupo', 'modulo_relacionado', 'remitente', 'estado', 'usuario_registro')
    search_fields = ('grupo__nombre', 'modulo_relacionado', 'remitente', 'mensaje_recibido', 'respuesta_sugerida', 'accion_recomendada')
    list_filter = ('estado', 'grupo', 'modulo_relacionado', 'fecha_creacion')
    readonly_fields = ('fecha_creacion',)


@admin.register(ClienteFiscal)
class ClienteFiscalAdmin(admin.ModelAdmin):
    list_display = ('numero_cliente', 'razon_social', 'rfc', 'tipo_cliente', 'moneda', 'sucursal', 'activo')
    search_fields = ('numero_cliente', 'razon_social', 'nombre_comercial', 'rfc')
    list_filter = ('activo', 'tipo_cliente', 'moneda', 'sucursal')
    fieldsets = (
        ('Datos generales', {'fields': ('numero_cliente', 'razon_social', 'nombre_comercial', 'rfc', 'curp', 'fecha_alta', 'tipo_cliente', 'moneda', 'iva_cliente', 'grupo', 'sucursal', 'activo', 'operador_logistico', 'aplicar_detalle_viaje_xml')}),
        ('Fiscal', {'fields': ('regimen_fiscal', 'uso_cfdi', 'correo_facturacion', 'contacto')}),
        ('Domicilio', {'fields': ('pais', 'codigo_postal', 'estado', 'municipio', 'localidad', 'colonia', 'calle', 'numero_exterior', 'numero_interior', 'domicilio_fiscal', 'telefono', 'celular')}),
        ('Pagos/Creditos', {'fields': ('forma_pago', 'dias_credito', 'limite_credito_pesos', 'limite_credito_dolares', 'saldo_facturado_pesos', 'saldo_facturado_dolares', 'viajes_pendientes_facturar_pesos', 'viajes_pendientes_facturar_dolares', 'limitar_viajes', 'limite_facturas_vencidas', 'banco_ordenante', 'banco_ordenante_extranjero', 'banco_rfc', 'banco_no_cuenta')}),
        ('Procesos especiales', {'fields': ('frecuencia_estado_cuenta_dias', 'enviar_estado_cuenta_cada', 'enviar_estado_cuenta_a_partir_de', 'activar_envio_seguimiento_viajes', 'importar_ubicaciones', 'importar_folio_manhattan', 'mostrar_solo_id_origen', 'valor_mercancia_moneda_xml', 'no_equivalencia_idubicacion', 'calculo_amortizacion', 'excluir_condiciones_pago_xml', 'short_name_sap', 'integracion_icl_mazda', 'correo_procesos', 'edi_ups', 'scac')}),
        ('Informacion adicional', {'fields': ('permitir_agrupar_conceptos_facturar', 'ajustar_decimales_conceptos', 'aplicar_detalle_concepto_xml', 'desglosar_detalle_concepto_xml', 'no_registro_identidad_fiscal', 'desglosar_info_viaje_xml', 'desglose_nombre_concepto', 'desglose_descripcion_ruta', 'desglose_fecha_viaje', 'desglose_no_viaje_cliente', 'desglose_observaciones_factura', 'clave_tar', 'distancia_distribuidora_cliente', 'no_proveedor', 'longitud', 'latitud')}),
        ('Complementos y observaciones', {'fields': ('complemento', 'clave_ifs', 'descripcion_observacion', 'archivo_observacion', 'observaciones_cliente')}),
    )


class ClienteFiscalFormatoInline(admin.TabularInline):
    model = ClienteFiscalFormato
    extra = 0


class ClienteFiscalContactoInline(admin.TabularInline):
    model = ClienteFiscalContacto
    extra = 0


ClienteFiscalAdmin.inlines = [ClienteFiscalFormatoInline, ClienteFiscalContactoInline]


@admin.register(CertificadoSelloDigital)
class CertificadoSelloDigitalAdmin(admin.ModelAdmin):
    list_display = ('empresa', 'no_serie', 'vigente_desde', 'vigente_hasta', 'activo')
    search_fields = ('empresa__nombre', 'no_serie')
    list_filter = ('activo', 'vigente_hasta')


@admin.register(FolioFiscalERP)
class FolioFiscalERPAdmin(admin.ModelAdmin):
    list_display = ('empresa', 'documento', 'serie', 'folio_actual', 'estatus', 'sucursal', 'complemento_timbrado', 'activo')
    search_fields = ('empresa__nombre', 'serie', 'aprobacion')
    list_filter = ('documento', 'estatus', 'complemento_timbrado', 'activo')


@admin.register(ProductoMercancia)
class ProductoMercanciaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'clave_sat', 'unidad_sat', 'material_peligroso', 'activo')
    search_fields = ('nombre', 'descripcion', 'clave_sat')
    list_filter = ('activo', 'material_peligroso')


class CartaPorteMercanciaInline(admin.TabularInline):
    model = CartaPorteMercancia
    extra = 0


class CartaPorteUbicacionInline(admin.TabularInline):
    model = CartaPorteUbicacion
    extra = 0


@admin.register(CartaPorte)
class CartaPorteAdmin(admin.ModelAdmin):
    list_display = ('id', 'programacion_unidad', 'cliente_fiscal', 'destino', 'estado', 'folio', 'uuid')
    search_fields = ('folio', 'uuid', 'programacion_unidad__operador__nombre', 'cliente_fiscal__razon_social')
    list_filter = ('estado', 'tipo_cfdi')
    inlines = [CartaPorteMercanciaInline, CartaPorteUbicacionInline]


class FacturaConceptoInline(admin.TabularInline):
    model = FacturaConcepto
    extra = 0


@admin.register(Factura)
class FacturaAdmin(admin.ModelAdmin):
    list_display = ('id', 'programacion_unidad', 'razon_social', 'estado', 'serie', 'folio_interno', 'uuid', 'total')
    search_fields = ('folio_interno', 'uuid', 'razon_social', 'rfc_cliente', 'programacion_unidad__operador__nombre')
    list_filter = ('estado', 'concepto')
    inlines = [FacturaConceptoInline]


@admin.register(PagoAbonoCobranza)
class PagoAbonoCobranzaAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'tipo', 'factura', 'cliente', 'importe', 'moneda', 'estado', 'referencia_bancaria')
    search_fields = ('factura__folio_interno', 'factura__uuid', 'cliente__razon_social', 'referencia_bancaria')
    list_filter = ('tipo', 'estado', 'moneda', 'fecha')


@admin.register(NotaCreditoCobranza)
class NotaCreditoCobranzaAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'folio', 'factura', 'cliente', 'importe', 'estado', 'uuid')
    search_fields = ('folio', 'uuid', 'factura__folio_interno', 'cliente__razon_social')
    list_filter = ('estado', 'fecha')


@admin.register(ContraReciboCliente)
class ContraReciboClienteAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'folio', 'cliente', 'fecha_promesa_pago', 'estado')
    search_fields = ('folio', 'cliente__razon_social', 'observaciones')
    list_filter = ('estado', 'fecha', 'fecha_promesa_pago')
    filter_horizontal = ('facturas',)


@admin.register(EstadoCuentaEnvio)
class EstadoCuentaEnvioAdmin(admin.ModelAdmin):
    list_display = ('fecha_registro', 'cliente', 'desde', 'hasta', 'correo_destino', 'estado')
    search_fields = ('cliente__razon_social', 'correo_destino', 'observaciones')
    list_filter = ('estado', 'desde', 'hasta')


@admin.register(BitacoraFiscalDocumento)
class BitacoraFiscalDocumentoAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'accion', 'usuario', 'carta_porte', 'factura')
    search_fields = ('accion', 'observaciones', 'usuario__username')
    list_filter = ('accion', 'fecha')
    readonly_fields = ('fecha',)


@admin.register(AutorizacionDocumentalSalida)
class AutorizacionDocumentalSalidaAdmin(admin.ModelAdmin):
    list_display = ('programacion_unidad', 'usuario_autoriza', 'fecha_autorizacion', 'activa')
    search_fields = ('programacion_unidad__operador__nombre', 'motivo', 'usuario_autoriza__username')
    list_filter = ('activa', 'fecha_autorizacion')
    ordering = ('-fecha_autorizacion',)


class CanalWhatsAppIAAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'telefono_o_id', 'grupo_operacion', 'activo', 'fecha_creacion')
    search_fields = ('nombre', 'telefono_o_id', 'grupo_operacion__nombre')
    list_filter = ('activo', 'grupo_operacion')
    ordering = ('nombre',)


class MensajeWhatsAppIAAdmin(admin.ModelAdmin):
    list_display = (
        'fecha_recepcion',
        'canal',
        'grupo_operacion',
        'remitente',
        'telefono_remitente',
        'tipo_mensaje',
        'procesado',
    )
    search_fields = ('mensaje', 'respuesta_sugerida', 'remitente', 'telefono_remitente', 'whatsapp_message_id')
    list_filter = ('procesado', 'tipo_mensaje', 'canal', 'grupo_operacion', 'fecha_recepcion')
    readonly_fields = ('fecha_recepcion',)
    ordering = ('-fecha_recepcion',)


@admin.register(Remolque)
class RemolqueAdmin(ImportExportModelAdmin):
    resource_classes = [RemolqueResource]
    readonly_fields = ('disponible',)

    list_display = (
        'numero_economico',
        'tipo_remolque',
        'tipo_caja',
        'placa',
        'permiso_federal',
        'permiso_full_admin',
        'disponible_calculado_admin',
        'estado_visual',
        'area_actual_admin',
        'estatus_actual_admin',
        'motivo_admin',
        'hora_estimada_admin',
        'ubicacion_actual',
    )
    search_fields = ('numero_economico', 'placa', 'ubicacion_actual')
    list_filter = ('tipo_remolque', 'tipo_caja', 'permiso_federal', 'permiso_full', 'disponible')
    ordering = ('numero_economico',)

    @admin.display(boolean=True, description='Permiso Full', ordering='permiso_full')
    def permiso_full_admin(self, obj):
        return obj.permiso_full

    @admin.display(boolean=True, description='Disponible')
    def disponible_calculado_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_remolque(obj)['disponible']

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'permiso_full':
            kwargs['label'] = 'Permiso Full'
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    @admin.display(description='Estado')
    def estado_visual(self, obj):
        estado = disponibilidad.obtener_estado_disponibilidad_remolque(obj)
        texto, clase = estado['color_texto'], estado['color']
        colores = {'success': '#15803d', 'danger': '#b91c1c', 'warning': '#92400e'}
        return format_html(
            '<strong style="color: {};">{}</strong>',
            colores.get(clase, '#374151'),
            texto,
        )

    @admin.display(description='Área actual')
    def area_actual_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_remolque(obj)['area_actual']

    @admin.display(description='Estatus actual')
    def estatus_actual_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_remolque(obj)['estatus']

    @admin.display(description='Motivo')
    def motivo_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_remolque(obj)['motivo']

    @admin.display(description='Hora estimada')
    def hora_estimada_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_remolque(obj)['hora_estimada_liberacion']


@admin.register(Unidad)
class UnidadAdmin(ImportExportModelAdmin):
    resource_classes = [UnidadResource]
    readonly_fields = ('disponible',)

    list_display = (
        'numero_economico',
        'tipo_unidad',
        'area_operativa',
        'placa',
        'kilometraje_actual',
        'permiso_federal',
        'permiso_full_admin',
        'disponible_calculado_admin',
        'estado_visual',
        'motivo_admin',
        'pronostico_admin',
    )
    search_fields = ('numero_economico', 'placa')
    list_filter = ('tipo_unidad', 'area_operativa', 'permiso_federal', 'permiso_full', 'disponible')
    ordering = ('numero_economico',)

    @admin.display(boolean=True, description='Permiso Full', ordering='permiso_full')
    def permiso_full_admin(self, obj):
        return obj.permiso_full

    @admin.display(boolean=True, description='Disponible')
    def disponible_calculado_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_unidad(obj)['disponible']

    @admin.display(description='Pronostico')
    def pronostico_admin(self, obj):
        alerta = obj.pronosticos.filter(activo=True, atendido=False).order_by('fecha_creacion').first()
        if not alerta:
            return 'Sin alertas'
        if alerta.bloquea_unidad:
            return format_html('<span style="color:#b91c1c;font-weight:bold;">Bloqueada: {}</span>', alerta.tipo_alerta)
        return format_html('<span style="color:#92400e;font-weight:bold;">Alerta: {}</span>', alerta.tipo_alerta)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'permiso_full':
            kwargs['label'] = 'Permiso Full'
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    @admin.display(description='Estado')
    def estado_visual(self, obj):
        estado = disponibilidad.obtener_estado_disponibilidad_unidad(obj)
        texto, clase = estado['color_texto'], estado['color']
        color = '#15803d' if clase == 'success' else '#b91c1c'
        return format_html('<strong style="color: {};">{}</strong>', color, texto)

    @admin.display(description='Motivo')
    def motivo_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_unidad(obj)['motivo']


@admin.register(MovimientoAlmacenRemolque)
class MovimientoAlmacenRemolqueAdmin(admin.ModelAdmin):
    list_display = (
        'remolque',
        'area',
        'estatus',
        'disponibilidad_admin',
        'hora_estimada_liberacion',
        'supervisor_asigno',
        'usuario',
        'fecha_asignacion',
        'fecha_hora',
        'observaciones',
    )
    search_fields = (
        'remolque__numero_economico',
        'area',
        'estatus',
        'usuario__username',
        'supervisor_asigno__username',
        'observaciones',
    )
    list_filter = ('area', 'estatus', 'hora_estimada_liberacion', 'fecha_asignacion', 'fecha_hora')
    ordering = ('-fecha_hora',)
    list_select_related = ('remolque', 'usuario', 'supervisor_asigno')

    @admin.display(description='Disponibilidad')
    def disponibilidad_admin(self, obj):
        if obj.remolque.disponible:
            return format_html('<strong style="color: #15803d;">Disponible</strong>')
        return format_html('<strong style="color: #b91c1c;">No disponible</strong>')

    def save_model(self, request, obj, form, change):
        if not obj.usuario_id:
            obj.usuario = request.user
        if not obj.supervisor_asigno_id:
            obj.supervisor_asigno = request.user
        super().save_model(request, obj, form, change)


@admin.register(ProgramacionRecolecta)
class ProgramacionRecolectaAdmin(admin.ModelAdmin):
    form = ProgramacionRecolectaForm
    list_display = (
        'fecha_programacion',
        'seccion',
        'remolque',
        'carga_para_granja',
        'descripcion_carga_granja',
        'unidad',
        'dolly',
        'operador',
        'estado_operativo',
        'remolque_disponible',
        'observaciones',
    )
    fields = (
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
    )
    search_fields = (
        'seccion',
        'remolque__numero_economico',
        'unidad__numero_economico',
        'dolly__numero_economico',
        'operador__nombre',
        'carga_para_granja',
        'descripcion_carga_granja',
        'observaciones',
    )
    list_filter = ('estado_operativo', 'carga_para_granja', 'fecha_programacion')
    ordering = ('-fecha_programacion',)
    list_select_related = ('remolque', 'unidad', 'dolly', 'operador')

    @admin.display(boolean=True, description='Disponible')
    def remolque_disponible(self, obj):
        return obj.remolque.disponible


@admin.register(ProgramacionHuamantla)
class ProgramacionHuamantlaAdmin(admin.ModelAdmin):
    form = ProgramacionHuamantlaForm
    list_display = (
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
        'estado_operativo',
    )
    search_fields = (
        'unidad__numero_economico',
        'remolque_1__numero_economico',
        'remolque_2__numero_economico',
        'dolly__numero_economico',
        'operador__nombre',
        'destino__destino',
        'descripcion_carga',
        'observaciones',
    )
    list_filter = ('tipo_operacion', 'tipo_viaje', 'estado_operativo', 'carga_salida', 'carga_retorno', 'fecha_programacion')
    ordering = ('-fecha_programacion',)
    list_select_related = ('destino', 'unidad', 'remolque_1', 'remolque_2', 'dolly', 'operador')


@admin.register(Dolly)
class DollyAdmin(ImportExportModelAdmin):
    resource_classes = [DollyResource]
    readonly_fields = ('disponible',)

    list_display = ('numero_economico', 'placa', 'disponible_calculado_admin', 'estado_visual', 'motivo_admin')
    search_fields = ('numero_economico', 'placa')
    list_filter = ('disponible',)
    ordering = ('numero_economico',)

    @admin.display(description='Estado')
    def estado_visual(self, obj):
        estado = disponibilidad.obtener_estado_disponibilidad_dolly(obj)
        texto, clase = estado['color_texto'], estado['color']
        color = '#15803d' if clase == 'success' else '#b91c1c'
        return format_html('<strong style="color: {};">{}</strong>', color, texto)

    @admin.display(boolean=True, description='Disponible')
    def disponible_calculado_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_dolly(obj)['disponible']

    @admin.display(description='Motivo')
    def motivo_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_dolly(obj)['motivo']


@admin.register(Operador)
class OperadorAdmin(ImportExportModelAdmin):
    resource_classes = [OperadorResource]
    readonly_fields = ('disponible',)

    list_display = (
        'nombre',
        'area_operativa',
        'usuario',
        'tiene_usuario_admin',
        'apodo_1028',
        'telefono',
        'correo',
        'pago_dia_nomina',
        'tipo_licencia',
        'fecha_vigencia_licencia',
        'estado_licencia_admin',
        'documentos_pendientes_revision',
        'revisado_por_admin',
        'tuvo_accidente',
        'tipo_accidente',
        'costo_accidente',
        'pendiente_subir_seguridad_vial',
        'tiempo_bloqueado_seguridad_vial_admin',
        'licencia_federal',
        'medico_actualizado',
        'licencia_estatal',
        'disponible_calculado_admin',
        'bloqueado',
        'estado_visual',
        'motivo_admin',
        'viaje_activo_admin',
        'liquidaciones_pendientes_admin',
        'puede_salir_admin',
        'faltas_consecutivas',
        'fecha_ultimo_descanso',
    )
    search_fields = (
        'nombre',
        'apodo_1028',
        'telefono',
        'correo',
        'usuario__username',
        'tipo_accidente',
        'observaciones_accidente',
    )
    list_filter = (
        'area_operativa',
        'licencia_federal',
        'medico_actualizado',
        'licencia_estatal',
        'disponible',
        'bloqueado',
        'documentos_pendientes_revision',
        'revisado_por_admin',
        'tuvo_accidente',
        'pendiente_subir_seguridad_vial',
    )
    ordering = ('nombre',)
    list_select_related = ('usuario',)

    @admin.display(boolean=True, description='Tiene usuario')
    def tiene_usuario_admin(self, obj):
        return bool(obj.usuario_id)

    @admin.display(description='Estado licencia')
    def estado_licencia_admin(self, obj):
        return obj.estado_licencia

    @admin.display(description='Tiempo bloqueado seguridad vial')
    def tiempo_bloqueado_seguridad_vial_admin(self, obj):
        return obj.tiempo_bloqueado_seguridad_vial

    def save_model(self, request, obj, form, change):
        if obj.revisado_por_admin and obj.documentos_pendientes_revision:
            obj.documentos_pendientes_revision = False
            obj.fecha_revision_admin = timezone.now()
        super().save_model(request, obj, form, change)

    @admin.display(description='Estado')
    def estado_visual(self, obj):
        estado = disponibilidad.obtener_estado_disponibilidad_operador(obj)
        texto, clase = estado['color_texto'], estado['color']
        color = '#15803d' if clase == 'success' else '#b91c1c'
        return format_html('<strong style="color: {};">{}</strong>', color, texto)

    @admin.display(boolean=True, description='Disponible')
    def disponible_calculado_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_operador(obj)['disponible']

    @admin.display(description='Motivo')
    def motivo_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_operador(obj)['motivo']

    @admin.display(description='Viaje activo')
    def viaje_activo_admin(self, obj):
        return disponibilidad.obtener_estado_disponibilidad_operador(obj).get('viaje_activo') or ''

    @admin.display(description='Liquidaciones pendientes')
    def liquidaciones_pendientes_admin(self, obj):
        return disponibilidad.obtener_estado_liquidacion_operador(obj)['cantidad_pendientes']

    @admin.display(boolean=True, description='Puede salir')
    def puede_salir_admin(self, obj):
        return disponibilidad.obtener_estado_liquidacion_operador(obj)['puede_salir']


@admin.register(AvisoViajeOperador)
class AvisoViajeOperadorAdmin(admin.ModelAdmin):
    list_display = (
        'programacion_unidad',
        'operador',
        'telefono_destino',
        'estado_aviso',
        'metodo_envio',
        'respuesta_operador',
        'codigo_verificado',
        'codigo_verificacion',
        'codigo_usado',
        'fecha_envio',
        'fecha_respuesta',
        'whatsapp_admin',
        'error_envio',
        'creado_por',
    )
    search_fields = (
        'operador__nombre',
        'programacion_unidad__unidad__numero_economico',
        'codigo_verificacion',
        'mensaje_generado',
        'motivo_rechazo',
        'telefono_destino',
    )
    list_filter = ('estado_aviso', 'metodo_envio', 'respuesta_operador', 'codigo_verificado', 'whatsapp_enviado', 'sms_enviado', 'autorizado_excepcion', 'fecha_envio', 'fecha_respuesta')
    readonly_fields = (
        'codigo_verificacion',
        'fecha_generacion_codigo',
        'codigo_usado',
        'fecha_validacion_codigo',
        'fecha_envio',
        'fecha_respuesta',
        'fecha_aceptacion',
        'fecha_rechazo',
        'whatsapp_admin',
        'fecha_creacion',
        'fecha_actualizacion',
    )
    list_select_related = ('programacion_unidad', 'programacion_unidad__unidad', 'operador', 'creado_por')
    ordering = ('-fecha_creacion',)

    def save_model(self, request, obj, form, change):
        if not obj.creado_por_id:
            obj.creado_por = request.user
        if obj.autorizado_excepcion and not obj.autorizado_por_id:
            obj.autorizado_por = request.user
            obj.fecha_autorizacion = timezone.now()
        super().save_model(request, obj, form, change)

    @admin.display(description='WhatsApp')
    def whatsapp_admin(self, obj):
        url = whatsapp_url_admin(obj)
        if not url:
            return 'Sin teléfono'
        return format_html('<a href="{}" target="_blank">Abrir WhatsApp</a>', url)


class ChecklistPreoperativoDetalleInline(admin.TabularInline):
    model = ChecklistPreoperativoDetalle
    extra = 0
    readonly_fields = ('fecha_hora',)


@admin.register(ChecklistPreoperativo)
class ChecklistPreoperativoAdmin(admin.ModelAdmin):
    list_display = (
        'programacion_unidad',
        'operador',
        'estado_checklist',
        'kilometraje_unidad',
        'fecha_inicio',
        'fecha_fin',
        'autorizado_excepcion',
        'autorizado_por',
    )
    search_fields = ('operador__nombre', 'programacion_unidad__unidad__numero_economico', 'observaciones_generales')
    list_filter = ('estado_checklist', 'autorizado_excepcion', 'fecha_inicio', 'fecha_fin')
    readonly_fields = ('fecha_inicio', 'fecha_fin')
    list_select_related = ('programacion_unidad', 'programacion_unidad__unidad', 'operador', 'autorizado_por')
    inlines = [ChecklistPreoperativoDetalleInline]

    def save_model(self, request, obj, form, change):
        if obj.autorizado_excepcion and not obj.autorizado_por_id:
            obj.autorizado_por = request.user
        super().save_model(request, obj, form, change)


@admin.register(BitacoraViajeOperador)
class BitacoraViajeOperadorAdmin(admin.ModelAdmin):
    list_display = ('programacion_unidad', 'operador', 'tipo_evento', 'fecha_hora', 'latitud', 'longitud')
    search_fields = ('operador__nombre', 'tipo_evento', 'motivo', 'observaciones')
    list_filter = ('tipo_evento', 'fecha_hora')
    readonly_fields = ('fecha_hora',)
    list_select_related = ('programacion_unidad', 'programacion_unidad__unidad', 'operador')


@admin.register(ChecklistPreoperativoDetalle)
class ChecklistPreoperativoDetalleAdmin(admin.ModelAdmin):
    list_display = ('checklist', 'categoria', 'concepto', 'ok', 'es_critico', 'fecha_hora')
    search_fields = ('checklist__operador__nombre', 'categoria', 'concepto', 'observaciones')
    list_filter = ('categoria', 'ok', 'es_critico', 'fecha_hora')
    readonly_fields = ('fecha_hora',)
    list_select_related = ('checklist', 'checklist__operador', 'checklist__programacion_unidad')


@admin.register(LiquidacionOperador)
class LiquidacionOperadorAdmin(admin.ModelAdmin):
    list_display = (
        'operador',
        'programacion_unidad',
        'estado',
        'saldo_pendiente',
        'color_admin',
        'puede_salir_admin',
        'autorizado_excepcion',
        'usuario_autorizo',
        'fecha_autorizacion',
        'fecha_actualizacion',
    )
    search_fields = (
        'operador__nombre',
        'estado',
        'observaciones',
        'motivo_autorizacion',
    )
    list_filter = ('estado', 'autorizado_excepcion', 'fecha_creacion', 'fecha_actualizacion')
    list_select_related = ('operador', 'programacion_unidad', 'usuario_autorizo')
    ordering = ('-fecha_creacion',)
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion', 'usuario_autorizo', 'fecha_autorizacion')

    @admin.display(description='Color operador')
    def color_admin(self, obj):
        estado = disponibilidad.obtener_estado_liquidacion_operador(obj.operador)
        colores = {'success': '#15803d', 'warning': '#92400e', 'danger': '#b91c1c'}
        return format_html(
            '<strong style="color: {};">{}</strong>',
            colores.get(estado['color'], '#374151'),
            estado['mensaje'],
        )

    @admin.display(boolean=True, description='Puede salir')
    def puede_salir_admin(self, obj):
        return disponibilidad.obtener_estado_liquidacion_operador(obj.operador)['puede_salir']

    def save_model(self, request, obj, form, change):
        if obj.autorizado_excepcion and not obj.usuario_autorizo_id:
            obj.usuario_autorizo = request.user
            obj.fecha_autorizacion = timezone.now()
        super().save_model(request, obj, form, change)


class GastoViajeInline(admin.TabularInline):
    model = GastoViaje
    extra = 0


class DescuentoLiquidacionInline(admin.TabularInline):
    model = DescuentoLiquidacion
    extra = 0


class BonoLiquidacionInline(admin.TabularInline):
    model = BonoLiquidacion
    extra = 0


@admin.register(LiquidacionViaje)
class LiquidacionViajeAdmin(admin.ModelAdmin):
    inlines = [GastoViajeInline, DescuentoLiquidacionInline, BonoLiquidacionInline]
    list_display = (
        'programacion_unidad',
        'operador',
        'unidad_admin',
        'remolque_1_admin',
        'remolque_2_admin',
        'dolly_admin',
        'destino_admin',
        'fecha_viaje_admin',
        'estado_operativo_admin',
        'estado_liquidacion',
        'total_gastos',
        'total_descuentos',
        'total_bonos',
        'anticipo_entregado',
        'total_comprobado',
        'saldo_pendiente',
        'color_admin',
        'cerrado_economico',
        'usuario_saldo',
        'fecha_saldado',
    )
    search_fields = (
        'operador__nombre',
        'programacion_unidad__unidad__numero_economico',
        'programacion_unidad__programacion_remolque__venta__destino__destino',
        'observaciones',
    )
    list_filter = ('estado_liquidacion', 'color_estado', 'cerrado_economico', 'programacion_unidad__fecha_programacion')
    readonly_fields = (
        'total_gastos',
        'total_descuentos',
        'total_bonos',
        'saldo_pendiente',
        'color_estado',
        'cerrado_economico',
        'fecha_creacion',
        'fecha_saldado',
    )
    list_select_related = ('programacion_unidad', 'programacion_unidad__unidad', 'programacion_unidad__dolly', 'operador')

    def _programacion_remolque(self, obj):
        return obj.programacion_unidad.programacion_remolque or obj.programacion_unidad.programacion_remolque_1

    @admin.display(description='Unidad')
    def unidad_admin(self, obj):
        return obj.programacion_unidad.unidad

    @admin.display(description='Remolque 1')
    def remolque_1_admin(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        if not programacion_remolque:
            return ''
        return programacion_remolque.remolque_1 or programacion_remolque.remolque

    @admin.display(description='Remolque 2')
    def remolque_2_admin(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.remolque_2 if programacion_remolque else ''

    @admin.display(description='Dolly')
    def dolly_admin(self, obj):
        return obj.programacion_unidad.dolly

    @admin.display(description='Destino')
    def destino_admin(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.venta.destino if programacion_remolque else ''

    @admin.display(description='Fecha viaje')
    def fecha_viaje_admin(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.venta.fecha if programacion_remolque else ''

    @admin.display(description='Estado operativo')
    def estado_operativo_admin(self, obj):
        return obj.programacion_unidad.estado

    @admin.display(description='Color')
    def color_admin(self, obj):
        colores = {'success': '#15803d', 'warning': '#92400e', 'danger': '#b91c1c'}
        return format_html('<strong style="color: {};">{}</strong>', colores.get(obj.color_estado, '#374151'), obj.get_color_estado_display())

    def save_model(self, request, obj, form, change):
        if not obj.usuario_creo_id:
            obj.usuario_creo = request.user
        super().save_model(request, obj, form, change)
        obj.recalcular_y_guardar(usuario=request.user)


@admin.register(GastoViaje)
class GastoViajeAdmin(admin.ModelAdmin):
    list_display = ('liquidacion', 'concepto', 'concepto_otro', 'monto', 'estatus_gasto', 'requiere_comprobante', 'usuario_creo', 'fecha_creacion', 'observaciones')
    search_fields = ('liquidacion__operador__nombre', 'concepto', 'concepto_otro', 'observaciones')
    list_filter = ('concepto', 'estatus_gasto', 'requiere_comprobante', 'fecha_creacion')
    list_select_related = ('liquidacion', 'usuario_creo')

    def save_model(self, request, obj, form, change):
        if not obj.usuario_creo_id:
            obj.usuario_creo = request.user
        super().save_model(request, obj, form, change)


@admin.register(DescuentoLiquidacion)
class DescuentoLiquidacionAdmin(admin.ModelAdmin):
    list_display = ('liquidacion', 'concepto', 'monto', 'usuario_creo', 'fecha_creacion', 'observaciones')
    search_fields = ('liquidacion__operador__nombre', 'concepto', 'observaciones')
    list_filter = ('concepto', 'fecha_creacion')
    list_select_related = ('liquidacion', 'usuario_creo')

    def save_model(self, request, obj, form, change):
        if not obj.usuario_creo_id:
            obj.usuario_creo = request.user
        super().save_model(request, obj, form, change)


@admin.register(BonoLiquidacion)
class BonoLiquidacionAdmin(admin.ModelAdmin):
    list_display = ('liquidacion', 'concepto', 'monto', 'usuario_creo', 'fecha_creacion', 'observaciones')
    search_fields = ('liquidacion__operador__nombre', 'concepto', 'observaciones')
    list_filter = ('concepto', 'fecha_creacion')
    list_select_related = ('liquidacion', 'usuario_creo')

    def save_model(self, request, obj, form, change):
        if not obj.usuario_creo_id:
            obj.usuario_creo = request.user
        super().save_model(request, obj, form, change)


@admin.register(Destino)
class DestinoAdmin(ImportExportModelAdmin):
    resource_classes = [DestinoResource]

    list_display = (
        'destino',
        'kilometros',
        'tipo_viaje',
        'costo_viaje',
        'horario_salida_convoy',
        'horario_llegada_acordada',
        'tiempo_descarga_acordada',
    )
    search_fields = ('destino', 'costo_viaje')
    list_filter = ('tipo_viaje', 'costo_viaje', 'horario_salida_convoy', 'horario_llegada_acordada')
    ordering = ('destino',)


@admin.register(PronosticoUnidad)
class PronosticoUnidadAdmin(admin.ModelAdmin):
    list_display = (
        'unidad',
        'tipo_alerta',
        'operador_notificado',
        'fecha_limite',
        'km_reportado',
        'activo',
        'atendido',
        'bloquea_unidad',
        'fecha_creacion',
    )
    search_fields = ('unidad__numero_economico', 'mensaje', 'operador_notificado__nombre')
    list_filter = ('tipo_alerta', 'activo', 'atendido', 'fecha_limite')
    autocomplete_fields = ('unidad', 'operador_notificado', 'checklist_origen')
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion', 'fecha_atendido')
    ordering = ('-activo', '-fecha_creacion')

    @admin.display(boolean=True, description='Bloquea unidad')
    def bloquea_unidad(self, obj):
        return obj.bloquea_unidad


@admin.register(CargaDiesel)
class CargaDieselAdmin(admin.ModelAdmin):
    list_display = (
        'fecha_hora',
        'tipo_movimiento',
        'area',
        'unidad',
        'operador',
        'destino',
        'litros_cargados',
        'km_anterior',
        'km_actual',
        'km_recorridos_admin',
        'llanta_auxiliar',
        'tiene_golpes',
        'golpes_unidad',
        'golpes_remolque',
        'golpes_dolly',
        'tablones_faltantes',
        'trae_producto_devolucion',
        'documentos_entregados',
        'carpeta_documentos',
        'estado_documentos_operador',
        'usuario_registro',
    )
    search_fields = (
        'unidad__numero_economico',
        'operador__nombre',
        'destino__destino',
        'carpeta_documentos',
        'descripcion_golpes',
        'descripcion_producto_devolucion',
        'observaciones',
    )
    list_filter = ('tipo_movimiento', 'area', 'documentos_entregados', 'estado_documentos_operador', 'llanta_auxiliar', 'tiene_golpes', 'golpes_unidad', 'golpes_remolque', 'golpes_dolly', 'tablones_faltantes', 'trae_producto_devolucion', 'fecha_hora')
    autocomplete_fields = ('programacion_unidad', 'unidad', 'operador', 'destino', 'documentos_remolque_1', 'documentos_remolque_2', 'documentos_dolly')
    readonly_fields = ('fecha_hora',)
    ordering = ('-fecha_hora',)

    @admin.display(description='KM recorridos')
    def km_recorridos_admin(self, obj):
        return obj.km_recorridos

    def save_model(self, request, obj, form, change):
        if not obj.usuario_registro_id:
            obj.usuario_registro = request.user
        super().save_model(request, obj, form, change)


@admin.register(RegistroECM)
class RegistroECMAdmin(ImportExportModelAdmin):
    resource_classes = [RegistroECMResource]
    list_display = (
        'fecha',
        'unidad',
        'operador',
        'destino',
        'km_recorridos_lectura',
        'litros_consumidos_lectura',
        'rendimiento_lectura_admin',
        'kms_acumulados_odometro',
        'max_rpm',
        'cantidad_frenadas',
        'velocidad_maxima',
        'frenadas_panico',
        'porcentaje_tiempo_exceso_velocidad',
    )
    search_fields = ('unidad__numero_economico', 'operador__nombre', 'destino__destino', 'observaciones')
    list_filter = ('fecha', 'unidad', 'operador', 'destino')
    autocomplete_fields = ('programacion_unidad', 'unidad', 'operador', 'destino')
    ordering = ('-fecha', '-fecha_creacion')

    @admin.display(description='Rendimiento lectura')
    def rendimiento_lectura_admin(self, obj):
        return obj.rendimiento_lectura

    def save_model(self, request, obj, form, change):
        if not obj.usuario_registro_id:
            obj.usuario_registro = request.user
        super().save_model(request, obj, form, change)


@admin.register(RendimientoDiesel)
class RendimientoDieselAdmin(ImportExportModelAdmin):
    resource_classes = [RendimientoDieselResource]
    list_display = (
        'carga_diesel',
        'unidad_admin',
        'operador_admin',
        'litros_foraneos',
        'ticket_foraneo',
        'kms_recorridos_fisico',
        'litros_consumidos_fisico',
        'rendimiento_fisico_admin',
        'descuento_nomina',
        'premio_nomina',
        'registro_ecm',
        'fecha_actualizacion',
    )
    search_fields = (
        'carga_diesel__unidad__numero_economico',
        'carga_diesel__operador__nombre',
        'ticket_foraneo',
        'observaciones',
    )
    list_filter = ('fecha_actualizacion', 'carga_diesel__unidad', 'carga_diesel__operador')
    autocomplete_fields = ('carga_diesel', 'registro_ecm')
    ordering = ('-fecha_actualizacion',)

    @admin.display(description='Unidad')
    def unidad_admin(self, obj):
        return obj.carga_diesel.unidad

    @admin.display(description='Operador')
    def operador_admin(self, obj):
        return obj.carga_diesel.operador

    @admin.display(description='Rendimiento fisico')
    def rendimiento_fisico_admin(self, obj):
        return obj.rendimiento_fisico

    def save_model(self, request, obj, form, change):
        if not obj.usuario_registro_id:
            obj.usuario_registro = request.user
        super().save_model(request, obj, form, change)


@admin.register(UbicacionOperador)
class UbicacionOperadorAdmin(admin.ModelAdmin):
    list_display = (
        'fecha_actualizacion',
        'operador',
        'programacion_unidad',
        'latitud',
        'longitud',
        'precision_metros',
        'fuente',
    )
    search_fields = ('operador__nombre', 'programacion_unidad__unidad__numero_economico', 'url_origen')
    list_filter = ('fuente', 'fecha_actualizacion')
    readonly_fields = ('fecha_actualizacion',)
    autocomplete_fields = ('operador', 'programacion_unidad')
    ordering = ('-fecha_actualizacion',)


class ParadaAutorizadaInline(admin.TabularInline):
    model = ParadaAutorizada
    extra = 1


@admin.register(RutaMonitoreo)
class RutaMonitoreoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'programacion_unidad', 'activa', 'max_detencion_no_autorizada_min', 'permitir_avisos_ia', 'fecha_actualizacion')
    search_fields = ('nombre', 'programacion_unidad__operador__nombre', 'programacion_unidad__unidad__numero_economico', 'url_google_maps')
    list_filter = ('activa', 'permitir_avisos_ia', 'fecha_actualizacion')
    autocomplete_fields = ('programacion_unidad', 'creado_por')
    inlines = [ParadaAutorizadaInline]
    ordering = ('-fecha_actualizacion',)


@admin.register(EventoMonitoreo)
class EventoMonitoreoAdmin(admin.ModelAdmin):
    list_display = ('fecha_creacion', 'tipo_evento', 'operador', 'programacion_unidad', 'ruta', 'atendido')
    search_fields = ('operador__nombre', 'mensaje', 'ruta__nombre')
    list_filter = ('tipo_evento', 'atendido', 'fecha_creacion')
    autocomplete_fields = ('ruta', 'programacion_unidad', 'operador')
    ordering = ('-fecha_creacion',)


@admin.register(NominaOperador)
class NominaOperadorAdmin(ImportExportModelAdmin):
    resource_classes = [NominaOperadorResource]
    readonly_fields = (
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
        'usuario_actualizo',
        'fecha_actualizacion',
    )
    list_display = (
        'semana_inicio',
        'semana_fin',
        'numero_empleado',
        'operador',
        'total_viajes',
        'total_asistencias',
        'total_costo_viajes',
        'cono',
        'premio',
        'diesel_casetas',
        'pago_dia',
        'pago_viajes',
        'descuentos_rendimiento',
        'premio_rendimiento',
        'total_nomina',
    )
    search_fields = ('operador__nombre', 'numero_empleado', 'observaciones')
    list_filter = ('semana_inicio', 'semana_fin')
    autocomplete_fields = ('operador', 'usuario_actualizo')
    ordering = ('-semana_inicio', 'operador__nombre')

    def has_add_permission(self, request):
        return False


@admin.register(RegistroAsistenciaOperador)
class RegistroAsistenciaOperadorAdmin(admin.ModelAdmin):
    list_display = (
        'fecha',
        'hora',
        'operador',
        'tipo_checada',
        'fuente',
        'dispositivo',
        'valida_nomina',
        'usuario_registro',
    )
    search_fields = ('operador__nombre', 'dispositivo', 'observaciones')
    list_filter = ('fecha', 'tipo_checada', 'fuente', 'valida_nomina')
    autocomplete_fields = ('operador', 'usuario_registro')
    ordering = ('-fecha', '-hora', 'operador__nombre')

    def save_model(self, request, obj, form, change):
        if not obj.usuario_registro_id:
            obj.usuario_registro = request.user
        super().save_model(request, obj, form, change)


@admin.register(Venta)
class VentaAdmin(ImportExportModelAdmin):
    resource_classes = [VentaResource]

    list_display = (
        'fecha',
        'prioridad',
        'destino',
        'cliente',
        'cajas_admin',
        'piezas',
        'peso',
        'tipo_producto',
        'descripcion_producto',
        'observaciones_admin',
    )
    fields = (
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
    search_fields = ('cliente', 'descripcion_producto', 'comentarios', 'tipo_producto')
    list_filter = ('fecha', 'prioridad', 'destino', 'tipo_producto')
    ordering = ('-fecha', '-fecha_creacion')
    list_select_related = ('destino',)

    @admin.display(description='Cajas', ordering='numero_cajas')
    def cajas_admin(self, obj):
        return obj.numero_cajas

    @admin.display(description='Observaciones', ordering='comentarios')
    def observaciones_admin(self, obj):
        return obj.comentarios


@admin.register(ProgramacionRemolque)
class ProgramacionRemolqueAdmin(ImportExportModelAdmin):
    resource_classes = [ProgramacionRemolqueResource]
    form = ProgramacionRemolqueForm

    class Media:
        js = ('core/admin_related_info.js',)

    list_display = (
        'fecha_programacion',
        'venta',
        'venta_fecha',
        'venta_prioridad',
        'venta_destino',
        'venta_cliente',
        'venta_cajas',
        'remolque_1',
        'remolque_2',
        'numero_remision',
        'numero_pedido',
        'numero_guia',
        'numero_vale_salida',
        'observaciones_almacen',
    )
    fields = (
        'venta',
        'venta_fecha',
        'venta_prioridad',
        'venta_destino',
        'venta_cliente',
        'venta_cajas',
        'venta_descripcion_producto',
        'venta_observaciones',
        'remolque_1',
        'remolque_2',
        'numero_remision',
        'numero_pedido',
        'numero_guia',
        'numero_vale_salida',
        'observaciones_almacen',
    )
    readonly_fields = (
        'venta_fecha',
        'venta_prioridad',
        'venta_destino',
        'venta_cliente',
        'venta_cajas',
        'venta_descripcion_producto',
        'venta_observaciones',
    )
    search_fields = (
        'venta__cliente',
        'venta__descripcion_producto',
        'venta__comentarios',
        'remolque_1__numero_economico',
        'remolque_2__numero_economico',
        'numero_remision',
        'numero_pedido',
        'numero_guia',
        'numero_vale_salida',
        'observaciones_almacen',
    )
    list_filter = ('fecha_programacion', 'venta__prioridad', 'venta__destino')
    ordering = ('-fecha_programacion',)
    list_select_related = ('venta', 'venta__destino', 'remolque_1', 'remolque_2')

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                'venta-info/<int:venta_id>/',
                self.admin_site.admin_view(self.venta_info),
                name='core_programacionremolque_venta_info',
            ),
        ]
        return custom_urls + urls

    def venta_info(self, request, venta_id):
        venta = Venta.objects.select_related('destino').get(pk=venta_id)
        return JsonResponse({
            'venta_fecha': venta.fecha.strftime('%Y-%m-%d') if venta.fecha else '',
            'venta_prioridad': venta.prioridad,
            'venta_destino': str(venta.destino),
            'venta_cliente': venta.cliente,
            'venta_cajas': venta.numero_cajas,
            'venta_descripcion_producto': venta.descripcion_producto,
            'venta_observaciones': venta.comentarios,
        })

    @admin.display(description='Fecha venta', ordering='venta__fecha')
    def venta_fecha(self, obj):
        if not obj:
            return ''
        return obj.venta.fecha

    @admin.display(description='Prioridad', ordering='venta__prioridad')
    def venta_prioridad(self, obj):
        if not obj:
            return ''
        return obj.venta.prioridad

    @admin.display(description='Destino', ordering='venta__destino')
    def venta_destino(self, obj):
        if not obj:
            return ''
        return obj.venta.destino

    @admin.display(description='Cliente', ordering='venta__cliente')
    def venta_cliente(self, obj):
        if not obj:
            return ''
        return obj.venta.cliente

    @admin.display(description='Cajas', ordering='venta__numero_cajas')
    def venta_cajas(self, obj):
        if not obj:
            return ''
        return obj.venta.numero_cajas

    @admin.display(description='Descripción producto')
    def venta_descripcion_producto(self, obj):
        if not obj:
            return ''
        return obj.venta.descripcion_producto

    @admin.display(description='Observaciones')
    def venta_observaciones(self, obj):
        if not obj:
            return ''
        return obj.venta.comentarios

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name in ('remolque_1', 'remolque_2'):
            kwargs['queryset'] = remolques_disponibles_para_viaje()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        if not obj.remolque_id and obj.remolque_1_id:
            obj.remolque = obj.remolque_1
        super().save_model(request, obj, form, change)


@admin.register(ProgramacionUnidad)
class ProgramacionUnidadAdmin(ImportExportModelAdmin):
    resource_classes = [ProgramacionUnidadResource]
    form = ProgramacionUnidadForm

    class Media:
        js = ('core/admin_related_info.js',)

    list_display = (
        'fecha_programacion',
        'programacion_remolque',
        'tipo_viaje',
        'unidad',
        'dolly',
        'operador',
        'aviso_operador_admin',
        'numero_vale_cena',
        'observaciones_programacion',
        'estado',
    )
    fields = (
        'programacion_remolque',
        'venta_fecha',
        'venta_prioridad',
        'venta_destino',
        'venta_cliente',
        'venta_cajas',
        'venta_descripcion_producto',
        'venta_observaciones',
        'almacen_remolque_1',
        'almacen_remolque_2',
        'almacen_numero_remision',
        'almacen_numero_pedido',
        'almacen_numero_guia',
        'almacen_numero_vale_salida',
        'almacen_observaciones',
        'unidad',
        'dolly',
        'operador',
        'tipo_viaje',
        'numero_vale_cena',
        'observaciones_programacion',
        'estado',
    )
    readonly_fields = (
        'venta_fecha',
        'venta_prioridad',
        'venta_destino',
        'venta_cliente',
        'venta_cajas',
        'venta_descripcion_producto',
        'venta_observaciones',
        'almacen_remolque_1',
        'almacen_remolque_2',
        'almacen_numero_remision',
        'almacen_numero_pedido',
        'almacen_numero_guia',
        'almacen_numero_vale_salida',
        'almacen_observaciones',
    )
    search_fields = (
        'unidad__numero_economico',
        'operador__nombre',
        'programacion_remolque__venta__cliente',
        'programacion_remolque__venta__descripcion_producto',
        'numero_vale_cena',
        'observaciones_programacion',
    )
    list_filter = ('tipo_viaje', 'estado', 'fecha_programacion')
    ordering = ('-fecha_programacion',)
    list_select_related = (
        'programacion_remolque',
        'programacion_remolque__venta',
        'programacion_remolque__venta__destino',
        'programacion_remolque__remolque_1',
        'programacion_remolque__remolque_2',
        'unidad',
        'dolly',
        'operador',
        'aviso_operador',
    )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                'programacion-remolque-info/<int:programacion_id>/',
                self.admin_site.admin_view(self.programacion_remolque_info),
                name='core_programacionunidad_programacion_remolque_info',
            ),
        ]
        return custom_urls + urls

    def programacion_remolque_info(self, request, programacion_id):
        programacion = ProgramacionRemolque.objects.select_related(
            'venta',
            'venta__destino',
            'remolque',
            'remolque_1',
            'remolque_2',
        ).get(pk=programacion_id)
        venta = programacion.venta
        return JsonResponse({
            'venta_fecha': venta.fecha.strftime('%Y-%m-%d') if venta.fecha else '',
            'venta_prioridad': venta.prioridad,
            'venta_destino': str(venta.destino),
            'venta_cliente': venta.cliente,
            'venta_cajas': venta.numero_cajas,
            'venta_descripcion_producto': venta.descripcion_producto,
            'venta_observaciones': venta.comentarios,
            'almacen_remolque_1': str(programacion.remolque_1 or programacion.remolque or ''),
            'almacen_remolque_2': str(programacion.remolque_2 or ''),
            'almacen_numero_remision': programacion.numero_remision,
            'almacen_numero_pedido': programacion.numero_pedido,
            'almacen_numero_guia': programacion.numero_guia,
            'almacen_numero_vale_salida': programacion.numero_vale_salida,
            'almacen_observaciones': programacion.observaciones_almacen,
        })

    def _programacion_remolque(self, obj):
        if not obj:
            return None
        return obj.programacion_remolque or obj.programacion_remolque_1

    def _venta(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.venta if programacion_remolque else None

    @admin.display(description='Fecha venta')
    def venta_fecha(self, obj):
        venta = self._venta(obj)
        return venta.fecha if venta else None

    @admin.display(description='Prioridad')
    def venta_prioridad(self, obj):
        venta = self._venta(obj)
        return venta.prioridad if venta else None

    @admin.display(description='Destino')
    def venta_destino(self, obj):
        venta = self._venta(obj)
        return venta.destino if venta else None

    @admin.display(description='Cliente')
    def venta_cliente(self, obj):
        venta = self._venta(obj)
        return venta.cliente if venta else None

    @admin.display(description='Cajas')
    def venta_cajas(self, obj):
        venta = self._venta(obj)
        return venta.numero_cajas if venta else None

    @admin.display(description='Descripción producto')
    def venta_descripcion_producto(self, obj):
        venta = self._venta(obj)
        return venta.descripcion_producto if venta else None

    @admin.display(description='Observaciones')
    def venta_observaciones(self, obj):
        venta = self._venta(obj)
        return venta.comentarios if venta else None

    @admin.display(description='Remolque 1')
    def almacen_remolque_1(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        if not programacion_remolque:
            return None
        return programacion_remolque.remolque_1 or programacion_remolque.remolque

    @admin.display(description='Remolque 2')
    def almacen_remolque_2(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.remolque_2 if programacion_remolque else None

    @admin.display(description='Remisión')
    def almacen_numero_remision(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.numero_remision if programacion_remolque else None

    @admin.display(description='Pedido')
    def almacen_numero_pedido(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.numero_pedido if programacion_remolque else None

    @admin.display(description='Guía')
    def almacen_numero_guia(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.numero_guia if programacion_remolque else None

    @admin.display(description='Vale salida')
    def almacen_numero_vale_salida(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.numero_vale_salida if programacion_remolque else None

    @admin.display(description='Observaciones almacén')
    def almacen_observaciones(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.observaciones_almacen if programacion_remolque else None

    @admin.display(description='Aviso operador')
    def aviso_operador_admin(self, obj):
        if not obj.pk:
            return ''
        if not obj.operador_id:
            return 'Sin operador'
        url = reverse('operador_aviso_whatsapp', args=[obj.pk])
        try:
            estado = obj.aviso_operador.estado_aviso
        except AvisoViajeOperador.DoesNotExist:
            estado = 'Pendiente'
        return format_html('<a href="{}">Avisar / copiar mensaje ({})</a>', url, estado)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'programacion_remolque':
            kwargs['label'] = 'Venta con remolque asignado'
            kwargs['queryset'] = ProgramacionRemolque.objects.select_related(
                'venta',
                'venta__destino',
                'remolque',
                'remolque_1',
                'remolque_2',
            )
        if db_field.name == 'unidad':
            kwargs['queryset'] = Unidad.objects.filter(disponible=True)
        if db_field.name == 'dolly':
            kwargs['queryset'] = Dolly.objects.filter(disponible=True)
        if db_field.name == 'operador':
            kwargs['queryset'] = Operador.objects.filter(
                disponible=True,
                bloqueado=False,
                licencia_federal=True,
                medico_actualizado=True,
                licencia_estatal=True,
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        if not obj.programacion_remolque_1_id and obj.programacion_remolque_id:
            obj.programacion_remolque_1 = obj.programacion_remolque
        if obj.estado in (ProgramacionUnidad.Estado.CERRADO, ProgramacionUnidad.Estado.CANCELADO):
            liberar_recursos_programacion(obj)
        super().save_model(request, obj, form, change)
        generar_o_actualizar_aviso_admin(obj, request)
        if obj.estado in (ProgramacionUnidad.Estado.CERRADO, ProgramacionUnidad.Estado.CANCELADO):
            liberar_recursos_programacion(obj)


@admin.register(HistoricoViaje)
class HistoricoViajeAdmin(ExportMixin, admin.ModelAdmin):
    resource_classes = [HistoricoViajeResource]

    list_display = (
        'fecha_programacion',
        'prioridad',
        'destino',
        'cliente',
        'cajas',
        'descripcion_producto',
        'observaciones',
        'remolque_1',
        'remolque_2',
        'numero_remision',
        'numero_pedido',
        'numero_guia',
        'numero_vale_salida',
        'observaciones_almacen',
        'unidad',
        'dolly',
        'operador',
        'tipo_viaje',
        'numero_vale_cena',
        'observaciones_programacion',
        'estado',
    )
    search_fields = (
        'programacion_remolque__venta__cliente',
        'programacion_remolque__venta__descripcion_producto',
        'programacion_remolque__venta__comentarios',
        'programacion_remolque__numero_remision',
        'programacion_remolque__numero_pedido',
        'programacion_remolque__numero_guia',
        'programacion_remolque__numero_vale_salida',
        'numero_vale_cena',
        'operador__nombre',
        'unidad__numero_economico',
    )
    list_filter = ('fecha_programacion', 'tipo_viaje', 'estado', 'operador')
    ordering = ('-fecha_programacion',)
    list_select_related = (
        'programacion_remolque',
        'programacion_remolque__venta',
        'programacion_remolque__venta__destino',
        'programacion_remolque__remolque_1',
        'programacion_remolque__remolque_2',
        'unidad',
        'dolly',
        'operador',
    )

    def _programacion_remolque(self, obj):
        return obj.programacion_remolque or obj.programacion_remolque_1

    def _venta(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.venta if programacion_remolque else None

    @admin.display(description='Prioridad')
    def prioridad(self, obj):
        venta = self._venta(obj)
        return venta.prioridad if venta else None

    @admin.display(description='Destino')
    def destino(self, obj):
        venta = self._venta(obj)
        return venta.destino if venta else None

    @admin.display(description='Cliente')
    def cliente(self, obj):
        venta = self._venta(obj)
        return venta.cliente if venta else None

    @admin.display(description='Cajas')
    def cajas(self, obj):
        venta = self._venta(obj)
        return venta.numero_cajas if venta else None

    @admin.display(description='Descripción producto')
    def descripcion_producto(self, obj):
        venta = self._venta(obj)
        return venta.descripcion_producto if venta else None

    @admin.display(description='Observaciones')
    def observaciones(self, obj):
        venta = self._venta(obj)
        return venta.comentarios if venta else None

    @admin.display(description='Remolque 1')
    def remolque_1(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        if not programacion_remolque:
            return None
        return programacion_remolque.remolque_1 or programacion_remolque.remolque

    @admin.display(description='Remolque 2')
    def remolque_2(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.remolque_2 if programacion_remolque else None

    @admin.display(description='Remisión')
    def numero_remision(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.numero_remision if programacion_remolque else None

    @admin.display(description='Pedido')
    def numero_pedido(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.numero_pedido if programacion_remolque else None

    @admin.display(description='Guía')
    def numero_guia(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.numero_guia if programacion_remolque else None

    @admin.display(description='Vale salida')
    def numero_vale_salida(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.numero_vale_salida if programacion_remolque else None

    @admin.display(description='Observaciones almacén')
    def observaciones_almacen(self, obj):
        programacion_remolque = self._programacion_remolque(obj)
        return programacion_remolque.observaciones_almacen if programacion_remolque else None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RegistroVigilancia)
class RegistroVigilanciaAdmin(admin.ModelAdmin):
    list_display = (
        'programacion_unidad',
        'salida_confirmada',
        'fecha_salida',
        'regreso_confirmado',
        'fecha_regreso',
        'checklist_mecanico',
        'llanta_auxiliar_salida',
        'llanta_auxiliar_regreso',
    )
    search_fields = (
        'programacion_unidad__programacion_remolque__venta__cliente',
        'programacion_unidad__unidad__numero_economico',
        'programacion_unidad__operador__nombre',
        'observaciones_salida',
        'observaciones_regreso',
    )
    list_filter = (
        'salida_confirmada',
        'regreso_confirmado',
        'checklist_mecanico',
        'fecha_salida',
        'fecha_regreso',
    )
    readonly_fields = ('fecha_salida', 'fecha_regreso')
    ordering = ('-programacion_unidad__fecha_programacion',)
    list_select_related = (
        'programacion_unidad',
        'programacion_unidad__programacion_remolque',
        'programacion_unidad__programacion_remolque__venta',
        'programacion_unidad__unidad',
        'programacion_unidad__dolly',
        'programacion_unidad__operador',
    )


admin.site.site_header = 'Torre de Control ERP Transporte'
admin.site.site_title = 'ERP Transporte Admin'
admin.site.index_title = 'Panel de control del ERP'
admin.site.index_template = 'admin/erp_index.html'
_admin_get_urls_original = admin.site.get_urls


def erp_admin_get_urls():
    custom_urls = [
        path(
            'asistente-ia/',
            admin.site.admin_view(asistente_ia_admin_view),
            name='asistente_ia_admin',
        ),
    ]
    return custom_urls + _admin_get_urls_original()


admin.site.get_urls = erp_admin_get_urls

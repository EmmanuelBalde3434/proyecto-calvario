from django.utils import timezone

from .models import EmpresaLogo, NotificacionERP, Operador


def empresa_logo(request):
    return {
        'empresa_logo_activo': EmpresaLogo.objects.filter(activo=True).first(),
    }


def notificaciones_erp(request):
    ruta = request.path.lower()
    modulo_actual = ''
    mapa = {
        'rendimiento': 'Rendimiento',
        'ecm': 'ECM',
        'nominas': 'Nominas',
        'ventas': 'Ventas',
        'programacion-remolques': 'Programacion Remolques',
        'programacion-unidades': 'Programacion Unidades y Operadores',
        'monitoreo': 'Monitoreo',
        'vigilancia': 'Vigilancia',
        'almacenes': 'Almacenes',
        'estacion-diesel': 'Estacion Diesel',
        'operador': 'Portal Operadores',
        'gestoria': 'Gestoria',
        'pronosticos': 'Pronosticos',
        'incidentes': 'Incidentes',
        'destinos': 'Destinos',
        'unidades': 'Unidades',
        'remolques': 'Remolques',
        'dollys': 'Dollys',
        'admin': 'Admin',
    }
    for clave, modulo in mapa.items():
        if clave in ruta:
            modulo_actual = modulo
            break
    qs = NotificacionERP.objects.filter(
        activa=True,
        fecha_expiracion__gt=timezone.now(),
    )
    operador = None
    if request.user.is_authenticated:
        operador = Operador.objects.filter(usuario=request.user).first()
    filtros = []
    if modulo_actual:
        filtros.append(modulo_actual)
    if modulo_actual == 'Admin':
        filtros.append('Admin')
    notificaciones = list(qs.filter(modulo_destino__in=filtros, operador_destino__isnull=True)[:5]) if filtros else []
    if operador:
        notificaciones += list(qs.filter(operador_destino=operador)[:5])
    return {
        'notificaciones_erp': notificaciones,
        'modulo_actual_notificacion': modulo_actual,
    }

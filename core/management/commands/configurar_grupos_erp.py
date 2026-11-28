from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand

from core.models import (
    AlertaIA,
    BonoLiquidacion,
    DescuentoLiquidacion,
    Destino,
    Dolly,
    GastoViaje,
    HistoricoViaje,
    LiquidacionViaje,
    MovimientoAlmacenRemolque,
    NominaOperador,
    Operador,
    ProgramacionRecolecta,
    ProgramacionRemolque,
    ProgramacionUnidad,
    RegistroECM,
    Remolque,
    RendimientoDiesel,
    Unidad,
    Venta,
)


class Command(BaseCommand):
    help = 'Configura grupos y permisos por area para el ERP de transporte.'

    def handle(self, *args, **options):
        grupos = {
            'Administrador': self.todos_los_permisos(),
            'Ventas': self.permisos([
                (Venta, ['view', 'add', 'change']),
                (Destino, ['view']),
            ]),
            'Almacén de huevo': self.permisos([
                (Venta, ['view']),
                (Remolque, ['view']),
                (ProgramacionRemolque, ['view', 'add', 'change']),
                (MovimientoAlmacenRemolque, ['view', 'add']),
            ]) | self.permisos_personalizados(MovimientoAlmacenRemolque, ['can_access_almacen_huevo']),
            'Andenes': self.permisos([
                (Remolque, ['view']),
                (MovimientoAlmacenRemolque, ['view', 'add']),
            ]) | self.permisos_personalizados(MovimientoAlmacenRemolque, ['can_access_andenes']),
            'Lavadora': self.permisos([
                (Remolque, ['view']),
                (MovimientoAlmacenRemolque, ['view', 'add']),
            ]) | self.permisos_personalizados(MovimientoAlmacenRemolque, ['can_access_lavadora']),
            'Seleccionadora': self.permisos([
                (Remolque, ['view']),
                (MovimientoAlmacenRemolque, ['view', 'add']),
            ]) | self.permisos_personalizados(MovimientoAlmacenRemolque, ['can_access_seleccionadora']),
            'Almacén de empaque': self.permisos([
                (Remolque, ['view']),
                (MovimientoAlmacenRemolque, ['view', 'add']),
            ]) | self.permisos_personalizados(MovimientoAlmacenRemolque, ['can_access_almacen_empaque']),
            'Desecho': self.permisos([
                (Remolque, ['view']),
                (MovimientoAlmacenRemolque, ['view', 'add']),
            ]) | self.permisos_personalizados(MovimientoAlmacenRemolque, ['can_access_desecho']),
            'Planta Moldeadora': self.permisos([
                (Remolque, ['view']),
                (MovimientoAlmacenRemolque, ['view', 'add']),
            ]) | self.permisos_personalizados(MovimientoAlmacenRemolque, ['can_access_planta_moldeadora']),
            'Taller Mecánico': self.permisos([
                (Remolque, ['view']),
                (MovimientoAlmacenRemolque, ['view', 'add']),
            ]) | self.permisos_personalizados(MovimientoAlmacenRemolque, ['can_access_taller_mecanico']),
            'Cono': self.permisos([
                (Remolque, ['view']),
                (MovimientoAlmacenRemolque, ['view', 'add']),
            ]) | self.permisos_personalizados(MovimientoAlmacenRemolque, ['can_access_cono']),
            'Programación': self.permisos([
                (Venta, ['view']),
                (ProgramacionRemolque, ['view']),
                (Unidad, ['view']),
                (Dolly, ['view']),
                (Operador, ['view']),
                (ProgramacionUnidad, ['view', 'add', 'change']),
                (HistoricoViaje, ['view']),
                (LiquidacionViaje, ['view']),
            ]),
            'Gastos y Liquidaciones': self.permisos([
                (ProgramacionUnidad, ['view']),
                (HistoricoViaje, ['view']),
                (LiquidacionViaje, ['view', 'add', 'change']),
                (GastoViaje, ['view', 'add', 'change', 'delete']),
                (DescuentoLiquidacion, ['view', 'add', 'change']),
                (BonoLiquidacion, ['view', 'add', 'change']),
            ]) | self.permisos_personalizados(LiquidacionViaje, [
                'can_saldar_liquidacionviaje',
                'can_reabrir_liquidacionviaje',
                'can_aprobar_gastoviaje',
            ]),
            'ECM': self.permisos([
                (ProgramacionUnidad, ['view']),
                (Unidad, ['view']),
                (Operador, ['view']),
                (Destino, ['view']),
                (RegistroECM, ['view', 'add', 'change']),
            ]),
            'Rendimiento': self.permisos([
                (ProgramacionUnidad, ['view']),
                (Unidad, ['view']),
                (Operador, ['view']),
                (Destino, ['view']),
                (RegistroECM, ['view', 'add', 'change']),
                (RendimientoDiesel, ['view', 'add', 'change']),
            ]),
            'Nominas': self.permisos([
                (ProgramacionUnidad, ['view']),
                (Operador, ['view']),
                (Destino, ['view']),
                (RendimientoDiesel, ['view']),
                (NominaOperador, ['view', 'add', 'change']),
            ]),
            'Inteligencia Artificial': self.permisos([
                (AlertaIA, ['view', 'add', 'change']),
                (ProgramacionUnidad, ['view']),
                (ProgramacionRemolque, ['view']),
                (Venta, ['view']),
                (Unidad, ['view']),
                (Remolque, ['view']),
                (Dolly, ['view']),
                (Operador, ['view']),
                (HistoricoViaje, ['view']),
            ]),
            'Supervisor': self.permisos([
                (Remolque, ['view']),
                (Unidad, ['view']),
                (Operador, ['view']),
                (MovimientoAlmacenRemolque, ['view', 'add', 'change']),
                (ProgramacionRecolecta, ['view', 'add', 'change']),
            ]),
            'Consulta / Dirección': self.permisos([
                (HistoricoViaje, ['view']),
                (Venta, ['view']),
                (ProgramacionRemolque, ['view']),
                (ProgramacionUnidad, ['view']),
                (MovimientoAlmacenRemolque, ['view']),
                (ProgramacionRecolecta, ['view']),
                (LiquidacionViaje, ['view']),
                (GastoViaje, ['view']),
                (DescuentoLiquidacion, ['view']),
                (BonoLiquidacion, ['view']),
                (RegistroECM, ['view']),
                (RendimientoDiesel, ['view']),
                (NominaOperador, ['view']),
                (AlertaIA, ['view']),
            ]),
            'Vigilancia': Permission.objects.none(),
        }

        for nombre_grupo, permisos in grupos.items():
            grupo, creado = Group.objects.get_or_create(name=nombre_grupo)
            grupo.permissions.set(permisos)

            accion = 'creado' if creado else 'actualizado'
            self.stdout.write(
                self.style.SUCCESS(
                    f'Grupo {accion}: {nombre_grupo} ({permisos.count()} permisos)'
                )
            )

        self.stdout.write(
            self.style.WARNING(
                'Este comando no crea usuarios ni cambia superusuarios. '
                'Asigna los usuarios a grupos desde el Admin de Django.'
            )
        )

    def todos_los_permisos(self):
        return Permission.objects.all()

    def permisos(self, reglas):
        permisos = Permission.objects.none()

        for modelo, acciones in reglas:
            content_type = ContentType.objects.get_for_model(modelo, for_concrete_model=False)
            codenames = [
                f'{accion}_{modelo._meta.model_name}'
                for accion in acciones
            ]
            permisos = permisos | Permission.objects.filter(
                content_type=content_type,
                codename__in=codenames,
            )

        return permisos.distinct()

    def permisos_personalizados(self, modelo, codenames):
        content_type = ContentType.objects.get_for_model(modelo, for_concrete_model=False)
        return Permission.objects.filter(content_type=content_type, codename__in=codenames)

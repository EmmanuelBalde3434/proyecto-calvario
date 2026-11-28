from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.crypto import get_random_string
from openpyxl import Workbook

from core.models import Operador


class Command(BaseCommand):
    help = 'Crea usuarios de Django para operadores sin usuario y genera un Excel con contrasenas temporales.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--salida',
            help='Ruta opcional del archivo Excel. Si no se indica, se guarda en media/usuarios_operadores/.',
        )

    def handle(self, *args, **options):
        User = get_user_model()
        grupo_operadores, _ = Group.objects.get_or_create(name='Operadores')
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = 'Usuarios operadores'
        sheet.append([
            'ID operador',
            'Nombre operador',
            'Usuario',
            'Contrasena temporal',
            'Grupo',
            'Creado si/no',
            'Observaciones',
        ])

        total_creados = 0
        total_existentes = 0

        for operador in Operador.objects.select_related('usuario').order_by('id'):
            password_temporal = ''
            creado = 'No'
            observaciones = ''

            if operador.usuario_id:
                usuario = operador.usuario
                total_existentes += 1
                observaciones = 'Ya tenia usuario. No se cambio contrasena.'
                if not usuario.groups.filter(name='Operadores').exists():
                    usuario.groups.add(grupo_operadores)
                    observaciones += ' Se agrego al grupo Operadores.'
            else:
                username = self.username_disponible(User, operador.id)
                password_temporal = self.generar_password_temporal(operador.id)
                usuario = User.objects.create_user(
                    username=username,
                    password=password_temporal,
                    first_name=operador.nombre[:150],
                    is_active=True,
                    is_staff=False,
                    is_superuser=False,
                )
                usuario.groups.add(grupo_operadores)
                operador.usuario = usuario
                operador.save(update_fields=['usuario'])
                total_creados += 1
                creado = 'Si'
                observaciones = 'Usuario creado y relacionado con operador.'

            sheet.append([
                operador.id,
                operador.nombre,
                usuario.username,
                password_temporal,
                'Operadores',
                creado,
                observaciones,
            ])

        ruta_salida = self.obtener_ruta_salida(options.get('salida'))
        ruta_salida.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(ruta_salida)

        self.stdout.write(self.style.SUCCESS(f'Usuarios creados: {total_creados}'))
        self.stdout.write(self.style.WARNING(f'Operadores que ya tenian usuario: {total_existentes}'))
        self.stdout.write(self.style.SUCCESS(f'Excel generado: {ruta_salida}'))
        self.stdout.write(
            self.style.WARNING(
                'El archivo contiene contrasenas temporales nuevas. Guardalo con cuidado y no lo publiques.'
            )
        )

    def username_disponible(self, User, operador_id):
        base = f'operador_{operador_id}'
        username = base
        contador = 1
        while User.objects.filter(username=username).exists():
            username = f'{base}_{contador}'
            contador += 1
        return username

    def generar_password_temporal(self, operador_id):
        year = timezone.localdate().year
        aleatorio = get_random_string(
            8,
            allowed_chars='ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789',
        )
        return f'Op{year}_{operador_id:04d}_{aleatorio}'

    def obtener_ruta_salida(self, salida):
        if salida:
            return Path(salida)
        timestamp = timezone.localtime().strftime('%Y%m%d_%H%M%S')
        return settings.MEDIA_ROOT / 'usuarios_operadores' / f'usuarios_operadores_{timestamp}.xlsx'

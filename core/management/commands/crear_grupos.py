from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Crea los grupos basicos del ERP de transporte.'

    def handle(self, *args, **options):
        group_names = [
            'Admin',
            'Ventas',
            'ProgramacionRemolques',
            'ProgramacionUnidades',
        ]

        for group_name in group_names:
            group, created = Group.objects.get_or_create(name=group_name)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Grupo creado: {group.name}'))
            else:
                self.stdout.write(f'Grupo ya existia: {group.name}')

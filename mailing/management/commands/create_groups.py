from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Создаёт группу Менеджер и назначает ей необходимые права доступа'

    def handle(self, *args, **options):
        manager_group, _ = Group.objects.get_or_create(name='Менеджер')
        permissions = Permission.objects.filter(
            codename__in=[
                'view_mailing',
                'can_disable_mailing',
                'view_recipient',
                'view_customuser',
                'can_block_user',
            ]
        )
        manager_group.permissions.set(permissions)
        self.stdout.write(self.style.SUCCESS('Группа "Менеджер" успешно создана и настроена.'))

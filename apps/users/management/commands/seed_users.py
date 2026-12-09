from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.users.models import CustomGroup, User

ROLE_PERMISSIONS = {
    'admin': {
        'group': 'Administrator',
        'is_superuser': True,
        'permissions': [],  # superuser ma wszystko
    },
    'admin_staff': {
        'group': 'Administracja',
        'is_superuser': False,
        'permissions': [
            'can_view_assets', 'can_create_assets', 'can_edit_assets',
            'can_change_asset_status', 'can_change_asset_location',
            'can_change_asset_responsible', 'can_add_asset_note',
            'can_manage_locations', 'can_manage_categories',
            'can_view_users',
        ],
    },
    'technician': {
        'group': 'Pracownik techniczny',
        'is_superuser': False,
        'permissions': [
            'can_view_assets', 'can_change_asset_status',
            'can_change_asset_location', 'can_add_asset_note',
        ],
    },
    'teacher': {
        'group': 'Nauczyciel',
        'is_superuser': False,
        'permissions': ['can_view_assets', 'can_add_asset_note'],
    },
    'director': {
        'group': 'Dyrektor',
        'is_superuser': False,
        'permissions': ['can_view_assets', 'can_view_asset_financial', 'can_view_users'],
    },
    'auditor': {
        'group': 'Organ kontrolny',
        'is_superuser': False,
        'permissions': ['can_view_assets', 'can_view_asset_financial', 'can_view_users'],
    },
}


class Command(BaseCommand):
    help = 'Tworzy grupy (role) i użytkowników testowych: username = hasło = nazwa roli.'

    @transaction.atomic
    def handle(self, *args, **options):
        for username, cfg in ROLE_PERMISSIONS.items():
            # 1) grupa
            group, _ = CustomGroup.objects.get_or_create(
                name=cfg['group'],
                defaults={'is_active': True},
            )
            group.is_active = True
            group.save()

            # 2) permisje do grupy
            if cfg['permissions']:
                perms = Permission.objects.filter(codename__in=cfg['permissions'])
                missing = set(cfg['permissions']) - set(perms.values_list('codename', flat=True))
                if missing:
                    self.stderr.write(f'  [UWAGA] Brak permisji w bazie: {sorted(missing)}')
                group.permissions.set(perms)

            # 3) użytkownik
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': f'{username}@szkola.local',
                    'first_name': cfg['group'],
                    'last_name': '(test)',
                    'is_staff': cfg['is_superuser'],
                    'is_superuser': cfg['is_superuser'],
                    'is_active': True,
                },
            )
            user.set_password(username)
            user.is_staff = cfg['is_superuser']
            user.is_superuser = cfg['is_superuser']
            user.is_active = True
            user.save()

            user.groups.set([group])

            action = 'utworzono' if created else 'zaktualizowano'
            self.stdout.write(
                self.style.SUCCESS(
                    f'  {action}: {username} / {username}  >  grupa "{group.name}"  '
                    f'({"superuser" if cfg["is_superuser"] else f"{len(cfg["permissions"])} permisji"})'
                )
            )

        self.stdout.write(self.style.SUCCESS('\nGotowe. Użytkownicy testowi:'))
        for username in ROLE_PERMISSIONS:
            self.stdout.write(f'  - {username} / {username}')
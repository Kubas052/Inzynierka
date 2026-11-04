from django.contrib.auth.models import AbstractUser, Group
from django.db import models


class CustomGroup(Group):
    is_active = models.BooleanField(default=True, verbose_name='Aktywna')

    class Meta:
        verbose_name = 'Rola'
        verbose_name_plural = 'Role'

    def __str__(self):
        return self.name


class User(AbstractUser):
    phone = models.CharField(max_length=15, blank=True, null=True, verbose_name='Telefon')
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name='Dział')

    class Meta:
        permissions = [
            ('can_view_users', 'Może wyświetlać użytkowników'),
            ('can_manage_users', 'Może zarządzać użytkownikami i grupami'),
        ]

    def __str__(self):
        return self.username
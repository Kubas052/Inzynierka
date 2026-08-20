from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Administrator'),
        ('admin_staff', 'Administracja'),
        ('technician', 'Pracownik techniczny'),
        ('teacher', 'Nauczyciel'),
        ('director', 'Dyrektor'),
        ('auditor', 'Organ kontrolny'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='teacher')
    phone = models.CharField(max_length=15, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
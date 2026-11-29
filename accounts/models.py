from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class CampusUserManager(UserManager):

    def create_user(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('role', 'CUSTOMER')
        return super().create_user(
            username, email, password, **extra_fields
        )

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('role', 'CAMPUS_ADMIN')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        return super().create_superuser(
            username, email, password, **extra_fields
        )


class User(AbstractUser):

    class Role(models.TextChoices):
        CUSTOMER = 'CUSTOMER', 'Customer'
        RESTAURANT_MANAGER = 'RESTAURANT_MANAGER', 'Restaurant Manager'
        CAMPUS_ADMIN = 'CAMPUS_ADMIN', 'Campus Admin'

    role = models.CharField(
        max_length=25,
        choices=Role.choices,
        default=Role.CUSTOMER
    )

    student_id = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )

    phone = models.CharField(max_length=15, blank=True)

    objects = CampusUserManager()

    def __str__(self):
        return f"{self.username} ({self.role})"
from django.conf import settings
from django.db import models


class Restaurant(models.Model):

    name = models.CharField(max_length=100, unique=True)

    location = models.CharField(max_length=150, blank=True)

    description = models.TextField(blank=True)

    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_restaurants'
    )

    is_active = models.BooleanField(default=True)

    opening_time = models.TimeField(null=True, blank=True)

    closing_time = models.TimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
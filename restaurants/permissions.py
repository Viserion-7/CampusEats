from django.core.exceptions import PermissionDenied

from .models import Restaurant


def get_managed_restaurant(user):

    if not user.is_authenticated:
        raise PermissionDenied

    if user.role != 'RESTAURANT_MANAGER':
        raise PermissionDenied

    restaurant = Restaurant.objects.filter(
        manager=user,
        is_active=True
    ).first()

    if restaurant is None:
        raise PermissionDenied

    return restaurant


def get_accessible_restaurants(user):

    if user.role == 'CAMPUS_ADMIN':
        return Restaurant.objects.all()

    if user.role == 'RESTAURANT_MANAGER':
        return Restaurant.objects.filter(
            manager=user
        )

    return Restaurant.objects.none()
from django.shortcuts import render, get_object_or_404

from accounts.decorators import role_required
from accounts.models import User
from .models import Restaurant


@role_required(User.Role.CUSTOMER)
def restaurant_list(request):

    restaurants = Restaurant.objects.filter(
        is_active=True
    ).order_by('name')

    return render(
        request,
        'customer/restaurants.html',
        {'restaurants': restaurants}
    )
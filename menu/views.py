from django.shortcuts import render, get_object_or_404

from accounts.decorators import role_required
from accounts.models import User
from restaurants.models import Restaurant
from .models import MenuItem


@role_required(User.Role.CUSTOMER)
def restaurant_menu(request, restaurant_id):

    restaurant = get_object_or_404(
        Restaurant,
        id=restaurant_id,
        is_active=True
    )

    menu_items = MenuItem.objects.filter(
        restaurant=restaurant,
        is_available=True
    ).select_related('category')

    return render(
        request,
        'customer/menu.html',
        {
            'restaurant': restaurant,
            'menu_items': menu_items
        }
    )
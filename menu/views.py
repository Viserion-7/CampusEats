from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST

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

@role_required(User.Role.RESTAURANT_MANAGER)
def manager_menu(request):

    restaurant = get_object_or_404(
        Restaurant,
        manager=request.user,
        is_active=True
    )

    menu_items = MenuItem.objects.filter(
        restaurant=restaurant
    ).select_related('category').order_by('category__name', 'name')

    return render(
        request,
        'restaurant/manage_menu.html',
        {
            'restaurant': restaurant,
            'menu_items': menu_items
        }
    )


@role_required(User.Role.RESTAURANT_MANAGER)
@require_POST
def toggle_item_availability(request, item_id):

    restaurant = get_object_or_404(
        Restaurant,
        manager=request.user,
        is_active=True
    )

    item = get_object_or_404(
        MenuItem,
        id=item_id,
        restaurant=restaurant
    )

    item.is_available = not item.is_available
    item.save(update_fields=['is_available'])

    if item.is_available:
        messages.success(request, f'{item.name} is now available.')
    else:
        messages.success(request, f'{item.name} is now marked out of stock.')

    return redirect('manager_menu')
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.db import transaction

from accounts.decorators import role_required
from accounts.models import User
from inventory.models import Inventory, InventoryMovement
from restaurants.models import Restaurant
from .models import MenuItem, MenuCategory
from .forms import MenuItemForm, MenuItemEditForm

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
    ).select_related('category').order_by(
        'category__name', 'name'
    )

    for item in menu_items:
        inventory, _ = Inventory.objects.get_or_create(
            menu_item=item
        )
        item.inventory = inventory

    return render(
        request,
        'restaurant/manage_menu.html',
        {
            'restaurant': restaurant,
            'menu_items': menu_items
        }
    )


@role_required(User.Role.RESTAURANT_MANAGER)
def add_menu_item(request):
    restaurant = get_object_or_404(
        Restaurant,
        manager=request.user,
        is_active=True
    )

    if request.method == 'POST':
        form = MenuItemForm(
            request.POST,
            request.FILES,
            restaurant=restaurant
        )

        if form.is_valid():
            with transaction.atomic():
                # Select an existing category or create a new one
                category = form.cleaned_data.get('category')
                new_category = form.cleaned_data.get('new_category', '').strip()

                if new_category:
                    category = MenuCategory.objects.filter(
                        restaurant=restaurant,
                        name__iexact=new_category
                    ).first()

                    if not category:
                        category = MenuCategory.objects.create(
                            restaurant=restaurant,
                            name=new_category
                        )

                item = form.save(commit=False)
                item.restaurant = restaurant
                item.category = category

                initial_stock = form.cleaned_data['initial_stock']
                daily_stock = form.cleaned_data['daily_stock_quantity']

                item.is_available = initial_stock > 0
                item.save()

                Inventory.objects.create(
                    menu_item=item,
                    quantity=initial_stock,
                    daily_stock_quantity=daily_stock
                )

                if initial_stock > 0:
                    InventoryMovement.objects.create(
                        menu_item=item,
                        movement_type=InventoryMovement.MovementType.RESTOCK,
                        quantity_change=initial_stock,
                        balance_after=initial_stock,
                        changed_by=request.user,
                        note='Initial stock when menu item was created'
                    )

            messages.success(
                request,
                f'{item.name} added successfully!'
            )
            return redirect('manager_menu')

    else:
        form = MenuItemForm(restaurant=restaurant)

    return render(
        request,
        'restaurant/add_menu_item.html',
        {
            'form': form,
            'restaurant': restaurant
        }
    )


@role_required(User.Role.RESTAURANT_MANAGER)
def edit_menu_item(request, item_id):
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

    if request.method == 'POST':
        form = MenuItemEditForm(
            request.POST,
            request.FILES,
            instance=item,
            restaurant=restaurant
        )

        if form.is_valid():
            with transaction.atomic():
                category = form.cleaned_data.get('category')
                new_category = form.cleaned_data.get(
                    'new_category', ''
                ).strip()

                if new_category:
                    category = MenuCategory.objects.filter(
                        restaurant=restaurant,
                        name__iexact=new_category
                    ).first()

                    if not category:
                        category = MenuCategory.objects.create(
                            restaurant=restaurant,
                            name=new_category
                        )

                updated_item = form.save(commit=False)
                updated_item.category = category
                updated_item.save()

            messages.success(
                request,
                f'{updated_item.name} updated successfully!'
            )
            return redirect('manager_menu')

    else:
        form = MenuItemEditForm(
            instance=item,
            restaurant=restaurant
        )

    return render(
        request,
        'restaurant/edit_menu_item.html',
        {
            'form': form,
            'restaurant': restaurant,
            'item': item
        }
    )

@role_required(User.Role.RESTAURANT_MANAGER)
@require_POST
def update_item_stock(request, item_id):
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

    action = request.POST.get('action')

    try:
        with transaction.atomic():
            inventory, _ = Inventory.objects.get_or_create(
                menu_item=item
            )

            old_quantity = inventory.quantity

            if action == 'zero':
                new_quantity = 0
                movement_type = InventoryMovement.MovementType.ADJUSTMENT

            elif action == 'restock':
                new_quantity = inventory.daily_stock_quantity
                movement_type = InventoryMovement.MovementType.RESTOCK

            elif action == 'save':
                new_quantity = int(request.POST.get('quantity', ''))
                daily_quantity = int(
                    request.POST.get('daily_stock_quantity', '')
                )

                if new_quantity < 0 or daily_quantity < 0:
                    raise ValueError

                inventory.daily_stock_quantity = daily_quantity
                movement_type = InventoryMovement.MovementType.ADJUSTMENT

            else:
                messages.error(request, 'Invalid stock action.')
                return redirect('manager_menu')

            difference = new_quantity - old_quantity

            inventory.quantity = new_quantity
            inventory.save()

            item.is_available = new_quantity > 0
            item.save(update_fields=['is_available'])

            if difference != 0:
                InventoryMovement.objects.create(
                    menu_item=item,
                    movement_type=movement_type,
                    quantity_change=difference,
                    balance_after=new_quantity,
                    changed_by=request.user,
                    note='Manager stock update'
                )

    except (ValueError, TypeError):
        messages.error(
            request,
            'Please enter valid non-negative stock quantities.'
        )
        return redirect('manager_menu')

    messages.success(
        request,
        f'{item.name} stock updated to {new_quantity}.'
    )

    return redirect('manager_menu')
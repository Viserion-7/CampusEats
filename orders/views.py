from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.views.decorators.http import require_POST
from django.shortcuts import render, redirect, get_object_or_404

from accounts.decorators import role_required
from accounts.models import User
from menu.models import MenuItem
from payments.models import Payment
from .services import create_order, update_order_status, verify_pickup_token
from .models import Order
from payments.services import verify_payment
from debts.services import get_outstanding_balance

@role_required(User.Role.CUSTOMER)
def add_to_cart(request, item_id):

    if request.method != 'POST':
        return redirect('restaurant_list')

    item = get_object_or_404(
        MenuItem.objects.select_related('restaurant'),
        id=item_id,
        is_available=True,
        restaurant__is_active=True
    )

    try:
        quantity = int(request.POST.get('quantity', 1))

        if quantity < 1 or quantity > 20:
            raise ValueError

    except (ValueError, TypeError):
        messages.error(request, 'Invalid quantity.')
        return redirect(
            'restaurant_menu',
            restaurant_id=item.restaurant_id
        )

    cart = request.session.get('cart', {})

    # Keep all cart items from one restaurant.
    if cart:
        existing_ids = list(cart.keys())

        existing_item = MenuItem.objects.filter(
            id__in=existing_ids
        ).first()

        if (
            existing_item and
            existing_item.restaurant_id != item.restaurant_id
        ):
            messages.error(
                request,
                'Your cart contains items from another restaurant. '
                'Please clear your cart first.'
            )
            return redirect('cart')

    current_quantity = int(cart.get(str(item.id), 0))

    if current_quantity + quantity > 20:
        messages.error(
            request,
            'Maximum quantity per item is 20.'
        )
        return redirect(
            'restaurant_menu',
            restaurant_id=item.restaurant_id
        )

    cart[str(item.id)] = current_quantity + quantity

    request.session['cart'] = cart
    request.session.modified = True

    messages.success(request, 'Item added to cart.')

    return redirect(
        'restaurant_menu',
        restaurant_id=item.restaurant_id
    )


@role_required(User.Role.CUSTOMER)
def cart_view(request):

    cart = request.session.get('cart', {})

    items = []
    total = Decimal('0.00')

    menu_items = MenuItem.objects.filter(
        id__in=cart.keys(),
        is_available=True,
        restaurant__is_active=True
    )

    for item in menu_items:

        quantity = int(cart[str(item.id)])

        subtotal = item.price * quantity

        items.append({
            'item': item,
            'quantity': quantity,
            'subtotal': subtotal
        })

        total += subtotal

    current_debt = Decimal("0.00")
    projected_debt = Decimal("0.00")
    restaurant = None

    if items:
        restaurant = items[0]["item"].restaurant

        current_debt = get_outstanding_balance(
            student=request.user,
            restaurant=restaurant
        )

        projected_debt = current_debt + total
    return render(
        request,
        'customer/cart.html',
        {
            'items': items,
            'total': total,
            'restaurant': restaurant,
            'current_debt': current_debt,
            'projected_debt': projected_debt,
        }
    )


@role_required(User.Role.CUSTOMER)
def update_cart(request, item_id):

    if request.method != 'POST':
        return redirect('cart')

    cart = request.session.get('cart', {})

    if str(item_id) not in cart:
        return redirect('cart')

    try:
        quantity = int(request.POST.get('quantity'))

        if quantity < 0 or quantity > 20:
            raise ValueError

    except (ValueError, TypeError):
        messages.error(request, 'Invalid quantity.')
        return redirect('cart')

    if quantity == 0:
        cart.pop(str(item_id))
    else:
        cart[str(item_id)] = quantity

    request.session['cart'] = cart
    request.session.modified = True

    return redirect('cart')


@role_required(User.Role.CUSTOMER)
def clear_cart(request):

    if request.method == 'POST':
        request.session['cart'] = {}
        request.session.modified = True

    return redirect('cart')

@role_required(User.Role.CUSTOMER)

def checkout(request):
    cart = request.session.get('cart', {})

    if not cart:
        messages.error(request, 'Your cart is empty.')
        return redirect('cart')

    # Build cart details for the checkout summary
    items = []
    total = 0

    for item_id, quantity in cart.items():
        try:
            menu_item = MenuItem.objects.get(
                id=item_id,
                is_available=True
            )

            quantity = int(quantity)

            if quantity <= 0 or quantity > 20:
                continue

            subtotal = menu_item.price * quantity
            total += subtotal

            items.append({
                'item': menu_item,
                'quantity': quantity,
                'subtotal': subtotal,
            })

        except (MenuItem.DoesNotExist, ValueError, TypeError):
            continue

    if not items:
        messages.error(request, 'Your cart has no valid items.')
        return redirect('cart')

    if request.method == 'POST':

        payment_method = request.POST.get('payment_method')

        allowed_methods = [
            choice[0] for choice in Payment.Method.choices
        ]

        if payment_method not in allowed_methods:
            messages.error(request, 'Invalid payment method.')
            return redirect('checkout')

        try:
            order = create_order(
                customer=request.user,
                cart=cart,
                payment_method=payment_method
            )

            request.session['cart'] = {}
            request.session.modified = True

            return redirect(
                'order_success',
                order_id=order.id
            )

        except ValidationError as error:
            messages.error(request, str(error))
            return redirect('cart')

    restaurant = items[0]['item'].restaurant

    current_debt = get_outstanding_balance(
        student=request.user,
        restaurant=restaurant
    )

    projected_debt = current_debt + total

    return render(
        request,
        'customer/checkout.html',
        {
            'items': items,
            'total': total,
            'current_debt': current_debt,
            'projected_debt': projected_debt,
            'restaurant': restaurant,
        }
    )

@role_required(User.Role.CUSTOMER)
def order_success(request, order_id):

    from .models import Order

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=request.user
    )

    return render(
        request,
        'customer/order_success.html',
        {'order': order}
    )


@role_required(User.Role.CUSTOMER)
def my_orders(request):

    from .models import Order

    orders = Order.objects.filter(
        customer=request.user
    ).select_related(
        'restaurant'
    ).order_by('-created_at')

    return render(
        request,
        'customer/my_orders.html',
        {'orders': orders}
    )

@role_required(User.Role.RESTAURANT_MANAGER)
def manager_order_queue(request):
    orders = (
        Order.objects
        .filter(restaurant__manager=request.user)
        .select_related("customer", "restaurant")
        .prefetch_related("items")
        .order_by("-created_at")
    )

    return render(request, "restaurant/order_queue.html", {
        "orders": orders,
    })

@role_required(User.Role.RESTAURANT_MANAGER)
@require_POST
def manager_update_order_status(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        restaurant__manager=request.user
    )

    new_status = request.POST.get("status")
    note = request.POST.get("note", "")

    try:
        update_order_status(
            order_id=order.id,
            manager=request.user,
            new_status=new_status,
            note=note
        )
        messages.success(
            request,
            f"Order #{order.id} updated to {order.get_status_display()}."
        )

    except ValidationError as error:
        messages.error(request, " ".join(error.messages))

    return redirect("manager_order_queue")

@role_required(User.Role.RESTAURANT_MANAGER)
@require_POST
def manager_verify_pickup(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        restaurant__manager=request.user
    )

    submitted_token = request.POST.get("pickup_token", "")

    try:
        verify_pickup_token(
            order_id=order.id,
            manager=request.user,
            submitted_token=submitted_token
        )

        messages.success(
            request,
            f"Order #{order.id} successfully completed."
        )

    except ValidationError as error:
        messages.error(request, " ".join(error.messages))

    return redirect("manager_order_queue")

@role_required(User.Role.RESTAURANT_MANAGER)
@require_POST
def manager_verify_payment(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        restaurant__manager=request.user
    )

    try:
        payment = verify_payment(
            order_id=order.id,
            manager=request.user
        )

        messages.success(
            request,
            f"Payment of ₹{payment.amount} verified successfully."
        )

    except ValidationError as error:
        messages.error(request, " ".join(error.messages))

    return redirect("manager_order_queue")

from decimal import Decimal
import secrets

from django.db import transaction
from django.core.exceptions import ValidationError

from accounts.models import User
from menu.models import MenuItem
from restaurants.models import Restaurant
from inventory.models import Inventory, InventoryMovement
from debts.models import DebtTransaction
from .models import Order, OrderItem, OrderStatusHistory

from payments.models import Payment
from debts.services import record_debt, record_debt_reversal

@transaction.atomic
def create_order(customer, cart, payment_method):

    if customer.role != User.Role.CUSTOMER:
        raise ValidationError("Only customers can place orders.")

    if not cart:
        raise ValidationError("Your cart is empty.")

    item_ids = list(cart.keys())

    # Lock menu records while validating the order.
    menu_items = list(
        MenuItem.objects.select_for_update()
        .filter(
            id__in=item_ids,
            is_available=True,
            restaurant__is_active=True
        )
        .select_related('restaurant')
    )

    if len(menu_items) != len(set(item_ids)):
        raise ValidationError(
            "Some products are no longer available."
        )

    restaurants = {
        item.restaurant_id for item in menu_items
    }

    if len(restaurants) != 1:
        raise ValidationError(
            "An order can contain products from only one outlet."
        )

    restaurant = menu_items[0].restaurant

    total = Decimal('0.00')
    order_lines = []

    # Validate all quantities and inventory before creating the order.
    for item in menu_items:

        try:
            quantity = int(cart[str(item.id)])
        except (ValueError, TypeError, KeyError):
            raise ValidationError("Invalid cart quantity.")

        if quantity < 1 or quantity > 20:
            raise ValidationError("Invalid product quantity.")

        inventory = Inventory.objects.select_for_update().filter(
            menu_item=item
        ).first()

        if inventory and inventory.quantity < quantity:
            raise ValidationError(
                f"Insufficient stock for {item.name}."
            )

        line_total = item.price * quantity
        total += line_total

        order_lines.append({
            'item': item,
            'quantity': quantity,
            'inventory': inventory,
            'line_total': line_total
        })

    # Create the main transaction.
    order = Order.objects.create(
        customer=customer,
        restaurant=restaurant,
        total_amount=total
    )

    # Create order item snapshots.
    for line in order_lines:

        item = line['item']
        quantity = line['quantity']

        OrderItem.objects.create(
            order=order,
            menu_item=item,
            item_name=item.name,
            quantity=quantity,
            unit_price=item.price,
            line_total=line['line_total']
        )

        # Deduct tracked stock atomically.
        inventory = line['inventory']

        if inventory:

            inventory.quantity -= quantity
            inventory.save(update_fields=[
                'quantity',
                'updated_at'
            ])

            InventoryMovement.objects.create(
                menu_item=item,
                movement_type=InventoryMovement.MovementType.ORDER,
                quantity_change=-quantity,
                balance_after=inventory.quantity,
                order=order,
                changed_by=customer,
                note=f"Stock consumed for Order #{order.id}"
            )

    # Record the initial order status.
    OrderStatusHistory.objects.create(
        order=order,
        status=Order.Status.PENDING,
        changed_by=customer,
        note="Order placed by customer."
    )

    # Create payment record.
    payment_status = (
        Payment.Status.DEFERRED
        if payment_method == Payment.Method.DEBT
        else Payment.Status.PENDING
    )

    Payment.objects.create(
        order=order,
        amount=total,
        method=payment_method,
        status=payment_status
    )

    if payment_method == Payment.Method.DEBT:
        record_debt(
            student=customer,
            restaurant=restaurant,
            order=order
        )

    return order

@transaction.atomic
def update_order_status(order_id, manager, new_status, note=""):
    order = (
        Order.objects
        .select_for_update()
        .select_related("restaurant")
        .get(id=order_id)
    )

    # Verify outlet ownership
    if order.restaurant.manager_id != manager.id:
        raise ValidationError("You are not authorised to manage this order.")

    # Define valid status transitions
    allowed_transitions = {
        Order.Status.PENDING: [
            Order.Status.ACCEPTED,
            Order.Status.REJECTED,
        ],
        Order.Status.ACCEPTED: [
            Order.Status.PREPARING,
        ],
        Order.Status.PREPARING: [
            Order.Status.READY,
        ],
        Order.Status.READY: [
            Order.Status.COMPLETED,
        ],
    }

    if new_status not in allowed_transitions.get(order.status, []):
        raise ValidationError(
            f"Cannot change order from {order.status} to {new_status}."
        )

    # Restore inventory if the order is rejected
    if new_status == Order.Status.REJECTED:
        from inventory.models import Inventory, InventoryMovement

        for item in order.items.all():
            inventory = Inventory.objects.select_for_update().filter(
                menu_item=item.menu_item
            ).first()

            if inventory:
                inventory.quantity += item.quantity
                inventory.save(update_fields=["quantity", "updated_at"])

                InventoryMovement.objects.create(
                    menu_item=item.menu_item,
                    movement_type=InventoryMovement.MovementType.RESTORE,
                    quantity_change=item.quantity,
                    balance_after=inventory.quantity,
                    order=order,
                    changed_by=manager,
                    note="Stock restored because order was rejected."
                )

    order.status = new_status
    order.save(update_fields=["status", "updated_at"])

    if new_status == Order.Status.REJECTED:
        payment = Payment.objects.filter(order=order).first()

        if payment and payment.method == Payment.Method.DEBT:
            record_debt_reversal(
                order=order,
                manager=manager
            )

    OrderStatusHistory.objects.create(
        order=order,
        status=new_status,
        changed_by=manager,
        note=note,
    )

    return order

@transaction.atomic
def verify_pickup_token(order_id, manager, submitted_token):
    order = (
        Order.objects
        .select_for_update()
        .select_related("restaurant")
        .get(id=order_id)
    )

    # Verify outlet ownership
    if order.restaurant.manager_id != manager.id:
        raise ValidationError(
            "You are not authorised to manage this order."
        )

    # Only READY orders can be completed
    if order.status != Order.Status.READY:
        raise ValidationError(
            "Only orders marked READY can be picked up."
        )

    # Validate the student's token
    submitted_token = (submitted_token or "").strip().upper()

    if not secrets.compare_digest(
        submitted_token,
        order.pickup_token
    ):
        raise ValidationError("Invalid pickup token.")
    
    payment = Payment.objects.get(order=order)

    if payment.method == Payment.Method.DEBT:
        debt_recorded = DebtTransaction.objects.filter(
            order=order,
            transaction_type=DebtTransaction.TransactionType.DEBT
        ).exists()

        debt_reversed = DebtTransaction.objects.filter(
            order=order,
            transaction_type=DebtTransaction.TransactionType.REVERSAL
        ).exists()

        if not debt_recorded or debt_reversed:
            raise ValueError("Valid debt record not found for this order.")

    elif payment.status != Payment.Status.PAID:
        raise ValueError("Payment must be verified before pickup.")
    
    order.status = Order.Status.COMPLETED
    order.save(update_fields=["status", "updated_at"])

    OrderStatusHistory.objects.create(
        order=order,
        status=Order.Status.COMPLETED,
        changed_by=manager,
        note="Pickup token verified. Order handed over to customer."
    )

    return order


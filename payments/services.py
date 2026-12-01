from django.db import transaction
from django.core.exceptions import ValidationError

from orders.models import Order
from .models import Payment

@transaction.atomic
def verify_payment(order_id, manager):
    order = (
        Order.objects
        .select_for_update()
        .select_related("restaurant")
        .get(id=order_id)
    )

    if order.restaurant.manager_id != manager.id:
        raise ValidationError(
            "You are not authorised to verify this payment."
        )

    if order.status not in [
        Order.Status.READY,
        Order.Status.COMPLETED,
    ]:
        raise ValidationError(
            "Payment can only be verified when the order is ready."
        )

    payment = Payment.objects.select_for_update().get(order=order)

    if payment.status == Payment.Status.PAID:
        raise ValidationError("This payment has already been verified.")

    if payment.method == Payment.Method.DEBT:
        raise ValueError(
            "Debt orders cannot be verified as counter payments."
        )
    
    if payment.status != Payment.Status.PENDING:
        raise ValidationError("Payment is not pending.")

    if payment.method == Payment.Method.ONLINE:
        raise ValidationError(
            "Online payments require gateway verification."
        )

    payment.status = Payment.Status.PAID
    payment.save(update_fields=["status", "updated_at"])

    return payment
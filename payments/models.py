from django.db import models
from orders.models import Order


class Payment(models.Model):

    class Method(models.TextChoices):
        CASH = 'CASH', 'Cash'
        UPI_COUNTER = 'UPI_COUNTER', 'UPI at Counter'
        ONLINE = 'ONLINE', 'Online Payment'
        DEBT = 'DEBT', 'Add to Debt'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        PAID = 'PAID', 'Paid'
        FAILED = 'FAILED', 'Failed'
        REFUNDED = 'REFUNDED', 'Refunded'
        DEFERRED = 'DEFERRED', 'Added to Debt'

    order = models.OneToOneField(
        Order,
        on_delete=models.PROTECT,
        related_name='payment'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    method = models.CharField(
        max_length=15,
        choices=Method.choices
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING
    )

    transaction_reference = models.CharField(
        max_length=100,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Payment for Order {self.order_id}"
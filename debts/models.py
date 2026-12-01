
from django.db import models
from django.db.models import Q

from accounts.models import User
from restaurants.models import Restaurant
from orders.models import Order


class DebtTransaction(models.Model):

    class TransactionType(models.TextChoices):
        DEBT = "DEBT", "Debt Added"
        REPAYMENT = "REPAYMENT", "Repayment"
        REVERSAL = "REVERSAL", "Debt Reversed"

    class PaymentMethod(models.TextChoices):
        CASH = "CASH", "Cash"
        UPI = "UPI", "UPI"

    # Student whose debt account is affected
    student = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="debt_transactions"
    )

    # Restaurant to which this debt belongs
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.PROTECT,
        related_name="debt_transactions"
    )

    transaction_type = models.CharField(
        max_length=10,
        choices=TransactionType.choices
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # Only debt additions are linked to an order
    order = models.ForeignKey(
        Order,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="debt_transactions"
    )

    # Only repayments have a payment method
    payment_method = models.CharField(
        max_length=10,
        choices=PaymentMethod.choices,
        null=True,
        blank=True
    )

    # Manager who recorded a repayment
    # Null for automatically generated debt entries
    recorded_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="recorded_debt_transactions"
    )

    note = models.CharField(
        max_length=255,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="debt_transaction_amount_positive"
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        transaction_type="DEBT",
                        order__isnull=False,
                        payment_method__isnull=True,
                        recorded_by__isnull=True
                    )
                    |
                    Q(
                        transaction_type="REPAYMENT",
                        order__isnull=True,
                        payment_method__in=["CASH", "UPI"],
                        recorded_by__isnull=False
                    )
                    |
                    Q(
                        transaction_type="REVERSAL",
                        order__isnull=False,
                        payment_method__isnull=True,
                        recorded_by__isnull=False
                    )
                ),
                name="debt_transaction_valid_type"
            )
        ]

    def __str__(self):
        return (
            f"{self.get_transaction_type_display()} - "
            f"{self.student.username} - ₹{self.amount}"
        )

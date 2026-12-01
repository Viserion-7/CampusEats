
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum, Q, Case, When, F, DecimalField

from accounts.models import User
from orders.models import Order

from .models import DebtTransaction


def get_outstanding_balance(student, restaurant=None):
    transactions = DebtTransaction.objects.filter(student=student)

    if restaurant:
        transactions = transactions.filter(restaurant=restaurant)

    balance = transactions.aggregate(
        balance=Sum(
            Case(
                When(
                    transaction_type=DebtTransaction.TransactionType.DEBT,
                    then=F("amount")
                ),
                When(
                    transaction_type__in=[
                        DebtTransaction.TransactionType.REPAYMENT,
                        DebtTransaction.TransactionType.REVERSAL,
                    ],
                    then=-F("amount")
                ),
                output_field=DecimalField(
                    max_digits=12,
                    decimal_places=2
                )
            )
        )
    )["balance"]

    return balance if balance is not None else Decimal("0.00")

@transaction.atomic
def record_debt(student, restaurant, order):
    """
    Record an order amount as student debt.
    """

    if student.role != User.Role.CUSTOMER:
        raise ValidationError("Only students can accumulate debt.")

    if order.customer_id != student.id:
        raise ValidationError("This order does not belong to the student.")

    if order.restaurant_id != restaurant.id:
        raise ValidationError("This order belongs to another restaurant.")

    if DebtTransaction.objects.filter(
        order=order,
        transaction_type=DebtTransaction.TransactionType.DEBT
    ).exists():
        raise ValidationError("Debt has already been recorded for this order.")

    return DebtTransaction.objects.create(
        student=student,
        restaurant=restaurant,
        transaction_type=DebtTransaction.TransactionType.DEBT,
        amount=order.total_amount,
        order=order
    )

@transaction.atomic
def record_debt_reversal(order, manager):
    debt_entry = DebtTransaction.objects.select_for_update().filter(
        order=order,
        transaction_type=DebtTransaction.TransactionType.DEBT
    ).first()

    if not debt_entry:
        return None

    if order.status != Order.Status.REJECTED:
        raise ValueError("Only rejected orders can have their debt reversed.")

    if manager.role != User.Role.RESTAURANT_MANAGER:
        raise ValueError("Only restaurant managers can reverse debt.")

    if order.restaurant.manager_id != manager.id:
        raise ValueError("You cannot reverse debt for another restaurant.")

    already_reversed = DebtTransaction.objects.filter(
        order=order,
        transaction_type=DebtTransaction.TransactionType.REVERSAL
    ).exists()

    if already_reversed:
        return None

    outstanding = get_outstanding_balance(
        student=debt_entry.student,
        restaurant=debt_entry.restaurant
    )

    reversal_amount = min(debt_entry.amount, outstanding)

    if reversal_amount <= 0:
        return None

    return DebtTransaction.objects.create(
        student=debt_entry.student,
        restaurant=debt_entry.restaurant,
        transaction_type=DebtTransaction.TransactionType.REVERSAL,
        amount=reversal_amount,
        order=order,
        recorded_by=manager,
        note=f"Reversal for rejected order #{order.id}"
    )

@transaction.atomic
def record_repayment(student, restaurant, manager, amount, payment_method, note=""):
    """
    Record a full or partial repayment.
    Only the manager assigned to the restaurant can record it.
    """

    if manager.role != User.Role.RESTAURANT_MANAGER:
        raise ValidationError("Only restaurant managers can record repayments.")

    if restaurant.manager_id != manager.id:
        raise ValidationError("You cannot manage debts for another restaurant.")

    if amount <= 0:
        raise ValidationError("Repayment amount must be greater than zero.")

    allowed_methods = [
        DebtTransaction.PaymentMethod.CASH,
        DebtTransaction.PaymentMethod.UPI
    ]

    if payment_method not in allowed_methods:
        raise ValidationError("Invalid repayment method.")

    # Lock existing debt transactions while calculating the balance.
    list(
        DebtTransaction.objects.select_for_update().filter(
            student=student,
            restaurant=restaurant
        )
    )

    outstanding = get_outstanding_balance(student, restaurant)

    if outstanding <= 0:
        raise ValidationError("This student has no outstanding debt here.")

    if amount > outstanding:
        raise ValidationError(
            f"Repayment cannot exceed the outstanding balance of ₹{outstanding}."
        )

    return DebtTransaction.objects.create(
        student=student,
        restaurant=restaurant,
        transaction_type=DebtTransaction.TransactionType.REPAYMENT,
        amount=amount,
        payment_method=payment_method,
        recorded_by=manager,
        note=note
    )

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import User
from restaurants.models import Restaurant
from orders.models import Order

from .models import DebtTransaction
from .services import (
    record_debt,
    record_repayment,
    get_outstanding_balance,
)


class DebtServiceTests(TestCase):

    def setUp(self):
        self.student = User.objects.create_user(
            username="debt_student",
            password="test123",
            role=User.Role.CUSTOMER,
            student_id="TEST001"
        )

        self.manager = User.objects.create_user(
            username="debt_manager",
            password="test123",
            role=User.Role.RESTAURANT_MANAGER
        )

        self.other_manager = User.objects.create_user(
            username="other_manager",
            password="test123",
            role=User.Role.RESTAURANT_MANAGER
        )

        self.restaurant = Restaurant.objects.create(
            name="Debt Test Cafe",
            location="Test Campus",
            manager=self.manager
        )

        self.other_restaurant = Restaurant.objects.create(
            name="Other Test Cafe",
            location="Test Campus",
            manager=self.other_manager
        )

        self.order = Order.objects.create(
            customer=self.student,
            restaurant=self.restaurant,
            total_amount=Decimal("200.00")
        )

    def test_record_debt(self):
        record_debt(
            self.student,
            self.restaurant,
            self.order
        )

        self.assertEqual(
            get_outstanding_balance(self.student, self.restaurant),
            Decimal("200.00")
        )

    def test_duplicate_debt_is_rejected(self):
        record_debt(self.student, self.restaurant, self.order)

        with self.assertRaises(ValidationError):
            record_debt(self.student, self.restaurant, self.order)

    def test_partial_repayment(self):
        record_debt(self.student, self.restaurant, self.order)

        record_repayment(
            self.student,
            self.restaurant,
            self.manager,
            Decimal("75.00"),
            DebtTransaction.PaymentMethod.CASH
        )

        self.assertEqual(
            get_outstanding_balance(self.student, self.restaurant),
            Decimal("125.00")
        )

    def test_full_repayment(self):
        record_debt(self.student, self.restaurant, self.order)

        record_repayment(
            self.student,
            self.restaurant,
            self.manager,
            Decimal("200.00"),
            DebtTransaction.PaymentMethod.UPI
        )

        self.assertEqual(
            get_outstanding_balance(self.student, self.restaurant),
            Decimal("0.00")
        )

    def test_overpayment_is_rejected(self):
        record_debt(self.student, self.restaurant, self.order)

        with self.assertRaises(ValidationError):
            record_repayment(
                self.student,
                self.restaurant,
                self.manager,
                Decimal("250.00"),
                DebtTransaction.PaymentMethod.CASH
            )

    def test_wrong_manager_cannot_record_repayment(self):
        record_debt(self.student, self.restaurant, self.order)

        with self.assertRaises(ValidationError):
            record_repayment(
                self.student,
                self.restaurant,
                self.other_manager,
                Decimal("50.00"),
                DebtTransaction.PaymentMethod.CASH
            )

    def test_restaurant_balances_are_separate(self):
        record_debt(self.student, self.restaurant, self.order)

        other_order = Order.objects.create(
            customer=self.student,
            restaurant=self.other_restaurant,
            total_amount=Decimal("100.00")
        )

        record_debt(
            self.student,
            self.other_restaurant,
            other_order
        )

        self.assertEqual(
            get_outstanding_balance(self.student, self.restaurant),
            Decimal("200.00")
        )

        self.assertEqual(
            get_outstanding_balance(self.student, self.other_restaurant),
            Decimal("100.00")
        )
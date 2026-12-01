from decimal import Decimal, InvalidOperation

from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.views.decorators.http import require_http_methods

from accounts.decorators import role_required
from accounts.models import User
from .models import DebtTransaction
from .services import get_outstanding_balance, record_repayment
from restaurants.models import Restaurant
from orders.models import Order

@role_required(User.Role.CUSTOMER)
def my_debt(request):
    transactions = (
        DebtTransaction.objects
        .filter(student=request.user)
        .select_related("restaurant", "order", "recorded_by")
        .order_by("-created_at")
    )

    restaurants = (
        DebtTransaction.objects
        .filter(student=request.user)
        .order_by()
        .values_list("restaurant_id", "restaurant__name")
        .distinct()
    )

    restaurant_balances = []

    for restaurant_id, restaurant_name in restaurants:
        from restaurants.models import Restaurant

        restaurant = Restaurant.objects.get(id=restaurant_id)

        balance = get_outstanding_balance(
            student=request.user,
            restaurant=restaurant
        )

        if balance > 0:
            restaurant_balances.append({
                "name": restaurant_name,
                "balance": balance,
            })

    total_outstanding = get_outstanding_balance(
        student=request.user
    )

    return render(
        request,
        "customer/my_debt.html",
        {
            "transactions": transactions,
            "restaurant_balances": restaurant_balances,
            "total_outstanding": total_outstanding,
        }
    )

@role_required(User.Role.RESTAURANT_MANAGER)
def manager_debts(request):
    search_query = request.GET.get("q", "").strip()

    restaurants = request.user.managed_restaurants.all()

    transactions = (
        DebtTransaction.objects
        .filter(
            restaurant__in=restaurants,
            transaction_type=DebtTransaction.TransactionType.DEBT
        )
        .select_related("student", "restaurant")
    )

    if search_query:
        transactions = transactions.filter(
            Q(student__student_id__icontains=search_query) |
            Q(student__username__icontains=search_query) |
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query)
        )

    accounts = []

    students = User.objects.filter(
        debt_transactions__restaurant__in=restaurants
    ).distinct()

    if search_query:
        students = students.filter(
            Q(student_id__icontains=search_query) |
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )

    for student in students:
        for restaurant in restaurants:
            balance = get_outstanding_balance(student, restaurant)

            if balance > 0:
                accounts.append({
                    "student": student,
                    "restaurant": restaurant,
                    "balance": balance,
                })

    return render(
        request,
        "restaurant/manager_debts.html",
        {
            "accounts": accounts,
            "search_query": search_query,
        }
    )


@role_required(User.Role.RESTAURANT_MANAGER)
@require_http_methods(["GET", "POST"])
def manager_student_debt(request, student_id):
    restaurant = get_object_or_404(
        Restaurant,
        manager=request.user
    )

    student = get_object_or_404(
        User,
        student_id=student_id,
        role=User.Role.CUSTOMER
    )

    transactions = (
        DebtTransaction.objects
        .filter(student=student, restaurant=restaurant)
        .select_related("order", "recorded_by")
        .order_by("-created_at")
    )

    balance = get_outstanding_balance(student, restaurant)

    if request.method == "POST":
        amount_input = request.POST.get("amount", "").strip()
        try:
            amount = Decimal(amount_input)
        except (InvalidOperation, ValueError):
            messages.error(request, "Please enter a valid repayment amount.")
            return redirect(
                "manager_student_debt",
                student_id=student.student_id,
            )
        payment_method = request.POST.get("payment_method", "").strip()
        note = request.POST.get("note", "").strip()

        try:
            record_repayment(
                student=student,
                restaurant=restaurant,
                manager=request.user,
                amount=amount,
                payment_method=payment_method,
                note=note,
            )
            messages.success(request, "Repayment recorded successfully.")
            return redirect(
                "manager_student_debt",
                student_id=student.student_id,
            )
        except (ValueError, ValidationError) as error:
            messages.error(request, str(error))

    return render(
        request,
        "restaurant/manager_student_debt.html",
        {
            "student": student,
            "restaurant": restaurant,
            "transactions": transactions,
            "balance": balance,
        },
    )


@role_required(User.Role.CAMPUS_ADMIN)
def admin_debts(request):
    search_query = request.GET.get("q", "").strip()

    students = User.objects.filter(
        debt_transactions__isnull=False,
        role=User.Role.CUSTOMER
    ).distinct()

    if search_query:
        students = students.filter(
            Q(student_id__icontains=search_query) |
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )

    restaurants = Restaurant.objects.all()

    accounts = []

    for student in students:
        for restaurant in restaurants:
            balance = get_outstanding_balance(student, restaurant)

            if balance > 0:
                accounts.append({
                    "student": student,
                    "restaurant": restaurant,
                    "balance": balance,
                })

    total_outstanding = sum(
        (account["balance"] for account in accounts),
        Decimal("0.00")
    )

    return render(
        request,
        "management/debts.html",
        {
            "accounts": accounts,
            "total_outstanding": total_outstanding,
            "search_query": search_query,
        }
    )

@role_required(User.Role.CAMPUS_ADMIN)
def admin_restaurant_debt(request, restaurant_id):
    restaurant = get_object_or_404(
        Restaurant,
        id=restaurant_id
    )

    students = User.objects.filter(
        debt_transactions__restaurant=restaurant,
        role=User.Role.CUSTOMER
    ).distinct()

    accounts = []

    for student in students:
        balance = get_outstanding_balance(student, restaurant)

        if balance > 0:
            accounts.append({
                "student": student,
                "balance": balance,
            })

    total_outstanding = sum(
        (account["balance"] for account in accounts),
        Decimal("0.00")
    )

    return render(
        request,
        "management/restaurant_debt.html",
        {
            "restaurant": restaurant,
            "accounts": accounts,
            "total_outstanding": total_outstanding,
        }
    )


@role_required(User.Role.CAMPUS_ADMIN)
def admin_student_debt(request, student_id):
    student = get_object_or_404(
        User,
        student_id=student_id,
        role=User.Role.CUSTOMER
    )

    transactions = (
        DebtTransaction.objects
        .filter(student=student)
        .select_related("restaurant", "order", "recorded_by")
        .order_by("-created_at")
    )

    restaurants = Restaurant.objects.filter(
        debt_transactions__student=student
    ).distinct()

    restaurant_balances = []

    for restaurant in restaurants:
        balance = get_outstanding_balance(student, restaurant)

        if balance > 0:
            restaurant_balances.append({
                "restaurant": restaurant,
                "balance": balance,
            })

    total_outstanding = get_outstanding_balance(student)

    return render(
        request,
        "management/student_debt.html",
        {
            "student": student,
            "transactions": transactions,
            "restaurant_balances": restaurant_balances,
            "total_outstanding": total_outstanding,
        }
    )


@role_required(User.Role.CAMPUS_ADMIN)
def admin_student_restaurant_history(request, student_id, restaurant_id):
    student = get_object_or_404(
        User,
        student_id=student_id,
        role=User.Role.CUSTOMER
    )

    restaurant = get_object_or_404(
        Restaurant,
        id=restaurant_id
    )

    orders = (
        Order.objects
        .filter(customer=student, restaurant=restaurant)
        .order_by("-created_at")[:10]
    )

    transactions = (
        DebtTransaction.objects
        .filter(student=student, restaurant=restaurant)
        .select_related("order", "recorded_by")
        .order_by("-created_at")
    )

    repayment_history = transactions.filter(
        transaction_type__in=[
            DebtTransaction.TransactionType.REPAYMENT,
            DebtTransaction.TransactionType.REVERSAL,
        ]
    )

    balance = get_outstanding_balance(student, restaurant)

    return render(
        request,
        "management/student_restaurant_history.html",
        {
            "student": student,
            "restaurant": restaurant,
            "orders": orders,
            "transactions": transactions,
            "repayment_history": repayment_history,
            "balance": balance,
        }
    )


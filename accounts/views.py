from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.db.models.functions import ExtractHour, TruncHour
from django.db.models import Count, Sum, F, Q
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from .forms import StudentRegistrationForm
from .models import User
from .decorators import role_required
from orders.models import Order, OrderItem
from inventory.models import Inventory
from restaurants.models import Restaurant
from payments.models import Payment

def register(request):

    if request.user.is_authenticated:
        return redirect('role_redirect')

    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('role_redirect')

    else:
        form = StudentRegistrationForm()

    return render(
        request,
        'accounts/register.html',
        {'form': form}
    )


def user_login(request):

    if request.user.is_authenticated:
        return redirect('role_redirect')

    if request.method == 'POST':

        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():
            login(request, form.get_user())
            return redirect('role_redirect')

    else:
        form = AuthenticationForm()

    return render(
        request,
        'accounts/login.html',
        {'form': form}
    )


@login_required
def role_redirect(request):

    if request.user.role == User.Role.CUSTOMER:
        return redirect('customer_dashboard')

    if request.user.role == User.Role.RESTAURANT_MANAGER:
        return redirect('restaurant_dashboard')

    if request.user.role == User.Role.CAMPUS_ADMIN:
        return redirect('campus_dashboard')

    logout(request)
    return redirect('login')


@login_required
def user_logout(request):

    logout(request)
    return redirect('login')


@role_required(User.Role.CUSTOMER)
def customer_dashboard(request):

    return render(
        request,
        'customer/dashboard.html'
    )

# Role Restriciton

@role_required(User.Role.RESTAURANT_MANAGER)
def restaurant_dashboard(request):
    restaurant = request.user.managed_restaurants.filter(
        is_active=True
    ).first()

    if not restaurant:
        return render(request, "restaurant/no_outlet.html")

    today = timezone.localdate()

    today_orders = Order.objects.filter(
        restaurant=restaurant,
        created_at__date=today
    )

    order_stats = today_orders.aggregate(
        total=Count("id"),
        completed_value=Sum(
            "total_amount",
            filter=Q(status=Order.Status.COMPLETED)
        )
    )

    context = {
        "restaurant": restaurant,

        "total_orders": order_stats["total"] or 0,

        "pending_orders": today_orders.filter(
            status=Order.Status.PENDING
        ).count(),

        "preparing_orders": today_orders.filter(
            status=Order.Status.PREPARING
        ).count(),

        "ready_orders": today_orders.filter(
            status=Order.Status.READY
        ).count(),

        "completed_orders": today_orders.filter(
            status=Order.Status.COMPLETED
        ).count(),

        "rejected_orders": today_orders.filter(
            status=Order.Status.REJECTED
        ).count(),

        "completed_order_value": order_stats["completed_value"] or 0,

        "low_stock_items": Inventory.objects.filter(
            menu_item__restaurant=restaurant,
            quantity__lte=F("low_stock_threshold")
        ).select_related("menu_item"),

        "recent_orders": Order.objects.filter(
            restaurant=restaurant
        ).order_by("-created_at")[:5],
    }

    return render(
        request,
        "restaurant/dashboard.html",
        context
    )

@role_required(User.Role.CAMPUS_ADMIN)
def campus_dashboard(request):
    today = timezone.localdate()

    today_orders = Order.objects.filter(
        created_at__date=today
    )

    campus_stats = today_orders.aggregate(
        total_orders=Count("id"),
        completed_orders=Count(
            "id",
            filter=Q(status=Order.Status.COMPLETED)
        ),
        pending_orders=Count(
            "id",
            filter=Q(status=Order.Status.PENDING)
        ),
        rejected_orders=Count(
            "id",
            filter=Q(status=Order.Status.REJECTED)
        ),
        cancelled_orders=Count(
            "id",
            filter=Q(status=Order.Status.CANCELLED)
        ),
        completed_order_value=Sum(
            "total_amount",
            filter=Q(status=Order.Status.COMPLETED)
        ),
    )

    outlet_stats = []

    active_outlets = Restaurant.objects.filter(
        is_active=True
    ).order_by("name")

    for outlet in active_outlets:

        outlet_orders = Order.objects.filter(
            restaurant=outlet,
            created_at__date=today
        )

        outlet_data = outlet_orders.aggregate(
            total_orders=Count("id"),

            completed_orders=Count(
                "id",
                filter=Q(status=Order.Status.COMPLETED)
            ),

            pending_orders=Count(
                "id",
                filter=Q(status=Order.Status.PENDING)
            ),

            rejected_orders=Count(
                "id",
                filter=Q(status=Order.Status.REJECTED)
            ),

            completed_order_value=Sum(
                "total_amount",
                filter=Q(status=Order.Status.COMPLETED)
            ),

            cancelled_orders=Count(
                "id",
                filter=Q(status=Order.Status.CANCELLED)
            ),
        )

        completed_value = (
            outlet_data["completed_order_value"] or Decimal("0.00")
        )

        completed_count = outlet_data["completed_orders"]

        average_order_value = (
            completed_value / completed_count
            if completed_count else Decimal("0.00")
        )

        outlet_stats.append({
            "name": outlet.name,
            "total_orders": outlet_data["total_orders"],
            "completed_orders": completed_count,
            "pending_orders": outlet_data["pending_orders"],
            "rejected_orders": outlet_data["rejected_orders"],
            "completed_order_value": completed_value,
            "average_order_value": average_order_value,
        })

    top_items = (
        OrderItem.objects
        .filter(
            order__created_at__date=today,
            order__status=Order.Status.COMPLETED
        )
        .values("item_name")
        .annotate(
            total_quantity=Sum("quantity")
        )
        .order_by("-total_quantity")[:5]
    )

    low_stock_items = Inventory.objects.filter(
        quantity__lte=F("low_stock_threshold"),
        menu_item__restaurant__is_active=True
    ).select_related(
        "menu_item",
        "menu_item__restaurant"
    )

    today_payments = Payment.objects.filter(
        order__created_at__date=today
    )

    payment_stats = today_payments.aggregate(
        total_payments=Count("id"),

        paid_count=Count(
            "id",
            filter=Q(status=Payment.Status.PAID)
        ),

        pending_count=Count(
            "id",
            filter=Q(status=Payment.Status.PENDING)
        ),

        failed_count=Count(
            "id",
            filter=Q(status=Payment.Status.FAILED)
        ),

        refunded_count=Count(
            "id",
            filter=Q(status=Payment.Status.REFUNDED)
        ),

        verified_amount=Sum(
            "amount",
            filter=Q(status=Payment.Status.PAID)
        ),

        pending_amount=Sum(
            "amount",
            filter=Q(status=Payment.Status.PENDING)
        ),

        refunded_amount=Sum(
            "amount",
            filter=Q(status=Payment.Status.REFUNDED)
        ),
    )

    payment_methods = (
        today_payments
        .values("method")
        .annotate(
            payment_count=Count("id"),
            verified_amount=Sum(
                "amount",
                filter=Q(status=Payment.Status.PAID)
            )
        )
        .order_by("method")
    )

    peak_hours = (
        Order.objects
        .filter(
            created_at__gte=timezone.now() - timedelta(days=7)
        )
        .annotate(
            hour=TruncHour(
                "created_at",
                tzinfo=timezone.get_current_timezone()
            )
        )
        .values("hour")
        .annotate(
            order_count=Count("id")
        )
        .order_by("-order_count")[:5]
    )
    context = {
        "total_outlets": Restaurant.objects.filter(
            is_active=True
        ).count(),

        "total_orders": campus_stats["total_orders"] or 0,
        "completed_orders": campus_stats["completed_orders"] or 0,
        "pending_orders": campus_stats["pending_orders"] or 0,
        "rejected_orders": campus_stats["rejected_orders"] or 0,
        "cancelled_orders": campus_stats["cancelled_orders"] or 0,

        "completed_order_value":
            campus_stats["completed_order_value"] or 0,

        "outlet_stats": outlet_stats,
        "payment_stats": payment_stats,
        "payment_methods": payment_methods,
        "top_items": top_items,
        "low_stock_items": low_stock_items,
        "peak_hours": peak_hours,

        "recent_orders": Order.objects
        .select_related("customer", "restaurant")
        .order_by("-created_at")[:10],
    }

    return render(
        request,
        "management/dashboard.html",
        context
    )
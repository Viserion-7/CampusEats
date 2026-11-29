from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, F, Q
from django.utils import timezone

from .forms import StudentRegistrationForm
from .models import User
from .decorators import role_required
from orders.models import Order, OrderItem
from inventory.models import Inventory
from restaurants.models import Restaurant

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

    stats = today_orders.aggregate(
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

    outlet_stats = (
        today_orders
        .values("restaurant__name")
        .annotate(
            total_orders=Count("id"),
            completed_orders=Count(
                "id",
                filter=Q(status=Order.Status.COMPLETED)
            ),
            completed_order_value=Sum(
                "total_amount",
                filter=Q(status=Order.Status.COMPLETED)
            ),
        )
        .order_by("-completed_order_value")
    )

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

    context = {
        "total_outlets": Restaurant.objects.filter(
            is_active=True
        ).count(),

        "total_orders": stats["total_orders"] or 0,
        "completed_orders": stats["completed_orders"] or 0,
        "pending_orders": stats["pending_orders"] or 0,
        "rejected_orders": stats["rejected_orders"] or 0,
        "cancelled_orders": stats["cancelled_orders"] or 0,

        "completed_order_value":
            stats["completed_order_value"] or 0,

        "outlet_stats": outlet_stats,
        "top_items": top_items,
        "low_stock_items": low_stock_items,

        "recent_orders": Order.objects
        .select_related("customer", "restaurant")
        .order_by("-created_at")[:10],
    }

    return render(
        request,
        "management/dashboard.html",
        context
    )
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, F, Q
from django.utils import timezone

from .forms import StudentRegistrationForm
from .models import User
from .decorators import role_required
from orders.models import Order
from inventory.models import Inventory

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

    return render(
        request,
        'management/dashboard.html'
    )
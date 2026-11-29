from django.urls import path

from . import views

urlpatterns = [

    path(
        'register/',
        views.register,
        name='register'
    ),

    path(
        'login/',
        views.user_login,
        name='login'
    ),

    path(
        'logout/',
        views.user_logout,
        name='logout'
    ),

    path(
        'redirect/',
        views.role_redirect,
        name='role_redirect'
    ),

    path(
        'customer/',
        views.customer_dashboard,
        name='customer_dashboard'
    ),

    path(
        'restaurant/',
        views.restaurant_dashboard,
        name='restaurant_dashboard'
    ),

    path(
        'management/',
        views.campus_dashboard,
        name='campus_dashboard'
    ),
]
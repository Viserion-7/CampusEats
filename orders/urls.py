from django.urls import path
from . import views

urlpatterns = [

    path('cart/', views.cart_view, name='cart'),

    path(
        'cart/add/<int:item_id>/',
        views.add_to_cart,
        name='add_to_cart'
    ),

    path(
        'cart/update/<int:item_id>/',
        views.update_cart,
        name='update_cart'
    ),

    path(
        'cart/clear/',
        views.clear_cart,
        name='clear_cart'
    ),

    path('checkout/', views.checkout, name='checkout'),

    path(
        'success/<int:order_id>/',
        views.order_success,
        name='order_success'
    ),

    path('my-orders/', views.my_orders, name='my_orders'),

    path(
    "restaurant/queue/",
    views.manager_order_queue,
    name="manager_order_queue"
    ),

    path(
    "restaurant/order/<int:order_id>/status/",
    views.manager_update_order_status,
    name="manager_update_order_status"
    ),

    path(
    "restaurant/order/<int:order_id>/verify-pickup/",
    views.manager_verify_pickup,
    name="manager_verify_pickup"
    ),

    path(
    "restaurant/order/<int:order_id>/verify-payment/",
    views.manager_verify_payment,
    name="manager_verify_payment"
    ),
    
]
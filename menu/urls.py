from django.urls import path
from . import views

urlpatterns = [
    path(
        'restaurant/<int:restaurant_id>/',
        views.restaurant_menu,
        name='restaurant_menu'
    ),
    
    path(
        'manage/',
        views.manager_menu,
        name='manager_menu'
    ),
    
    path(
        'manage/toggle/<int:item_id>/',
        views.toggle_item_availability,
        name='toggle_item_availability'
    ),
]
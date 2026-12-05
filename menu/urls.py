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
        'manage/stock/<int:item_id>/',
        views.update_item_stock,
        name='update_item_stock'
    ),

    path(
       'manage/add/',
        views.add_menu_item,
        name='add_menu_item'
    ),

    path(
        'manage/edit/<int:item_id>/',
        views.edit_menu_item,
        name='edit_menu_item'
    ),
]
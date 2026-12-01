from django.urls import path
from . import views

urlpatterns = [
    path('my-debt/', views.my_debt, name='my_debt'),
    path('manager/', views.manager_debts, name='manager_debts'),
    path(
        'manager/student/<str:student_id>/',
        views.manager_student_debt,
        name='manager_student_debt'
    ),
    path('management/', views.admin_debts, name='admin_debts'),
    path(
    'management/restaurant/<int:restaurant_id>/',
    views.admin_restaurant_debt,
    name='admin_restaurant_debt'
    ),
    path(
    'management/student/<str:student_id>/',
    views.admin_student_debt,
    name='admin_student_debt'
    ),
    path(
    'management/student/<str:student_id>/restaurant/<int:restaurant_id>/',
    views.admin_student_restaurant_history,
    name='admin_student_restaurant_history'
),
]
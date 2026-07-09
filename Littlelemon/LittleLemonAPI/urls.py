from django.urls import path
from .views import (
    CategoryView,
    MenuItemView,
    ManagerUsersView,
    DeliveryCrewUsersView,
    CartView,
    OrderView,
    OrderDetailView,
)

urlpatterns = [
    path('categories/', CategoryView.as_view(), name='categories'),
    path('menu-items/', MenuItemView.as_view(), name='menu-items'),
    path('groups/manager/users/', ManagerUsersView.as_view(), name='manager-users'),
    path('groups/delivery-crew/users/', DeliveryCrewUsersView.as_view(), name='delivery-users'),
    path('cart/menu-items/', CartView.as_view(), name='cart'),
    path('orders/', OrderView.as_view(), name='orders'),
    path('orders/<int:pk>/', OrderDetailView.as_view(), name='order-detail'),
]
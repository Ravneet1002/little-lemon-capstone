from django.contrib.auth.models import User, Group
from rest_framework import generics, status
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, MenuItem, Cart, Order, OrderItem
from .serializers import (
    CategorySerializer,
    MenuItemSerializer,
    CartSerializer,
    OrderSerializer,
)


# -----------------------------
# Categories
# -----------------------------
class CategoryView(generics.ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


# -----------------------------
# Menu Items
# -----------------------------
class MenuItemView(generics.ListCreateAPIView):
    serializer_class = MenuItemSerializer

    def get_queryset(self):
        queryset = MenuItem.objects.all()

        category = self.request.query_params.get('category')
        ordering = self.request.query_params.get('ordering')

        if category:
            queryset = queryset.filter(category__title=category)

        if ordering:
            queryset = queryset.order_by(ordering)

        return queryset


# -----------------------------
# Manager Users
# -----------------------------
class ManagerUsersView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        manager_group = Group.objects.get(name='Manager')
        users = manager_group.user_set.all()

        data = [
            {
                "id": user.id,
                "username": user.username
            }
            for user in users
        ]

        return Response(data)

    def post(self, request):
        username = request.data.get('username')

        try:
            user = User.objects.get(username=username)
            manager_group = Group.objects.get(name='Manager')
            manager_group.user_set.add(user)

            return Response(
                {"message": f"{username} added to Manager group"},
                status=status.HTTP_201_CREATED
            )

        except User.DoesNotExist:
            return Response(
                {"error": "User not found"},
                status=status.HTTP_404_NOT_FOUND
            )


# -----------------------------
# Delivery Crew Users
# -----------------------------
class DeliveryCrewUsersView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        delivery_group = Group.objects.get(name='Delivery crew')
        users = delivery_group.user_set.all()

        data = [
            {
                "id": user.id,
                "username": user.username
            }
            for user in users
        ]

        return Response(data)

    def post(self, request):
        username = request.data.get('username')

        try:
            user = User.objects.get(username=username)
            delivery_group = Group.objects.get(name='Delivery crew')
            delivery_group.user_set.add(user)

            return Response(
                {"message": f"{username} added to Delivery crew group"},
                status=status.HTTP_201_CREATED
            )

        except User.DoesNotExist:
            return Response(
                {"error": "User not found"},
                status=status.HTTP_404_NOT_FOUND
            )


# -----------------------------
# Cart
# -----------------------------
class CartView(generics.ListCreateAPIView):
    serializer_class = CartSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        menuitem = serializer.validated_data['menuitem']
        quantity = serializer.validated_data['quantity']

        serializer.save(
            user=self.request.user,
            unit_price=menuitem.price,
            price=menuitem.price * quantity
        )

    def delete(self, request):
        Cart.objects.filter(user=request.user).delete()

        return Response(
            {"message": "Cart cleared"},
            status=status.HTTP_200_OK
        )


# -----------------------------
# Orders
# -----------------------------
class OrderView(generics.ListCreateAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.groups.filter(name='Manager').exists():
            return Order.objects.all()

        elif user.groups.filter(name='Delivery crew').exists():
            return Order.objects.filter(delivery_crew=user)

        return Order.objects.filter(user=user)

    def create(self, request, *args, **kwargs):
        cart_items = Cart.objects.filter(user=request.user)

        if not cart_items.exists():
            return Response(
                {"message": "Cart is empty"},
                status=status.HTTP_400_BAD_REQUEST
            )

        total = sum(item.price for item in cart_items)

        order = Order.objects.create(
            user=request.user,
            total=total,
            status=False
        )

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                menuitem=item.menuitem,
                quantity=item.quantity,
                unit_price=item.unit_price,
                price=item.price
            )

        cart_items.delete()

        serializer = OrderSerializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
# -----------------------------
# Order Details
# -----------------------------
class OrderDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        order = self.get_object()

        if (
            request.user.groups.filter(name='Manager').exists()
            or order.user == request.user
            or order.delivery_crew == request.user
        ):
            serializer = self.get_serializer(order)
            return Response(serializer.data)

        return Response(
            {"error": "Not authorized"},
            status=status.HTTP_403_FORBIDDEN
        )

    def patch(self, request, *args, **kwargs):
        order = self.get_object()

        # Manager
        if request.user.groups.filter(name='Manager').exists():
            delivery_crew_id = request.data.get("delivery_crew")
            status_value = request.data.get("status")

            if delivery_crew_id:
                try:
                    delivery_user = User.objects.get(id=delivery_crew_id)
                    order.delivery_crew = delivery_user
                except User.DoesNotExist:
                    return Response(
                        {"error": "Delivery crew user not found"},
                        status=status.HTTP_404_NOT_FOUND
                    )

            if status_value is not None:
                order.status = status_value

            order.save()
            return Response(OrderSerializer(order).data)

        # Delivery crew
        elif (
            request.user.groups.filter(name='Delivery crew').exists()
            and order.delivery_crew == request.user
        ):
            order.status = request.data.get("status", order.status)
            order.save()
            return Response(OrderSerializer(order).data)

        return Response(
            {"error": "Not authorized"},
            status=status.HTTP_403_FORBIDDEN
        )

    def delete(self, request, *args, **kwargs):
        if not request.user.groups.filter(name='Manager').exists():
            return Response(
                {"error": "Only managers can delete orders"},
                status=status.HTTP_403_FORBIDDEN
            )

        return super().delete(request, *args, **kwargs)
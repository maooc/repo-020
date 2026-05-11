from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import Store, Employee
from .serializers import (
    StoreSerializer,
    EmployeeSerializer,
    EmployeeListSerializer
)
from stores.permissions import IsStoreManager, IsStoreOwner


class StoreViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = StoreSerializer
    queryset = Store.objects.filter(is_active=True)

    def get_queryset(self):
        user = self.request.user
        if user.is_manager and hasattr(user, 'managed_store'):
            return Store.objects.filter(id=user.managed_store.id)
        elif user.is_employee and hasattr(user, 'employee_profile'):
            return Store.objects.filter(id=user.employee_profile.store.id)
        return Store.objects.none()


class EmployeeViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, IsStoreOwner]
    serializer_class = EmployeeListSerializer
    queryset = Employee.objects.filter(is_active=True)

    def get_permissions(self):
        if self.action == 'get_my_profile':
            return [IsAuthenticated()]
        return super().get_permissions()

    def get_queryset(self):
        user = self.request.user
        store = None

        if user.is_manager and hasattr(user, 'managed_store'):
            store = user.managed_store
        elif user.is_employee and hasattr(user, 'employee_profile'):
            store = user.employee_profile.store

        if store:
            return Employee.objects.filter(store=store, is_active=True).select_related('user')
        return Employee.objects.none()

    @action(detail=False, methods=['get'], url_path='me')
    def get_my_profile(self, request):
        user = request.user
        if not hasattr(user, 'employee_profile'):
            return Response(
                {'error': '用户没有员工资料'},
                status=status.HTTP_404_NOT_FOUND
            )

        employee = user.employee_profile
        serializer = EmployeeSerializer(employee)
        return Response(serializer.data)

from rest_framework import permissions


class IsStoreManager(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_manager


class IsEmployee(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_employee


class IsStoreManagerOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user.is_authenticated
        return request.user.is_authenticated and request.user.is_manager


class IsStoreOwner(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.user.is_manager:
            return True
        if hasattr(request.user, 'employee_profile'):
            return True
        return False

    def has_object_permission(self, request, view, obj):
        if hasattr(obj, 'store'):
            store = obj.store
        elif hasattr(obj, 'employee'):
            store = obj.employee.store
        else:
            return False

        if request.user.is_manager:
            return request.user.managed_store == store

        if request.user.is_employee:
            if hasattr(request.user, 'employee_profile'):
                return request.user.employee_profile.store == store
        return False

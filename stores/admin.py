from django.contrib import admin
from .models import Store, Employee


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ['name', 'manager', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'address']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['get_username', 'store', 'hourly_rate', 'position', 'is_active']
    list_filter = ['is_active', 'store']
    search_fields = ['user__username', 'user__first_name', 'user__last_name']
    readonly_fields = ['created_at', 'updated_at']

    def get_username(self, obj):
        return obj.user.username
    get_username.short_description = '员工姓名'

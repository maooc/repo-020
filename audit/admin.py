from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['action', 'module', 'object_id', 'store', 'user', 'created_at']
    list_filter = ['action', 'module', 'created_at']
    search_fields = ['module', 'object_id', 'user__username']
    readonly_fields = ['created_at', 'store', 'user', 'action', 'module', 'object_id', 'details']
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

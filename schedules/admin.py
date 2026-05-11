from django.contrib import admin
from .models import ShiftTemplate, Schedule


@admin.register(ShiftTemplate)
class ShiftTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'store', 'start_time', 'end_time', 'is_active']
    list_filter = ['is_active', 'store']
    search_fields = ['name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ['get_employee_name', 'store', 'schedule_date', 'start_time', 'end_time', 'status']
    list_filter = ['status', 'store', 'schedule_date']
    search_fields = ['employee__user__username', 'schedule_date']
    readonly_fields = ['created_at', 'updated_at', 'confirmed_at']
    date_hierarchy = 'schedule_date'

    def get_employee_name(self, obj):
        return obj.employee.user.username
    get_employee_name.short_description = '员工'

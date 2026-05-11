from rest_framework import serializers
from .models import ShiftTemplate, Schedule
from stores.models import Employee
from stores.serializers import EmployeeListSerializer


class ShiftTemplateSerializer(serializers.ModelSerializer):
    store_name = serializers.SerializerMethodField()
    duration_hours = serializers.FloatField(read_only=True)

    class Meta:
        model = ShiftTemplate
        fields = ['id', 'name', 'store', 'store_name', 'start_time', 'end_time', 'duration_hours', 'is_active']
        read_only_fields = ['id', 'duration_hours', 'store_name']

    def get_store_name(self, obj):
        return obj.store.name if obj.store else None


class ScheduleSerializer(serializers.ModelSerializer):
    employee_name = serializers.SerializerMethodField()
    store_name = serializers.SerializerMethodField()
    shift_template_name = serializers.SerializerMethodField()
    duration_hours = serializers.FloatField(read_only=True)
    estimated_cost = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Schedule
        fields = [
            'id', 'store', 'store_name', 'employee', 'employee_name',
            'shift_template', 'shift_template_name', 'schedule_date',
            'start_time', 'end_time', 'duration_hours', 'estimated_cost',
            'status', 'status_display', 'created_by', 'confirmed_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'store_name', 'employee_name', 'shift_template_name',
            'duration_hours', 'estimated_cost', 'status_display',
            'created_by', 'confirmed_at', 'created_at', 'updated_at'
        ]

    def get_employee_name(self, obj):
        if obj.employee and obj.employee.user:
            return obj.employee.user.get_full_name() or obj.employee.user.username
        return None

    def get_store_name(self, obj):
        return obj.store.name if obj.store else None

    def get_shift_template_name(self, obj):
        return obj.shift_template.name if obj.shift_template else None


class ScheduleCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Schedule
        fields = [
            'employee', 'shift_template', 'schedule_date',
            'start_time', 'end_time'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        if request and hasattr(request.user, 'managed_store'):
            store = request.user.managed_store
            if store:
                self.fields['employee'].queryset = Employee.objects.filter(
                    store=store,
                    is_active=True
                ).select_related('user')
                self.fields['shift_template'].queryset = ShiftTemplate.objects.filter(
                    store=store,
                    is_active=True
                )

    def validate(self, data):
        if data.get('shift_template'):
            template = data['shift_template']
            data['start_time'] = template.start_time
            data['end_time'] = template.end_time

        if 'start_time' not in data or 'end_time' not in data:
            raise serializers.ValidationError('必须提供开始时间和结束时间，或选择班次模板')

        return data


class ScheduleDetailSerializer(serializers.ModelSerializer):
    employee = EmployeeListSerializer(read_only=True)
    shift_template = ShiftTemplateSerializer(read_only=True)
    duration_hours = serializers.FloatField(read_only=True)
    estimated_cost = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Schedule
        fields = [
            'id', 'employee', 'shift_template', 'schedule_date',
            'start_time', 'end_time', 'duration_hours', 'estimated_cost',
            'status', 'status_display', 'confirmed_at', 'created_at', 'updated_at'
        ]
        read_only_fields = fields


class EmployeeCostSummarySerializer(serializers.Serializer):
    employee = serializers.CharField()
    hourly_rate = serializers.DecimalField(max_digits=10, decimal_places=2)
    total_hours = serializers.FloatField()
    total_cost = serializers.DecimalField(max_digits=15, decimal_places=2)
    schedule_count = serializers.IntegerField()


class WeeklyCostSummarySerializer(serializers.Serializer):
    week_start = serializers.DateField()
    week_end = serializers.DateField()
    total_hours = serializers.FloatField()
    total_cost = serializers.DecimalField(max_digits=15, decimal_places=2)
    employee_summary = EmployeeCostSummarySerializer(many=True)

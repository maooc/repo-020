from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from datetime import datetime, date

from .models import ShiftTemplate, Schedule
from .serializers import (
    ShiftTemplateSerializer,
    ScheduleSerializer,
    ScheduleCreateSerializer,
    ScheduleDetailSerializer,
    WeeklyCostSummarySerializer
)
from .services import (
    check_schedule_conflict,
    get_weekly_schedules,
    calculate_weekly_cost,
    get_week_start_end
)
from stores.models import Store, Employee
from stores.permissions import IsStoreManager, IsStoreOwner, IsEmployee
from audit.services import (
    log_create,
    log_update,
    log_publish,
    log_confirm,
    log_cancel
)


class ShiftTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, IsStoreOwner]
    serializer_class = ShiftTemplateSerializer
    queryset = ShiftTemplate.objects.filter(is_active=True)

    def get_queryset(self):
        user = self.request.user
        store = None

        if user.is_manager and hasattr(user, 'managed_store'):
            store = user.managed_store
        elif user.is_employee and hasattr(user, 'employee_profile'):
            store = user.employee_profile.store

        if store:
            return ShiftTemplate.objects.filter(store=store, is_active=True)
        return ShiftTemplate.objects.none()


class ScheduleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsStoreOwner]
    serializer_class = ScheduleSerializer
    queryset = Schedule.objects.all()

    def get_serializer_class(self):
        if self.action == 'create':
            return ScheduleCreateSerializer
        elif self.action == 'retrieve':
            return ScheduleDetailSerializer
        return ScheduleSerializer

    def get_queryset(self):
        user = self.request.user
        store = None

        if user.is_manager and hasattr(user, 'managed_store'):
            store = user.managed_store
        elif user.is_employee and hasattr(user, 'employee_profile'):
            store = user.employee_profile.store

        if store:
            queryset = Schedule.objects.filter(store=store)

            if user.is_employee and hasattr(user, 'employee_profile'):
                employee = user.employee_profile
                queryset = queryset.filter(employee=employee)

            schedule_date = self.request.query_params.get('schedule_date')
            if schedule_date:
                try:
                    queryset = queryset.filter(schedule_date=schedule_date)
                except (ValueError, TypeError):
                    pass

            week_start = self.request.query_params.get('week_start')
            week_end = self.request.query_params.get('week_end')
            if week_start and week_end:
                try:
                    queryset = queryset.filter(
                        schedule_date__gte=week_start,
                        schedule_date__lte=week_end
                    )
                except (ValueError, TypeError):
                    pass

            status_filter = self.request.query_params.get('status')
            if status_filter:
                queryset = queryset.filter(status=status_filter)

            return queryset.select_related('employee__user', 'shift_template').order_by(
                'schedule_date', 'start_time'
            )
        return Schedule.objects.none()

    def create(self, request, *args, **kwargs):
        user = request.user

        if not user.is_manager or not hasattr(user, 'managed_store'):
            return Response(
                {'error': '只有店长可以创建排班'},
                status=status.HTTP_403_FORBIDDEN
            )

        store = user.managed_store

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        employee = serializer.validated_data['employee']
        if employee.store != store or not employee.is_active:
            return Response(
                {'error': '员工不存在或不属于当前门店'},
                status=status.HTTP_400_BAD_REQUEST
            )

        schedule_date = serializer.validated_data['schedule_date']
        start_time = serializer.validated_data['start_time']
        end_time = serializer.validated_data['end_time']
        shift_template = serializer.validated_data.get('shift_template')

        conflicts = check_schedule_conflict(
            employee,
            schedule_date,
            start_time,
            end_time
        )

        if conflicts:
            return Response(
                {
                    'error': '排班冲突',
                    'conflicts': conflicts,
                    'message': f'员工 {employee.user.username} 在 {schedule_date} {start_time}-{end_time} 已有排班'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        schedule = Schedule.objects.create(
            store=store,
            employee=employee,
            shift_template=shift_template,
            schedule_date=schedule_date,
            start_time=start_time,
            end_time=end_time,
            status='draft',
            created_by=user
        )

        log_create(
            user=user,
            module='schedule',
            object_id=schedule.id,
            store=store,
            details={
                'employee': employee.user.username,
                'date': str(schedule_date),
                'start_time': str(start_time),
                'end_time': str(end_time)
            }
        )

        schedule.refresh_from_db()
        output_serializer = ScheduleSerializer(schedule)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='publish')
    def publish(self, request, pk=None):
        user = request.user

        if not user.is_manager or not hasattr(user, 'managed_store'):
            return Response(
                {'error': '只有店长可以发布排班'},
                status=status.HTTP_403_FORBIDDEN
            )

        schedule = self.get_object()

        if schedule.status != 'draft':
            return Response(
                {'error': f'只有草稿状态的排班才能发布，当前状态: {schedule.get_status_display()}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        schedule.status = 'published'
        schedule.save()

        log_publish(
            user=user,
            module='schedule',
            object_id=schedule.id,
            store=schedule.store,
            details={
                'employee': schedule.employee.user.username,
                'date': str(schedule.schedule_date),
                'from_status': 'draft',
                'to_status': 'published'
            }
        )

        serializer = ScheduleSerializer(schedule)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='confirm')
    def confirm(self, request, pk=None):
        user = request.user

        if not user.is_employee or not hasattr(user, 'employee_profile'):
            return Response(
                {'error': '只有员工可以确认排班'},
                status=status.HTTP_403_FORBIDDEN
            )

        schedule = self.get_object()
        employee = user.employee_profile

        if schedule.employee != employee:
            return Response(
                {'error': '只能确认自己的排班'},
                status=status.HTTP_403_FORBIDDEN
            )

        if schedule.status not in ['published', 'confirmed']:
            return Response(
                {'error': f'只有已发布的排班才能确认，当前状态: {schedule.get_status_display()}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if schedule.status == 'confirmed':
            return Response(
                {'error': '排班已确认'},
                status=status.HTTP_400_BAD_REQUEST
            )

        schedule.status = 'confirmed'
        schedule.confirmed_at = timezone.now()
        schedule.save()

        log_confirm(
            user=user,
            module='schedule',
            object_id=schedule.id,
            store=schedule.store,
            details={
                'employee': employee.user.username,
                'date': str(schedule.schedule_date),
                'from_status': 'published',
                'to_status': 'confirmed'
            }
        )

        serializer = ScheduleSerializer(schedule)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        user = request.user

        if not user.is_manager or not hasattr(user, 'managed_store'):
            return Response(
                {'error': '只有店长可以取消排班'},
                status=status.HTTP_403_FORBIDDEN
            )

        schedule = self.get_object()

        if schedule.status != 'draft':
            return Response(
                {'error': f'只有草稿状态的排班才能取消，当前状态: {schedule.get_status_display()}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        schedule.status = 'cancelled'
        schedule.save()

        log_cancel(
            user=user,
            module='schedule',
            object_id=schedule.id,
            store=schedule.store,
            details={
                'employee': schedule.employee.user.username,
                'date': str(schedule.schedule_date),
                'from_status': 'draft',
                'to_status': 'cancelled'
            }
        )

        serializer = ScheduleSerializer(schedule)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='weekly-cost-summary')
    def weekly_cost_summary(self, request):
        user = request.user
        store = None

        if user.is_manager and hasattr(user, 'managed_store'):
            store = user.managed_store
        elif user.is_employee and hasattr(user, 'employee_profile'):
            store = user.employee_profile.store

        if not store:
            return Response(
                {'error': '用户没有关联的门店'},
                status=status.HTTP_400_BAD_REQUEST
            )

        target_date_str = request.query_params.get('date')
        if target_date_str:
            try:
                target_date = datetime.strptime(target_date_str, '%Y-%m-%d').date()
            except (ValueError, TypeError):
                return Response(
                    {'error': '日期格式错误，请使用 YYYY-MM-DD'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            target_date = timezone.localdate()

        week_start, week_end = get_week_start_end(target_date)

        schedules = get_weekly_schedules(
            store=store,
            week_start=week_start,
            week_end=week_end
        )

        summary = calculate_weekly_cost(schedules)
        summary['week_start'] = week_start
        summary['week_end'] = week_end

        serializer = WeeklyCostSummarySerializer(summary)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='batch-create')
    def batch_create(self, request):
        user = request.user

        if not user.is_manager or not hasattr(user, 'managed_store'):
            return Response(
                {'error': '只有店长可以创建排班'},
                status=status.HTTP_403_FORBIDDEN
            )

        store = user.managed_store
        schedules_data = request.data.get('schedules', [])

        if not schedules_data:
            return Response(
                {'error': '排班列表不能为空'},
                status=status.HTTP_400_BAD_REQUEST
            )

        created_schedules = []
        errors = []

        for idx, schedule_data in enumerate(schedules_data):
            try:
                serializer = ScheduleCreateSerializer(
                    data=schedule_data,
                    context={'request': request}
                )
                serializer.is_valid(raise_exception=True)

                employee = serializer.validated_data['employee']
                if employee.store != store or not employee.is_active:
                    errors.append({
                        'index': idx,
                        'error': f'员工不存在或不属于当前门店'
                    })
                    continue

                schedule_date = serializer.validated_data['schedule_date']
                start_time = serializer.validated_data['start_time']
                end_time = serializer.validated_data['end_time']
                shift_template = serializer.validated_data.get('shift_template')

                conflicts = check_schedule_conflict(
                    employee,
                    schedule_date,
                    start_time,
                    end_time
                )

                if conflicts:
                    errors.append({
                        'index': idx,
                        'error': '排班冲突',
                        'conflicts': conflicts
                    })
                    continue

                schedule = Schedule.objects.create(
                    store=store,
                    employee=employee,
                    shift_template=shift_template,
                    schedule_date=schedule_date,
                    start_time=start_time,
                    end_time=end_time,
                    status='draft',
                    created_by=user
                )

                created_schedules.append(schedule.id)

                log_create(
                    user=user,
                    module='schedule',
                    object_id=schedule.id,
                    store=store,
                    details={
                        'employee': employee.user.username,
                        'date': str(schedule_date),
                        'start_time': str(start_time),
                        'end_time': str(end_time)
                    }
                )

            except Exception as e:
                errors.append({
                    'index': idx,
                    'error': str(e)
                })

        return Response({
            'created_count': len(created_schedules),
            'created_ids': created_schedules,
            'errors': errors
        })

from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
from django.db import models
from django.utils import timezone
from .models import Schedule


def check_schedule_conflict(employee, schedule_date, start_time, end_time, exclude_schedule_id=None):
    from datetime import datetime, date as dt_date

    def time_to_seconds(t):
        return t.hour * 3600 + t.minute * 60 + t.second

    new_start = time_to_seconds(start_time)
    new_end = time_to_seconds(end_time)

    if new_end <= new_start:
        new_end += 24 * 3600

    schedules = Schedule.objects.filter(
        employee=employee,
        schedule_date=schedule_date,
        status__in=['draft', 'published', 'confirmed']
    )

    if exclude_schedule_id:
        schedules = schedules.exclude(id=exclude_schedule_id)

    conflicts = []
    for schedule in schedules:
        s_start = time_to_seconds(schedule.start_time)
        s_end = time_to_seconds(schedule.end_time)

        if s_end <= s_start:
            s_end += 24 * 3600

        if not (new_end <= s_start or new_start >= s_end):
            conflicts.append({
                'schedule_id': schedule.id,
                'employee': schedule.employee.user.username,
                'date': schedule.schedule_date,
                'start_time': schedule.start_time,
                'end_time': schedule.end_time,
                'status': schedule.get_status_display()
            })

    return conflicts


def get_weekly_schedules(store, week_start, week_end, employee=None):
    schedules = Schedule.objects.filter(
        store=store,
        schedule_date__gte=week_start,
        schedule_date__lte=week_end,
        status__in=['draft', 'published', 'confirmed']
    )

    if employee:
        schedules = schedules.filter(employee=employee)

    return schedules.order_by('schedule_date', 'start_time')


def calculate_weekly_cost(schedules):
    total_hours = Decimal('0')
    total_cost = Decimal('0')
    employee_summary = {}

    for schedule in schedules:
        hours = schedule.duration_hours_decimal
        cost = schedule.estimated_cost
        total_hours += hours
        total_cost += cost

        employee_id = schedule.employee.id
        if employee_id not in employee_summary:
            employee_summary[employee_id] = {
                'employee': schedule.employee.user.username,
                'hourly_rate': schedule.employee.hourly_rate,
                'total_hours': Decimal('0'),
                'total_cost': Decimal('0'),
                'schedule_count': 0
            }

        employee_summary[employee_id]['total_hours'] += hours
        employee_summary[employee_id]['total_cost'] += cost
        employee_summary[employee_id]['schedule_count'] += 1

    for emp_id in employee_summary:
        summary = employee_summary[emp_id]
        summary['total_hours'] = float(summary['total_hours'].quantize(Decimal('0.00'), rounding=ROUND_HALF_UP))
        summary['total_cost'] = summary['total_cost'].quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
        summary['hourly_rate'] = summary['hourly_rate']

    return {
        'total_hours': float(total_hours.quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)),
        'total_cost': total_cost.quantize(Decimal('0.00'), rounding=ROUND_HALF_UP),
        'employee_summary': list(employee_summary.values())
    }


def get_week_start_end(target_date=None):
    from datetime import timedelta

    if target_date is None:
        target_date = timezone.localdate()

    week_start = target_date - timedelta(days=target_date.weekday())
    week_end = week_start + timedelta(days=6)

    return week_start, week_end

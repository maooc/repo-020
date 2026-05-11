from decimal import Decimal, ROUND_HALF_UP
from django.db import models
from django.conf import settings
from stores.models import Store, Employee


class ShiftTemplate(models.Model):
    name = models.CharField(max_length=50, help_text='班次名称，如：早班、晚班')
    store = models.ForeignKey(
        Store,
        on_delete=models.CASCADE,
        related_name='shift_templates',
        help_text='所属门店'
    )
    start_time = models.TimeField(help_text='开始时间')
    end_time = models.TimeField(help_text='结束时间')
    is_active = models.BooleanField(default=True, help_text='是否启用')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'shift_templates'
        verbose_name = '班次模板'
        verbose_name_plural = '班次模板'
        unique_together = ['store', 'name']

    def __str__(self):
        return f'{self.name} ({self.store.name}) - {self.start_time}~{self.end_time}'

    @property
    def duration_hours(self):
        from datetime import datetime, date
        d = date(1, 1, 1)
        start = datetime.combine(d, self.start_time)
        end = datetime.combine(d, self.end_time)
        if end <= start:
            end = datetime.combine(date(1, 1, 2), self.end_time)
        delta = end - start
        return delta.total_seconds() / 3600


class Schedule(models.Model):
    STATUS_CHOICES = [
        ('draft', '草稿'),
        ('published', '已发布'),
        ('confirmed', '已确认'),
        ('cancelled', '已取消'),
    ]

    store = models.ForeignKey(
        Store,
        on_delete=models.CASCADE,
        related_name='schedules',
        help_text='所属门店'
    )
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='schedules',
        help_text='员工'
    )
    shift_template = models.ForeignKey(
        ShiftTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='schedules',
        help_text='班次模板'
    )
    schedule_date = models.DateField(help_text='排班日期')
    start_time = models.TimeField(help_text='开始时间')
    end_time = models.TimeField(help_text='结束时间')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        help_text='状态'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_schedules',
        help_text='创建人'
    )
    confirmed_at = models.DateTimeField(null=True, blank=True, help_text='确认时间')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'schedules'
        verbose_name = '排班'
        verbose_name_plural = '排班'
        indexes = [
            models.Index(fields=['store', 'schedule_date']),
            models.Index(fields=['employee', 'schedule_date']),
        ]

    def __str__(self):
        return f'{self.employee.user.username} - {self.schedule_date} ({self.get_status_display()})'

    @property
    def duration_hours(self):
        from datetime import datetime, date
        d = date(1, 1, 1)
        start = datetime.combine(d, self.start_time)
        end = datetime.combine(d, self.end_time)
        if end <= start:
            end = datetime.combine(date(1, 1, 2), self.end_time)
        delta = end - start
        return delta.total_seconds() / 3600

    @property
    def duration_hours_decimal(self):
        from datetime import datetime, date
        d = date(1, 1, 1)
        start = datetime.combine(d, self.start_time)
        end = datetime.combine(d, self.end_time)
        if end <= start:
            end = datetime.combine(date(1, 1, 2), self.end_time)
        delta = end - start
        total_seconds = Decimal(delta.total_seconds())
        hours = total_seconds / Decimal('3600')
        return hours.quantize(Decimal('0.0000'), rounding=ROUND_HALF_UP)

    @property
    def estimated_cost(self):
        hours = self.duration_hours_decimal
        hourly_rate = self.employee.hourly_rate
        cost = hours * hourly_rate
        return cost.quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)

from django.db import models
from django.conf import settings


class Store(models.Model):
    name = models.CharField(max_length=100, help_text='门店名称')
    address = models.CharField(max_length=255, blank=True, null=True, help_text='门店地址')
    manager = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_store',
        help_text='店长'
    )
    is_active = models.BooleanField(default=True, help_text='是否启用')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stores'
        verbose_name = '门店'
        verbose_name_plural = '门店'

    def __str__(self):
        return self.name


class Employee(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='employee_profile',
        help_text='关联用户'
    )
    store = models.ForeignKey(
        Store,
        on_delete=models.CASCADE,
        related_name='employees',
        help_text='所属门店'
    )
    hourly_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text='时薪'
    )
    position = models.CharField(max_length=50, blank=True, null=True, help_text='职位')
    is_active = models.BooleanField(default=True, help_text='是否在职')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'employees'
        verbose_name = '员工'
        verbose_name_plural = '员工'

    def __str__(self):
        return f'{self.user.username} - {self.store.name}'

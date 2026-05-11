from django.db import models
from django.conf import settings
from stores.models import Store


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('create', '创建'),
        ('update', '更新'),
        ('delete', '删除'),
        ('publish', '发布'),
        ('confirm', '确认'),
        ('cancel', '取消'),
    ]

    store = models.ForeignKey(
        Store,
        on_delete=models.CASCADE,
        related_name='audit_logs',
        null=True,
        blank=True,
        help_text='所属门店'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='audit_logs',
        help_text='操作人'
    )
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        help_text='操作类型'
    )
    module = models.CharField(max_length=50, help_text='模块名称：如 schedule, employee, store')
    object_id = models.BigIntegerField(help_text='操作对象ID')
    details = models.JSONField(
        default=dict,
        blank=True,
        help_text='操作详情，JSON格式'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'audit_logs'
        verbose_name = '审计日志'
        verbose_name_plural = '审计日志'
        indexes = [
            models.Index(fields=['store', '-created_at']),
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['module', 'object_id']),
        ]

    def __str__(self):
        return f'{self.get_action_display()} - {self.module} #{self.object_id} by {self.user}'

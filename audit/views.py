from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .models import AuditLog
from .serializers import AuditLogSerializer
from stores.permissions import IsStoreManager


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, IsStoreManager]
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.all()

    def get_queryset(self):
        user = self.request.user
        store = None

        if user.is_manager and hasattr(user, 'managed_store'):
            store = user.managed_store

        if store:
            queryset = AuditLog.objects.filter(store=store)

            module = self.request.query_params.get('module')
            if module:
                queryset = queryset.filter(module=module)

            action = self.request.query_params.get('action')
            if action:
                queryset = queryset.filter(action=action)

            object_id = self.request.query_params.get('object_id')
            if object_id:
                try:
                    queryset = queryset.filter(object_id=int(object_id))
                except (ValueError, TypeError):
                    pass

            return queryset.select_related('user').order_by('-created_at')
        return AuditLog.objects.none()

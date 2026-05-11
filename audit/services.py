from .models import AuditLog
from stores.models import Store


def log_audit(user, action, module, object_id, store=None, details=None):
    if details is None:
        details = {}

    audit_log = AuditLog.objects.create(
        store=store,
        user=user,
        action=action,
        module=module,
        object_id=object_id,
        details=details
    )
    return audit_log


def log_create(user, module, object_id, store=None, details=None):
    return log_audit(user, 'create', module, object_id, store, details)


def log_update(user, module, object_id, store=None, details=None):
    return log_audit(user, 'update', module, object_id, store, details)


def log_delete(user, module, object_id, store=None, details=None):
    return log_audit(user, 'delete', module, object_id, store, details)


def log_publish(user, module, object_id, store=None, details=None):
    return log_audit(user, 'publish', module, object_id, store, details)


def log_confirm(user, module, object_id, store=None, details=None):
    return log_audit(user, 'confirm', module, object_id, store, details)


def log_cancel(user, module, object_id, store=None, details=None):
    return log_audit(user, 'cancel', module, object_id, store, details)

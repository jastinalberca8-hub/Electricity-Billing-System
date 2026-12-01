from .models import AuditLog


def log_activity(*, user, action, target, ip_address=None):
    return AuditLog.objects.create(user=user, action=action, target=str(target)[:255], ip_address=ip_address)

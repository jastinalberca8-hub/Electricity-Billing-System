from .models import AuditLog


def record_audit(request, action, model_name="", object_id="", description=""):

    return AuditLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        action=action,
        model_name=model_name,
        object_id=str(object_id or ""),
        description=description,
        ip_address=request.META.get("REMOTE_ADDR") or None,
    )
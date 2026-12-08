from .models import AuditLog, SecurityAlert



def record_audit(
    request,
    action,
    model_name="",
    object_id="",
    description="",
):
    # Do not trust X-Forwarded-For unless a trusted proxy is explicitly
    # configured. Clients can otherwise spoof that header.
    return AuditLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        action=action,
        model_name=model_name,
        object_id=str(object_id or ""),
        description=description,
        ip_address=request.META.get("REMOTE_ADDR") or None,
    )

#BY AJ
def record_security_alert(alert_type, message, user=None, ip_address=None):
    """Helper to record custom security alerts like unauthorized admin page access."""
    return SecurityAlert.objects.create(
        alert_type=alert_type,
        message=message,
        user=user,
        ip_address=ip_address
    )

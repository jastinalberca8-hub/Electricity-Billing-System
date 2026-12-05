from .models import AuditLog, SecurityAlert


def record_audit(request, action, model_name="", object_id="", description=""):
    ip = request.META.get("REMOTE_ADDR") or None
    user = request.user if request.user.is_authenticated else None

    # 1. Create the standard audit log entry
    log = AuditLog.objects.create(
        user=user,
        action=action,
        model_name=model_name,
        object_id=str(object_id or ""),
        description=description,
        ip_address=ip,
    )

    # PAG CHECK sa INTRUSION Alert Conditions
    if action == "login_failed" and user:
        # Check if this user account has 5+ failed logins recently
        failed_count = AuditLog.objects.filter(
            action="login_failed", 
            user=user
        ).count()

        if failed_count >= 5:
            # Avoid duplicating alerts for the exact same event flood if desired, or create one:
            SecurityAlert.objects.create(
                alert_type="failed_login",
                message=f"Account '{user.username}' has reached {failed_count} failed login attempts.",
                user=user,
                ip_address=ip
            )

    elif action == "login_failed" and ip and not user:
        # Check for multiple failed logins from the same IP address (IP spam)
        ip_fail_count = AuditLog.objects.filter(
            action="login_failed", 
            ip_address=ip, 
            user__isnull=True
        ).count()

        if ip_fail_count >= 5:
            SecurityAlert.objects.create(
                alert_type="ip_spam",
                message=f"Multiple failed login attempts ({ip_fail_count}) detected from IP address {ip}.",
                ip_address=ip
            )

    return log


def record_security_alert(alert_type, message, user=None, ip_address=None):
    """Helper to record custom security alerts like unauthorized admin page access."""
    return SecurityAlert.objects.create(
        alert_type=alert_type,
        message=message,
        user=user,
        ip_address=ip_address
    )
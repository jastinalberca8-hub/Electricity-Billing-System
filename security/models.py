from django.conf import settings
from django.db import models


class AuditLogQuerySet(models.QuerySet):
    """Block normal queryset operations that would alter existing audit logs."""

    def update(self, **kwargs):
        # Django needs this limited update for the user SET_NULL relationship.
        # It changes only the actor reference, not the recorded event.
        if kwargs == {"user": None}:
            return super().update(**kwargs)
        raise PermissionError("Audit log entries cannot be edited.")

    def delete(self):
        raise PermissionError("Audit log entries cannot be deleted.")


class AuditLog(models.Model):
    ACTIONS = [
        ("create", "Create"),
        ("update", "Update"),
        ("delete", "Delete"),
        ("login", "Login"),
        ("login_failed", "Failed Login"),
        ("logout", "Logout"),
        ("backup", "Backup"),
        ("restore", "Restore"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    action = models.CharField(max_length=20, choices=ACTIONS)
    model_name = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=64, blank=True)
    description = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = AuditLogQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise PermissionError("Audit log entries cannot be edited.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("Audit log entries cannot be deleted.")

# FOR #5 SECURITY ALERTS TABLE by AJ
class SecurityAlert(models.Model):
    ALERT_TYPES = [
        ("failed_login", "Failed Logins (5+ on account)"),
        ("ip_spam", "Multiple Failed Logins from IP"),
        ("unauthorized_access", "Repeated Access Denied (Admin Page)"),
    ]

    alert_type = models.CharField(max_length=50, choices=ALERT_TYPES)
    message = models.TextField()
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    seen = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_alert_type_display()} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"

    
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

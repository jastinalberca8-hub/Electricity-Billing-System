from django.conf import settings
from django.db import models


class ImmutableAuditLogQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise TypeError("Audit log entries cannot be edited.")

    def delete(self):
        raise TypeError("Audit log entries cannot be deleted.")


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ("LOGIN_SUCCESS", "Login success"),
        ("LOGIN_FAILED", "Login failed"),
        ("LOGOUT", "Logout"),
        ("ADD_CUSTOMER", "Add customer"),
        ("EDIT_CUSTOMER", "Edit customer"),
        ("DELETE_CUSTOMER", "Delete customer"),
        ("ADD_BILL", "Add bill"),
        ("RECORD_PAYMENT", "Record payment"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="audit_logs")
    action = models.CharField(max_length=50, choices=ACTION_CHOICES)
    target = models.CharField(max_length=255)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    objects = ImmutableAuditLogQuerySet.as_manager()

    class Meta:
        ordering = ["-timestamp", "-pk"]
        verbose_name = "Audit log entry"
        verbose_name_plural = "Audit log entries"

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise TypeError("Audit log entries cannot be edited.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("Audit log entries cannot be deleted.")

    def __str__(self):
        username = self.user.get_username() if self.user else "Unknown user"
        return f"{self.timestamp:%Y-%m-%d %H:%M:%S} | {username} | {self.action}"

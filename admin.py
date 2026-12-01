from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "user", "action", "target", "ip_address")
    list_filter = ("action", "timestamp")
    search_fields = ("user__username", "target", "ip_address")
    ordering = ("-timestamp", "-pk")
    readonly_fields = ("user", "action", "target", "timestamp", "ip_address")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

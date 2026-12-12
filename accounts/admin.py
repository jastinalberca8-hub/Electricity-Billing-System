from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from security.admin_audit import AuditedAdminMixin
from security.services import record_audit

from .models import LoginAttempt, User


@admin.action(description="Unlock selected user accounts")
def unlock_accounts(modeladmin, request, queryset):
    for user in queryset:
        record_audit(
            request, "update", "User", user.pk,
            f"Django Admin: unlocked account {user.username}.",
        )
    queryset.update(failed_login_attempts=0, locked_until=None)


@admin.register(User)
class CustomUserAdmin(AuditedAdminMixin, UserAdmin):
    list_display = ("username", "email", "role", "failed_login_attempts", "locked_until", "is_staff")
    fieldsets = UserAdmin.fieldsets + (
        ("Security & Lockout", {"fields": ("role", "failed_login_attempts", "locked_until")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Security & Lockout", {"fields": ("role", "failed_login_attempts", "locked_until")}),
    )
    actions = [unlock_accounts]


@admin.register(LoginAttempt)
class LoginAttemptAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ("username", "ip_address", "success", "timestamp")
    list_filter = ("success", "timestamp")
    search_fields = ("username", "ip_address")
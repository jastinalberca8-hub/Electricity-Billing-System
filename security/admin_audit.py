from .services import record_audit


def _message_text(message):
    """Turn Django Admin's change message (text or a list) into plain text."""
    if not message:
        return ""
    if isinstance(message, str):
        return message
    parts = []
    for item in message:
        for action, details in item.items():
            fields = details.get("fields") if isinstance(details, dict) else None
            if fields:
                parts.append(f"{action}: {', '.join(fields)}")
            else:
                parts.append(action)
    return "; ".join(parts)


class AuditedAdminMixin:
    """
    Copy every add, change and delete done in Django Admin into our Audit Log,
    so the Audit Log page shows admin actions too (not only the app pages).
    Django's own admin history is still kept.
    """

    def log_addition(self, request, obj, message):
        result = super().log_addition(request, obj, message)
        record_audit(
            request,
            "create",
            obj._meta.object_name,
            obj.pk,
            f"Django Admin: added {obj}. {_message_text(message)}".strip(),
        )
        return result

    def log_change(self, request, obj, message):
        result = super().log_change(request, obj, message)
        record_audit(
            request,
            "update",
            obj._meta.object_name,
            obj.pk,
            f"Django Admin: changed {obj}. {_message_text(message)}".strip(),
        )
        return result

    def log_deletions(self, request, queryset):
        # Django calls this just before the objects are deleted.
        for obj in queryset:
            record_audit(
                request,
                "delete",
                obj._meta.object_name,
                obj.pk,
                f"Django Admin: deleted {obj}.",
            )
        return super().log_deletions(request, queryset)

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render

from .models import AuditLog


@login_required(login_url="login")
def audit_log_view(request):
    if not (request.user.is_superuser or request.user.role == "admin"):
        raise PermissionDenied
    logs = AuditLog.objects.select_related("user").order_by("-timestamp", "-pk")
    return render(request, "security/audit_log.html", {"logs": logs})

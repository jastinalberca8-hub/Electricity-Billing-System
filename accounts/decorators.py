
from datetime import timedelta
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.shortcuts import render
from django.utils import timezone

from security.models import SecurityAlert
from security.services import record_security_alert


def role_required(allowed_roles=None):
    allowed_roles = set(allowed_roles or [])

    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):

            # Check whether the user is authenticated
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())

            # Allow superusers and users with permitted roles
            if (
                request.user.is_superuser
                or getattr(request.user, "role", None) in allowed_roles
            ):
                return view_func(request, *args, **kwargs)

            # Record unauthorized access at most once per user per 15 minutes
            window = timezone.now() - timedelta(minutes=15)

            already = SecurityAlert.objects.filter(
                alert_type="unauthorized_access",
                user=request.user,
                created_at__gte=window,
            ).exists()

            if not already:
                record_security_alert(
                    alert_type="unauthorized_access",
                    message=(
                        f"{request.user.username} tried to open "
                        f"{request.path} without permission."
                    ),
                    user=request.user,
                    ip_address=request.META.get("REMOTE_ADDR"),
                )

            return render(request, "403.html", status=403)

        return wrapped_view

    return decorator

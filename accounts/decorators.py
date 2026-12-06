from datetime import timedelta
from django.contrib import messages
from django.shortcuts import render
from django.utils import timezone
from security.models import SecurityAlert
from security.services import record_audit, record_security_alert


def role_required(allowed_roles):
    def decorator(view_func):
        def wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect("login")

            # Check if user has any of the allowed roles
            user_roles = [
                group.name.lower() for group in request.user.groups.all()
            ]
            if request.user.is_superuser or any(
                role in user_roles for role in allowed_roles
            ):
                return view_func(request, *args, **kwargs)

            # --- RECORD SECURITY ALERT FOR UNAUTHORIZED ACCESS ---
            record_audit(
                request, "access_denied", "Page", "", request.path
            )
            
            # Rate limit/window check: keep it to one alert per user per 15 minutes
            window = timezone.now() - timedelta(minutes=15)
            already = SecurityAlert.objects.filter(
                alert_type="unauthorized_access",
                user=request.user,
                created_at__gte=window,
            ).exists()

            if not already:
                record_security_alert(
                    alert_type="unauthorized_access",
                    message=f"{request.user.username} tried to open {request.path} without permission.",
                    user=request.user,
                    ip_address=request.META.get("REMOTE_ADDR"),
                )

            return render(request, "403.html", status=403)

        return wrapped_view

    return decorator

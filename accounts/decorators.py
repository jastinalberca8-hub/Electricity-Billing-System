from django.contrib.auth.views import redirect_to_login
from django.shortcuts import render
from security.services import record_security_alert

def role_required(allowed_roles=[]):
    def decorator(view_func):
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            
            # Allow superusers or users matching the role
            if request.user.is_superuser or request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            
            # Record security alert for unauthorized admin page access attempts
            record_security_alert(
                alert_type="unauthorized_access",
                message=f"User '{request.user.username}' attempted to access restricted URL: {request.path}",
                user=request.user,
                ip_address=request.META.get("REMOTE_ADDR")
            )
            
            # Render the custom 403.html template with a 403 status code
            return render(request, "403.html", status=403)
        return _wrapped_view
    return decorator
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.shortcuts import render


def role_required(allowed_roles=None):
    allowed_roles = set(allowed_roles or [])

    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())

            if request.user.is_superuser or getattr(request.user, "role", None) in allowed_roles:
                return view_func(request, *args, **kwargs)

            return render(request, "403.html", status=403)

        return wrapped_view

    return decorator

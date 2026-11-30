from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from security.services import log_activity

User = get_user_model()
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
GENERIC_LOGIN_ERROR = "Invalid username or password."


def get_client_ip(request):
    return request.META.get("REMOTE_ADDR")


@login_required(login_url="login")
def home(request):
    return render(request, "accounts/home.html")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    username = ""

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        ip = get_client_ip(request)
        user = User.objects.filter(username__iexact=username).first()

        if user and user.is_currently_locked():
            log_activity(user=user, action="LOGIN_FAILED", target=f"username:{username} (account locked)", ip_address=ip)
            messages.error(request, "Account locked")
            return render(request, "accounts/login.html", {"username": username})

        if user is not None and user.is_active and user.check_password(password):
            user.failed_login_attempts = 0
            user.locked_until = None
            user.save(update_fields=["failed_login_attempts", "locked_until"])
            login(request, user)
            log_activity(user=user, action="LOGIN_SUCCESS", target=f"user:{user.pk}", ip_address=ip)
            return redirect("home")

        log_activity(
            user=user if user and user.is_active else None,
            action="LOGIN_FAILED",
            target=f"username:{username}",
            ip_address=ip,
        )
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
                user.locked_until = timezone.now() + timedelta(minutes=LOCKOUT_MINUTES)
                user.save(update_fields=["failed_login_attempts", "locked_until"])
                messages.error(request, "Account locked")
            else:
                user.save(update_fields=["failed_login_attempts"])
                messages.error(request, GENERIC_LOGIN_ERROR)
        else:
            messages.error(request, GENERIC_LOGIN_ERROR)

    return render(request, "accounts/login.html", {"username": username})


@require_POST
@login_required(login_url="login")
def logout_view(request):
    user = request.user
    ip = get_client_ip(request)
    log_activity(user=user, action="LOGOUT", target=f"user:{user.pk}", ip_address=ip)
    logout(request)
    return redirect("login")

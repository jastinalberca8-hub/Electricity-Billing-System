from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from .models import LoginAttempt

User = get_user_model()
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def get_client_ip(request):
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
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

        # Check if currently locked (and auto-unlock if 15 minutes have passed)
        if user and user.is_currently_locked():
            LoginAttempt.objects.create(username=username, ip_address=ip, success=False)
            messages.error(request, "Account locked")
            return render(request, "accounts/login.html", {"username": username})

        # Verify password hash and reset counters on success
        if user and user.check_password(password):
            user.failed_login_attempts = 0
            user.locked_until = None
            user.save(update_fields=["failed_login_attempts", "locked_until"])
            LoginAttempt.objects.create(username=username, ip_address=ip, success=True)
            login(request, user)
            return redirect("home")

        # Log failed attempt and lock on the 5th failed try
        LoginAttempt.objects.create(username=username, ip_address=ip, success=False)
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
                user.locked_until = timezone.now() + timedelta(minutes=LOCKOUT_MINUTES)
                user.save(update_fields=["failed_login_attempts", "locked_until"])
                messages.error(request, "Account locked")
            else:
                remaining = MAX_FAILED_ATTEMPTS - user.failed_login_attempts
                user.save(update_fields=["failed_login_attempts"])
                messages.error(
                    request,
                    f"Invalid username or password. {remaining} attempt(s) remaining before lock.",
                )
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, "accounts/login.html", {"username": username})


def logout_view(request):
    logout(request)
    return redirect("login")
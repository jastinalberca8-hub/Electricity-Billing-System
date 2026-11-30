from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from .decorators import role_required
from .models import LoginAttempt
from django.views.decorators.http import require_POST

User = get_user_model()
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
GENERIC_LOGIN_ERROR = "Invalid username or password."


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

        if user and user.is_currently_locked():
            LoginAttempt.objects.create(username=username, ip_address=ip, success=False)
            messages.error(request, "Account locked")
            return render(request, "accounts/login.html", {"username": username})

         # Verify active account, password hash, and reset counters on success
        if user is not None and user.is_active and user.check_password(password):
            user.failed_login_attempts = 0
            user.locked_until = None
            user.save(update_fields=["failed_login_attempts", "locked_until"])
            LoginAttempt.objects.create(username=username, ip_address=ip, success=True)
            login(request, user)
            return redirect("home")

        LoginAttempt.objects.create(username=username, ip_address=ip, success=False)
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
def logout_view(request):
    logout(request)
    return redirect("login")


# ==========================================
# Role-Protected Operational Views (Staff & Admin)
# ==========================================

@role_required(allowed_roles=['staff', 'admin'])
def customers_view(request):
    return render(request, "billing/customers.html")


@role_required(allowed_roles=['staff', 'admin'])
def readings_view(request):
    return render(request, "billing/readings.html")


@role_required(allowed_roles=['staff', 'admin'])
def bills_view(request):
    return render(request, "billing/bills.html")


@role_required(allowed_roles=['staff', 'admin'])
def payments_view(request):
    return render(request, "billing/payments.html")


# ==========================================
# Admin-Only Restricted Views
# ==========================================

@role_required(allowed_roles=['admin'])
def user_management_view(request):
    return render(request, "accounts/user_management.html")


@role_required(allowed_roles=['admin'])
def audit_log_view(request):
    return render(request, "security/audit_log.html")


@role_required(allowed_roles=['admin'])
def backup_restore_view(request):
    return render(request, "security/backup_restore.html")
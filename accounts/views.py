from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.shortcuts import redirect

from .decorators import role_required
from .models import LoginAttempt
from security.services import record_audit
from security.services import record_audit, record_security_alert
from security.models import SecurityAlert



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
            LoginAttempt.objects.create(username=username, ip_address=ip, success=False)
            record_audit(request, "login_failed", "User", user.pk, "Login attempt blocked because the account is locked.")
            messages.error(request, "Account locked")
            return render(request, "accounts/login.html", {"username": username})

         # Verify active account, password hash, and reset counters on success
        if user is not None and user.is_active and user.check_password(password):
            user.failed_login_attempts = 0
            user.locked_until = None
            user.save(update_fields=["failed_login_attempts", "locked_until"])
            LoginAttempt.objects.create(username=username, ip_address=ip, success=True)
            login(request, user)
            record_audit(request, "login", "User", user.pk, "Successful login.")
            return redirect("home")

        LoginAttempt.objects.create(username=username, ip_address=ip, success=False)
        record_audit(request, "login_failed", "User", user.pk if user else "", f"Invalid username or password (username: {username})",)
        
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
                user.locked_until = timezone.now() + timedelta(minutes=LOCKOUT_MINUTES)
                user.save(update_fields=["failed_login_attempts", "locked_until"])
                
                # ---> CREATE INTRUSION ALERT FOR FAILED LOGINS (5+ on account) <---
                record_security_alert(
                    alert_type="failed_login",
                    message=f"Account '{user.username}' locked due to {MAX_FAILED_ATTEMPTS}+ consecutive failed login attempts.",
                    user=user,
                    ip_address=ip
                )
                
                messages.error(request, "Account locked")
            else:
                user.save(update_fields=["failed_login_attempts"])
                messages.error(request, GENERIC_LOGIN_ERROR)
        else:
            # Check for multiple failed logins / spam from the same IP address within a time window
            window = timezone.now() - timedelta(minutes=15)
            ip_fail_count = LoginAttempt.objects.filter(ip_address=ip, success=False, timestamp__gte=window).count()
            already_alerted = SecurityAlert.objects.filter(alert_type="ip_spam", ip_address=ip, created_at__gte=window).exists()

            if ip_fail_count >= 5 and not already_alerted:
                record_security_alert(
                    alert_type="ip_spam",
                    message=f"Multiple failed login attempts ({ip_fail_count}) detected from IP address {ip}.",
                    ip_address=ip
                )
            
            messages.error(request, GENERIC_LOGIN_ERROR)

    return render(request, "accounts/login.html", {"username": username})

@login_required(login_url="login")
@require_POST
def logout_view(request):
    record_audit(request, "logout", "User", request.user.pk, "User logged out.")
    logout(request)
    return redirect("login")


# ==========================================
# Role-Protected Operational Views (Staff & Admin)
# ==========================================

@role_required(allowed_roles=['staff', 'admin'])
def customers_view(request):
    from billing.views import customers_view as view
    return view(request)


@role_required(allowed_roles=['staff', 'admin'])
def readings_view(request):
    from billing.views import readings_view as view
    return view(request)


@role_required(allowed_roles=['staff', 'admin'])
def bills_view(request):
    from billing.views import bills_view as view
    return view(request)


@role_required(allowed_roles=['staff', 'admin'])
def payments_view(request):
    from billing.views import payments_view as view
    return view(request)    


# ==========================================
# Admin-Only Restricted Views
# ==========================================

@role_required(allowed_roles=['admin'])
def user_management_view(request):
    return render(request, "accounts/user_management.html")


@role_required(allowed_roles=['admin'])
def audit_log_view(request):
    from security.views import audit_log_view as view
    return view(request)


@role_required(allowed_roles=['admin'])
def backup_restore_view(request):
    from security.views import backup_restore_view as view
    return view(request)

@login_required
def mark_alerts_read_view(request):
    """Mark all security alerts as seen/read."""
    SecurityAlert.objects.filter(seen=False).update(seen=True)
    return redirect(request.META.get("HTTP_REFERER", "home"))

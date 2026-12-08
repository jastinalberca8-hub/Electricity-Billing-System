# Electricity Billing System

A Django application for managing electricity customers, meter readings, bills, payments, user access, audit logs, login-attempt monitoring, and billing-data backups.

## Requirements

- Git
- Python 3.13 or newer
- Windows PowerShell (commands below use PowerShell)
- Packages listed in `requirements.txt`

## Fresh-laptop setup

### 1. Clone the RETON branch

```powershell
git clone --branch RETON https://github.com/ninogabs66-blip/Electricity-Billing-System.git
cd Electricity-Billing-System
```

### 2. Create and activate a virtual environment

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation in the current terminal, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Create your local environment file

```powershell
Copy-Item .env.example .env
```

Open `.env` and replace the placeholder `SECRET_KEY` with a newly generated value. Generate one with:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

For local HTTP development, use these settings:

```env
DEBUG=True
SECURE_SSL_REDIRECT=False
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False
SECURE_HSTS_SECONDS=0
```

Keep the other values in `.env.example` unless your local setup requires different hosts. Never commit your real `.env` file or share its secret key.

### 5. Apply database migrations

```powershell
python manage.py migrate
```

### 6. Create demo accounts

For a fresh local database, create one Admin account and one Staff account. These commands also update the credentials and role if the usernames already exist.

```powershell
python manage.py shell
```

Paste the following into the Django shell:

```python
from accounts.models import User

# ADMIN ACCOUNT
admin, created = User.objects.get_or_create(
    username="admin",
    defaults={
        "email": "admin@example.com",
        "role": "admin",
    },
)
admin.email = "admin@example.com"
admin.role = "admin"
admin.is_staff = True
admin.is_superuser = True
admin.is_active = True
admin.set_password("Admin12345!")
admin.save()

# STAFF ACCOUNT
staff, created = User.objects.get_or_create(
    username="staff",
    defaults={
        "email": "staff@example.com",
        "role": "staff",
    },
)
staff.email = "staff@example.com"
staff.role = "staff"
staff.is_staff = False
staff.is_superuser = False
staff.is_active = True
staff.set_password("Staff12345!")
staff.save()

print("Admin and Staff accounts successfully created or updated.")
```

Type `exit()` to leave the Django shell.

**Local demo login credentials**

| Account | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin12345!` |
| Staff | `staff` | `Staff12345!` |

The Admin account has Django staff and superuser privileges. The Staff account has the application Staff role but does not have Django admin/superuser privileges. These are public demonstration credentials: use them only in a disposable local demo database, never in production. Change the passwords or remove the accounts after the demonstration.

### 7. Start the server

```powershell
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser. The home page redirects unauthenticated visitors to the login page.

## Security features and where to find them

The following list describes the protections currently present in the RETON source:

| # | Feature | Where to find it | What it does |
|---|---|---|---|
| 1 | Login lockout | `accounts/views.py`, `accounts/models.py`, `accounts/admin.py` | Locks an existing account after 5 failed attempts for 15 minutes; an admin can unlock it. |
| 2 | Role-based access control (RBAC) | `accounts/decorators.py`, `accounts/views.py` | Restricts billing pages to Staff/Admin and user management, audit logs, and backup/restore to Admin. |
| 3 | Audit logging | `security/models.py`, `security/services.py`, `security/views.py`, `billing/views.py`, `accounts/views.py` | Records login/logout and billing events with actor, action, target, timestamp, and IP where available. The audit page is Admin-only. |
| 4 | Login-attempt monitoring | `accounts/models.py`, `accounts/admin.py` | Stores successful and failed login attempts with username, IP address, result, and time. Admins can inspect Login Attempts in Django Admin. This is monitoring, not a separate real-time intrusion-alert system. |
| 5 | Password hashing and secret-key protection | Django authentication; `config/settings.py`, `.env.example` | Django stores password hashes rather than plaintext passwords. The application requires a real secret key supplied through the environment. This is not encryption of customer or billing fields at rest. |
| 6 | Backup and restore safeguards | `security/views.py`, `security/templates/security/backup_restore.html` | Admin-only billing backup download and restore; restore validates allowed models, limits uploads to 10 MB and 10,000 records, and runs inside a database transaction. |
| 7 | Input and business-rule validation | `accounts/validators.py`, `billing/forms.py`, `billing/models.py`, `security/views.py` | Validates password strength, billing periods, meter readings, payment amounts, and backup structure/size. |
| 8 | Session and deployment security settings | `config/settings.py`, `.env.example` | Configures session expiry, secure-cookie/HTTPS options, allowed hosts, CSRF trusted origins, and browser security headers. HTTPS protections must be enabled for production. |

**Scope clarification:** The current source supports login-attempt monitoring and password hashing, but does not establish a separate intrusion-alert notification feature or encryption of stored billing records. Do not present those two stronger capabilities as implemented unless they are added and tested.

## Suggested 10-minute group demo

Prepare the demo database and browser before starting the timer. Use the local Admin and Staff demo accounts above. The times below total 10 minutes.

| Time | Demo step | What to show |
|---|---|---|
| 0:00–1:00 | Login | Sign in as Admin, then show the Staff account can also sign in. |
| 1:00–2:00 | Lockout | Use a disposable test account to demonstrate the 5-attempt lockout and 15-minute lock period. Do not lock the only Admin account. |
| 2:00–3:00 | RBAC | Show Staff access to billing pages and the denial of Admin-only pages. Then show Admin access. |
| 3:00–4:00 | Audit log | Perform a small action and show the actor, action, target, time, and IP in the Admin audit page. |
| 4:00–5:00 | Login-attempt monitoring | Show successful/failed login records under Django Admin → Login Attempts. This is the current monitoring feature; it is not a separate alert notification. |
| 5:00–6:00 | Password protection | Explain that Django stores password hashes, not plaintext passwords, and show the configured password validator/secret-key handling. Do not claim billing data is encrypted at rest. |
| 6:00–7:30 | Backup/restore | Download a backup, explain the yellow restore warning, and restore only a prepared demo backup. |
| 7:30–9:00 | Input validation | Demonstrate a rejected weak password, invalid meter reading, invalid billing period, or payment above the outstanding balance. |
| 9:00–10:00 | Wrap-up | Recap the controls and answer questions. |

### Group rehearsal checklist

- [ ] Every member can clone the RETON branch and follow the setup instructions on a clean laptop.
- [ ] Confirm dependencies install and `python manage.py migrate` completes.
- [ ] Confirm the `admin` and `staff` accounts can log in with their documented credentials.
- [ ] Prepare a disposable account for lockout testing; keep the Admin account available.
- [ ] Prepare sample customers, readings, bills, payments, and a known-good backup file.
- [ ] Rehearse role restrictions, audit logging, login-attempt monitoring, and validation.
- [ ] Time the complete demonstration and keep it within 10 minutes.

## Useful checks

Run these commands after setup or before committing changes:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The RETON GitHub Actions workflow runs Django checks, migration consistency checks, and tests when commits are pushed to RETON or a pull request targets RETON.

## Security and deployment notes

- Never commit `.env` or a real `SECRET_KEY`. The committed `.env.example` contains a placeholder only.
- Set `DEBUG=False` in production and configure the real host names through `ALLOWED_HOSTS`.
- Production deployments must use HTTPS and configure `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, and an appropriate HSTS policy.
- Keep `CSRF_TRUSTED_ORIGINS` limited to the exact HTTPS origins used by the deployment.
- The default database is SQLite for local development. SQLite does not provide row-level `SELECT FOR UPDATE` locking; use a database backend with row-level locking for deployments that may process simultaneous payments.
- Billing backup restore replaces the existing billing records. Only administrators can download or restore backups. Restore uploads are limited to 10 MB and 10,000 records.
- Audit-log protections block normal Django ORM and admin edits/deletions. They are not protection against direct database or raw-SQL access.
- Demo credentials in this README are intentionally public and must never be used in production.

## Branch safety

Development changes for this task are applied to `RETON`. The `main` branch is not the target of these changes.

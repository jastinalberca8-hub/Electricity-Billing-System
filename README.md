# Electricity Billing System

A Django application for managing electricity customers, meter readings, bills, and payments, protected by eight security features: secure login, lockout, role-based access, audit log, intrusion alerts, AES encryption, backup/restore, and input validation.

This is an academic project (IT311). All data used in the system and in the demo is fake.

## Requirements

- Git
- Python 3.13 or newer
- Windows PowerShell (commands below use PowerShell; the same steps work in a Linux or macOS terminal, see the notes in steps 2 and 4)
- Packages listed in `requirements.txt`

## Fresh-laptop setup

### 1. Clone the project

```powershell
git clone https://github.com/jastinalberca8-hub/Electricity-Billing-System.git
cd Electricity-Billing-System
```

The project lives on the `main` branch, which is what `git clone` downloads by default.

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

Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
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

Linux or macOS: `cp .env.example .env`

Open `.env` and set two secret values:

1. Replace the placeholder `SECRET_KEY` with a newly generated value:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

2. Put a newly generated AES key after `AES_ENCRYPTION_KEY=`. This key encrypts the customers' address and contact number:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

> **Keep your AES key.** Do not change it after you have saved customers. If the key is lost or changed, the encrypted address and contact number can no longer be read. If `AES_ENCRYPTION_KEY` is empty, saving a customer fails with an error.

For local HTTP development, these settings are already in `.env.example`:

```env
DEBUG=True
SECURE_SSL_REDIRECT=False
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False
SECURE_HSTS_SECONDS=0
```

Keep the other values in `.env.example` unless your local setup requires different hosts. Never commit your real `.env` file or share its secret key or AES key.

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

If the browser keeps jumping to `https://`, open the address in a private/incognito window or clear the cached redirect. The local server supports HTTP only.

## Security features and where to find them

| # | Feature | Where to find it | What it does |
|---|---|---|---|
| 1 | Secure login + salted password hash | `accounts/models.py`, `accounts/views.py`, `config/settings.py` | Django stores every password as a salted PBKDF2 hash, never as plain text. The login form never says whether the username or the password was wrong. |
| 2 | Password rules + lockout + session timeout | `accounts/validators.py`, `accounts/views.py`, `config/settings.py` | New passwords need at least 8 characters with an uppercase letter, a lowercase letter, a number, and a special character. 5 wrong passwords lock the account for 15 minutes; an Admin can unlock it in Django Admin. Idle sessions end after 15 minutes. |
| 3 | Role-based access control (RBAC) | `accounts/decorators.py`, `accounts/views.py` | Staff can use the billing pages. The Audit Log, Backup/Restore, and User Management pages are Admin-only; a Staff user gets a 403 page. |
| 4 | Audit log | `security/models.py`, `security/services.py`, `security/views.py`, `billing/views.py`, `accounts/views.py` | Records who did what and when (user, action, target, time, IP address) for logins, failed logins, logouts, billing changes, backups, and restores. Entries cannot be edited or deleted through the Django ORM or Django Admin. The Audit Log page is Admin-only. |
| 5 | Intrusion alert | `security/models.py` (`SecurityAlert`), `security/services.py`, `accounts/views.py`, `accounts/decorators.py`, `security/templates/security/audit_log.html` | Creates an alert when an account is locked after repeated failed logins, when one IP address makes 5 or more failed logins within 15 minutes, and when a user is denied access to an Admin page. Admins see a red banner on the Audit Log page and can mark the alerts as read. |
| 6 | AES encryption | `security/aes_crypto.py`, `billing/models.py`, `.env.example` | A customer's address and contact number are stored encrypted in the database (Fernet: AES-128-CBC with an HMAC check) and shown as readable text in the application. The key is `AES_ENCRYPTION_KEY` in `.env`. |
| 7 | Backup / restore | `security/views.py`, `security/templates/security/backup_restore.html` | An Admin downloads the billing data as `billing-backup.json` and can restore it after a confirmation. Restore only accepts allowed billing models, files up to 10 MB and 10,000 records, and runs inside one database transaction. Backup and restore are written to the audit log. |
| 8 | Input validation + SQL injection protection | `billing/forms.py`, `billing/models.py`, `accounts/forms.py`, `accounts/validators.py` | Forms reject invalid phone numbers, meter readings, billing periods, rates, and payments. Attack text such as `' OR 1=1 --` and `<script>alert(1)</script>` is rejected or shown as plain text. All database access goes through the Django ORM, with no raw SQL. |

**Known limits** (be honest about these in the Q&A):

- Only the customer address and contact number are encrypted. The email field is stored as plain text.
- Customers saved before encryption was added are encrypted the next time they are edited.
- The backup file contains the already encrypted address and contact number, so keep the backup file and the AES key safe.
- Audit-log protections block normal Django ORM and Django Admin edits and deletions. They do not protect against direct database or raw-SQL access.
- The default database is SQLite for local development. SQLite does not provide row-level `SELECT FOR UPDATE` locking; use a database backend with row-level locking for deployments that may process simultaneous payments.

## Suggested 10-minute group demo

Prepare the demo database and browser before starting the timer. Use the local Admin and Staff demo accounts above and fake customer data only. The times below total 10 minutes.

| Time | Demo step | What to show |
|---|---|---|
| 0:00–1:00 | Login (#1) | Sign in as Admin, then as Staff. In Django Admin (`/admin/`), show that the stored password is a `pbkdf2_sha256$...` hash. |
| 1:00–2:00 | Lockout (#2) | Use a disposable test account: 5 wrong passwords show "Account locked". Do not lock the only Admin account. |
| 2:00–3:00 | RBAC (#3) | As Staff, open Customers (works) and Audit Log (403 page). Then show Admin opening the Audit Log. |
| 3:00–4:00 | Audit log (#4) | Add a customer, then show the user, action, time, and IP address on the Audit Log page. |
| 4:00–5:30 | Intrusion alert (#5) | Show the alert created by the lockout and by the Staff user opening an Admin page, then click "Mark as read" as Admin. |
| 5:30–7:00 | AES encryption (#6) | Show the customer's address and contact number on the Customers page, then the same fields in the database (`billing_customer` in Django Admin or SQLite) as `gAAAAAB...`. |
| 7:00–8:30 | Backup/restore (#7) | Download a backup, delete a customer, restore the file, and show that the customer is back and that both actions are in the audit log. |
| 8:30–9:30 | Input validation (#8) | Try `' OR 1=1 --` in the login and customer search boxes, `<script>` as a customer name, an invalid phone number, and a present reading lower than the previous reading. |
| 9:30–10:00 | Wrap-up | Recap the eight controls and answer questions. |

### Group rehearsal checklist

- [ ] Every member can clone the project and follow the setup instructions on a clean laptop (including the AES key).
- [ ] Confirm dependencies install and `python manage.py migrate` completes.
- [ ] Confirm the `admin` and `staff` accounts can log in with their documented credentials.
- [ ] Prepare a disposable account for lockout testing; keep the Admin account available.
- [ ] Prepare sample customers, readings, bills, payments, and a known-good backup file.
- [ ] Rehearse login and lockout, role restrictions, audit logging, intrusion alerts, encryption, backup/restore, and validation.
- [ ] Time the complete demonstration and keep it within 10 minutes.

## Useful checks

Run these commands after setup or before committing changes:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The GitHub Actions workflow runs Django checks, migration consistency checks, and tests when commits are pushed to `main` or a pull request targets `main`.

## Security and deployment notes

- Never commit `.env`, a real `SECRET_KEY`, or `AES_ENCRYPTION_KEY`. The committed `.env.example` contains placeholders only.
- Losing or changing `AES_ENCRYPTION_KEY` makes the encrypted customer fields unreadable.
- Set `DEBUG=False` in production and configure the real host names through `ALLOWED_HOSTS`.
- Production deployments must use HTTPS and configure `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, and an appropriate HSTS policy.
- Keep `CSRF_TRUSTED_ORIGINS` limited to the exact HTTPS origins used by the deployment.
- Billing backup restore replaces the existing billing records. Only administrators can download or restore backups.
- Demo credentials in this README are intentionally public and must never be used in production.
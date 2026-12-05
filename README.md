# Electricity Billing System

A Django application for managing electricity customers, meter readings, bills, payments, user access, audit logs, and billing-data backups.

## Requirements

- Python 3.13 or newer
- Git
- The packages listed in `requirements.txt`

## Local setup (Windows PowerShell)

1. Create and activate a virtual environment:

   ```powershell
   py -3.13 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install the project dependencies:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. Create your local environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

4. Open `.env` and replace `SECRET_KEY` with a newly generated key. For local development, keep `DEBUG=True`, `SECURE_SSL_REDIRECT=False`, `SESSION_COOKIE_SECURE=False`, and `CSRF_COOKIE_SECURE=False`.

   Generate a secret key with:

   ```powershell
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

5. Apply database migrations:

   ```powershell
   python manage.py migrate
   ```

6. Create an administrator account:

   ```powershell
   python manage.py createsuperuser
   ```

7. Start the local development server:

   ```powershell
   python manage.py runserver
   ```

Open `http://127.0.0.1:8000/` in your browser.

## Useful checks

Run these commands before committing changes:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The `RETON` branch has a GitHub Actions workflow that runs these checks and the test suite when commits are pushed to that branch or a pull request targets it.

## Security and deployment notes

- Never commit `.env` or a real `SECRET_KEY`. The committed `.env.example` contains configuration names and a placeholder only.
- Set `DEBUG=False` in production and provide the real host names through `ALLOWED_HOSTS`.
- Production deployments must use HTTPS and configure `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, and an appropriate HSTS policy.
- Keep `CSRF_TRUSTED_ORIGINS` limited to the exact HTTPS origins used by the deployment.
- The default database is SQLite for local development. SQLite does not provide row-level `SELECT FOR UPDATE` locking; use a database backend with row-level locking for deployments that may process simultaneous payments.
- Billing backup restore replaces the existing billing records. Only administrators can download or restore backups. Restore uploads are limited to 10 MB and 10,000 records.
- Audit-log protections block normal Django ORM and admin edits/deletions. They are not protection against direct database or raw-SQL access.

## Branch safety

Development fixes for this task are applied to `RETON`. The `main` branch is not the target of these changes.

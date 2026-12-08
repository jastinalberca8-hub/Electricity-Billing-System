import re
from django.core.exceptions import ValidationError


def get_password_errors(password):
    errors = []

    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", password):
        errors.append("Password must contain at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        errors.append("Password must contain at least one lowercase letter.")
    if not re.search(r"[0-9]", password):
        errors.append("Password must contain at least one number.")
    if not re.search(r"[^A-Za-z0-9]", password):
        errors.append("Password must contain at least one special character.")

    return errors


class StrongPasswordValidator:
    def validate(self, password, user=None):
        errors = get_password_errors(password)
        if errors:
            raise ValidationError(errors)

    def get_help_text(self):
        return (
            "Use at least 8 characters with uppercase, lowercase, "
            "a number, and a special character (and avoid common passwords)."
        )
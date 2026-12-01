from django.db import migrations


def copy_login_attempts(apps, schema_editor):
    LoginAttempt = apps.get_model("accounts", "LoginAttempt")
    AuditLog = apps.get_model("security", "AuditLog")
    User = apps.get_model("accounts", "User")
    alias = schema_editor.connection.alias

    for attempt in LoginAttempt.objects.using(alias).all().iterator():
        user = User.objects.using(alias).filter(username__iexact=attempt.username).first()
        entry = AuditLog.objects.using(alias).create(
            user_id=user.pk if user else None,
            action="LOGIN_SUCCESS" if attempt.success else "LOGIN_FAILED",
            target=f"username:{attempt.username}",
            ip_address=attempt.ip_address,
        )
        # auto_now_add sets the current time on insert, so restore the original timestamp.
        AuditLog.objects.using(alias).filter(pk=entry.pk).update(timestamp=attempt.timestamp)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_loginattempt_user_failed_login_attempts_and_more"),
        ("security", "0001_initial"),
    ]
    operations = [migrations.RunPython(copy_login_attempts, migrations.RunPython.noop)]

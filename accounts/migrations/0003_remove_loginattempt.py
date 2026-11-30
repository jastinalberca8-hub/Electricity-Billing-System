from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_loginattempt_user_failed_login_attempts_and_more"),
        ("security", "0002_import_login_attempts"),
    ]
    operations = [migrations.DeleteModel(name="LoginAttempt")]

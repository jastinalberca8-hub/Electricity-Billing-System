from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="AuditLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(choices=[
                    ("LOGIN_SUCCESS", "Login success"), ("LOGIN_FAILED", "Login failed"), ("LOGOUT", "Logout"),
                    ("ADD_CUSTOMER", "Add customer"), ("EDIT_CUSTOMER", "Edit customer"),
                    ("DELETE_CUSTOMER", "Delete customer"), ("ADD_BILL", "Add bill"),
                    ("RECORD_PAYMENT", "Record payment"),
                ], max_length=50)),
                ("target", models.CharField(max_length=255)),
                ("timestamp", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("ip_address", models.GenericIPAddressField(blank=True, null=True)),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="audit_logs", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "Audit log entry", "verbose_name_plural": "Audit log entries", "ordering": ["-timestamp", "-pk"]},
        ),
    ]

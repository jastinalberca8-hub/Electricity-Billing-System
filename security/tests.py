import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import serializers
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone

from billing.models import Bill, Customer, MeterReading
from .models import AuditLog
from .views import MAX_BACKUP_SIZE


@override_settings(
    ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"],
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    SECURE_SSL_REDIRECT=False,
)
class AuditLogAndBackupTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            username="billing-admin",
            email="admin@example.com",
            password="StrongPass123!",
        )
        self.customer = Customer.objects.create(
            account_number="B-100",
            full_name="Backup Customer",
            address="Cagayan de Oro",
        )
        self.reading = MeterReading.objects.create(
            customer=self.customer,
            previous_reading=Decimal("10.00"),
            present_reading=Decimal("20.00"),
            reading_date=timezone.localdate(),
            period="2026-12",
            recorded_by=self.admin,
        )
        self.bill = Bill.objects.create(
            reading=self.reading,
            rate_per_kwh=Decimal("12.0000"),
            due_date=timezone.localdate(),
        )
        self.client.force_login(self.admin)

    def test_audit_record_stores_actor(self):
        log = AuditLog.objects.create(
            user=self.admin,
            action="create",
            model_name="Customer",
            object_id=str(self.customer.pk),
        )
        self.assertEqual(log.user, self.admin)

    def test_deleting_user_preserves_audit_event(self):
        user = get_user_model().objects.create_user(
            username="former-user",
            email="former@example.com",
            password="StrongPass123!",
        )
        log = AuditLog.objects.create(user=user, action="login")

        user.delete()
        log.refresh_from_db()

        self.assertIsNone(log.user_id)
        self.assertEqual(log.action, "login")

    def test_audit_log_cannot_be_edited_or_deleted_through_orm(self):
        log = AuditLog.objects.create(user=self.admin, action="create")

        log.description = "Changed"
        with self.assertRaises(PermissionError):
            log.save()

        with self.assertRaises(PermissionError):
            AuditLog.objects.filter(pk=log.pk).update(description="Changed")

        with self.assertRaises(PermissionError):
            AuditLog.objects.filter(pk=log.pk).delete()

        with self.assertRaises(PermissionError):
            log.delete()

    def test_audit_page_is_admin_only(self):
        response = self.client.get("/audit-logs/")
        self.assertEqual(response.status_code, 200)

        staff = get_user_model().objects.create_user(
            username="regular-staff",
            email="staff@example.com",
            password="StrongPass123!",
            role="staff",
        )
        self.client.force_login(staff)
        self.assertEqual(self.client.get("/audit-logs/").status_code, 403)

    def test_backup_download_returns_billing_json(self):
        self.client.force_login(self.admin)
        response = self.client.get("/backup-restore/download/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        payload = json.loads(response.content.decode("utf-8"))
        self.assertTrue(any(row["model"] == "billing.customer" for row in payload))

    def test_valid_backup_restore_replaces_billing_records(self):
        backup = serializers.serialize(
            "json", [self.customer, self.reading, self.bill]
        )
        self.customer.full_name = "Changed Name"
        self.customer.save()

        upload = SimpleUploadedFile(
            "billing-backup.json",
            backup.encode("utf-8"),
            content_type="application/json",
        )
        response = self.client.post(
            "/backup-restore/",
            {"backup_file": upload},
        )

        self.assertRedirects(response, "/backup-restore/")
        self.assertEqual(
            Customer.objects.get(account_number="B-100").full_name,
            "Backup Customer",
        )
        self.assertEqual(Bill.objects.count(), 1)
        self.assertTrue(AuditLog.objects.filter(action="restore").exists())

    def test_invalid_backup_does_not_delete_existing_data(self):
        upload = SimpleUploadedFile(
            "invalid.json",
            b'{"not": "a billing backup"}',
            content_type="application/json",
        )

        response = self.client.post(
            "/backup-restore/",
            {"backup_file": upload},
        )

        self.assertRedirects(response, "/backup-restore/")
        self.assertEqual(Customer.objects.count(), 1)
        self.assertEqual(Bill.objects.count(), 1)

    def test_oversized_backup_is_rejected_without_changing_data(self):
        upload = SimpleUploadedFile(
            "too-large.json",
            b" " * (MAX_BACKUP_SIZE + 1),
            content_type="application/json",
        )

        self.client.post("/backup-restore/", {"backup_file": upload})

        self.assertEqual(Customer.objects.count(), 1)
        self.assertEqual(Bill.objects.count(), 1)

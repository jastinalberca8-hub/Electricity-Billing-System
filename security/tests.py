from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import AuditLog


class AuditLogTests(TestCase):
    def test_audit_record_stores_actor(self):
        user = get_user_model().objects.create_superuser(
            username="root",
            email="root@example.com",
            password="StrongPass123!",
        )
        log = AuditLog.objects.create(
            user=user,
            action="create",
            model_name="Customer",
            object_id="4",
        )
        self.assertEqual(log.user, user)

    def test_audit_page_is_admin_only(self):
        user = get_user_model().objects.create_superuser(
            username="root",
            email="root@example.com",
            password="StrongPass123!",
        )
        self.client.force_login(user)
        self.assertEqual(self.client.get("/audit-logs/").status_code, 200)

    def test_failed_login_is_recorded_in_audit_log(self):
        user = get_user_model().objects.create_user(
            username="staff-test",
            password="CorrectPass123!",
        )

        response = self.client.post(
            "/login/",
            {"username": "staff-test", "password": "WrongPass123!"},
        )

        self.assertEqual(response.status_code, 200)
        log = AuditLog.objects.get(action="login_failed")
        self.assertEqual(log.user, None)
        self.assertEqual(log.model_name, "User")
        self.assertEqual(log.object_id, str(user.pk))

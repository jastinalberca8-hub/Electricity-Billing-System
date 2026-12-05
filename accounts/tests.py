from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from .models import LoginAttempt
from security.models import AuditLog


@override_settings(
    ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"],
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    SECURE_SSL_REDIRECT=False,
)
class AuthenticationFlowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="staff-user",
            email="staff@example.com",
            password="StrongPass123!",
            role="staff",
        )

    def test_successful_login_resets_failed_attempts(self):
        self.user.failed_login_attempts = 3
        self.user.save(update_fields=["failed_login_attempts"])

        response = self.client.post(
            "/login/",
            {"username": "staff-user", "password": "StrongPass123!"},
        )

        self.assertRedirects(response, "/")
        self.user.refresh_from_db()
        self.assertEqual(self.user.failed_login_attempts, 0)
        self.assertTrue(
            LoginAttempt.objects.filter(username="staff-user", success=True).exists()
        )
        self.assertTrue(AuditLog.objects.filter(action="login").exists())

    def test_invalid_login_records_attempt_without_revealing_account_details(self):
        response = self.client.post(
            "/login/",
            {"username": "staff-user", "password": "wrong-password"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username or password.")
        self.assertTrue(
            LoginAttempt.objects.filter(username="staff-user", success=False).exists()
        )
        self.assertTrue(AuditLog.objects.filter(action="login_failed").exists())

    def test_account_is_locked_after_five_failed_attempts(self):
        for _ in range(5):
            response = self.client.post(
                "/login/",
                {"username": "staff-user", "password": "wrong-password"},
            )

        self.user.refresh_from_db()
        self.assertEqual(self.user.failed_login_attempts, 5)
        self.assertIsNotNone(self.user.locked_until)
        self.assertContains(response, "Account locked")

    def test_expired_lockout_is_cleared(self):
        self.user.failed_login_attempts = 5
        self.user.locked_until = timezone.now() - timedelta(minutes=1)
        self.user.save(update_fields=["failed_login_attempts", "locked_until"])

        self.assertFalse(self.user.is_currently_locked())
        self.user.refresh_from_db()
        self.assertEqual(self.user.failed_login_attempts, 0)
        self.assertIsNone(self.user.locked_until)

    def test_staff_can_access_billing_but_not_user_management(self):
        self.client.force_login(self.user)

        self.assertEqual(self.client.get("/customers/").status_code, 200)
        self.assertEqual(self.client.get("/users/").status_code, 403)

    def test_logout_requires_post(self):
        self.client.force_login(self.user)

        self.assertEqual(self.client.get("/logout/").status_code, 405)

        response = self.client.post("/logout/")
        self.assertRedirects(response, "/login/")
        self.assertTrue(AuditLog.objects.filter(action="logout").exists())

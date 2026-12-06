from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .forms import LoginForm
from .models import LoginAttempt


class LoginValidationTests(TestCase):
    def setUp(self):
        get_user_model().objects.create_user(
            username="valid-user",
            email="valid@example.com",
            password="SecurePass123!",
        )

    def test_login_form_requires_credentials_and_limits_lengths(self):
        empty_form = LoginForm(data={"username": "", "password": ""})
        self.assertFalse(empty_form.is_valid())
        self.assertIn("username", empty_form.errors)
        self.assertIn("password", empty_form.errors)

        oversized_form = LoginForm(data={
            "username": "u" * 151,
            "password": "p" * 129,
        })
        self.assertFalse(oversized_form.is_valid())
        self.assertIn("username", oversized_form.errors)
        self.assertIn("password", oversized_form.errors)

    def test_sql_injection_style_username_does_not_authenticate(self):
        response = self.client.post(reverse("login"), {
            "username": "' OR 1=1 --",
            "password": "SecurePass123!",
        })

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertFalse(LoginAttempt.objects.filter(success=True).exists())
        self.assertContains(response, "Invalid username or password.")

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone

from security.models import AuditLog

from .forms import CustomerForm
from .models import Bill, Customer, MeterReading, Payment


class CustomerFormValidationTests(TestCase):
    def customer_form(self, full_name):
        return CustomerForm(
            data={
                "account_number": "A-200",
                "full_name": full_name,
                "address": "Cagayan de Oro",
                "contact_number": "",
                "email": "",
                "is_active": "on",
            }
        )

    def test_full_name_is_limited_to_100_characters(self):
        valid_form = self.customer_form("A" * 100)
        invalid_form = self.customer_form("A" * 101)

        self.assertTrue(valid_form.is_valid(), valid_form.errors)
        self.assertFalse(invalid_form.is_valid())
        self.assertIn("full_name", invalid_form.errors)

    def test_full_name_allows_punctuation_but_rejects_symbols(self):
        valid_form = self.customer_form("O'Neil-Smith Jr.")
        invalid_form = self.customer_form("Jane @#$% Doe")

        self.assertTrue(valid_form.is_valid(), valid_form.errors)
        self.assertFalse(invalid_form.is_valid())
        self.assertIn("full_name", invalid_form.errors)


class BillingWorkflowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="billing-staff",
            email="billing@example.com",
            password="StrongPass123!",
            role="staff",
        )
        self.customer = Customer.objects.create(
            account_number="A-100",
            full_name="Test Customer",
            address="Cagayan de Oro",
        )
        self.reading = MeterReading.objects.create(
            customer=self.customer,
            previous_reading=Decimal("100.00"),
            present_reading=Decimal("150.00"),
            reading_date=timezone.localdate(),
            period="2026-12",
            recorded_by=self.user,
        )

    def create_bill(self, rate="10.0000"):
        return Bill.objects.create(
            reading=self.reading,
            rate_per_kwh=Decimal(rate),
            due_date=timezone.localdate(),
        )

    def test_bill_amount_is_calculated_from_consumption(self):
        bill = self.create_bill("12.5000")
        self.assertEqual(bill.amount, Decimal("625.00"))

    def test_bill_amount_uses_currency_rounding(self):
        reading = MeterReading.objects.create(
            customer=self.customer,
            previous_reading=Decimal("200.00"),
            present_reading=Decimal("201.00"),
            reading_date=timezone.localdate(),
            period="2027-01",
            recorded_by=self.user,
        )
        bill = Bill.objects.create(
            reading=reading,
            rate_per_kwh=Decimal("1.0050"),
            due_date=timezone.localdate(),
        )
        self.assertEqual(bill.amount, Decimal("1.01"))

    def test_payment_updates_bill_status_and_balance(self):
        bill = self.create_bill()
        Payment.objects.create(
            bill=bill,
            amount=Decimal("200.00"),
            reference_number="PAY-001",
            received_by=self.user,
        )

        bill.refresh_from_db()
        self.assertEqual(bill.status, "partial")
        self.assertEqual(bill.balance, Decimal("300.00"))

        Payment.objects.create(
            bill=bill,
            amount=Decimal("300.00"),
            reference_number="PAY-002",
            received_by=self.user,
        )

        bill.refresh_from_db()
        self.assertEqual(bill.status, "paid")
        self.assertEqual(bill.balance, Decimal("0.00"))

    def test_payment_cannot_exceed_outstanding_balance(self):
        bill = self.create_bill()
        payment = Payment(
            bill=bill,
            amount=Decimal("500.01"),
            reference_number="PAY-OVER",
            received_by=self.user,
        )

        with self.assertRaises(ValidationError):
            payment.full_clean()

    def test_editing_payment_validates_balance_without_counting_it_twice(self):
        bill = self.create_bill()
        payment = Payment.objects.create(
            bill=bill,
            amount=Decimal("100.00"),
            reference_number="PAY-EDIT",
            received_by=self.user,
        )

        payment.amount = Decimal("200.00")
        payment.save()

        bill.refresh_from_db()
        self.assertEqual(bill.paid_amount, Decimal("200.00"))
        self.assertEqual(bill.balance, Decimal("300.00"))

    def test_meter_reading_cannot_decrease(self):
        reading = MeterReading(
            customer=self.customer,
            previous_reading=Decimal("20.00"),
            present_reading=Decimal("10.00"),
            period="2027-01",
            recorded_by=self.user,
        )
        with self.assertRaises(ValidationError):
            reading.full_clean()

    def test_billing_period_must_be_valid_year_and_month(self):
        reading = MeterReading(
            customer=self.customer,
            previous_reading=Decimal("10.00"),
            present_reading=Decimal("20.00"),
            period="2026-13",
            recorded_by=self.user,
        )
        with self.assertRaises(ValidationError):
            reading.full_clean()

    def test_customer_with_readings_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            self.customer.delete()



class AuditEventIntegrationTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user(
            username="audit-staff",
            email="audit-staff@example.com",
            password="StrongPass123!",
            role="staff",
        )
        self.admin = get_user_model().objects.create_superuser(
            username="audit-admin",
            email="audit-admin@example.com",
            password="StrongPass123!",
        )

    def test_three_customer_actions_show_actor_and_timestamp_in_audit_page(self):
        self.client.force_login(self.staff)
        started_at = timezone.now()

        create_response = self.client.post(
            "/customers/",
            {
                "account_number": "AUD-001",
                "full_name": "Audit Customer",
                "address": "Cagayan de Oro",
                "contact_number": "09170000000",
                "email": "audit-customer@example.com",
                "is_active": "on",
            },
        )
        self.assertEqual(create_response.status_code, 302)
        customer = Customer.objects.get(account_number="AUD-001")

        edit_response = self.client.post(
            f"/customers/{customer.pk}/edit/",
            {
                "account_number": "AUD-001",
                "full_name": "Updated Audit Customer",
                "address": "Cagayan de Oro",
                "contact_number": "09170000000",
                "email": "audit-customer@example.com",
                "is_active": "on",
            },
        )
        self.assertEqual(edit_response.status_code, 302)

        delete_response = self.client.post(
            f"/customers/{customer.pk}/delete/"
        )
        self.assertEqual(delete_response.status_code, 302)
        finished_at = timezone.now()

        logs = list(
            AuditLog.objects.filter(
                model_name="Customer",
                object_id=str(customer.pk),
            ).order_by("created_at", "pk")
        )
        self.assertEqual(
            [entry.action for entry in logs],
            ["create", "update", "delete"],
        )

        for entry in logs:
            self.assertEqual(entry.user_id, self.staff.pk)
            self.assertGreaterEqual(entry.created_at, started_at)
            self.assertLessEqual(entry.created_at, finished_at)
            self.assertEqual(entry.ip_address, "127.0.0.1")

        self.client.force_login(self.admin)
        audit_page = self.client.get("/audit-logs/")
        self.assertEqual(audit_page.status_code, 200)
        visible_log_ids = {entry.pk for entry in audit_page.context["logs"]}
        self.assertTrue(all(entry.pk in visible_log_ids for entry in logs))


class FormPlaceholderTests(TestCase):
    def test_forms_show_placeholders_for_date_and_period_boxes(self):
        from .forms import BillForm, MeterReadingForm, PaymentForm

        reading = MeterReadingForm()
        self.assertIn("YYYY-MM", reading.fields["period"].widget.attrs["placeholder"])
        self.assertIn("YYYY-MM-DD", reading.fields["reading_date"].widget.attrs["placeholder"])
        self.assertIn("YYYY-MM-DD", BillForm().fields["due_date"].widget.attrs["placeholder"])
        self.assertIn("YYYY-MM-DD", PaymentForm().fields["payment_date"].widget.attrs["placeholder"])
        self.assertIn("09", CustomerForm().fields["contact_number"].widget.attrs["placeholder"])

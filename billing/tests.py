from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone

from .models import Bill, Customer, MeterReading, Payment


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

from datetime import date
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from .models import Customer,MeterReading,Bill,Payment
class BillingWorkflowTests(TestCase):
 def setUp(self):
  self.user=get_user_model().objects.create_user(username="staff",email="staff@example.com",password="StrongPass123!",role="staff")
  self.customer=Customer.objects.create(account_number="A-1",full_name="Test",address="CDO")
  self.reading=MeterReading.objects.create(customer=self.customer,previous_reading=100,present_reading=150,reading_date=date.today(),period="2026-12",recorded_by=self.user)
 def test_bill_calculation(self):
  bill=Bill.objects.create(reading=self.reading,rate_per_kwh=Decimal("12.5"),due_date=date.today())
  self.assertEqual(bill.amount,Decimal("625.00"))
 def test_payment_status(self):
  bill=Bill.objects.create(reading=self.reading,rate_per_kwh=10,due_date=date.today())
  Payment.objects.create(bill=bill,amount=200,reference_number="P-1",received_by=self.user)
  bill.refresh_from_db(); self.assertEqual(bill.status,"partial")
  Payment.objects.create(bill=bill,amount=300,reference_number="P-2",received_by=self.user)
  bill.refresh_from_db(); self.assertEqual(bill.status,"paid")
 def test_reading_validation(self):
  x=MeterReading(customer=self.customer,previous_reading=20,present_reading=10,period="2027-01",recorded_by=self.user)
  with self.assertRaises(ValidationError): x.full_clean()

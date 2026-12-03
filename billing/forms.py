from django import forms
from .models import Customer,MeterReading,Bill,Payment
class CustomerForm(forms.ModelForm):
    class Meta: model=Customer; fields=["account_number","full_name","address","contact_number","email","is_active"]
class MeterReadingForm(forms.ModelForm):
    class Meta: model=MeterReading; fields=["customer","previous_reading","present_reading","reading_date","period"]
class BillForm(forms.ModelForm):
    class Meta: model=Bill; fields=["reading","rate_per_kwh","due_date"]
class PaymentForm(forms.ModelForm):
    class Meta: model=Payment; fields=["bill","amount","reference_number","payment_date","notes"]

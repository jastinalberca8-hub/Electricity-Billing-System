import re
from decimal import Decimal

from django import forms
from django.core.validators import MinValueValidator
from .models import Customer, MeterReading, Bill, Payment

PHONE_REGEX = re.compile(r"^(?:\+63|0)9[0-9]{9}$")


def add_placeholders(form, placeholders):
    """Show a grey example inside each input box so users know what to type."""
    for name, text in placeholders.items():
        field = form.fields.get(name)
        if field is not None:
            field.widget.attrs["placeholder"] = text


class CustomerSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        max_length=100,
        strip=True,
        widget=forms.TextInput(
            attrs={"maxlength": 100, "placeholder": "Search account number"}
        ),
    )


class CustomerForm(forms.ModelForm):
    full_name = forms.CharField(max_length=100)

    class Meta:
        model = Customer
        fields = ["account_number", "full_name", "address", "contact_number", "email", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_placeholders(self, {
            "account_number": "e.g. ACC-001",
            "full_name": "e.g. Juan D. Cruz",
            "address": "House no., street, barangay, city",
            "contact_number": "e.g. 09171234567",
            "email": "Optional",
        })
        if self.instance and self.instance.pk:
            self.initial["address"] = self.instance.decrypted_address
            self.initial["contact_number"] = self.instance.decrypted_contact_number
        else:
            # New customers are always active (model default), so hide the checkbox.
            # It is still shown on the edit page so an account can be deactivated later.
            del self.fields["is_active"]

    def clean_account_number(self):
        value = self.cleaned_data["account_number"].strip()
        if not value:
            raise forms.ValidationError("Account number is required.")
        return value

    def clean_full_name(self):
        value = self.cleaned_data["full_name"].strip()
        if not value:
            raise forms.ValidationError("Full name is required.")
        if not all(character.isalpha() or character in " .-'" for character in value):
            raise forms.ValidationError(
                "Full name may contain only letters, spaces, periods, hyphens, and apostrophes."
            )
        return value

    def clean_contact_number(self):
        phone = self.cleaned_data["contact_number"].strip()
        if phone and not PHONE_REGEX.match(phone):
            raise forms.ValidationError("Enter a valid mobile number (e.g., 09171234567 or +639171234567).")
        return phone


class MeterReadingForm(forms.ModelForm):
    present_reading = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0, message="Present reading must be 0 or greater.")],
    )

    class Meta:
        model = MeterReading
        fields = ["customer", "present_reading", "reading_date", "period"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_placeholders(self, {
            "present_reading": "e.g. 250.00",
            "reading_date": "YYYY-MM-DD",
            "period": "YYYY-MM, e.g. 2026-12",
        })

    def clean(self):
        cleaned = super().clean()
        customer = cleaned.get("customer")
        period = cleaned.get("period")
        curr = cleaned.get("present_reading")

        if customer is None:
            return cleaned

        last = (
            MeterReading.objects.filter(customer=customer)
            .order_by("-period", "-reading_date", "-id")
            .first()
        )

        # Previous reading is automatic: the customer's last present reading,
        # or 0 if this is their first reading.
        prev = last.present_reading if last else Decimal("0.00")
        self.instance.previous_reading = prev

        if last is not None and period and period <= last.period:
            self.add_error(
                "period",
                f"Period must be after the last recorded period ({last.period}).",
            )
        if curr is not None and curr < prev:
            self.add_error(
                "present_reading",
                f"Present reading cannot be less than the previous reading ({prev}).",
            )
        return cleaned


class BillForm(forms.ModelForm):
    class Meta:
        model = Bill
        fields = ["reading", "rate_per_kwh", "due_date"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_placeholders(self, {
            "rate_per_kwh": "e.g. 11.5000",
            "due_date": "YYYY-MM-DD",
        })

    def clean_rate_per_kwh(self):
        rate = self.cleaned_data.get("rate_per_kwh")
        if rate is not None and rate <= 0:
            raise forms.ValidationError("Rate per kWh must be greater than 0.")
        return rate


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ["bill", "amount", "reference_number", "payment_date", "notes"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_placeholders(self, {
            "amount": "e.g. 500.00",
            "reference_number": "e.g. GCASH-123456",
            "payment_date": "YYYY-MM-DD",
            "notes": "Optional note",
        })

    def clean_amount(self):
        amount = self.cleaned_data.get("amount")
        if amount is not None and amount <= 0:
            raise forms.ValidationError("Payment amount must be greater than 0.")
        return amount

    def clean_reference_number(self):
        ref = self.cleaned_data["reference_number"].strip()
        if not ref:
            raise forms.ValidationError("Reference number is required.")
        return ref
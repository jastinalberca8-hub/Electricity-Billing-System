from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone

# Billing period must look like 2026-12 (year-month)
period_validator = RegexValidator(r"^\d{4}-(0[1-9]|1[0-2])$", "Use the format YYYY-MM, e.g. 2026-12.")


class Customer(models.Model):
    account_number = models.CharField(max_length=30, unique=True)
    full_name = models.CharField(max_length=150)
    address = models.TextField()
    contact_number = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.account_number} - {self.full_name}"


class MeterReading(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="readings")
    previous_reading = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    present_reading = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    reading_date = models.DateField(default=timezone.localdate)
    period = models.CharField(max_length=7, validators=[period_validator])
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta:
        ordering = ["-reading_date"]
        constraints = [
            models.UniqueConstraint(fields=["customer", "period"], name="unique_customer_reading_period")
        ]

    def __str__(self):
        return f"{self.customer.account_number} | {self.period} | {self.consumption} kWh"

    @property
    def consumption(self):
        return Decimal(str(self.present_reading)) - Decimal(str(self.previous_reading))

    def clean(self):
        if self.present_reading is not None and self.previous_reading is not None:
            if self.present_reading < self.previous_reading:
                raise ValidationError({"present_reading": "Present reading cannot be lower than previous reading."})


class Bill(models.Model):
    STATUS_CHOICES = [("unpaid", "Unpaid"), ("partial", "Partially paid"), ("paid", "Paid")]

    reading = models.OneToOneField(MeterReading, on_delete=models.PROTECT, related_name="bill")
    rate_per_kwh = models.DecimalField(max_digits=10, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))])
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due_date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="unpaid")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Bill #{self.pk} | {self.reading.customer.account_number} | {self.reading.period} | PHP {self.amount}"

    def save(self, *args, **kwargs):
        # Amount = consumption (kWh) x rate per kWh, rounded to 2 decimals
        consumption = Decimal(str(self.reading.consumption))
        rate = Decimal(str(self.rate_per_kwh))
        self.amount = (consumption * rate).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)

    @property
    def paid_amount(self):
        return sum((p.amount for p in self.payments.all()), Decimal("0.00"))

    @property
    def balance(self):
        return max(self.amount - self.paid_amount, Decimal("0.00"))

    def refresh_status(self):
        paid = self.paid_amount
        self.status = "paid" if paid >= self.amount else ("partial" if paid else "unpaid")
        self.save(update_fields=["status", "amount"])


class Payment(models.Model):
    bill = models.ForeignKey(Bill, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    reference_number = models.CharField(max_length=60, unique=True)
    payment_date = models.DateField(default=timezone.localdate)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    notes = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.reference_number} | PHP {self.amount}"

    def clean(self):
        if self.bill_id and self.amount is not None and self.amount > self.bill.balance:
            raise ValidationError({"amount": "Payment exceeds the outstanding balance."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        self.bill.refresh_status()

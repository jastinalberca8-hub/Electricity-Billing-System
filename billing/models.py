from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone
from security.aes_crypto import AESEncryptionError, decrypt_aes, encrypt_aes

period_validator = RegexValidator(
    regex=r"^\d{4}-(0[1-9]|1[0-2])$",
    message="Use the format YYYY-MM, e.g. 2026-12.",
)


def _encrypt_if_needed(value: str) -> str:
    if not value:
        return value
    try:
        decrypt_aes(value)
        return value
    except AESEncryptionError:
        return encrypt_aes(value)


class Customer(models.Model):
    account_number = models.CharField(max_length=30, unique=True)
    full_name = models.CharField(max_length=150)
    address = models.TextField()
    contact_number = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def decrypted_address(self) -> str:
        if not self.address:
            return ""
        try:
            return decrypt_aes(self.address)
        except AESEncryptionError:
            return self.address

    @property
    def decrypted_contact_number(self) -> str:
        if not self.contact_number:
            return ""
        try:
            return decrypt_aes(self.contact_number)
        except AESEncryptionError:
            return self.contact_number

    def save(self, *args, **kwargs):
        self.address = _encrypt_if_needed(self.address)
        self.contact_number = _encrypt_if_needed(self.contact_number)
        super().save(*args, **kwargs)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.account_number} - {self.full_name}"


class MeterReading(models.Model):   
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name="readings"
    )
    previous_reading = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    present_reading = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    reading_date = models.DateField(default=timezone.localdate)
    period = models.CharField(max_length=7, validators=[period_validator])
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT
    )

    class Meta:
        ordering = ["-reading_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["customer", "period"],
                name="unique_customer_reading_period",
            )
        ]

    def __str__(self):
        return f"{self.customer.account_number} | {self.period} | {self.consumption} kWh"

    @property
    def consumption(self):
        return Decimal(str(self.present_reading)) - Decimal(str(self.previous_reading))

    def clean(self):
        super().clean()
        if (
            self.present_reading is not None
            and self.previous_reading is not None
            and self.present_reading < self.previous_reading
        ):
            raise ValidationError(
                {
                    "present_reading": (
                        "Present reading cannot be lower than previous reading."
                    )
                }
            )


class Bill(models.Model):
    STATUS_CHOICES = [
        ("unpaid", "Unpaid"),
        ("partial", "Partially paid"),
        ("paid", "Paid"),
    ]

    reading = models.OneToOneField(
        MeterReading, on_delete=models.PROTECT, related_name="bill"
    )
    rate_per_kwh = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        validators=[MinValueValidator(Decimal("0.0001"))],
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due_date = models.DateField()
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default="unpaid"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"Bill #{self.pk} | {self.reading.customer.account_number} | "
            f"{self.reading.period} | PHP {self.amount}"
        )

    def save(self, *args, **kwargs):
        consumption = self.reading.consumption
        if consumption < 0:
            raise ValidationError(
                "A bill cannot be generated from a negative meter consumption."
            )

        self.amount = (consumption * self.rate_per_kwh).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def paid_amount(self):
        return sum(
            (payment.amount for payment in self.payments.all()),
            Decimal("0.00"),
        )

    @property
    def balance(self):
        return max(self.amount - self.paid_amount, Decimal("0.00"))

    def refresh_status(self):
        paid = self.paid_amount
        self.status = (
            "paid" if paid >= self.amount else ("partial" if paid else "unpaid")
        )
        self.save(update_fields=["status", "amount"])


class Payment(models.Model):
    bill = models.ForeignKey(
        Bill, on_delete=models.PROTECT, related_name="payments"
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    reference_number = models.CharField(max_length=60, unique=True)
    payment_date = models.DateField(default=timezone.localdate)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT
    )
    notes = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.reference_number} | PHP {self.amount}"

    def clean(self):
        super().clean()
        if not self.bill_id or self.amount is None:
            return

        available_balance = self.bill.balance
        if self.pk:
            previous_payment = (
                Payment.objects.filter(pk=self.pk)
                .values("bill_id", "amount")
                .first()
            )
            if (
                previous_payment
                and previous_payment["bill_id"] == self.bill_id
            ):
                available_balance += previous_payment["amount"]

        if self.amount > available_balance:
            raise ValidationError(
                {"amount": "Payment exceeds the outstanding balance."}
            )

    def save(self, *args, **kwargs):
        previous_bill_id = None
        if self.pk:
            previous_bill_id = (
                Payment.objects.filter(pk=self.pk)
                .values_list("bill_id", flat=True)
                .first()
            )

        self.full_clean()
        super().save(*args, **kwargs)
        self.bill.refresh_status()

        if previous_bill_id and previous_bill_id != self.bill_id:
            old_bill = Bill.objects.filter(pk=previous_bill_id).first()
            if old_bill:
                old_bill.refresh_status()

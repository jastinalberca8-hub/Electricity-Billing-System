from django.contrib import admin
from .models import Customer, MeterReading, Bill, Payment

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("account_number", "full_name", "contact_number", "is_active")
    search_fields = ("account_number", "full_name", "email")
    list_filter = ("is_active",)

@admin.register(MeterReading)
class MeterReadingAdmin(admin.ModelAdmin):
    list_display = ("customer", "period", "previous_reading", "present_reading", "reading_date")
    list_filter = ("period",)

@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ("reading", "amount", "rate_per_kwh", "due_date", "status")
    list_filter = ("status",)

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("reference_number", "bill", "amount", "payment_date", "received_by")

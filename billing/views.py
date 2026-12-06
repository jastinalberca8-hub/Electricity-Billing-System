from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.decorators import role_required
from security.services import record_audit
from .forms import CustomerForm, CustomerSearchForm, MeterReadingForm, BillForm, PaymentForm
from .models import Customer, MeterReading, Bill, Payment


@login_required
@role_required(allowed_roles=["staff", "admin"])
def customers_view(request):
    form = CustomerForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        customer = form.save()
        record_audit(request, "create", "Customer", customer.pk, customer.account_number)
        messages.success(request, "Customer saved.")
        return redirect("customers")
    return render(request, "billing/customers.html", {
        "form": form,
        "search_form": CustomerSearchForm(),
        "search_query": "",
        "customers": Customer.objects.all(),
    })


@login_required
@role_required(allowed_roles=["staff", "admin"])
def customer_edit_view(request, customer_id):
    customer = get_object_or_404(Customer, pk=customer_id)
    form = CustomerForm(request.POST if request.method == "POST" else None, instance=customer)
    if request.method == "POST" and form.is_valid():
        updated = form.save()
        record_audit(request, "update", "Customer", updated.pk, updated.account_number)
        messages.success(request, "Customer updated.")
        return redirect("customers")
    return render(request, "billing/customer_edit.html", {"form": form, "customer": customer})


@login_required
@role_required(allowed_roles=["staff", "admin"])
@require_POST
def customer_delete_view(request, customer_id):
    customer = get_object_or_404(Customer, pk=customer_id)
    account_number = customer.account_number
    try:
        customer.delete()
    except Exception:
        messages.error(request, "Customer cannot be deleted because related meter readings or bills exist.")
    else:
        record_audit(request, "delete", "Customer", customer_id, account_number)
        messages.success(request, "Customer deleted.")
    return redirect("customers")


@login_required
@role_required(allowed_roles=["staff", "admin"])
def readings_view(request):
    form = MeterReadingForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        reading = form.save(commit=False)
        reading.recorded_by = request.user
        reading.full_clean()
        reading.save()
        record_audit(request, "create", "MeterReading", reading.pk, reading.period)
        messages.success(request, "Reading saved.")
        return redirect("readings")
    return render(request, "billing/readings.html", {"form": form, "readings": MeterReading.objects.select_related("customer")})


@login_required
@role_required(allowed_roles=["staff", "admin"])
def bills_view(request):
    form = BillForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        bill = form.save()
        record_audit(request, "create", "Bill", bill.pk, "Bill generated")
        messages.success(request, "Bill generated.")
        return redirect("bills")
    return render(request, "billing/bills.html", {"form": form, "bills": Bill.objects.select_related("reading__customer").prefetch_related("payments")})


@login_required
@role_required(allowed_roles=["staff", "admin"])
def payments_view(request):
    form = PaymentForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        payment = form.save(commit=False)
        payment.received_by = request.user
        try:
            with transaction.atomic():
                payment.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            record_audit(request, "create", "Payment", payment.pk, payment.reference_number)
            messages.success(request, "Payment saved.")
            return redirect("payments")
    return render(request, "billing/payments.html", {"form": form, "payments": Payment.objects.select_related("bill__reading__customer")})


@login_required
@role_required(allowed_roles=["staff", "admin"])
def search_customers_view(request):
    search_form = CustomerSearchForm(request.GET)
    query = ""
    customers = Customer.objects.none()
    if search_form.is_valid():
        query = search_form.cleaned_data["q"]
        if query:
            customers = Customer.objects.filter(
                Q(account_number__icontains=query)
            ).order_by("id")
    return render(request, "billing/customers.html", {
        "form": CustomerForm(),
        "search_form": search_form,
        "customers": customers,
        "search_query": query,
    })
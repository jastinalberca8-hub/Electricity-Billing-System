from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from security.services import record_audit

from .forms import (
    BillForm,
    CustomerForm,
    CustomerSearchForm,
    MeterReadingForm,
    PaymentForm,
)
from .models import Bill, Customer, MeterReading, Payment


@login_required
@role_required(allowed_roles=["staff", "admin"])
def customers_view(request):
    form = CustomerForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        customer = form.save()
        record_audit(
            request, "create", "Customer", customer.pk, customer.account_number
        )
        messages.success(request, "Customer saved.")
        return redirect("customers")
    return render(
        request,
        "billing/customers.html",
        {
            "form": form,
            "search_form": CustomerSearchForm(),
            "search_query": "",
            "customers": Customer.objects.all(),
        },
    )


@login_required
@role_required(allowed_roles=["staff", "admin"])
def customer_edit_view(request, customer_id):
    customer = get_object_or_404(Customer, pk=customer_id)
    form = CustomerForm(request.POST or None, instance=customer)

    if request.method == "POST" and form.is_valid():
        updated = form.save()
        record_audit(
            request, "update", "Customer", updated.pk, updated.account_number
        )
        messages.success(request, "Customer updated.")
        return redirect("customers")

    return render(
        request,
        "billing/customer_edit.html",
        {"form": form, "customer": customer},
    )


@login_required
@role_required(allowed_roles=["staff", "admin"])
@require_POST
def customer_delete_view(request, customer_id):
    customer = get_object_or_404(Customer, pk=customer_id)
    account_number = customer.account_number

    try:
        customer.delete()
    except ProtectedError:
        messages.error(
            request,
            "This customer cannot be deleted because meter readings or bills "
            "are linked to the account.",
        )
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

    readings = MeterReading.objects.select_related("customer", "recorded_by")
    return render(
        request,
        "billing/readings.html",
        {"form": form, "readings": readings},
    )


@login_required
@role_required(allowed_roles=["staff", "admin"])
def bills_view(request):
    form = BillForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        bill = form.save()
        record_audit(request, "create", "Bill", bill.pk, "Bill generated")
        messages.success(request, "Bill generated.")
        return redirect("bills")

    bills = (
        Bill.objects.select_related("reading__customer")
        .prefetch_related("payments")
    )
    return render(request, "billing/bills.html", {"form": form, "bills": bills})


@login_required
@role_required(allowed_roles=["staff", "admin"])
def payments_view(request):
    form = PaymentForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        payment = form.save(commit=False)
        payment.received_by = request.user

        try:
            with transaction.atomic():
                # This row lock prevents two simultaneous payments from using
                # the same balance on databases that support SELECT FOR UPDATE.
                locked_bill = Bill.objects.select_for_update().get(
                    pk=payment.bill_id
                )
                payment.bill = locked_bill
                payment.full_clean()
                payment.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        except IntegrityError:
            form.add_error(
                "reference_number",
                "This payment reference number has already been used.",
            )
        except DatabaseError:
            form.add_error(
                None,
                "The payment could not be saved because of a database error. "
                "Please try again.",
            )
        else:
            record_audit(
                request,
                "create",
                "Payment",
                payment.pk,
                payment.reference_number,
            )
            messages.success(request, "Payment saved.")
            return redirect("payments")
    payments = Payment.objects.select_related(
        "bill__reading__customer", "received_by"
    )
    return render(
        request,
        "billing/payments.html",
        {"form": form, "payments": payments},
    )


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
                | Q(full_name__icontains=query)
            ).order_by("id")
        else:
            customers = Customer.objects.all()
    return render(
        request,
        "billing/customers.html",
        {
            "form": CustomerForm(),
            "search_form": search_form,
            "customers": customers,
            "search_query": query,
        },
    )

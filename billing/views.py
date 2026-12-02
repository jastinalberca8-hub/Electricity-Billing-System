from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render,redirect
from accounts.decorators import role_required
from security.services import record_audit
from .forms import CustomerForm,MeterReadingForm,BillForm,PaymentForm
from .models import Customer,MeterReading,Bill,Payment

@login_required
@role_required(allowed_roles=["staff","admin"])
def customers_view(request):
    form=CustomerForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        x=form.save(); record_audit(request,"create","Customer",x.pk,x.account_number); messages.success(request,"Customer saved."); return redirect("customers")
    return render(request,"billing/customers.html",{"form":form,"customers":Customer.objects.all()})

@login_required
@role_required(allowed_roles=["staff","admin"])
def readings_view(request):
    form=MeterReadingForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        x=form.save(commit=False); x.recorded_by=request.user; x.full_clean(); x.save(); record_audit(request,"create","MeterReading",x.pk,x.period); messages.success(request,"Reading saved."); return redirect("readings")
    return render(request,"billing/readings.html",{"form":form,"readings":MeterReading.objects.select_related("customer")})

@login_required
@role_required(allowed_roles=["staff","admin"])
def bills_view(request):
    form=BillForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        x=form.save(); record_audit(request,"create","Bill",x.pk,"Bill generated"); messages.success(request,"Bill generated."); return redirect("bills")
    return render(request,"billing/bills.html",{"form":form,"bills":Bill.objects.select_related("reading__customer").prefetch_related("payments")})

@login_required
@role_required(allowed_roles=["staff","admin"])
def payments_view(request):
    form=PaymentForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        x=form.save(commit=False); x.received_by=request.user
        try:
            with transaction.atomic(): x.save()
        except Exception as e: form.add_error(None,str(e))
        else:
            record_audit(request,"create","Payment",x.pk,x.reference_number); messages.success(request,"Payment saved."); return redirect("payments")
    return render(request,"billing/payments.html",{"form":form,"payments":Payment.objects.select_related("bill__reading__customer")})

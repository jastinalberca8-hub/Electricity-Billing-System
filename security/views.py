import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import serializers
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import render,redirect
from accounts.decorators import role_required
from billing.models import Customer,MeterReading,Bill,Payment
from .models import AuditLog
from .services import record_audit
from .models import SecurityAlert

@login_required
@role_required(allowed_roles=["admin"])
def audit_log_view(request):
    return render(request,"security/audit_log.html",{"logs":AuditLog.objects.select_related("user")[:500]})

@login_required
@role_required(allowed_roles=["admin"])
def backup_restore_view(request):
    if request.method=="POST":
        try:
            upload=request.FILES.get("backup_file")
            if not upload: raise ValueError("Select a backup JSON file.")
            data=json.loads(upload.read().decode("utf-8"))
            allowed={"billing.customer","billing.meterreading","billing.bill","billing.payment"}
            if not isinstance(data,list) or any(not isinstance(x,dict) or x.get("model") not in allowed for x in data): raise ValueError("Unsupported backup format.")
            with transaction.atomic():
                Payment.objects.all().delete(); Bill.objects.all().delete(); MeterReading.objects.all().delete(); Customer.objects.all().delete()
                for obj in serializers.deserialize("json",json.dumps(data)): obj.save()
            record_audit(request,"restore","Database","","Billing data restored")
            messages.success(request,"Billing data restored.")
        except Exception as e: messages.error(request,f"Restore failed: {e}")
        return redirect("backup-restore")
    return render(request,"security/backup_restore.html")

@login_required
@role_required(allowed_roles=["admin"])
def backup_download_view(request):
    objects=[*Customer.objects.all(),*MeterReading.objects.all(),*Bill.objects.all(),*Payment.objects.all()]
    response=HttpResponse(serializers.serialize("json",objects),content_type="application/json")
    response["Content-Disposition"]='attachment; filename="billing-backup.json"'
    record_audit(request,"backup","Database","","Billing backup downloaded")
    return response

#5 ADDED THE SECURITY ALERT FOR ADMIN TO SEE IN LOG (5 Failed Logins on Account, Multiple Failed Logins from IP, Repeated Access Denied (Admin Page))
@login_required
@role_required(allowed_roles=["admin"])
def audit_log_view(request):
    logs = AuditLog.objects.select_related("user")[:500]
    alerts = SecurityAlert.objects.filter(seen=False).order_by("-created_at")
    return render(request, "security/audit_log.html", {"logs": logs, "alerts": alerts})
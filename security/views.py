import json
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import serializers
from django.core.serializers.base import DeserializationError
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from accounts.decorators import role_required
from billing.models import Bill, Customer, MeterReading, Payment

from .models import AuditLog, SecurityAlert
from .services import record_audit


logger = logging.getLogger(__name__)

MAX_BACKUP_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_BACKUP_RECORDS = 10000

ALLOWED_BACKUP_MODELS = {
    "billing.customer",
    "billing.meterreading",
    "billing.bill",
    "billing.payment",
}
RESTORE_ORDER = {
    "billing.customer": 0,
    "billing.meterreading": 1,
    "billing.bill": 2,
    "billing.payment": 3,
}


#BY AJ
#5 ADDED THE SECURITY ALERT FOR ADMIN TO SEE IN LOG (5 Failed Logins on Account, Multiple Failed Logins from IP, Repeated Access Denied (Admin Page))
@login_required
@role_required(allowed_roles=["admin"])
def audit_log_view(request):
    logs = AuditLog.objects.select_related("user")[:500]
    alerts = SecurityAlert.objects.filter(seen=False).order_by("-created_at")
    return render(request, "security/audit_log.html", {"logs": logs, "alerts": alerts})

@login_required
@role_required(allowed_roles=["admin"])
@require_POST
def mark_alerts_read_view(request):
    SecurityAlert.objects.filter(seen=False).update(seen=True)
    messages.success(request, "All security alerts marked as read.")
    return redirect("audit-log")


@login_required
@role_required(allowed_roles=["admin"])
@require_http_methods(["GET", "POST"])
def backup_restore_view(request):
    if request.method == "GET":
        return render(request, "security/backup_restore.html")

    upload = request.FILES.get("backup_file")
    if upload is None:
        messages.error(request, "Select a JSON backup file.")
        return redirect("backup-restore")

    try:
        if upload.size > MAX_BACKUP_SIZE:
            raise ValueError("The backup file exceeds the 10 MB upload limit.")

        raw_data = upload.read(MAX_BACKUP_SIZE + 1)
        if len(raw_data) > MAX_BACKUP_SIZE:
            raise ValueError("The backup file exceeds the 10 MB upload limit.")

        try:
            data = json.loads(raw_data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError(
                "Restore failed. The uploaded file is not a valid billing backup."
            ) from None

        if not isinstance(data, list):
            raise ValueError("Unsupported backup format.")

        if len(data) > MAX_BACKUP_RECORDS:
            raise ValueError("The backup contains too many records.")

        for record in data:
            if not isinstance(record, dict):
                raise ValueError("Unsupported backup format.")
            if set(record) != {"model", "pk", "fields"}:
                raise ValueError("Unsupported backup format.")
            model_label = record["model"]
            if (
                not isinstance(model_label, str)
                or model_label not in ALLOWED_BACKUP_MODELS
            ):
                raise ValueError("The backup contains an unsupported model.")
            if not isinstance(record["fields"], dict):
                raise ValueError("A backup record has invalid fields.")
            primary_key = record["pk"]
            if primary_key is not None and (
                not isinstance(primary_key, int)
                or isinstance(primary_key, bool)
            ):
                raise ValueError("A backup record has an invalid primary key.")

        # Restore parent records before records that reference them.
        data.sort(key=lambda record: RESTORE_ORDER[record["model"]])
        restored_objects = list(
            serializers.deserialize("json", json.dumps(data))
        )

        with transaction.atomic():
            # Delete dependent records first. Any restore error rolls back
            # these deletions together with all partially restored records.
            Payment.objects.all().delete()
            Bill.objects.all().delete()
            MeterReading.objects.all().delete()
            Customer.objects.all().delete()

            for restored_object in restored_objects:
                restored_object.save()

            record_audit(
                request,
                "restore",
                "Database",
                "",
                f"Restored {len(restored_objects)} billing records.",
            )

    except ValueError as exc:
        messages.error(request, str(exc))
    except DeserializationError:
        messages.error(
            request,
            "Restore failed. The uploaded file is not a valid billing backup.",
        )
    except Exception:
        logger.exception("Billing backup restore failed.")
        messages.error(
            request,
            "Restore failed. The existing billing records were not changed.",
        )
    else:
        messages.success(request, "Billing data restored successfully.")

    return redirect("backup-restore")


@login_required
@role_required(allowed_roles=["admin"])
@require_GET
def backup_download_view(request):
    objects = [
        *Customer.objects.all(),
        *MeterReading.objects.all(),
        *Bill.objects.all(),
        *Payment.objects.all(),
    ]
    response = HttpResponse(
        serializers.serialize("json", objects),
        content_type="application/json",
    )
    response["Content-Disposition"] = 'attachment; filename="billing-backup.json"'
    record_audit(
        request,
        "backup",
        "Database",
        "",
        f"Downloaded a backup containing {len(objects)} billing records.",
    )
    return response


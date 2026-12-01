from django.urls import path
from . import views

urlpatterns = [path("audit-log/", views.audit_log_view, name="audit_log")]

from django.urls import path
from . import views
from billing import views as billing_views
from security.views import backup_download_view, mark_alerts_read_view


urlpatterns = [
    path("", views.home, name="home"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("customers/", views.customers_view, name="customers"),
    path("customers/search/", billing_views.search_customers_view, name="search-customers"),
    path("customers/<int:customer_id>/edit/", billing_views.customer_edit_view, name="customer-edit"),
    path("customers/<int:customer_id>/delete/", billing_views.customer_delete_view, name="customer-delete"),
    path("readings/", views.readings_view, name="readings"),
    path("bills/", views.bills_view, name="bills"),
    path("payments/", views.payments_view, name="payments"),
    path("users/", views.user_management_view, name="user-management"),
    path("audit-logs/", views.audit_log_view, name="audit-log"),
    path("backup-restore/", views.backup_restore_view, name="backup-restore"),
    path("backup-restore/download/", backup_download_view, name="backup-download"),
    path("audit/clear-alerts/", mark_alerts_read_view, name="clear-security-alerts"),
]

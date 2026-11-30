from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Operational Views (Staff & Admin)
    path('customers/', views.customers_view, name='customers'),
    path('readings/', views.readings_view, name='readings'),
    path('bills/', views.bills_view, name='bills'),
    path('payments/', views.payments_view, name='payments'),
    
    # Admin-Only Views
    path('users/', views.user_management_view, name='user-management'),
    path('audit-logs/', views.audit_log_view, name='audit-log'),
    path('backup-restore/', views.backup_restore_view, name='backup-restore'),
]

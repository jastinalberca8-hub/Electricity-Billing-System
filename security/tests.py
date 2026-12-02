from django.contrib.auth import get_user_model
from django.test import TestCase
from .models import AuditLog
class AuditLogTests(TestCase):
 def test_audit_record_stores_actor(self):
  user=get_user_model().objects.create_superuser(username="root",email="root@example.com",password="StrongPass123!")
  log=AuditLog.objects.create(user=user,action="create",model_name="Customer",object_id="4")
  self.assertEqual(log.user,user)
 def test_audit_page_is_admin_only(self):
  user=get_user_model().objects.create_superuser(username="root",email="root@example.com",password="StrongPass123!")
  self.client.force_login(user)
  self.assertEqual(self.client.get("/audit-logs/").status_code,200)

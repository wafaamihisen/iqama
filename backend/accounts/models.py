from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """مستخدم واحد بأربعة أدوار (القسم 2.2 من وثيقة المتطلبات)."""

    class Role(models.TextChoices):
        ADMIN = "admin", "مدير"
        OWNER = "owner", "مالك"
        GUEST = "guest", "ضيف"
        WORKER = "worker", "عامل"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.GUEST)
    phone = models.CharField(max_length=30, blank=True)
    fcm_token = models.CharField(max_length=255, blank=True)  # لإشعارات الموبايل

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def __str__(self):
        return self.get_full_name() or self.username

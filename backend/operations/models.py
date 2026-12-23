from django.conf import settings
from django.db import models


class Task(models.Model):
    """FR-26..FR-30: مهام التنظيف والصيانة."""

    class Kind(models.TextChoices):
        CLEANING = "cleaning", "تنظيف"
        REPAIR = "repair", "صيانة"

    class Status(models.TextChoices):
        OPEN = "open", "مفتوحة"
        DONE = "done", "منجزة"

    apartment = models.ForeignKey("apartments.Apartment", on_delete=models.CASCADE, related_name="tasks")
    booking = models.ForeignKey("bookings.Booking", on_delete=models.CASCADE, null=True, blank=True,
                                related_name="tasks")
    worker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                               related_name="tasks", limit_choices_to={"role": "worker"})
    kind = models.CharField(max_length=10, choices=Kind.choices)
    title = models.CharField(max_length=150)
    due_date = models.DateField(db_index=True)
    status = models.CharField(max_length=6, choices=Status.choices, default=Status.OPEN)
    photo = models.ImageField(upload_to="tasks/", null=True, blank=True)
    done_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["status", "due_date"]

    def __str__(self):
        return self.title


class MaintenanceReport(models.Model):
    """FR-29: بلاغ عطل من الضيف."""
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports")
    apartment = models.ForeignKey("apartments.Apartment", on_delete=models.CASCADE, related_name="reports")
    description = models.TextField()
    photo = models.ImageField(upload_to="reports/", null=True, blank=True)
    task = models.OneToOneField(Task, on_delete=models.SET_NULL, null=True, blank=True, related_name="report")
    created_at = models.DateTimeField(auto_now_add=True)


class Expense(models.Model):
    """FR-31: مصروف على الشقة، ومن يتحمله."""

    class PaidBy(models.TextChoices):
        OWNER = "owner", "المالك"
        COMPANY = "company", "الشركة"

    apartment = models.ForeignKey("apartments.Apartment", on_delete=models.CASCADE, related_name="expenses")
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_by = models.CharField(max_length=8, choices=PaidBy.choices, default=PaidBy.OWNER)
    date = models.DateField(db_index=True)

    class Meta:
        ordering = ["-date"]

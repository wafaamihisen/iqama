from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from bookings.models import Booking

from . import notify
from .models import Task


@receiver(post_save, sender=Booking)
def schedule_cleaning(sender, instance: Booking, **kwargs):
    """FR-26: عند تأكيد الحجز تُجدول مهمة تنظيف بتاريخ المغادرة (مرة واحدة)."""
    if instance.status == Booking.Status.CONFIRMED and not instance.tasks.filter(kind=Task.Kind.CLEANING).exists():
        Task.objects.create(apartment=instance.apartment, booking=instance, kind=Task.Kind.CLEANING,
                            title=f"تنظيف {instance.apartment.name} بعد الحجز #{instance.pk}",
                            due_date=instance.check_out)


@receiver(pre_save, sender=Task)
def remember_worker(sender, instance: Task, **kwargs):
    old = Task.objects.filter(pk=instance.pk).values_list("worker_id", flat=True).first() if instance.pk else None
    instance._worker_changed = instance.worker_id and instance.worker_id != old


@receiver(post_save, sender=Task)
def notify_worker(sender, instance: Task, **kwargs):
    if getattr(instance, "_worker_changed", False):
        notify.task_assigned(instance)   # FR-36

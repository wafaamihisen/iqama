from datetime import timedelta

try:
    from celery import shared_task
except ImportError:  # النسخة الخفيفة بدون Celery
    def shared_task(fn):
        return fn
from django.utils import timezone

from operations import notify

from . import services
from .models import Booking


@shared_task
def expire_pending_bookings():
    return services.expire_pending()


@shared_task
def send_arrival_reminders():
    """FR-35: تذكير قبل الوصول بيوم مع تعليمات الدخول."""
    tomorrow = timezone.localdate() + timedelta(days=1)
    sent = 0
    for b in Booking.objects.filter(status=Booking.Status.CONFIRMED, check_in=tomorrow, reminder_sent=False):
        notify.arrival_reminder(b)
        b.reminder_sent = True
        b.save(update_fields=["reminder_sent"])
        sent += 1
    return sent

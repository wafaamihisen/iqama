"""الإشعارات (FR-34..FR-36): بريد إلكتروني وإشعارات موبايل.
إرسال Firebase مفصول في دالة واحدة ليسهل ربطه بمفتاح الخدمة لاحقاً."""
import logging

from django.core.mail import send_mail

log = logging.getLogger("iqama.notify")


def push(user, title, body):
    if not getattr(user, "fcm_token", ""):
        log.info("push skipped (no token) user=%s title=%s", user.pk, title)
        return False
    # اربطي هنا firebase_admin.messaging.send(...) عند توفر مفتاح الخدمة
    log.info("PUSH -> %s: %s | %s", user.pk, title, body)
    return True


def _email(user, subject, body):
    if user.email:
        send_mail(subject, body, None, [user.email], fail_silently=True)


def booking_confirmed(booking):
    g = booking.guest
    body = (f"تم تأكيد حجزك رقم {booking.pk} في {booking.apartment.name} "
            f"من {booking.check_in} إلى {booking.check_out}. المبلغ الإجمالي {booking.total_price}.")
    _email(g, "تأكيد الحجز - إقامة", body)
    push(g, "تم تأكيد الحجز", body)


def arrival_reminder(booking):
    g = booking.guest
    body = (f"نذكّرك بوصولك غداً إلى {booking.apartment.name}.\n"
            f"العنوان: {booking.apartment.address}\n"
            f"تعليمات الدخول: {booking.apartment.access_instructions or 'سيتواصل معك فريقنا.'}")
    _email(g, "تذكير بموعد وصولك - إقامة", body)
    push(g, "وصولك غداً", body)


def task_assigned(task):
    if task.worker:
        push(task.worker, "مهمة جديدة", f"{task.title} - {task.due_date}")

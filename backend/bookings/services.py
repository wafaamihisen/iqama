"""منطق الحجز كله في مكان واحد، لتستدعيه الـ API ولوحة الإدارة والمهام الخلفية."""
import threading
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apartments.models import Apartment
from apartments.pricing import money, quote
from operations import notify

from .models import Booking, Payment

RULES = settings.IQAMA

# SQLite لا يدعم قفل الصفوف، فنستخدم قفلاً داخل البرنامج يجعل طلبات الحجز تُنفَّذ واحداً تلو الآخر.
# مع PostgreSQL يعمل select_for_update إضافة إلى قيد قاعدة البيانات.
_booking_lock = threading.Lock()


class BookingError(Exception):
    code = "booking_error"


class BookingConflict(BookingError):
    code = "dates_unavailable"


def _overlaps(apartment, check_in, check_out, exclude_id=None):
    qs = Booking.objects.filter(apartment=apartment, status__in=Booking.ACTIVE,
                                check_in__lt=check_out, check_out__gt=check_in)
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    return qs.exists()


def create_booking(*, guest, apartment: Apartment, check_in, check_out, guests_count=1, notes=""):
    """FR-14, FR-15: ينشئ حجزاً معلّقاً لمدة محددة، أو يرفض إذا تداخلت الفترة."""
    if not apartment.is_active:
        raise BookingError("الشقة غير متاحة للحجز حالياً.")
    if guests_count > apartment.capacity:
        raise BookingError(f"السعة القصوى لهذه الشقة {apartment.capacity} أشخاص.")
    price = quote(apartment, check_in, check_out)
    expire_pending()  # حرّر أولاً الحجوزات المعلّقة التي انتهت مهلتها (يغني عن Celery في النسخة الخفيفة)
    try:
        with _booking_lock, transaction.atomic():
            # قفل صف الشقة: الطلبات المتزامنة لنفس الشقة تُنفذ واحداً تلو الآخر
            Apartment.objects.select_for_update().get(pk=apartment.pk)
            if _overlaps(apartment, check_in, check_out):
                raise BookingConflict("هذه الفترة محجوزة. جرّب تواريخ أخرى.")
            return Booking.objects.create(
                guest=guest, apartment=apartment, check_in=check_in, check_out=check_out,
                guests_count=guests_count, total_price=price["total"], deposit=price["deposit"],
                notes=notes,
                expires_at=timezone.now() + timedelta(minutes=RULES["PAYMENT_TIMEOUT_MINUTES"]),
            )
    except IntegrityError as exc:
        # خط الدفاع الأخير: قيد Exclusion في PostgreSQL
        if "no_overlapping_bookings" in str(exc):
            raise BookingConflict("هذه الفترة محجوزة. جرّب تواريخ أخرى.") from exc
        raise


@transaction.atomic
def record_payment(booking: Booking, *, amount, method, kind=Payment.Kind.DEPOSIT, reference=""):
    """FR-23, FR-24: تسجيل دفعة. أول عربون يحوّل الحجز إلى مؤكد."""
    booking = Booking.objects.select_for_update().get(pk=booking.pk)
    if booking.status == Booking.Status.CANCELLED:
        raise BookingError("لا يمكن الدفع لحجز ملغى.")
    if booking.status == Booking.Status.PENDING and booking.expires_at and booking.expires_at < timezone.now():
        raise BookingError("انتهت مهلة الدفع لهذا الحجز.")
    payment = Payment.objects.create(booking=booking, amount=money(amount), method=method,
                                     kind=kind, reference=reference)
    if booking.status == Booking.Status.PENDING:
        if booking.paid_amount < booking.deposit:
            raise BookingError(f"المبلغ أقل من العربون المطلوب ({booking.deposit}).")
        booking.status = Booking.Status.CONFIRMED
        booking.expires_at = None
        booking.save(update_fields=["status", "expires_at"])
        transaction.on_commit(lambda: notify.booking_confirmed(booking))
    return payment


def refund_amount(booking: Booking, now=None) -> Decimal:
    """BR-05..BR-07: قيمة الاسترداد حسب وقت الإلغاء قبل الوصول."""
    now = now or timezone.now()
    paid = money(booking.paid_amount)
    if paid <= 0:
        return Decimal("0.00")
    arrival = timezone.make_aware(
        timezone.datetime.combine(booking.check_in, timezone.datetime.min.time()).replace(hour=14))
    left = arrival - now
    if left >= timedelta(days=RULES["FULL_REFUND_DAYS"]):
        return paid
    if left >= timedelta(hours=RULES["HALF_REFUND_HOURS"]):
        return money(paid / 2)
    return Decimal("0.00")


@transaction.atomic
def cancel_booking(booking: Booking, *, now=None) -> Decimal:
    """FR-17: إلغاء الحجز وتسجيل الاسترداد، وإلغاء مهمة التنظيف المرتبطة."""
    booking = Booking.objects.select_for_update().get(pk=booking.pk)
    if booking.status not in (Booking.Status.PENDING, Booking.Status.CONFIRMED):
        raise BookingError("لا يمكن إلغاء هذا الحجز في حالته الحالية.")
    refund = refund_amount(booking, now)
    if refund > 0:
        Payment.objects.create(booking=booking, amount=-refund, kind=Payment.Kind.REFUND,
                               method=Payment.Method.CARD, reference="auto-refund")
    booking.status = Booking.Status.CANCELLED
    booking.save(update_fields=["status"])
    booking.tasks.filter(status="open").delete()
    return refund


def check_in(booking: Booking):
    if booking.status != Booking.Status.CONFIRMED:
        raise BookingError("لا يمكن تسجيل الوصول إلا لحجز مؤكد.")
    booking.status = Booking.Status.CHECKED_IN
    booking.save(update_fields=["status"])


def check_out(booking: Booking):
    if booking.status != Booking.Status.CHECKED_IN:
        raise BookingError("لا يمكن تسجيل المغادرة قبل تسجيل الوصول.")
    booking.status = Booking.Status.COMPLETED
    booking.save(update_fields=["status"])
    apt = booking.apartment
    apt.status = Apartment.Status.CLEANING   # FR-30
    apt.save(update_fields=["status"])


def expire_pending(now=None) -> int:
    """FR-16: يلغي الحجوزات المعلّقة التي انتهت مهلتها."""
    now = now or timezone.now()
    return Booking.objects.filter(status=Booking.Status.PENDING, expires_at__lt=now).update(
        status=Booking.Status.CANCELLED)

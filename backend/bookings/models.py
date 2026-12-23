from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "معلّق"
        CONFIRMED = "confirmed", "مؤكد"
        CHECKED_IN = "checked_in", "الضيف في الشقة"
        COMPLETED = "completed", "منتهٍ"
        CANCELLED = "cancelled", "ملغى"

    # الحالات التي تحجز الشقة فعلياً ويشملها قيد منع التداخل
    ACTIVE = [Status.PENDING, Status.CONFIRMED, Status.CHECKED_IN]
    ACTIVE_OR_DONE = ACTIVE + [Status.COMPLETED]

    guest = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings")
    apartment = models.ForeignKey("apartments.Apartment", on_delete=models.PROTECT, related_name="bookings")
    check_in = models.DateField()
    check_out = models.DateField()
    guests_count = models.PositiveSmallIntegerField(default=1)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)   # BR-09: مثبّت لحظة الحجز
    deposit = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)
    expires_at = models.DateTimeField(null=True, blank=True)             # BR-04
    reminder_sent = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-check_in"]
        # NFR-01: قيد Exclusion يمنع التداخل داخل PostgreSQL نفسها، ويُضاف في الترحيل 0002
        constraints = [
            models.CheckConstraint(check=Q(check_out__gt=F("check_in")), name="checkout_after_checkin"),
        ]

    @property
    def nights(self):
        return (self.check_out - self.check_in).days

    @property
    def paid_amount(self):
        return sum(p.amount for p in self.payments.all())

    def __str__(self):
        return f"#{self.pk} {self.apartment} {self.check_in}→{self.check_out}"


class Payment(models.Model):
    class Kind(models.TextChoices):
        DEPOSIT = "deposit", "عربون"
        REST = "rest", "باقي المبلغ"
        REFUND = "refund", "استرداد"

    class Method(models.TextChoices):
        CARD = "card", "بطاقة"
        CASH = "cash", "نقداً"
        TRANSFER = "transfer", "تحويل"

    booking = models.ForeignKey(Booking, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)  # سالب للاسترداد
    kind = models.CharField(max_length=10, choices=Kind.choices)
    method = models.CharField(max_length=10, choices=Method.choices)
    reference = models.CharField(max_length=100, blank=True)
    paid_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-paid_at"]


class Review(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="review")  # BR-11
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

from datetime import date

from rest_framework import serializers

from accounts.models import User

from .models import Booking, Payment, Review


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ["id", "amount", "kind", "method", "reference", "paid_at"]


class BookingSerializer(serializers.ModelSerializer):
    apartment_name = serializers.CharField(source="apartment.name", read_only=True)
    city = serializers.CharField(source="apartment.city", read_only=True)
    guest_name = serializers.CharField(source="guest.__str__", read_only=True)
    nights = serializers.IntegerField(read_only=True)
    paid_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)
    has_review = serializers.SerializerMethodField()
    address = serializers.CharField(source="apartment.address", read_only=True)
    access_instructions = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = ["id", "apartment", "apartment_name", "city", "address", "guest", "guest_name", "check_in",
                  "check_out", "nights", "guests_count", "total_price", "deposit", "paid_amount",
                  "status", "expires_at", "notes", "payments", "has_review", "access_instructions", "created_at"]
        read_only_fields = ["guest", "total_price", "deposit", "status", "expires_at"]

    def get_access_instructions(self, obj):
        # تعليمات الدخول تظهر فقط بعد تأكيد الحجز
        if obj.status in (Booking.Status.CONFIRMED, Booking.Status.CHECKED_IN):
            return obj.apartment.access_instructions
        return ""

    def get_has_review(self, obj):
        return hasattr(obj, "review")

    def validate(self, d):
        if d["check_out"] <= d["check_in"]:
            raise serializers.ValidationError("تاريخ المغادرة يجب أن يكون بعد تاريخ الوصول.")
        if d["check_in"] < date.today():
            raise serializers.ValidationError("لا يمكن الحجز في تاريخ مضى.")
        return d


class AdminBookingSerializer(BookingSerializer):
    """FR-18: المدير يحجز نيابة عن ضيف."""
    guest = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())

    class Meta(BookingSerializer.Meta):
        read_only_fields = ["total_price", "deposit", "status", "expires_at"]


class OwnerBookingSerializer(serializers.ModelSerializer):
    """NFR-06: المالك يرى الحجوزات والمبالغ دون بيانات الضيف الشخصية."""
    apartment_name = serializers.CharField(source="apartment.name", read_only=True)

    class Meta:
        model = Booking
        fields = ["id", "apartment", "apartment_name", "check_in", "check_out", "total_price", "status"]


class PaySerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    method = serializers.ChoiceField(choices=Payment.Method.choices, default=Payment.Method.CARD)
    kind = serializers.ChoiceField(choices=Payment.Kind.choices, default=Payment.Kind.DEPOSIT)


class ReviewSerializer(serializers.ModelSerializer):
    apartment = serializers.IntegerField(source="booking.apartment_id", read_only=True)
    guest_name = serializers.CharField(source="booking.guest.first_name", read_only=True)

    class Meta:
        model = Review
        fields = ["id", "booking", "apartment", "guest_name", "rating", "comment", "created_at"]

    def validate_booking(self, booking):
        user = self.context["request"].user
        if booking.guest_id != user.id:
            raise serializers.ValidationError("يمكنك تقييم حجوزاتك فقط.")
        if booking.status != Booking.Status.COMPLETED:
            raise serializers.ValidationError("التقييم متاح بعد انتهاء الإقامة فقط.")
        return booking

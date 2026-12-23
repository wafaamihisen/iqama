import hashlib
import hmac

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from . import services
from .models import Booking, Payment, Review
from .serializers import (AdminBookingSerializer, BookingSerializer, OwnerBookingSerializer,
                          PaySerializer, ReviewSerializer)


def _fail(exc: services.BookingError):
    code = status.HTTP_409_CONFLICT if isinstance(exc, services.BookingConflict) else status.HTTP_400_BAD_REQUEST
    return Response({"detail": str(exc), "code": exc.code}, status=code)


class BookingViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "apartment"]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        u = self.request.user
        qs = Booking.objects.select_related("apartment", "guest").prefetch_related("payments")
        if u.is_admin_role:
            return qs
        if u.role == "owner":
            return qs.filter(apartment__owner=u)
        return qs.filter(guest=u)

    def get_serializer_class(self):
        u = self.request.user
        if u.is_admin_role:
            return AdminBookingSerializer
        if u.role == "owner":
            return OwnerBookingSerializer
        return BookingSerializer

    def create(self, request, *args, **kwargs):
        if request.user.role not in ("guest", "admin") and not request.user.is_superuser:
            return Response({"detail": "الحجز متاح للضيوف والمدير فقط."}, status=403)
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        try:
            booking = services.create_booking(
                guest=d.get("guest", request.user), apartment=d["apartment"],
                check_in=d["check_in"], check_out=d["check_out"],
                guests_count=d.get("guests_count", 1), notes=d.get("notes", ""))
        except services.BookingError as exc:
            return _fail(exc)
        return Response(BookingSerializer(booking).data, status=201)

    def partial_update(self, request, *args, **kwargs):
        if not request.user.is_admin_role:
            return Response({"detail": "التعديل للمدير فقط."}, status=403)
        booking = self.get_object()
        booking.notes = request.data.get("notes", booking.notes)
        booking.save(update_fields=["notes"])
        return Response(BookingSerializer(booking).data)

    @action(detail=True, methods=["post"])
    def pay(self, request, pk=None):
        """دفع العربون. في وضع التطوير يحاكي بوابة الدفع مباشرة؛
        في الإنتاج تُستخدم نقطة webhook أدناه، والمدير يسجل الدفعات النقدية."""
        booking = self.get_object()
        s = PaySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        is_admin = request.user.is_admin_role
        if not is_admin and not settings.DEBUG:
            return Response({"detail": "الدفع الإلكتروني يتم عبر بوابة الدفع."}, status=400)
        if not is_admin and d["method"] != Payment.Method.CARD:
            raise ValidationError("الضيف يدفع بالبطاقة فقط.")
        try:
            payment = services.record_payment(booking, amount=d.get("amount") or booking.deposit,
                                              method=d["method"], kind=d["kind"],
                                              reference="admin" if is_admin else "simulated-gateway")
        except services.BookingError as exc:
            return _fail(exc)
        booking.refresh_from_db()
        return Response({"payment_id": payment.id, "booking": BookingSerializer(booking).data})

    @action(detail=True, methods=["get"])
    def refund_preview(self, request, pk=None):
        return Response({"refund": services.refund_amount(self.get_object())})

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        booking = self.get_object()
        if request.user.role == "owner":
            return Response({"detail": "المالك لا يلغي الحجوزات."}, status=403)
        try:
            refund = services.cancel_booking(booking)
        except services.BookingError as exc:
            return _fail(exc)
        return Response({"status": "cancelled", "refund": refund})

    @action(detail=True, methods=["post"], url_path="check-in")
    def do_check_in(self, request, pk=None):
        return self._transition(services.check_in)

    @action(detail=True, methods=["post"], url_path="check-out")
    def do_check_out(self, request, pk=None):
        return self._transition(services.check_out)

    def _transition(self, fn):
        if not self.request.user.is_admin_role:
            return Response({"detail": "للمدير فقط."}, status=403)
        booking = self.get_object()
        try:
            fn(booking)
        except services.BookingError as exc:
            return _fail(exc)
        return Response(BookingSerializer(booking).data)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def payment_webhook(request):
    """تستدعيها بوابة الدفع بعد نجاح الدفع. التوقيع HMAC-SHA256 على جسم الطلب."""
    secret = settings.IQAMA["PAYMENT_WEBHOOK_SECRET"].encode()
    expected = hmac.new(secret, request.body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, request.headers.get("X-Signature", "")):
        return Response({"detail": "invalid signature"}, status=401)
    booking = get_object_or_404(Booking, pk=request.data.get("booking_id"))
    try:
        services.record_payment(booking, amount=request.data["amount"], method=Payment.Method.CARD,
                                reference=request.data.get("reference", ""))
    except services.BookingError as exc:
        return _fail(exc)
    return Response({"ok": True})


class ReviewViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        qs = Review.objects.select_related("booking__guest")
        apt = self.request.query_params.get("apartment")
        return qs.filter(booking__apartment_id=apt) if apt else qs

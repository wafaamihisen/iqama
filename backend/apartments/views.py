from datetime import date

from django.db.models import Avg, Count, Exists, OuterRef, Q
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.permissions import IsAdminOrReadOnly, IsAdminRole
from bookings.models import Booking

from .models import Amenity, Apartment, ApartmentImage, SeasonalPrice
from .pricing import quote, suggest_price
from .serializers import AmenitySerializer, ApartmentSerializer, ImageSerializer, SeasonSerializer


class DateRangeSerializer(serializers.Serializer):
    check_in = serializers.DateField()
    check_out = serializers.DateField()

    def validate(self, d):
        if d["check_out"] <= d["check_in"]:
            raise serializers.ValidationError("تاريخ المغادرة يجب أن يكون بعد تاريخ الوصول.")
        if d["check_in"] < date.today():
            raise serializers.ValidationError("لا يمكن الحجز في تاريخ مضى.")
        return d


class ApartmentViewSet(viewsets.ModelViewSet):
    """FR-06..FR-13: إدارة الشقق والبحث عن المتاح منها."""
    serializer_class = ApartmentSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        qs = Apartment.objects.prefetch_related("images", "amenities").annotate(
            rating=Avg("bookings__review__rating"),
            reviews_count=Count("bookings__review"),
        ).order_by("city", "name")
        user = self.request.user
        if not (user.is_authenticated and user.is_admin_role):
            qs = qs.filter(is_active=True)
        if self.action != "list":
            # فلاتر البحث للقائمة فقط؛ حساب السعر والتقويم يحتاجان الشقة نفسها حتى لو كانت محجوزة
            return qs
        p = self.request.query_params
        if p.get("city"):
            qs = qs.filter(city__iexact=p["city"])
        if p.get("guests"):
            qs = qs.filter(capacity__gte=int(p["guests"]))
        if p.get("max_price"):
            qs = qs.filter(base_price__lte=p["max_price"])
        if p.get("check_in") and p.get("check_out"):
            rng = DateRangeSerializer(data=p)
            rng.is_valid(raise_exception=True)
            clash = Booking.objects.filter(
                apartment=OuterRef("pk"), status__in=Booking.ACTIVE,
                check_in__lt=rng.validated_data["check_out"],
                check_out__gt=rng.validated_data["check_in"])
            qs = qs.filter(~Exists(clash))
        return qs

    @action(detail=False, permission_classes=[AllowAny])
    def cities(self, request):
        """قائمة المدن التي فيها شقق متاحة، لقائمة البحث في الموقع.
        والمدير مع ?all=1 يحصل على كل المدن مع عدد الشقق في كل منها، لصفحة إدارة المدن."""
        user = request.user
        if request.query_params.get("all") and user.is_authenticated and user.is_admin_role:
            rows = (Apartment.objects.values("city")
                    .annotate(count=Count("id"), active=Count("id", filter=Q(is_active=True)))
                    .order_by("city"))
            return Response([{"name": r["city"], "count": r["count"], "active": r["active"]} for r in rows])
        names = (Apartment.objects.filter(is_active=True)
                 .values_list("city", flat=True).distinct().order_by("city"))
        return Response(list(names))

    @action(detail=False, methods=["post"], permission_classes=[IsAdminRole])
    def rename_city(self, request):
        """تغيير اسم مدينة في كل شققها دفعة واحدة، أو دمج مدينتين بكتابة اسم موجود."""
        old = (request.data.get("old") or "").strip()
        new = (request.data.get("new") or "").strip()
        if not old or not new:
            return Response({"detail": "اكتب الاسم القديم والاسم الجديد."}, status=400)
        changed = Apartment.objects.filter(city=old).update(city=new)
        if not changed:
            return Response({"detail": "لا توجد شقق في هذه المدينة."}, status=404)
        return Response({"changed": changed})

    @action(detail=True, permission_classes=[AllowAny])
    def quote(self, request, pk=None):
        rng = DateRangeSerializer(data=request.query_params)
        rng.is_valid(raise_exception=True)
        apartment = self.get_object()
        d = rng.validated_data
        if apartment.bookings.filter(status__in=Booking.ACTIVE, check_in__lt=d["check_out"],
                                     check_out__gt=d["check_in"]).exists():
            return Response({"detail": "بعض الليالي في هذه الفترة محجوزة. اختر تواريخ أخرى من شريط الليالي.",
                             "code": "dates_unavailable"}, status=409)
        return Response(quote(apartment, **d))

    @action(detail=True, permission_classes=[AllowAny])
    def calendar(self, request, pk=None):
        """الفترات المحجوزة للشقة، لعرضها في تقويم الموقع (FR-37)."""
        busy = self.get_object().bookings.filter(
            status__in=Booking.ACTIVE, check_out__gte=date.today()
        ).values("check_in", "check_out")
        return Response(list(busy))

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole])
    def images(self, request, pk=None):
        """FR-07: رفع صورة أو عدة صور معاً بالحقل نفسه (image).
        أول صورة لشقة بلا صورة رئيسية تصبح رئيسية تلقائياً."""
        apt = self.get_object()
        files = request.FILES.getlist("image")
        if not files:
            return Response({"image": "اختر صورة واحدة على الأقل."}, status=400)
        make_main = str(request.data.get("is_main", "")).lower() in ("1", "true")
        created = []
        for f in files:
            s = ImageSerializer(data={"image": f})
            s.is_valid(raise_exception=True)
            created.append(s.save(apartment=apt))
        if make_main or not apt.images.filter(is_main=True).exists():
            apt.images.update(is_main=False)
            created[0].is_main = True
            created[0].save(update_fields=["is_main"])
        return Response(ImageSerializer(apt.images.all(), many=True, context={"request": request}).data, status=201)

    @action(detail=True, permission_classes=[IsAdminRole])
    def price_suggestion(self, request, pk=None):
        return Response(suggest_price(self.get_object()))


class ImageViewSet(mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """حذف صورة، أو جعلها الصورة الرئيسية للشقة."""
    queryset = ApartmentImage.objects.all()
    serializer_class = ImageSerializer
    permission_classes = [IsAdminRole]

    def perform_destroy(self, image):
        apt, was_main = image.apartment, image.is_main
        image.image.delete(save=False)   # يحذف الملف نفسه من القرص، لا السجل فقط
        image.delete()
        if was_main:                      # إن حُذفت الرئيسية، تصبح أقدم صورة باقية رئيسية
            first = apt.images.order_by("id").first()
            if first:
                first.is_main = True
                first.save(update_fields=["is_main"])

    @action(detail=True, methods=["post"])
    def make_main(self, request, pk=None):
        image = self.get_object()
        image.apartment.images.update(is_main=False)
        image.is_main = True
        image.save(update_fields=["is_main"])
        return Response(ImageSerializer(image, context={"request": request}).data)


class AmenityViewSet(viewsets.ModelViewSet):
    queryset = Amenity.objects.all()
    serializer_class = AmenitySerializer
    permission_classes = [IsAdminOrReadOnly]


class SeasonViewSet(viewsets.ModelViewSet):
    queryset = SeasonalPrice.objects.all()
    serializer_class = SeasonSerializer
    permission_classes = [IsAdminRole]
    filterset_fields = ["apartment"]

from datetime import date

from django.http import HttpResponse
from django.utils import timezone
from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from accounts.permissions import IsAdminRole, has_role
from apartments.models import Apartment
from bookings.models import Booking

from . import reports
from .models import Expense, MaintenanceReport, Task
from .serializers import ExpenseSerializer, ReportSerializer, TaskSerializer


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    permission_classes = [has_role("admin", "worker")]
    filterset_fields = ["status", "kind", "worker", "apartment", "due_date"]

    def get_queryset(self):
        qs = Task.objects.select_related("apartment", "worker")
        u = self.request.user
        return qs if u.is_admin_role else qs.filter(worker=u)

    def check_permissions(self, request):
        super().check_permissions(request)
        if self.action in ("create", "update", "partial_update", "destroy") and not request.user.is_admin_role:
            raise PermissionDenied("إدارة المهام للمدير فقط.")

    @action(detail=False)
    def today(self, request):
        """FR-28: مهام اليوم والمتأخرة غير المنجزة."""
        qs = self.get_queryset().filter(status=Task.Status.OPEN, due_date__lte=timezone.localdate())
        return Response(TaskSerializer(qs, many=True, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        """إغلاق المهمة بصورة إثبات، وإعادة الشقة إلى «جاهزة» إن لم تبق مهام مفتوحة (FR-30)."""
        task = self.get_object()
        photo = request.FILES.get("photo")
        if not photo:
            raise ValidationError({"photo": "أرفق صورة تثبت إنجاز المهمة."})
        task.photo, task.status, task.done_at = photo, Task.Status.DONE, timezone.now()
        task.save()
        apt = task.apartment
        if not apt.tasks.filter(status=Task.Status.OPEN, due_date__lte=timezone.localdate()).exists():
            apt.status = Apartment.Status.READY
            apt.save(update_fields=["status"])
        return Response(TaskSerializer(task, context={"request": request}).data)


class MaintenanceViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    """FR-29: الضيف يبلغ عن عطل في شقة يقيم فيها أو حجزها."""
    serializer_class = ReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        u = self.request.user
        qs = MaintenanceReport.objects.all()
        return qs if u.is_admin_role else qs.filter(reporter=u)

    def perform_create(self, serializer):
        u = self.request.user
        apt = serializer.validated_data["apartment"]
        if not u.is_admin_role and not Booking.objects.filter(
                guest=u, apartment=apt, status__in=[Booking.Status.CONFIRMED, Booking.Status.CHECKED_IN]).exists():
            raise PermissionDenied("يمكنك الإبلاغ عن أعطال الشقة التي تقيم فيها فقط.")
        task = Task.objects.create(apartment=apt, kind=Task.Kind.REPAIR, due_date=timezone.localdate(),
                                   title=f"صيانة: {serializer.validated_data['description'][:80]}")
        apt.status = Apartment.Status.MAINTENANCE
        apt.save(update_fields=["status"])
        serializer.save(reporter=u, task=task)


class ExpenseViewSet(viewsets.ModelViewSet):
    queryset = Expense.objects.select_related("apartment")
    serializer_class = ExpenseSerializer
    permission_classes = [IsAdminRole]
    filterset_fields = ["apartment", "paid_by"]


def _period(request):
    today = date.today()
    try:
        y = int(request.query_params.get("year", today.year))
        m = int(request.query_params.get("month", today.month))
        date(y, m, 1)
    except ValueError:
        raise ValidationError("صيغة الشهر غير صحيحة.")
    return y, m


@api_view(["GET"])
@permission_classes([IsAdminRole])
def company_report(request):
    y, m = _period(request)
    return Response(reports.company_report(y, m))


@api_view(["GET"])
@permission_classes([IsAdminRole])
def dashboard(request):
    """لوحة المدير: حالة الشقق اليوم + سلسلة الأشهر الستة الأخيرة."""
    today = timezone.localdate()
    apts = []
    for a in Apartment.objects.all():
        current = a.bookings.filter(status__in=Booking.ACTIVE, check_in__lte=today, check_out__gt=today).first()
        apts.append({"id": a.id, "name": a.name, "city": a.city, "status": a.status,
                     "occupied": bool(current), "guest_booking": current.id if current else None})
    return Response({
        "apartments": apts,
        "arrivals_today": Booking.objects.filter(check_in=today, status=Booking.Status.CONFIRMED).count(),
        "departures_today": Booking.objects.filter(check_out=today, status=Booking.Status.CHECKED_IN).count(),
        "open_tasks": Task.objects.filter(status=Task.Status.OPEN).count(),
        "series": reports.monthly_series(6),
    })


@api_view(["GET"])
@permission_classes([has_role("owner")])
def owner_statement(request):
    y, m = _period(request)
    data = reports.owner_statement(request.user, y, m)
    if request.query_params.get("format_type") == "pdf":
        resp = HttpResponse(reports.statement_pdf(data), content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="statement-{y}-{m:02d}.pdf"'
        return resp
    return Response(data)

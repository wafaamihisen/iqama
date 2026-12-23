from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import FileResponse, HttpResponse
from django.urls import include, path, re_path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.views import MeView, QuickGuestView, RegisterView, StaffViewSet
from apartments.views import AmenityViewSet, ApartmentViewSet, ImageViewSet, SeasonViewSet
from bookings.views import BookingViewSet, ReviewViewSet, payment_webhook
from operations import views as ops

def spa(request):
    """أي مسار ليس api أو admin يعرض صفحة React، وهي تتولى التنقل بين صفحاتها."""
    index = settings.FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(open(index, "rb"), content_type="text/html")
    return HttpResponse("الموقع غير مبني بعد. نفّذي: cd web && npm install && npm run build", status=404)


router = DefaultRouter()
router.register("apartments", ApartmentViewSet, basename="apartment")
router.register("amenities", AmenityViewSet)
router.register("apartment-images", ImageViewSet)
router.register("seasons", SeasonViewSet)
router.register("bookings", BookingViewSet, basename="booking")
router.register("reviews", ReviewViewSet, basename="review")
router.register("tasks", ops.TaskViewSet, basename="task")
router.register("maintenance", ops.MaintenanceViewSet, basename="maintenance")
router.register("expenses", ops.ExpenseViewSet)
router.register("staff", StaffViewSet, basename="staff")

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/auth/login/", TokenObtainPairView.as_view()),
    path("api/auth/refresh/", TokenRefreshView.as_view()),
    path("api/auth/register/", RegisterView.as_view()),
    path("api/auth/me/", MeView.as_view()),
    path("api/guests/quick/", QuickGuestView.as_view()),
    path("api/payments/webhook/", payment_webhook),
    path("api/reports/company/", ops.company_report),
    path("api/reports/dashboard/", ops.dashboard),
    path("api/owners/me/statement/", ops.owner_statement),
    path("api/", include(router.urls)),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) + [
    re_path(r"^(?!api/|django-admin/|media/|static/).*$", spa),
]

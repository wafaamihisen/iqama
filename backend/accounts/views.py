from rest_framework import generics, permissions, viewsets

from .models import User
from .permissions import IsAdminRole
from .serializers import RegisterSerializer, StaffSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class StaffViewSet(viewsets.ModelViewSet):
    queryset = User.objects.exclude(role=User.Role.GUEST).order_by("role", "username")
    serializer_class = StaffSerializer
    permission_classes = [IsAdminRole]
    filterset_fields = ["role"]


class QuickGuestView(generics.GenericAPIView):
    """FR-18: المدير يسجل ضيفاً اتصل هاتفياً (اسم + هاتف) ويحصل على رقمه ليحجز له."""
    permission_classes = [IsAdminRole]

    def post(self, request):
        from rest_framework.response import Response
        phone = (request.data.get("phone") or "").strip()
        name = (request.data.get("first_name") or "").strip()
        if not phone or not name:
            return Response({"detail": "الاسم ورقم الهاتف مطلوبان."}, status=400)
        user, created = User.objects.get_or_create(
            username=phone, defaults={"first_name": name, "phone": phone, "role": User.Role.GUEST})
        if created:
            user.set_unusable_password()
            user.save()
        elif user.role != User.Role.GUEST:
            return Response({"detail": "هذا الرقم مسجل لموظف وليس لضيف."}, status=400)
        return Response({"id": user.id, "created": created})

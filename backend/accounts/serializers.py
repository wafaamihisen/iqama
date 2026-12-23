from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "phone", "role"]
        read_only_fields = ["role"]


class RegisterSerializer(serializers.ModelSerializer):
    """FR-01: تسجيل ضيف جديد. الدور دائماً ضيف."""
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "phone", "password"]

    def create(self, data):
        return User.objects.create_user(role=User.Role.GUEST, **data)


class StaffSerializer(serializers.ModelSerializer):
    """FR-03: المدير ينشئ حسابات المالكين والعاملين."""
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "phone", "role", "password"]

    def create(self, data):
        return User.objects.create_user(**data)

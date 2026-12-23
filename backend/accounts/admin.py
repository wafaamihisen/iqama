from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class IqamaUserAdmin(UserAdmin):
    list_display = ["username", "get_full_name", "role", "phone", "is_active"]
    list_filter = ["role", "is_active"]
    fieldsets = UserAdmin.fieldsets + (("إقامة", {"fields": ("role", "phone", "fcm_token")}),)

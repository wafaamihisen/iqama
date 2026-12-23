from django.contrib import admin

from .models import Booking, Payment, Review


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["id", "apartment", "guest", "check_in", "check_out", "total_price", "status"]
    list_filter = ["status", "apartment__city"]
    date_hierarchy = "check_in"
    inlines = [PaymentInline]


admin.site.register(Review)

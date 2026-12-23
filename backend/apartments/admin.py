from django.contrib import admin

from .models import Amenity, Apartment, ApartmentImage, SeasonalPrice


class ImageInline(admin.TabularInline):
    model = ApartmentImage
    extra = 1


class SeasonInline(admin.TabularInline):
    model = SeasonalPrice
    extra = 0


@admin.register(Apartment)
class ApartmentAdmin(admin.ModelAdmin):
    list_display = ["name", "city", "owner", "base_price", "status", "is_active"]
    list_filter = ["city", "status", "is_active"]
    inlines = [ImageInline, SeasonInline]
    filter_horizontal = ["amenities"]


admin.site.register(Amenity)

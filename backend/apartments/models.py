from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Amenity(models.Model):
    name_ar = models.CharField(max_length=60)
    name_en = models.CharField(max_length=60)
    icon = models.CharField(max_length=40, blank=True)

    class Meta:
        verbose_name_plural = "amenities"
        ordering = ["name_ar"]

    def __str__(self):
        return self.name_ar


class Apartment(models.Model):
    class Status(models.TextChoices):
        READY = "ready", "جاهزة"
        CLEANING = "cleaning", "قيد التنظيف"
        MAINTENANCE = "maintenance", "قيد الصيانة"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                              related_name="apartments", limit_choices_to={"role": "owner"})
    name = models.CharField(max_length=120)
    city = models.CharField(max_length=60, db_index=True)
    address = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    capacity = models.PositiveSmallIntegerField(default=2)
    bedrooms = models.PositiveSmallIntegerField(default=1)
    base_price = models.DecimalField(max_digits=10, decimal_places=2)               # FR-19
    weekend_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # FR-21
    company_share = models.DecimalField(                                            # FR-09
        max_digits=4, decimal_places=2, default=Decimal("0.20"),
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        help_text="نسبة الشركة من الدخل، مثلاً 0.20 = 20%")
    amenities = models.ManyToManyField(Amenity, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.READY)
    is_active = models.BooleanField(default=True)                                   # FR-10
    access_instructions = models.TextField(blank=True, help_text="تُرسل للضيف قبل الوصول")

    class Meta:
        ordering = ["city", "name"]

    def __str__(self):
        return f"{self.name} ({self.city})"


class ApartmentImage(models.Model):
    apartment = models.ForeignKey(Apartment, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="apartments/")
    is_main = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_main", "id"]   # الصورة الرئيسية أولاً، ثم الباقي بترتيب الرفع


class SeasonalPrice(models.Model):
    """FR-20: سعر موسمي من تاريخ إلى تاريخ (شاملاً)."""
    apartment = models.ForeignKey(Apartment, on_delete=models.CASCADE, related_name="seasons")
    name = models.CharField(max_length=60)
    start_date = models.DateField()
    end_date = models.DateField()
    price_per_night = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["start_date"]
        constraints = [models.CheckConstraint(check=models.Q(end_date__gte=models.F("start_date")),
                                              name="season_end_after_start")]

    def __str__(self):
        return f"{self.name}: {self.start_date} → {self.end_date}"

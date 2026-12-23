from rest_framework import serializers

from .models import Amenity, Apartment, ApartmentImage, SeasonalPrice


class AmenitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Amenity
        fields = ["id", "name_ar", "name_en", "icon"]


class ImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApartmentImage
        fields = ["id", "image", "is_main"]


class SeasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeasonalPrice
        fields = ["id", "apartment", "name", "start_date", "end_date", "price_per_night"]


class ApartmentSerializer(serializers.ModelSerializer):
    images = ImageSerializer(many=True, read_only=True)
    amenities_detail = AmenitySerializer(source="amenities", many=True, read_only=True)
    rating = serializers.FloatField(read_only=True, default=None)
    reviews_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Apartment
        fields = ["id", "name", "city", "address", "description", "lat", "lng", "capacity",
                  "bedrooms", "base_price", "weekend_price", "company_share", "amenities",
                  "amenities_detail", "images", "status", "is_active", "owner",
                  "rating", "reviews_count", "access_instructions"]
        extra_kwargs = {"amenities": {"write_only": True}}

    def to_representation(self, obj):
        data = super().to_representation(obj)
        request = self.context.get("request")
        user = getattr(request, "user", None)
        # نسبة الشركة والمالك تظهر للمدير والمالك فقط
        if not (user and user.is_authenticated and user.role in ("admin", "owner")):
            data.pop("company_share", None)
            data.pop("owner", None)
            data.pop("access_instructions", None)
        return data

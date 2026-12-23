"""بيانات تجريبية للعرض أمام اللجنة:  python manage.py seed"""
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from apartments.models import Amenity, Apartment, SeasonalPrice
from bookings.models import Booking, Payment, Review
from operations.models import Expense, Task

APARTMENTS = [
    ("شقة الياسمين", "دمشق", "المزة، شارع الفيلات", 4, 2, 45, 60),
    ("بيت القيمرية", "دمشق", "باب توما، حارة القيمرية", 6, 3, 70, 90),
    ("استوديو أبو رمانة", "دمشق", "أبو رمانة، قرب الحديقة", 2, 1, 35, 45),
    ("إطلالة البحر", "اللاذقية", "الكورنيش الغربي", 5, 2, 55, 80),
    ("شاليه الشاطئ الأزرق", "اللاذقية", "الشاطئ الأزرق", 8, 4, 95, 130),
    ("شقة العزيزية", "حلب", "العزيزية، شارع البارون", 4, 2, 40, 50),
    ("شقة الزيتون", "إدلب", "وسط المدينة، قرب الساحة العامة", 4, 2, 30, 40),
    ("بيت الكرمة", "إدلب", "الحي الشمالي، شارع المدارس", 6, 3, 45, 55),
]


class Command(BaseCommand):
    help = "إنشاء مستخدمين وشقق وحجوزات تجريبية"

    @transaction.atomic
    def handle(self, *args, **opts):
        # تُضاف البيانات التجريبية مرة واحدة فقط، في أول تشغيل.
        # بعدها لا يلمس هذا الأمر شيئاً، فتبقى كل تعديلات المدير على الشقق والمدن والمرافق كما هي.
        if Apartment.objects.exists():
            self.stdout.write("Demo data already exists. Your edits are kept, nothing was changed.")
            return
        def user(username, role, first, **kw):
            u, created = User.objects.get_or_create(username=username, defaults={"role": role, "first_name": first, **kw})
            if created:
                u.set_password("iqama12345")
                u.save()
            return u

        admin = user("admin", "admin", "مدير النظام", is_staff=True, is_superuser=True)
        owners = [user("owner1", "owner", "رامي الخطيب", email="owner1@iqama.local"),
                  user("owner2", "owner", "سلمى حداد", email="owner2@iqama.local")]
        worker = user("worker1", "worker", "أبو أحمد")
        guests = [user("guest1", "guest", "ليلى", last_name="سعيد", email="guest1@iqama.local"),
                  user("guest2", "guest", "James", last_name="Carter", email="guest2@iqama.local")]

        names = [("إنترنت", "Wi-Fi", "wifi"), ("مكيف", "Air conditioning", "snow"),
                 ("موقف سيارة", "Parking", "car"), ("مطبخ مجهز", "Kitchen", "cooking"),
                 ("غسالة", "Washer", "washer"), ("إطلالة", "View", "view")]
        amenities = [Amenity.objects.get_or_create(name_ar=a, defaults={"name_en": e, "icon": i})[0]
                     for a, e, i in names]

        today = timezone.localdate()
        apts = []
        for i, (name, city, addr, cap, rooms, base, wkd) in enumerate(APARTMENTS):
            a, _ = Apartment.objects.get_or_create(name=name, defaults=dict(
                owner=owners[i % 2], city=city, address=addr, capacity=cap, bedrooms=rooms,
                base_price=Decimal(base), weekend_price=Decimal(wkd), company_share=Decimal("0.20"),
                description=f"{name}: شقة مفروشة بالكامل في {city}، نظيفة وقريبة من الخدمات.",
                access_instructions="المفتاح في الصندوق قرب الباب، الرمز يُرسل يوم الوصول."))
            a.amenities.set(amenities[: 3 + i % 4])
            apts.append(a)
        SeasonalPrice.objects.get_or_create(apartment=apts[3], name="موسم الصيف", defaults=dict(
            start_date=today.replace(month=7, day=1), end_date=today.replace(month=8, day=31),
            price_per_night=Decimal(100)))

        # حجوزات منتهية في الأشهر الماضية لتظهر التقارير
        for k in range(1, 6):
            for j, a in enumerate(apts):
                start = today - timedelta(days=30 * k + j * 3)
                b = Booking.objects.create(guest=guests[(k + j) % 2], apartment=a, check_in=start,
                                           check_out=start + timedelta(days=2 + (j % 3)), guests_count=2,
                                           total_price=a.base_price * (2 + j % 3), deposit=0,
                                           status=Booking.Status.COMPLETED)
                Payment.objects.create(booking=b, amount=b.total_price, kind="rest", method="cash")
                if j % 2 == 0:
                    Review.objects.create(booking=b, rating=4 + (j % 2), comment="إقامة مريحة ونظيفة.")
            Expense.objects.create(apartment=apts[k % 6], description="صيانة سخان", amount=Decimal(25),
                                   paid_by="owner", date=today - timedelta(days=30 * k))

        # حجز حالي وحجز قادم (مع دفع العربون)
        current = Booking.objects.create(guest=guests[0], apartment=apts[0], check_in=today - timedelta(days=1),
                               check_out=today + timedelta(days=2), total_price=Decimal(150),
                               deposit=Decimal(45), status=Booking.Status.CHECKED_IN)
        upcoming = Booking.objects.create(guest=guests[1], apartment=apts[3], check_in=today + timedelta(days=5),
                               check_out=today + timedelta(days=9), total_price=Decimal(260),
                               deposit=Decimal(78), status=Booking.Status.CONFIRMED)
        for b in (current, upcoming):
            Payment.objects.create(booking=b, amount=b.deposit, kind="deposit", method="card", reference="seed")
        Task.objects.filter(due_date__lt=today).update(status="done")
        Task.objects.filter(status="open").update(worker=worker)
        Task.objects.create(apartment=apts[1], kind="cleaning", title="تنظيف بيت القيمرية", due_date=today,
                            worker=worker)
        self.stdout.write(self.style.SUCCESS(
            "Seeded. Users: admin, owner1, owner2, worker1, guest1, guest2 — password: iqama12345"))

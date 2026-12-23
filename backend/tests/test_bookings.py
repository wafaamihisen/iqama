"""اختبارات القواعد الأساسية. التشغيل:  python manage.py test"""
import threading
import unittest
from datetime import date, timedelta
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, connection, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from apartments.models import Apartment
from apartments.pricing import quote
from bookings import services
from bookings.models import Booking
from operations.models import Expense, Task
from operations.reports import owner_statement


def next_weekday(d, wd):
    return d + timedelta(days=(wd - d.weekday()) % 7)


class Base:
    def make(self):
        self.owner = User.objects.create_user("o", password="x", role="owner")
        self.guest = User.objects.create_user("g", password="x", role="guest")
        self.guest2 = User.objects.create_user("g2", password="x", role="guest")
        self.worker = User.objects.create_user("w", password="x", role="worker")
        self.admin = User.objects.create_user("a", password="x", role="admin")
        self.apt = Apartment.objects.create(owner=self.owner, name="A", city="دمشق", address="x",
                                            capacity=4, base_price=Decimal(50), weekend_price=Decimal(70))
        self.d0 = date.today() + timedelta(days=30)

    def book(self, start, nights, guest=None):
        return services.create_booking(guest=guest or self.guest, apartment=self.apt, check_in=start,
                                       check_out=start + timedelta(days=nights))


class BookingRulesTest(Base, TestCase):
    def setUp(self):
        self.make()

    def test_overlap_rejected_by_service(self):           # FR-15
        self.book(self.d0, 3)
        with self.assertRaises(services.BookingConflict):
            self.book(self.d0 + timedelta(days=2), 2, self.guest2)

    @unittest.skipUnless(connection.vendor == "postgresql", "قيد قاعدة البيانات خاص بـ PostgreSQL")
    def test_overlap_rejected_by_database(self):          # NFR-01
        self.book(self.d0, 3)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Booking.objects.create(guest=self.guest2, apartment=self.apt, check_in=self.d0 + timedelta(days=1),
                                   check_out=self.d0 + timedelta(days=4), total_price=1, deposit=0)

    def test_checkout_day_can_start_new_booking(self):    # BR-02
        self.book(self.d0, 3)
        self.assertTrue(self.book(self.d0 + timedelta(days=3), 2, self.guest2).pk)

    def test_cancelled_booking_frees_dates(self):
        b = self.book(self.d0, 3)
        services.cancel_booking(b)
        self.assertTrue(self.book(self.d0, 3, self.guest2).pk)

    def test_price_example_from_srs(self):                 # BR-08, section 5.1
        thursday = next_weekday(self.d0, 3)
        q = quote(self.apt, thursday, thursday + timedelta(days=3))
        self.assertEqual([n["price"] for n in q["nights"]], [50, 70, 70])
        self.assertEqual(q["total"], Decimal("190.00"))
        self.assertEqual(q["deposit"], Decimal("57.00"))

    def test_season_beats_weekend(self):
        thursday = next_weekday(self.d0, 3)
        self.apt.seasons.create(name="عيد", start_date=thursday, end_date=thursday + timedelta(days=5),
                                price_per_night=Decimal(100))
        self.assertEqual(quote(self.apt, thursday, thursday + timedelta(days=2))["total"], Decimal("200.00"))

    def test_refund_policy(self):                           # BR-05..07
        b = self.book(self.d0, 2)
        services.record_payment(b, amount=b.deposit, method="card")
        arrival = timezone.make_aware(timezone.datetime.combine(b.check_in, timezone.datetime.min.time())
                                      .replace(hour=14))
        self.assertEqual(services.refund_amount(b, arrival - timedelta(days=8)), b.deposit)
        self.assertEqual(services.refund_amount(b, arrival - timedelta(days=3)), b.deposit / 2)
        self.assertEqual(services.refund_amount(b, arrival - timedelta(hours=10)), 0)

    def test_pending_expires(self):                         # FR-16
        b = self.book(self.d0, 2)
        self.assertEqual(services.expire_pending(timezone.now() + timedelta(minutes=16)), 1)
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.Status.CANCELLED)

    def test_payment_confirms_and_schedules_cleaning(self):  # FR-23, FR-26
        b = self.book(self.d0, 2)
        services.record_payment(b, amount=b.deposit, method="card")
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.Status.CONFIRMED)
        self.assertTrue(Task.objects.filter(booking=b, kind="cleaning", due_date=b.check_out).exists())

    def test_capacity(self):
        with self.assertRaises(services.BookingError):
            services.create_booking(guest=self.guest, apartment=self.apt, check_in=self.d0,
                                    check_out=self.d0 + timedelta(days=1), guests_count=9)

    def test_owner_statement(self):                         # BR-10
        start = date.today().replace(day=1)
        Booking.objects.create(guest=self.guest, apartment=self.apt, check_in=start,
                               check_out=start + timedelta(days=1), total_price=Decimal(100), deposit=0,
                               status="completed")
        Expense.objects.create(apartment=self.apt, description="x", amount=Decimal(10), paid_by="owner", date=start)
        s = owner_statement(self.owner, start.year, start.month)
        self.assertEqual(s["totals"]["owner_net"], Decimal("70.00"))   # 100 - 20 - 10


class ApiTest(Base, TestCase):
    def setUp(self):
        self.make()
        self.c = APIClient()

    def login(self, user):
        self.c.force_authenticate(user)

    def test_booking_flow_and_conflict(self):
        self.login(self.guest)
        body = {"apartment": self.apt.id, "check_in": self.d0, "check_out": self.d0 + timedelta(days=2)}
        r = self.c.post("/api/bookings/", body, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.login(self.guest2)
        r2 = self.c.post("/api/bookings/", body, format="json")
        self.assertEqual(r2.status_code, 409)
        self.assertEqual(r2.data["code"], "dates_unavailable")

    def test_search_hides_booked_apartment(self):
        self.book(self.d0, 3)
        r = self.c.get("/api/apartments/", {"check_in": self.d0, "check_out": self.d0 + timedelta(days=1)})
        self.assertEqual(r.data["count"], 0)

    def test_owner_cannot_see_guest(self):                   # NFR-06
        self.book(self.d0, 2)
        self.login(self.owner)
        row = self.c.get("/api/bookings/").data["results"][0]
        self.assertNotIn("guest_name", row)
        self.assertNotIn("guest", row)

    def test_guest_sees_only_own(self):
        self.book(self.d0, 2, self.guest2)
        self.login(self.guest)
        self.assertEqual(self.c.get("/api/bookings/").data["count"], 0)

    def test_worker_needs_photo(self):                        # FR-28
        t = Task.objects.create(apartment=self.apt, kind="cleaning", title="t", due_date=date.today(),
                                worker=self.worker)
        self.login(self.worker)
        self.assertEqual(self.c.post(f"/api/tasks/{t.id}/complete/").status_code, 400)
        img = SimpleUploadedFile("p.gif", b"GIF89a\x01\x00\x01\x00\x00\x00\x00;", content_type="image/gif")
        self.assertEqual(self.c.post(f"/api/tasks/{t.id}/complete/", {"photo": img}).status_code, 200)

    def test_guest_cannot_manage_apartments(self):
        self.login(self.guest)
        self.assertEqual(self.c.post("/api/apartments/", {"name": "x"}).status_code, 403)


@unittest.skipUnless(connection.vendor == "postgresql", "SQLite في الاختبارات يعمل في الذاكرة ولا يصلح لاختبار الخيوط")
class ConcurrencyTest(Base, TransactionTestCase):
    """طلبان في اللحظة نفسها على نفس التواريخ: ينجح واحد فقط."""

    def test_simultaneous_requests(self):
        self.make()
        results, barrier = [], threading.Barrier(2)

        def attempt(guest):
            barrier.wait()
            try:
                self.book(self.d0, 3, guest)
                results.append("ok")
            except services.BookingConflict:
                results.append("conflict")
            finally:
                connection.close()

        threads = [threading.Thread(target=attempt, args=(g,)) for g in (self.guest, self.guest2)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(sorted(results), ["conflict", "ok"])


class LateFeaturesTest(Base, TestCase):
    def setUp(self):
        self.make()
        self.c = APIClient()
        self.apt.access_instructions = "الرمز 1234"
        self.apt.save()

    def test_access_instructions_only_after_confirmation(self):
        b = self.book(self.d0, 2)
        self.c.force_authenticate(self.guest)
        self.assertEqual(self.c.get(f"/api/bookings/{b.id}/").data["access_instructions"], "")
        services.record_payment(b, amount=b.deposit, method="card")
        self.assertEqual(self.c.get(f"/api/bookings/{b.id}/").data["access_instructions"], "الرمز 1234")

    def test_public_apartment_hides_private_fields(self):
        data = self.c.get(f"/api/apartments/{self.apt.id}/").data
        for key in ("access_instructions", "company_share", "owner"):
            self.assertNotIn(key, data)

    def test_quick_guest_then_phone_booking(self):          # FR-18
        self.c.force_authenticate(self.admin)
        r = self.c.post("/api/guests/quick/", {"first_name": "سامر", "phone": "0944000111"}, format="json")
        self.assertEqual(r.status_code, 200)
        again = self.c.post("/api/guests/quick/", {"first_name": "سامر", "phone": "0944000111"}, format="json")
        self.assertEqual(again.data["id"], r.data["id"])
        b = self.c.post("/api/bookings/", {"apartment": self.apt.id, "guest": r.data["id"], "check_in": self.d0,
                                           "check_out": self.d0 + timedelta(days=2)}, format="json")
        self.assertEqual(b.status_code, 201, b.data)
        self.assertEqual(b.data["guest"], r.data["id"])

    def test_image_upload_sets_single_main(self):           # FR-07
        self.c.force_authenticate(self.admin)
        gif = b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x00\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
        for name in ("a.gif", "b.gif"):
            img = SimpleUploadedFile(name, gif, content_type="image/gif")
            r = self.c.post(f"/api/apartments/{self.apt.id}/images/", {"image": img, "is_main": "true"})
            self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(self.apt.images.filter(is_main=True).count(), 1)

    def test_guest_reports_issue_creates_repair_task(self):  # FR-29
        b = self.book(self.d0, 2)
        services.record_payment(b, amount=b.deposit, method="card")
        self.c.force_authenticate(self.guest)
        r = self.c.post("/api/maintenance/", {"apartment": self.apt.id, "description": "المكيف لا يعمل"})
        self.assertEqual(r.status_code, 201, r.data)
        self.apt.refresh_from_db()
        self.assertEqual(self.apt.status, "maintenance")
        self.assertTrue(Task.objects.filter(kind="repair", apartment=self.apt).exists())


class CitiesTest(Base, TestCase):
    def test_cities_come_from_active_apartments(self):
        self.make()
        Apartment.objects.create(owner=self.owner, name="B", city="إدلب", address="x", base_price=Decimal(30))
        Apartment.objects.create(owner=self.owner, name="C", city="حمص", address="x", base_price=Decimal(30), is_active=False)
        r = APIClient().get("/api/apartments/cities/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("إدلب", r.data)
        self.assertIn("دمشق", r.data)
        self.assertNotIn("حمص", r.data)          # الشقة الموقوفة لا تُظهر مدينتها
        self.assertEqual(len(r.data), len(set(r.data)))


class QuoteTest(Base, TestCase):
    def setUp(self):
        self.make()
        self.c = APIClient()

    def test_quote_on_booked_dates_says_unavailable(self):
        self.book(self.d0, 3)
        r = self.c.get(f"/api/apartments/{self.apt.id}/quote/",
                       {"check_in": self.d0, "check_out": self.d0 + timedelta(days=10)})
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.data["code"], "dates_unavailable")

    def test_quote_and_calendar_ignore_search_filters(self):
        self.book(self.d0, 3)
        free = self.d0 + timedelta(days=5)
        r = self.c.get(f"/api/apartments/{self.apt.id}/quote/", {"check_in": free, "check_out": free + timedelta(days=2)})
        self.assertEqual(r.status_code, 200)
        r = self.c.get(f"/api/apartments/{self.apt.id}/calendar/", {"check_in": self.d0, "check_out": free})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data), 1)


def tiny_gif(name="p.gif"):
    return SimpleUploadedFile(name, b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x00\x00\x00\x00\x00,"
                                    b"\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;", content_type="image/gif")


class EditingTest(Base, TestCase):
    """المدير يعدّل الشقق وصورها ومدنها، ولا يمحو التشغيل التالي تعديلاته."""

    def setUp(self):
        self.make()
        self.c = APIClient()
        self.c.force_authenticate(self.admin)

    def test_upload_several_photos_first_becomes_main(self):
        r = self.c.post(f"/api/apartments/{self.apt.id}/images/", {"image": [tiny_gif("a.gif"), tiny_gif("b.gif")]})
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(len(r.data), 2)
        self.assertEqual(self.apt.images.filter(is_main=True).count(), 1)
        self.assertTrue(r.data[0]["is_main"])          # الرئيسية تأتي أولاً

    def test_make_main_and_delete_main_promotes_next(self):
        self.c.post(f"/api/apartments/{self.apt.id}/images/", {"image": [tiny_gif("a.gif"), tiny_gif("b.gif")]})
        first, second = self.apt.images.order_by("id")
        self.assertEqual(self.c.post(f"/api/apartment-images/{second.id}/make_main/").status_code, 200)
        second.refresh_from_db(); first.refresh_from_db()
        self.assertTrue(second.is_main); self.assertFalse(first.is_main)
        self.assertEqual(self.c.delete(f"/api/apartment-images/{second.id}/").status_code, 204)
        first.refresh_from_db()
        self.assertTrue(first.is_main)

    def test_guest_cannot_manage_photos(self):
        self.c.force_authenticate(self.guest)
        self.assertEqual(self.c.post(f"/api/apartments/{self.apt.id}/images/", {"image": tiny_gif()}).status_code, 403)

    def test_rename_city_everywhere(self):
        Apartment.objects.create(owner=self.owner, name="B", city="دمشق", address="x", base_price=Decimal(30))
        r = self.c.post("/api/apartments/rename_city/", {"old": "دمشق", "new": "دمشق القديمة"}, format="json")
        self.assertEqual(r.data["changed"], 2)
        self.assertFalse(Apartment.objects.filter(city="دمشق").exists())
        cities = self.c.get("/api/apartments/cities/?all=1").data
        self.assertEqual(cities, [{"name": "دمشق القديمة", "count": 2, "active": 2}])

    def test_edit_apartment_specs(self):
        r = self.c.patch(f"/api/apartments/{self.apt.id}/", {"capacity": 6, "base_price": "65.00", "city": "حمص"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.apt.refresh_from_db()
        self.assertEqual((self.apt.capacity, self.apt.base_price, self.apt.city), (6, Decimal("65.00"), "حمص"))

    def test_seed_never_overwrites_edits(self):
        from django.core.management import call_command
        Apartment.objects.all().delete()                   # قاعدة فارغة، كأول تشغيل
        call_command("seed", verbosity=0)
        apt = Apartment.objects.get(name="شقة الياسمين")
        apt.name, apt.capacity = "شقة الياسمين الجديدة", 9
        apt.save()
        apt.amenities.clear()
        count = Apartment.objects.count()
        call_command("seed", verbosity=0)                  # تشغيل start.bat مرة ثانية
        apt.refresh_from_db()
        self.assertEqual((apt.name, apt.capacity, apt.amenities.count()), ("شقة الياسمين الجديدة", 9, 0))
        self.assertEqual(Apartment.objects.count(), count)

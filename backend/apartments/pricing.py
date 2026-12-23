"""حساب السعر وفق القاعدة BR-08: الموسم ← نهاية الأسبوع ← السعر الأساسي."""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings


@dataclass
class Night:
    day: date
    rule: str      # season | weekend | base
    price: Decimal


def nightly_breakdown(apartment, check_in: date, check_out: date) -> list[Night]:
    seasons = list(apartment.seasons.filter(start_date__lt=check_out, end_date__gte=check_in))
    weekend_days = settings.IQAMA["WEEKEND_DAYS"]
    nights, day = [], check_in
    while day < check_out:
        season = next((s for s in seasons if s.start_date <= day <= s.end_date), None)
        if season:
            nights.append(Night(day, "season", season.price_per_night))
        elif apartment.weekend_price and day.weekday() in weekend_days:
            nights.append(Night(day, "weekend", apartment.weekend_price))
        else:
            nights.append(Night(day, "base", apartment.base_price))
        day += timedelta(days=1)
    return nights


def money(value) -> Decimal:
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def quote(apartment, check_in: date, check_out: date) -> dict:
    nights = nightly_breakdown(apartment, check_in, check_out)
    total = money(sum(n.price for n in nights))
    deposit = money(total * Decimal(str(settings.IQAMA["DEPOSIT_RATE"])))
    return {
        "nights": [{"date": n.day, "rule": n.rule, "price": n.price} for n in nights],
        "total": total,
        "deposit": deposit,
    }


def suggest_price(apartment, today: date | None = None) -> dict:
    """FR-22 (نسخة أولى قائمة على قواعد): نسبة الإشغال في آخر 30 يوماً تحدد التعديل.
    يمكن استبدالها لاحقاً بنموذج scikit-learn بنفس المدخلات والمخرجات."""
    from bookings.models import Booking

    today = today or date.today()
    start = today - timedelta(days=30)
    booked = 0
    for b in apartment.bookings.filter(status__in=Booking.ACTIVE_OR_DONE,
                                       check_out__gt=start, check_in__lt=today):
        booked += (min(b.check_out, today) - max(b.check_in, start)).days
    occupancy = booked / 30
    if occupancy >= 0.85:
        factor, reason = Decimal("1.15"), "high_demand"
    elif occupancy >= 0.60:
        factor, reason = Decimal("1.05"), "good_demand"
    elif occupancy < 0.30:
        factor, reason = Decimal("0.90"), "low_demand"
    else:
        factor, reason = Decimal("1.00"), "stable"
    return {
        "occupancy_30d": round(occupancy, 2),
        "current_price": apartment.base_price,
        "suggested_price": money(apartment.base_price * factor),
        "reason": reason,
    }

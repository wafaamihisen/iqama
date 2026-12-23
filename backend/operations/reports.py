"""التقارير وكشوف المالكين (FR-32, FR-33, FR-38).
قاعدة الاحتساب: دخل الحجز يُحسب في شهر المغادرة للحجوزات المنتهية."""
import calendar
import io
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Sum

from apartments.models import Apartment
from apartments.pricing import money
from bookings.models import Booking

from .models import Expense

ZERO = Decimal("0.00")


def month_bounds(year: int, month: int):
    first = date(year, month, 1)
    return first, first + timedelta(days=calendar.monthrange(year, month)[1])


def booked_nights(apartment, start: date, end: date) -> int:
    total = 0
    for b in apartment.bookings.filter(status__in=Booking.ACTIVE_OR_DONE, check_in__lt=end, check_out__gt=start):
        total += (min(b.check_out, end) - max(b.check_in, start)).days
    return total


def apartment_month(apartment, year, month) -> dict:
    start, end = month_bounds(year, month)
    income = apartment.bookings.filter(status=Booking.Status.COMPLETED, check_out__gte=start,
                                       check_out__lt=end).aggregate(s=Sum("total_price"))["s"] or ZERO
    exp = apartment.expenses.filter(date__gte=start, date__lt=end)
    owner_exp = exp.filter(paid_by=Expense.PaidBy.OWNER).aggregate(s=Sum("amount"))["s"] or ZERO
    company_exp = exp.filter(paid_by=Expense.PaidBy.COMPANY).aggregate(s=Sum("amount"))["s"] or ZERO
    share = money(income * apartment.company_share)
    nights = booked_nights(apartment, start, end)
    return {
        "apartment_id": apartment.id,
        "apartment": apartment.name,
        "income": money(income),
        "company_share": share,
        "owner_expenses": money(owner_exp),
        "company_expenses": money(company_exp),
        "owner_net": money(income - share - owner_exp),          # BR-10
        "company_profit": money(share - company_exp),
        "booked_nights": nights,
        "occupancy": round(nights / (end - start).days, 2),
    }


def owner_statement(owner, year, month) -> dict:
    rows = [apartment_month(a, year, month) for a in owner.apartments.all()]
    return {
        "owner": str(owner), "year": year, "month": month, "apartments": rows,
        "totals": {k: money(sum(r[k] for r in rows)) if rows else ZERO
                   for k in ("income", "company_share", "owner_expenses", "owner_net")},
    }


def company_report(year, month) -> dict:
    rows = [apartment_month(a, year, month) for a in Apartment.objects.all()]
    rows.sort(key=lambda r: r["income"], reverse=True)
    n = len(rows) or 1
    return {
        "year": year, "month": month,
        "occupancy_avg": round(sum(r["occupancy"] for r in rows) / n, 2),
        "income": money(sum(r["income"] for r in rows)) if rows else ZERO,
        "company_profit": money(sum(r["company_profit"] for r in rows)) if rows else ZERO,
        "top_apartments": rows[:5],
        "apartments": rows,
    }


def monthly_series(months=6, today=None) -> list:
    today = today or date.today()
    y, m, out = today.year, today.month, []
    for _ in range(months):
        r = company_report(y, m)
        out.append({"month": f"{y}-{m:02d}", "income": r["income"],
                    "company_profit": r["company_profit"], "occupancy": r["occupancy_avg"]})
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return list(reversed(out))


def statement_pdf(statement: dict) -> bytes:
    """كشف المالك PDF (العناوين بالإنجليزية لتجنب مشاكل تشكيل الحروف العربية في reportlab)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="Owner statement")
    st = getSampleStyleSheet()
    head = ["Apartment", "Income", "Company share", "Owner expenses", "Owner net", "Occupancy"]
    body = [[r["apartment"], r["income"], r["company_share"], r["owner_expenses"], r["owner_net"],
             f"{int(r['occupancy'] * 100)}%"] for r in statement["apartments"]]
    t = statement["totals"]
    body.append(["Total", t["income"], t["company_share"], t["owner_expenses"], t["owner_net"], ""])
    table = Table([head] + [[str(c) for c in row] for row in body], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E5E4E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B9C2BE")),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
    ]))
    doc.build([
        Paragraph("Iqama - Monthly owner statement", st["Title"]),
        Paragraph(f"Owner: {statement['owner']} &nbsp;&nbsp; Period: {statement['year']}-{statement['month']:02d}",
                  st["Normal"]),
        Spacer(1, 16), table, Spacer(1, 12),
        Paragraph("Owner net = income - company share - expenses paid by the owner.", st["Italic"]),
    ])
    return buf.getvalue()

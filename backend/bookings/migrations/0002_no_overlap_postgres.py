"""NFR-01: قيد يمنع حجزين نشطين متداخلين لنفس الشقة داخل قاعدة البيانات نفسها.
يُطبَّق على PostgreSQL فقط. مع SQLite يبقى المنع في الكود (bookings/services.py)."""
from django.db import migrations

ADD = """
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE bookings_booking
ADD CONSTRAINT no_overlapping_bookings
EXCLUDE USING gist (
    apartment_id WITH =,
    daterange(check_in, check_out, '[)') WITH &&
)
WHERE (status IN ('pending', 'confirmed', 'checked_in'));
"""
DROP = "ALTER TABLE bookings_booking DROP CONSTRAINT IF EXISTS no_overlapping_bookings;"


def forwards(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(ADD)


def backwards(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(DROP)


class Migration(migrations.Migration):
    dependencies = [("bookings", "0001_initial")]
    operations = [migrations.RunPython(forwards, backwards)]

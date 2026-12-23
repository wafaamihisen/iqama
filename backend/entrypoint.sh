#!/bin/sh
set -e
# ينتظر قاعدة البيانات ثم يطبق الترحيلات قبل تشغيل الخادم
until python -c "import psycopg2,os;psycopg2.connect(host=os.getenv('POSTGRES_HOST','db'),dbname=os.getenv('POSTGRES_DB'),user=os.getenv('POSTGRES_USER'),password=os.getenv('POSTGRES_PASSWORD'))" 2>/dev/null; do
  echo "waiting for database..."; sleep 2
done
if [ "$RUN_MIGRATIONS" = "1" ]; then
  python manage.py migrate --noinput
  python manage.py collectstatic --noinput -v0
  [ "$SEED_DEMO" = "1" ] && python manage.py seed
fi
exec "$@"

# Celery اختياري: النسخة الخفيفة تعمل بدونه
try:
    from .celery import app as celery_app
    __all__ = ("celery_app",)
except ImportError:
    pass

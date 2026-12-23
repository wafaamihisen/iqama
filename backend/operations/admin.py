from django.contrib import admin

from .models import Expense, MaintenanceReport, Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ["title", "kind", "apartment", "worker", "due_date", "status"]
    list_filter = ["kind", "status"]


admin.site.register(MaintenanceReport)
admin.site.register(Expense)

from rest_framework import serializers

from .models import Expense, MaintenanceReport, Task


class TaskSerializer(serializers.ModelSerializer):
    apartment_name = serializers.CharField(source="apartment.name", read_only=True)
    address = serializers.CharField(source="apartment.address", read_only=True)
    worker_name = serializers.CharField(source="worker.__str__", read_only=True, default=None)

    class Meta:
        model = Task
        fields = ["id", "apartment", "apartment_name", "address", "booking", "worker", "worker_name",
                  "kind", "title", "due_date", "status", "photo", "done_at"]
        read_only_fields = ["status", "photo", "done_at"]


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenanceReport
        fields = ["id", "apartment", "description", "photo", "task", "created_at"]
        read_only_fields = ["task"]


class ExpenseSerializer(serializers.ModelSerializer):
    apartment_name = serializers.CharField(source="apartment.name", read_only=True)

    class Meta:
        model = Expense
        fields = ["id", "apartment", "apartment_name", "description", "amount", "paid_by", "date"]

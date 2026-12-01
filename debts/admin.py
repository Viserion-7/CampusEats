from django.contrib import admin
from .models import DebtTransaction


@admin.register(DebtTransaction)
class DebtTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "student",
        "restaurant",
        "transaction_type",
        "amount",
        "payment_method",
        "recorded_by",
        "created_at",
    )

    list_filter = (
        "transaction_type",
        "restaurant",
        "payment_method",
        "created_at",
    )

    search_fields = (
        "student__username",
        "student__first_name",
        "student__last_name",
        "student__student_id",
        "restaurant__name",
    )

    readonly_fields = ("created_at",)

    ordering = ("-created_at",)
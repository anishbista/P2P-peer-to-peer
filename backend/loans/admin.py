from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import Instalment, Loan


@admin.register(Loan)
class LoanAdmin(ReadOnlyAdmin):
    list_display = ["id", "borrower", "amount", "rate_pct", "term_months", "status", "paid_out_on"]
    list_filter = ["status"]
    list_select_related = ["borrower"]
    search_fields = ["borrower__username"]


@admin.register(Instalment)
class InstalmentAdmin(ReadOnlyAdmin):
    list_display = ["loan", "number", "due_date", "principal", "interest"]
    list_select_related = ["loan"]
    search_fields = ["loan__borrower__username"]

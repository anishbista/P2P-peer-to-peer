from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import BankMessage, LenderPart, LenderShare, MoneyMove, Repayment


@admin.register(MoneyMove)
class MoneyMoveAdmin(ReadOnlyAdmin):
    list_display = ["id", "kind", "person", "amount", "status", "asked_on", "ended_on"]
    list_filter = ["kind", "status"]
    list_select_related = ["person"]
    search_fields = ["person__username"]


@admin.register(BankMessage)
class BankMessageAdmin(ReadOnlyAdmin):
    list_display = ["at", "service", "key", "succeeded", "amount", "outcome"]
    list_filter = ["service", "outcome", "succeeded"]
    search_fields = ["key"]


@admin.register(LenderShare)
class LenderShareAdmin(ReadOnlyAdmin):
    list_display = ["loan", "lender", "amount"]
    list_select_related = ["loan", "lender"]
    search_fields = ["lender__username"]


@admin.register(Repayment)
class RepaymentAdmin(ReadOnlyAdmin):
    list_display = ["loan", "instalment", "principal", "interest", "made_on"]
    list_select_related = ["loan", "instalment__loan"]
    search_fields = ["loan__borrower__username"]


@admin.register(LenderPart)
class LenderPartAdmin(ReadOnlyAdmin):
    list_display = ["repayment", "share", "principal", "interest"]
    list_select_related = ["repayment", "share__loan"]
    search_fields = ["share__lender__username"]

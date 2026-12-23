from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import BorrowRequest, LendRequest, StatusChange


@admin.register(BorrowRequest)
class BorrowRequestAdmin(ReadOnlyAdmin):
    list_display = ["id", "user", "amount", "term_months", "status", "rate_pct", "asked_on"]
    list_filter = ["status"]
    list_select_related = ["user"]
    search_fields = ["user__username", "purpose"]


@admin.register(LendRequest)
class LendRequestAdmin(ReadOnlyAdmin):
    list_display = ["id", "user", "amount", "lowest_grade", "longest_term_months", "status"]
    list_filter = ["status", "lowest_grade"]
    list_select_related = ["user"]
    search_fields = ["user__username"]


@admin.register(StatusChange)
class StatusChangeAdmin(ReadOnlyAdmin):
    list_display = ["at", "borrow_request", "lend_request", "old", "new", "actor", "note"]
    list_filter = ["new"]
    list_select_related = ["borrow_request", "lend_request"]
    search_fields = ["actor"]

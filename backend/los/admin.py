from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import (
    BorrowRequest,
    LendRequest,
    LimitCheck,
    Question,
    RequestDocument,
    StatusChange,
)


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


@admin.register(LimitCheck)
class LimitCheckAdmin(ReadOnlyAdmin):
    list_display = ["id", "user", "decision"]
    list_select_related = ["user", "decision"]
    search_fields = ["user__username"]


@admin.register(StatusChange)
class StatusChangeAdmin(ReadOnlyAdmin):
    list_display = ["at", "borrow_request", "lend_request", "old", "new", "actor", "note"]
    list_filter = ["new"]
    list_select_related = ["borrow_request", "lend_request"]
    search_fields = ["actor"]


@admin.register(Question)
class QuestionAdmin(ReadOnlyAdmin):
    list_display = ["id", "borrow_request", "lend_request", "asked_by", "asked_on", "answered_on"]
    list_select_related = ["borrow_request", "lend_request"]
    search_fields = ["asked_by"]


@admin.register(RequestDocument)
class RequestDocumentAdmin(ReadOnlyAdmin):
    """The file opens only in the portal, which records who opened it."""

    list_display = ["id", "question", "kind", "added_at"]
    list_filter = ["kind"]
    list_select_related = ["question"]
    search_fields = ["question__asked_by"]
    exclude = ["file"]

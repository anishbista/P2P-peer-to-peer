from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import MockMifosRecord, OutboxItem


@admin.register(OutboxItem)
class OutboxItemAdmin(ReadOnlyAdmin):
    """To send an item again, use "Try again" on the portal's Mifos page."""

    list_display = ["id", "action", "status", "attempts", "next_try_at", "sent_at", "last_error"]
    list_filter = ["status", "action"]
    search_fields = ["key", "action"]


@admin.register(MockMifosRecord)
class MockMifosRecordAdmin(ReadOnlyAdmin):
    list_display = ["kind", "reference", "data", "created_at"]
    list_filter = ["kind"]
    search_fields = ["reference"]

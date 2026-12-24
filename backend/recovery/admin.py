from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import LossRecord, WriteOff


@admin.register(WriteOff)
class WriteOffAdmin(ReadOnlyAdmin):
    list_display = ["loan", "amount", "status", "asked_by", "asked_on", "decided_by", "decided_on"]
    list_filter = ["status"]
    list_select_related = ["loan", "asked_by", "decided_by"]
    search_fields = ["loan__borrower__username"]


@admin.register(LossRecord)
class LossRecordAdmin(ReadOnlyAdmin):
    list_display = ["write_off", "share", "amount"]
    list_select_related = ["write_off__loan", "share__loan"]
    search_fields = ["share__lender__username"]

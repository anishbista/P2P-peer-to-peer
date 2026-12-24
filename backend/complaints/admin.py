from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import Complaint


@admin.register(Complaint)
class ComplaintAdmin(ReadOnlyAdmin):
    list_display = ["id", "user", "topic", "status", "sent_on", "due_on", "answered_on"]
    list_filter = ["status", "topic"]
    list_select_related = ["user"]
    search_fields = ["user__username"]

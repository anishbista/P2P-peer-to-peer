from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(ReadOnlyAdmin):
    list_display = ["id", "user", "code", "sent_on", "read_at"]
    list_filter = ["code"]
    list_select_related = ["user"]
    search_fields = ["user__username"]

from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import PaymentAccount


@admin.register(PaymentAccount)
class PaymentAccountAdmin(ReadOnlyAdmin):
    """The whole number is not shown here."""

    list_display = ["id", "user", "provider_name", "ending", "added_on", "replaced_on"]
    list_filter = ["kind", "provider"]
    list_select_related = ["user"]
    search_fields = ["user__username"]
    exclude = ["number"]
    readonly_fields = ["ending"]

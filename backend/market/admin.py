from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import Listing, Pledge


@admin.register(Listing)
class ListingAdmin(ReadOnlyAdmin):
    list_display = ["id", "request", "opened_on", "open_until"]
    list_select_related = ["request"]
    search_fields = ["request__user__username", "request__purpose"]


@admin.register(Pledge)
class PledgeAdmin(ReadOnlyAdmin):
    list_display = ["id", "listing", "lender", "amount", "status", "pledged_on", "ended_on"]
    list_filter = ["status"]
    list_select_related = ["listing", "lender"]
    search_fields = ["lender__username"]

from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import (
    Consent,
    MifosCustomer,
    MockBalance,
    MockFailure,
    MockMifosRecord,
    MockPayment,
    MockPerson,
    OutboxItem,
    ServiceCall,
)


@admin.register(OutboxItem)
class OutboxItemAdmin(ReadOnlyAdmin):
    """To send an item again, use "Try again" on the portal's Mifos page."""

    list_display = ["id", "action", "status", "attempts", "next_try_at", "sent_at", "last_error"]
    list_filter = ["status", "action"]
    search_fields = ["key", "action"]


@admin.register(MifosCustomer)
class MifosCustomerAdmin(ReadOnlyAdmin):
    list_display = ["user", "client_id", "mode", "created_at"]
    list_filter = ["mode"]
    list_select_related = ["user"]
    search_fields = ["user__username"]


@admin.register(MockMifosRecord)
class MockMifosRecordAdmin(ReadOnlyAdmin):
    list_display = ["kind", "reference", "data", "created_at"]
    list_filter = ["kind"]
    search_fields = ["reference"]


@admin.register(Consent)
class ConsentAdmin(ReadOnlyAdmin):
    list_display = ["user", "service", "purpose", "agreed_at"]
    list_filter = ["service"]
    list_select_related = ["user"]
    search_fields = ["user__username"]


@admin.register(ServiceCall)
class ServiceCallAdmin(ReadOnlyAdmin):
    list_display = ["user", "service", "outcome", "at"]
    list_filter = ["service", "outcome"]
    list_select_related = ["user"]
    search_fields = ["user__username"]


@admin.register(MockPerson)
class MockPersonAdmin(ReadOnlyAdmin):
    list_display = ["code", "user", "registered_name", "nid_number"]
    list_select_related = ["user"]
    search_fields = ["code", "registered_name", "user__username"]


@admin.register(MockFailure)
class MockFailureAdmin(ReadOnlyAdmin):
    """Switch failures on the portal's Demo tools page."""

    list_display = ["service", "failure"]


@admin.register(MockPayment)
class MockPaymentAdmin(ReadOnlyAdmin):
    list_display = ["service", "key", "payer", "payee", "amount", "succeeded", "message_on"]
    list_filter = ["service", "succeeded"]
    search_fields = ["key", "payer", "payee"]


@admin.register(MockBalance)
class MockBalanceAdmin(ReadOnlyAdmin):
    """Set a balance on the portal's Bank balances page."""

    list_display = ["user", "amount", "set_by", "created_at"]
    list_select_related = ["user"]
    search_fields = ["user__username"]

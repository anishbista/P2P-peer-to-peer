from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import Agreement, Signature


@admin.register(Agreement)
class AgreementAdmin(ReadOnlyAdmin):
    """The file opens only in the portal, which records who opened it."""

    list_display = ["id", "request", "sign_until", "made_on", "fingerprint"]
    list_select_related = ["request"]
    search_fields = ["request__user__username", "fingerprint"]
    exclude = ["file"]


@admin.register(Signature)
class SignatureAdmin(ReadOnlyAdmin):
    list_display = ["id", "agreement", "number", "signer", "signed_at"]
    list_select_related = ["agreement", "signer"]
    search_fields = ["signer__username"]

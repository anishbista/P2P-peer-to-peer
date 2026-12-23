from django import forms
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from core.admin import AuditedAdmin

from . import services
from .exceptions import RegistrationError
from .models import (
    Application,
    FaceCheck,
    IncomeDetail,
    NidDocument,
    OtpRequest,
    PersonalDetail,
    TdsCertificate,
)


def checked_form(check, required=()):
    """A form that applies the same service check as the app and the portal."""

    class CheckedForm(forms.ModelForm):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            for name in required:
                if name in self.fields:  # absent for staff who may only view
                    self.fields[name].required = True

        def clean(self):
            super().clean()
            if not self.errors:
                try:
                    check(self.cleaned_data)
                except RegistrationError as error:
                    raise forms.ValidationError(error.message) from error
            return self.cleaned_data

    return CheckedForm


@admin.register(Application)
class ApplicationAdmin(AuditedAdmin):
    list_display = ["user", "status", "submitted_at", "reviewed_by", "created_at"]
    list_filter = ["status"]
    list_select_related = ["user", "reviewed_by"]
    search_fields = ["user__username", "personal__first_name", "personal__last_name"]
    autocomplete_fields = ["user"]
    # The status changes only through the services: use Approve / Reject in the portal.
    readonly_fields = [
        "status",
        "portal_page",
        "submitted_at",
        "reviewed_by",
        "reviewed_at",
        "rejection_reason",
        "created_at",
        "updated_at",
    ]

    def audit_target(self, application):
        return services.audit_name(application)

    @admin.display(description="Approve or reject")
    def portal_page(self, application):
        if application.pk is None:
            return "-"
        return format_html(
            '<a href="{}">Open in the portal</a>', reverse("portal:user", args=[application.pk])
        )


class DetailAdmin(AuditedAdmin):
    """Shared by the records that belong to one application."""

    list_select_related = ["application__user"]
    search_fields = ["application__user__username"]
    autocomplete_fields = ["application"]

    def audit_target(self, record):
        return services.audit_name(record.application)


class PhotoAdmin(DetailAdmin):
    """Uploads a photo when adding; afterwards links to the portal's staff-only photo page."""

    photo_field = ""
    photo_kind = ""

    def get_exclude(self, request, obj=None):
        return [self.photo_field] if obj else []

    def get_readonly_fields(self, request, obj=None):
        return ["photo"] if obj else []

    @admin.display(description="Photo")
    def photo(self, record):
        url = reverse("portal:photo", args=[record.application_id, self.photo_kind])
        return format_html('<a href="{}" target="_blank">View photo</a>', url)


@admin.register(PersonalDetail)
class PersonalDetailAdmin(DetailAdmin):
    form = checked_form(services.check_personal)
    list_display = ["application", "full_name", "province", "district"]
    list_filter = ["province", "gender"]
    search_fields = ["application__user__username", "first_name", "last_name"]


@admin.register(NidDocument)
class NidDocumentAdmin(PhotoAdmin):
    form = checked_form(services.check_nid, required=["date_of_birth"])
    photo_field, photo_kind = "front_image", "nid"
    list_display = ["application", "full_name", "nid_number", "confirmed_at"]
    search_fields = ["application__user__username", "full_name", "nid_number"]


@admin.register(FaceCheck)
class FaceCheckAdmin(PhotoAdmin):
    photo_field, photo_kind = "selfie", "face"
    list_display = ["application", "verified_at"]


@admin.register(IncomeDetail)
class IncomeDetailAdmin(DetailAdmin):
    form = checked_form(services.check_income)
    list_display = ["application", "source", "organization", "monthly_income"]
    list_filter = ["source"]


@admin.register(TdsCertificate)
class TdsCertificateAdmin(PhotoAdmin):
    form = checked_form(services.check_tds, required=["pan", "gross_income", "tax_deducted"])
    photo_field, photo_kind = "image", "tds"
    list_display = ["application", "fiscal_year", "employer", "gross_income", "confirmed_at"]


@admin.register(OtpRequest)
class OtpRequestAdmin(AuditedAdmin):
    """A log: codes are created by the app. The hash of the code is not shown."""

    list_display = ["phone", "created_at", "expires_at", "attempts", "consumed_at"]
    search_fields = ["phone"]
    exclude = ["code_hash"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

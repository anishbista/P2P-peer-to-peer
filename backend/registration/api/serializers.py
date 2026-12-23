from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from core.services import roles_of
from registration import services
from registration.models import (
    Application,
    IncomeDetail,
    NidDocument,
    PersonalDetail,
    TdsCertificate,
)


class OtpRequestSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    terms_accepted = serializers.BooleanField()


class OtpSentSerializer(serializers.Serializer):
    phone = serializers.CharField()
    expires_at = serializers.DateTimeField()


class OtpVerifySerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    code = serializers.CharField(max_length=6)


class PersonalSerializer(serializers.ModelSerializer):
    ward = serializers.IntegerField(min_value=1, max_value=33)

    class Meta:
        model = PersonalDetail
        exclude = ["id", "application"]


class NidUploadSerializer(serializers.Serializer):
    front_image = serializers.ImageField()


class NidSerializer(serializers.ModelSerializer):
    class Meta:
        model = NidDocument
        exclude = ["id", "application", "front_image", "confirmed_at"]
        extra_kwargs = {
            name: {"required": True, "allow_blank": False}
            for name in [
                "nid_number",
                "full_name",
                "gender",
                "citizenship_number",
                "permanent_address",
                "father_name",
                "mother_name",
            ]
        } | {"date_of_birth": {"required": True, "allow_null": False}}


class NidConfirmSerializer(NidSerializer):
    consent = serializers.BooleanField(
        help_text="The user agrees that these details are compared with the National ID register."
    )


class FaceSerializer(serializers.Serializer):
    selfie = serializers.ImageField()


class IncomeSerializer(serializers.ModelSerializer):
    class Meta:
        model = IncomeDetail
        exclude = ["id", "application"]


class TdsUploadSerializer(serializers.Serializer):
    image = serializers.ImageField()


class TdsSerializer(serializers.ModelSerializer):
    fiscal_year = serializers.RegexField(r"^[0-9]{4}/[0-9]{2}$")

    class Meta:
        model = TdsCertificate
        exclude = ["id", "application", "image", "confirmed_at"]
        extra_kwargs = {
            "employer": {"required": True, "allow_blank": False},
            "pan": {"required": True, "allow_blank": False},
            "gross_income": {"required": True, "allow_null": False},
            "tax_deducted": {"required": True, "allow_null": False},
        }


class SubmitSerializer(serializers.Serializer):
    declaration_accepted = serializers.BooleanField()


class BiometricSerializer(serializers.Serializer):
    enabled = serializers.BooleanField()


class ApplicationSerializer(serializers.ModelSerializer):
    """The whole registration state. Every step returns it, so the app never has to refetch."""

    phone = serializers.CharField(source="user.username")
    has_password = serializers.BooleanField(source="user.has_usable_password")
    roles = serializers.SerializerMethodField()
    current_step = serializers.SerializerMethodField()
    completed_steps = serializers.SerializerMethodField()
    personal = serializers.SerializerMethodField()
    nid = serializers.SerializerMethodField()
    income = serializers.SerializerMethodField()
    tds = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            "phone",
            "status",
            "current_step",
            "completed_steps",
            "personal",
            "nid",
            "income",
            "tds",
            "tds_skipped",
            "biometric_enabled",
            "rejection_reason",
            "has_password",
            "roles",
        ]

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_roles(self, application):
        """Borrower, Lender, both, or none before approval."""
        return sorted(roles_of(application.user))

    @extend_schema_field(serializers.ChoiceField(choices=[*services.STEPS, "done"]))
    def get_current_step(self, application):
        return services.current_step(application)

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_completed_steps(self, application):
        return [step for step, done in services.completed_steps(application).items() if done]

    def _related(self, application, name, serializer):
        record = getattr(application, name, None)
        return serializer(record).data if record is not None else None

    @extend_schema_field(PersonalSerializer(allow_null=True))
    def get_personal(self, application):
        return self._related(application, "personal", PersonalSerializer)

    @extend_schema_field(NidSerializer(allow_null=True))
    def get_nid(self, application):
        return self._related(application, "nid", NidSerializer)

    @extend_schema_field(IncomeSerializer(allow_null=True))
    def get_income(self, application):
        return self._related(application, "income", IncomeSerializer)

    @extend_schema_field(TdsSerializer(allow_null=True))
    def get_tds(self, application):
        return self._related(application, "tds", TdsSerializer)


class SessionSerializer(serializers.Serializer):
    token = serializers.CharField()
    registration = ApplicationSerializer()

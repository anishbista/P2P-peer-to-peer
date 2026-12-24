from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from los.api.serializers import money
from market.api.serializers import STAGE_HELP, ProblemSerializer


class SignerSerializer(serializers.Serializer):
    """Nobody's name: signers know each other only by number."""

    number = serializers.IntegerField(help_text="0 is the borrower. Lenders are 1, 2, 3...")
    is_me = serializers.SerializerMethodField()
    amount = money(
        source="pledge.amount", default=None, allow_null=True, help_text="Null for the borrower."
    )
    signed_on = serializers.DateField(allow_null=True)

    def get_is_me(self, signature) -> bool:
        return signature.pk == self.context["mine"].pk


class AgreementSerializer(serializers.Serializer):
    id = serializers.UUIDField(source="agreement.pk")
    stage = serializers.CharField(source="agreement.request.status", help_text=STAGE_HELP)
    first_name = serializers.CharField(
        source="agreement.request.user.registration.personal.first_name",
        help_text="Of the borrower.",
    )
    amount = money(source="agreement.request.amount")
    sign_until = serializers.DateField(source="agreement.sign_until")
    is_ready = serializers.SerializerMethodField(help_text="False until the file is made.")
    fingerprint = serializers.CharField(
        source="agreement.fingerprint", help_text="SHA-256 of the file. Send it when signing."
    )
    my_number = serializers.IntegerField(source="mine.number")
    signed_on = serializers.DateField(source="mine.signed_on", allow_null=True)
    can_sign = serializers.BooleanField()
    problem = ProblemSerializer(allow_null=True, help_text="Why this person cannot sign now.")
    signers = serializers.SerializerMethodField()

    def get_is_ready(self, view) -> bool:
        return bool(view.agreement.fingerprint)

    @extend_schema_field(SignerSerializer(many=True))
    def get_signers(self, view) -> list:
        context = {"mine": view.mine}
        return SignerSerializer(view.signatures, many=True, context=context).data


class CodeSentSerializer(serializers.Serializer):
    sent = serializers.BooleanField()


class SignInputSerializer(serializers.Serializer):
    code = serializers.RegexField(r"^[0-9]{6}$")
    fingerprint = serializers.RegexField(
        r"^[0-9a-f]{64}$", help_text="Of the file the user has read."
    )
    has_read = serializers.BooleanField(help_text="The user has read the agreement.")

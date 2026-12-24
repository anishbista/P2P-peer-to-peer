from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from core.setting_fields import GRADES
from los.api.serializers import money, percent
from market import services
from market.models import Listing, Pledge
from money.api.serializers import PaymentSerializer
from money.services import share_payment

STAGE_HELP = "Status of the borrower's request: LISTED while lenders can pledge."


class FilterSerializer(serializers.Serializer):
    lowest_grade = serializers.ChoiceField(
        choices=GRADES, required=False, help_text="This grade and better ones."
    )
    most = money(required=False, min_value=0, help_text="Loans of at most this amount.")
    longest = serializers.IntegerField(
        required=False, min_value=1, max_value=1000, help_text="Loans of at most this many months."
    )


class ListingSerializer(serializers.ModelSerializer):
    """What lenders may know. Never the last name, phone, address, ID, income or score."""

    first_name = serializers.CharField(source="request.user.registration.personal.first_name")
    purpose = serializers.CharField(source="request.purpose")
    grade = serializers.CharField(source="request.decision.grade")
    amount = money(source="request.amount")
    left = serializers.SerializerMethodField(help_text="What is not pledged yet.")
    term_months = serializers.IntegerField(source="request.term_months")
    rate_pct = percent(source="request.rate_pct")
    stage = serializers.CharField(source="request.status", help_text=STAGE_HELP)

    class Meta:
        model = Listing
        fields = [
            "id",
            "first_name",
            "purpose",
            "grade",
            "amount",
            "left",
            "term_months",
            "rate_pct",
            "open_until",
            "stage",
        ]

    @extend_schema_field(money())
    def get_left(self, listing) -> str:
        return f"{services.left_of(listing):.2f}"


class ListedSerializer(ListingSerializer):
    """Context: `mine`, the open lend requests of the lender."""

    fits = serializers.SerializerMethodField(
        help_text="False: does not fit any open lend request of this lender."
    )

    class Meta(ListingSerializer.Meta):
        fields = [*ListingSerializer.Meta.fields, "fits"]

    def get_fits(self, listing) -> bool:
        mine = self.context["mine"]
        return not mine or any(services.fits(listing, item) for item in mine)


class ListingListSerializer(serializers.Serializer):
    has_lend_request = serializers.BooleanField(
        help_text="False: the lender must make a lend request before they can pledge."
    )
    results = ListedSerializer(many=True)


class MatchesSerializer(serializers.Serializer):
    results = ListedSerializer(many=True)


class StrengthSerializer(serializers.Serializer):
    code = serializers.CharField(help_text="Stable. The app translates it.")
    name = serializers.CharField(help_text="The same thing in plain English.")
    level = serializers.ChoiceField(
        choices=[services.STRONG, services.FAIR, services.WEAK, services.UNKNOWN]
    )


class ProblemSerializer(serializers.Serializer):
    code = serializers.CharField(help_text="Stable. The app translates it.")
    text = serializers.CharField(source="message", help_text="The same thing in plain English.")


class OfferSerializer(serializers.Serializer):
    lowest = money()
    highest = money(help_text="0 when nothing can be pledged.")
    limited_by = ProblemSerializer(allow_null=True, help_text="Why not more than `highest`.")
    problem = ProblemSerializer(allow_null=True, help_text="Why nothing at all.")


class ListingDetailSerializer(ListingSerializer):
    """Context: `offer`, what this lender may pledge."""

    monthly_amount = money(source="request.monthly_amount")
    total_interest = money(source="request.total_interest")
    strengths = serializers.SerializerMethodField(
        help_text="Why this grade: each part of the score, in words."
    )
    offer = serializers.SerializerMethodField()

    class Meta(ListingSerializer.Meta):
        fields = [
            *ListingSerializer.Meta.fields,
            "monthly_amount",
            "total_interest",
            "strengths",
            "offer",
        ]

    @extend_schema_field(StrengthSerializer(many=True))
    def get_strengths(self, listing) -> list:
        parts = services.why_this_grade(listing.request.decision)
        return StrengthSerializer(parts, many=True).data

    @extend_schema_field(OfferSerializer)
    def get_offer(self, listing) -> dict:
        return OfferSerializer(self.context["offer"]).data


class PledgeInputSerializer(serializers.Serializer):
    amount = money(min_value=0)
    accepts_risk = serializers.BooleanField(
        help_text="The lender confirmed that they can lose all of this money."
    )


class PledgeSerializer(serializers.ModelSerializer):
    listing = ListingSerializer()
    agreement = serializers.UUIDField(
        source="signature.agreement_id",
        default=None,
        allow_null=True,
        help_text="Id of the agreement. Null before the loan is full.",
    )
    payment = serializers.SerializerMethodField(
        help_text="Null until this lender is asked to send their share."
    )
    can_cancel = serializers.SerializerMethodField()

    class Meta:
        model = Pledge
        fields = [
            "id",
            "status",
            "amount",
            "pledged_on",
            "ended_on",
            "listing",
            "agreement",
            "payment",
            "can_cancel",
        ]

    @extend_schema_field(PaymentSerializer(allow_null=True))
    def get_payment(self, pledge) -> dict | None:
        payment = share_payment(pledge)
        return PaymentSerializer(payment).data if payment else None

    def get_can_cancel(self, pledge) -> bool:
        return services.can_cancel(pledge)


class PledgeListSerializer(serializers.Serializer):
    results = PledgeSerializer(many=True)

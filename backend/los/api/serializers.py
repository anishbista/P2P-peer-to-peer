from rest_framework import serializers

from core.setting_fields import GRADES
from los.models import BorrowRequest, LendRequest


def money(**kwargs):
    return serializers.DecimalField(max_digits=14, decimal_places=2, **kwargs)


def percent(**kwargs):
    return serializers.DecimalField(max_digits=5, decimal_places=2, **kwargs)


class BorrowLimitsSerializer(serializers.Serializer):
    min_amount = money()
    max_amount = money(help_text="What this person can still ask for.")
    min_term_months = serializers.IntegerField()
    max_term_months = serializers.IntegerField()
    fee_pct = percent()
    max_rate_pct = percent()
    can_ask = serializers.BooleanField(help_text="False: too many open borrow requests.")


class PreviewInputSerializer(serializers.Serializer):
    amount = money(min_value=0)
    term_months = serializers.IntegerField(min_value=1, max_value=1000)


class InstalmentSerializer(serializers.Serializer):
    number = serializers.IntegerField()
    due_date = serializers.DateField()
    amount = money()
    principal = money()
    interest = money()


class PreviewSerializer(serializers.Serializer):
    amount = money()
    term_months = serializers.IntegerField()
    rate_pct = percent(help_text="The highest rate allowed. The final rate is the same or lower.")
    monthly_amount = money()
    total_interest = money()
    fee_pct = percent()
    fee = money(help_text="Paid separately, never taken from the loan.")
    instalments = InstalmentSerializer(source="schedule.instalments", many=True)


class BorrowInputSerializer(PreviewInputSerializer):
    purpose = serializers.CharField(max_length=100, help_text="Lenders will see this.")
    consent = serializers.BooleanField(
        help_text="The user agrees to the check of credit history, income and bank account."
    )


class ReasonSerializer(serializers.Serializer):
    code = serializers.CharField(help_text="Stable. The app translates it.")
    text = serializers.CharField(help_text="The same thing in plain English.")
    limits = serializers.ListField(
        child=serializers.CharField(), help_text="The numbers in the text, in order."
    )
    unknown = serializers.BooleanField(help_text="True: we have no information for this check.")


class BorrowRequestSerializer(serializers.ModelSerializer):
    """Points and rule results stay with staff."""

    reasons = ReasonSerializer(many=True)
    grade = serializers.CharField(source="decision.grade", default=None, allow_null=True)
    approved_limit = money(
        source="decision.approved_limit",
        default=None,
        allow_null=True,
        help_text='"You can borrow up to ...". Only when the decision is yes.',
    )
    can_cancel = serializers.SerializerMethodField()

    class Meta:
        model = BorrowRequest
        fields = [
            "id",
            "status",
            "amount",
            "term_months",
            "purpose",
            "rate_pct",
            "monthly_amount",
            "total_interest",
            "fee",
            "grade",
            "approved_limit",
            "reasons",
            "asked_on",
            "can_cancel",
        ]

    def get_can_cancel(self, request) -> bool:
        return "CANCELLED" in request.MOVES.get(request.status, set())


class BorrowRequestListSerializer(serializers.Serializer):
    results = BorrowRequestSerializer(many=True)


class LendLimitsSerializer(serializers.Serializer):
    min_amount = money()
    max_amount = money(help_text="What this person can still offer.")
    min_term_months = serializers.IntegerField()
    max_term_months = serializers.IntegerField()
    open_days = serializers.IntegerField()


class LendInputSerializer(serializers.Serializer):
    amount = money(min_value=0)
    lowest_grade = serializers.ChoiceField(choices=GRADES)
    longest_term_months = serializers.IntegerField(min_value=1, max_value=1000)
    consent = serializers.BooleanField(
        help_text="The user agrees to the check of their bank account."
    )


class LendRequestSerializer(serializers.ModelSerializer):
    reasons = ReasonSerializer(many=True)
    can_cancel = serializers.SerializerMethodField()

    class Meta:
        model = LendRequest
        fields = [
            "id",
            "status",
            "amount",
            "lowest_grade",
            "longest_term_months",
            "reasons",
            "asked_on",
            "open_until",
            "can_cancel",
        ]

    def get_can_cancel(self, request) -> bool:
        return "CANCELLED" in request.MOVES.get(request.status, set())


class LendRequestListSerializer(serializers.Serializer):
    results = LendRequestSerializer(many=True)

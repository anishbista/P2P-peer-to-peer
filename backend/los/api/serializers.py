from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from cde import services as cde
from core.setting_fields import GRADES
from los import services
from los.models import BorrowRequest, LendRequest, Question
from market.services import left_of, pledged
from money.api.serializers import PaymentSerializer
from money.services import fee_payment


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


class StrengthSerializer(serializers.Serializer):
    code = serializers.CharField(help_text="Stable. The app translates it.")
    name = serializers.CharField(help_text="The same thing in plain English.")
    level = serializers.ChoiceField(choices=[cde.STRONG, cde.FAIR, cde.WEAK, cde.UNKNOWN])


class MyLimitInputSerializer(serializers.Serializer):
    consent = serializers.BooleanField(
        help_text="The user agrees to the check of credit history, income and bank account."
    )


class MyLimitSerializer(serializers.Serializer):
    """An estimate for the borrower alone. Points and rule results stay with staff."""

    outcome = serializers.ChoiceField(
        choices=services.LimitOutcome.choices,
        help_text="READY: can borrow. TEAM_CHECKS: a person looks at each request. "
        "NOT_NOW: a request would be declined.",
    )
    min_amount = money()
    max_amount = money(allow_null=True, help_text="Null when there is no limit to show.")
    term_months = serializers.IntegerField(help_text="The limit is worked out for this length.")
    monthly_room = money(
        allow_null=True, help_text="The monthly payment the income still carries comfortably."
    )
    score = serializers.IntegerField(allow_null=True, help_text="Null: no credit history.")
    best_score = serializers.IntegerField()
    grade = serializers.CharField(help_text="For the smallest loan. A larger one can lower it.")
    strengths = StrengthSerializer(many=True)
    reasons = ReasonSerializer(many=True)
    checked_on = serializers.DateField()
    valid_until = serializers.DateField()


class MyLimitAnswerSerializer(serializers.Serializer):
    limit = MyLimitSerializer(
        allow_null=True, help_text="Null: never checked, or the check is out of date."
    )


class QuestionSerializer(serializers.ModelSerializer):
    """The files themselves never leave the server through the API."""

    files = serializers.SerializerMethodField(help_text="How many files the user added.")

    class Meta:
        model = Question
        fields = ["text", "asked_on", "answer", "answered_on", "files"]

    def get_files(self, question) -> int:
        return len(question.documents.all())


class AnswerInputSerializer(serializers.Serializer):
    """Send as a form (multipart)."""

    text = serializers.CharField(max_length=1000)
    files = serializers.ListField(
        child=serializers.FileField(),
        default=list,
        help_text="Up to 3 files: PDF, JPEG or PNG, each at most 5 MB.",
    )


class BorrowRequestSerializer(serializers.ModelSerializer):
    """Points and rule results stay with staff."""

    reasons = ReasonSerializer(many=True)
    grade = serializers.CharField(source="decision.grade", default=None, allow_null=True)
    approved_limit = serializers.SerializerMethodField(
        help_text='"You can borrow up to ...". Only when the decision is yes.'
    )
    questions = QuestionSerializer(many=True)
    pledged = serializers.SerializerMethodField(
        help_text="What lenders have promised. Null before the request is listed."
    )
    open_until = serializers.DateField(
        source="listing.open_until",
        default=None,
        allow_null=True,
        help_text="The last day lenders can pledge.",
    )
    agreement = serializers.UUIDField(
        source="agreement.pk",
        default=None,
        allow_null=True,
        help_text="Id of the agreement. Null before the request is fully pledged.",
    )
    fee_payment = serializers.SerializerMethodField(
        help_text="Null until everyone has signed, or when there is no fee."
    )
    can_cancel = serializers.SerializerMethodField()

    class Meta:
        model = BorrowRequest
        fields = [
            "id",
            "status",
            "amount",
            "asked_amount",
            "term_months",
            "purpose",
            "rate_pct",
            "monthly_amount",
            "total_interest",
            "fee",
            "grade",
            "approved_limit",
            "reasons",
            "questions",
            "asked_on",
            "pledged",
            "open_until",
            "agreement",
            "fee_payment",
            "can_cancel",
        ]

    @extend_schema_field(PaymentSerializer(allow_null=True))
    def get_fee_payment(self, request) -> dict | None:
        payment = fee_payment(request)
        return PaymentSerializer(payment).data if payment else None

    @extend_schema_field(money(allow_null=True))
    def get_pledged(self, request) -> str | None:
        listing = getattr(request, "listing", None)
        return f"{pledged(listing):.2f}" if listing else None

    @extend_schema_field(money(allow_null=True))
    def get_approved_limit(self, request) -> str | None:
        """Not when staff approved less: the larger number would contradict them."""
        limit = request.decision and request.decision.approved_limit
        return f"{limit:.2f}" if limit and request.amount == request.asked_amount else None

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
    questions = QuestionSerializer(many=True)
    left = serializers.SerializerMethodField(help_text="What is not pledged yet.")
    can_cancel = serializers.SerializerMethodField()

    class Meta:
        model = LendRequest
        fields = [
            "id",
            "status",
            "amount",
            "asked_amount",
            "lowest_grade",
            "longest_term_months",
            "reasons",
            "questions",
            "asked_on",
            "open_until",
            "left",
            "can_cancel",
        ]

    @extend_schema_field(money())
    def get_left(self, request) -> str:
        return f"{left_of(request):.2f}"

    def get_can_cancel(self, request) -> bool:
        return "CANCELLED" in request.MOVES.get(request.status, set())


class LendRequestListSerializer(serializers.Serializer):
    results = LendRequestSerializer(many=True)

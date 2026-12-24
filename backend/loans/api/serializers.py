from rest_framework import serializers

from loans.models import Loan
from los.api.serializers import InstalmentSerializer, money, percent


class InstalmentLineSerializer(InstalmentSerializer):
    number = serializers.IntegerField(source="instalment.number")
    due_date = serializers.DateField(source="instalment.due_date")
    amount = money(source="instalment.amount")
    principal = money(source="instalment.principal")
    interest = money(source="instalment.interest")
    state = serializers.ChoiceField(
        choices=["PAID", "UNDER_WAY", "LATE", "OPEN", "NOT_NEEDED"],
        help_text="NOT_NEEDED: the whole loan was paid back early.",
    )
    paid_on = serializers.DateField(allow_null=True)


class NextPaymentSerializer(serializers.Serializer):
    number = serializers.IntegerField(source="instalment.number")
    due_date = serializers.DateField(source="instalment.due_date")
    amount = money(source="instalment.amount")
    opens_on = serializers.DateField(help_text="The first day it can be paid.")
    can_pay = serializers.BooleanField()
    is_late = serializers.BooleanField()


class RepaymentSerializer(serializers.Serializer):
    """One payment that has arrived."""

    number = serializers.IntegerField(
        source="instalment.number",
        default=None,
        allow_null=True,
        help_text="Of the instalment. Null: everything that was left.",
    )
    paid_on = serializers.DateField(source="move.ended_on")
    amount = money()
    principal = money()
    interest = money()


class LoanSerializer(serializers.Serializer):
    id = serializers.UUIDField(source="loan.pk", help_text="The same as of the borrow request.")
    status = serializers.ChoiceField(source="loan.status", choices=Loan.Status.choices)
    amount = money(source="loan.amount")
    rate_pct = percent(source="loan.rate_pct")
    term_months = serializers.IntegerField(source="loan.term_months")
    purpose = serializers.CharField(source="loan.request.purpose")
    paid_out_on = serializers.DateField(source="loan.paid_out_on")
    closed_on = serializers.DateField(source="loan.closed_on", allow_null=True)
    paid = money(help_text="Everything the borrower has paid back so far, with interest.")
    left = money(help_text="Everything still to pay if each instalment is paid in turn.")
    next = NextPaymentSerializer(
        allow_null=True, help_text="Null when closed, or while the table is not ready yet."
    )
    under_way = money(
        source="under_way.amount",
        default=None,
        allow_null=True,
        help_text="A payment that the bank has not confirmed yet.",
    )
    failed_before = serializers.BooleanField(help_text="The last payment did not work.")
    can_pay_off = serializers.BooleanField(help_text="The whole loan can be paid back today.")
    pays_off_from = serializers.DateField(
        allow_null=True,
        help_text="The first day the whole loan can be paid back at once. Null: not now.",
    )
    instalments = InstalmentLineSerializer(many=True)
    payments = RepaymentSerializer(many=True, help_text="The newest first.")


class LoanListSerializer(serializers.Serializer):
    results = LoanSerializer(many=True)


class PayInputSerializer(serializers.Serializer):
    number = serializers.IntegerField(
        min_value=1, help_text="Of the instalment the borrower saw. Always the next one."
    )


class PayoffSerializer(serializers.Serializer):
    """What closes the loan today. Mifos works it out."""

    amount = money()
    principal = money()
    interest = money(help_text="Up to today only.")


class PayoffInputSerializer(serializers.Serializer):
    amount = money(min_value=0, help_text="What the borrower saw. Refused if it has changed.")

"""What a lender sees of their running and closed loans. In a file of its own: `los` and `market`
use `serializers.py` here, and this one uses theirs."""

from rest_framework import serializers

from loans.models import Loan
from los.api.serializers import money, percent


class TotalsSerializer(serializers.Serializer):
    lent = money()
    received = money(help_text="In the lender's bank account, with interest.")
    interest = money(help_text="The part of `received` that is interest.")
    to_come = money(help_text="If the borrowers pay every instalment. Not a promise.")
    late = money(help_text="The part of `to_come` that should have been here already.")
    lost = money(help_text="Written off.")


class ReceivedSerializer(serializers.Serializer):
    paid_on = serializers.DateField(help_text="The day the borrower paid.")
    amount = money()
    principal = money()
    interest = money()
    has_arrived = serializers.BooleanField(help_text="False: on its way to the lender's bank.")


class LentSerializer(serializers.Serializer):
    """Never more about the borrower than the listing showed."""

    pledge = serializers.UUIDField(source="pledge.pk")
    status = serializers.ChoiceField(source="loan.status", choices=Loan.Status.choices)
    first_name = serializers.CharField(source="loan.request.user.registration.personal.first_name")
    purpose = serializers.CharField(source="loan.request.purpose")
    rate_pct = percent(source="loan.rate_pct")
    paid_out_on = serializers.DateField(source="loan.paid_out_on")
    closed_on = serializers.DateField(source="loan.closed_on", allow_null=True)
    totals = TotalsSerializer()
    next_date = serializers.DateField(allow_null=True)
    next_amount = money(allow_null=True)
    received = ReceivedSerializer(many=True, help_text="The newest first.")


class PortfolioSerializer(serializers.Serializer):
    totals = TotalsSerializer()
    loans = LentSerializer(many=True)

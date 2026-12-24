from rest_framework import serializers


class PaymentSerializer(serializers.Serializer):
    """How far the fee of a borrower, or the share of a lender, is."""

    status = serializers.ChoiceField(
        choices=["DUE", "ASKED", "DONE", "FAILED", "DROPPED", "REFUNDING", "REFUNDED"],
        help_text="DUE: press Send. ASKED: on its way. DONE: it arrived. DROPPED: not needed.",
    )
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    pay_until = serializers.DateField(allow_null=True)
    can_pay = serializers.BooleanField()
    failed_before = serializers.BooleanField(help_text="The last try failed. Try again.")

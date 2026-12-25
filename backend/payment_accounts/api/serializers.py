from rest_framework import serializers

from payment_accounts.models import PaymentAccount


class PaymentAccountSerializer(serializers.Serializer):
    """Never the whole number."""

    kind = serializers.ChoiceField(choices=PaymentAccount.Kind.choices)
    provider = serializers.CharField(source="provider_name", help_text="The name of the bank.")
    ending = serializers.CharField(help_text="The last 4 digits.")
    holder = serializers.CharField()


class BankSerializer(serializers.Serializer):
    code = serializers.CharField()
    name = serializers.CharField()


class MyPaymentAccountSerializer(serializers.Serializer):
    account = PaymentAccountSerializer(allow_null=True, help_text="Null: none was added yet.")
    holder = serializers.CharField(help_text="The account must be in this name, as on the ID.")
    banks = BankSerializer(many=True, help_text="The banks to choose from.")


class PaymentAccountInputSerializer(serializers.Serializer):
    provider = serializers.CharField(max_length=30, help_text="The code of a bank.")
    number = serializers.CharField(max_length=40, help_text="Spaces and - are ignored.")
    consent = serializers.BooleanField(
        help_text="The user agrees that the bank checks who owns the account."
    )

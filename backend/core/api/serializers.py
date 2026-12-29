from rest_framework import serializers


class HealthSerializer(serializers.Serializer):
    status = serializers.CharField()
    debug = serializers.BooleanField()


class SettingsSerializer(serializers.Serializer):
    """Only what users need to know. How decisions are scored stays with staff."""

    active_scenario = serializers.CharField()
    scenario_label = serializers.CharField()
    today = serializers.DateField(help_text="The platform's date. The demo clock can move it.")
    currency = serializers.CharField()
    min_loan_amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    borrower_cap_with_salary_or_business_account = serializers.DecimalField(
        max_digits=14, decimal_places=2
    )
    borrower_cap_other = serializers.DecimalField(max_digits=14, decimal_places=2)
    min_term_months = serializers.IntegerField()
    max_term_months = serializers.IntegerField()
    max_rate_pct = serializers.DecimalField(max_digits=5, decimal_places=2)
    platform_fee_pct = serializers.DecimalField(max_digits=5, decimal_places=2)
    lender_cap_per_borrower = serializers.DecimalField(max_digits=14, decimal_places=2)
    lender_cap_total = serializers.DecimalField(max_digits=14, decimal_places=2)
    min_pledge = serializers.DecimalField(max_digits=14, decimal_places=2)
    listing_days = serializers.IntegerField()
    signing_days = serializers.IntegerField()
    funding_days = serializers.IntegerField()
    lend_request_days = serializers.IntegerField()

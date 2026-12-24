from rest_framework import serializers

from los.api.serializers import money


class FiguresSerializer(serializers.Serializer):
    as_of = serializers.DateField()
    loans = serializers.IntegerField(help_text="All loans ever paid out.")
    lent = money(help_text="The money of all loans ever paid out.")
    running = serializers.IntegerField()
    still_out = money(help_text="Money lent in running loans that did not come back yet.")
    late_loans = serializers.IntegerField(help_text="Running loans with a late instalment.")
    late_out = money(help_text="All the money still out in late loans.")
    late_pct = serializers.DecimalField(
        max_digits=5, decimal_places=1, allow_null=True, help_text="`late_out` of `still_out`."
    )
    defaulted_loans = serializers.IntegerField(help_text="Late for the longest time.")
    written_off_loans = serializers.IntegerField()
    lost = money(help_text="Written off, and not paid back since.")
    lost_pct = serializers.DecimalField(
        max_digits=5, decimal_places=1, allow_null=True, help_text="`lost` of `lent`."
    )


class MonthSerializer(FiguresSerializer):
    month = serializers.DateField(help_text="The first day of the month.")


class PlatformFiguresSerializer(serializers.Serializer):
    now = FiguresSerializer()
    default_after_days = serializers.IntegerField(help_text="Later than this is defaulted.")
    months = MonthSerializer(many=True, help_text="As saved at the end of each, newest first.")

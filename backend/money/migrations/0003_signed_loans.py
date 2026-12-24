from datetime import timedelta

from django.db import migrations
from django.utils import timezone

DAYS = 2  # the start value of the setting "funding_days"


def ask_for_fees(apps, schema_editor):
    """Loans that everyone had signed before money could move. The borrower pays the fee first."""
    clock = apps.get_model("core", "DemoClock").objects.first()
    now = clock.date if clock else timezone.localdate()
    MoneyMove = apps.get_model("money", "MoneyMove")
    signed = apps.get_model("los", "BorrowRequest").objects.filter(status="FUNDING", fee__gt=0)
    for request in signed:
        MoneyMove.objects.create(
            request=request,
            kind="FEE",
            person_id=request.user_id,
            amount=request.fee,
            status="DUE",
            pay_until=now + timedelta(days=DAYS),
        )


class Migration(migrations.Migration):
    dependencies = [("money", "0002_protect_money"), ("core", "0003_demo_clock")]
    operations = [migrations.RunPython(ask_for_fees, migrations.RunPython.noop)]

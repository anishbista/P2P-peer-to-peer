from datetime import timedelta

from django.db import migrations
from django.utils import timezone

DAYS = 3  # the start value of the setting "signing_days"


def open_agreements(apps, schema_editor):
    """Loans that were full before agreements existed. The files are made when they are needed."""
    clock = apps.get_model("core", "DemoClock").objects.first()
    now = clock.date if clock else timezone.localdate()
    Agreement = apps.get_model("agreements", "Agreement")
    Signature = apps.get_model("agreements", "Signature")
    Pledge = apps.get_model("market", "Pledge")
    for request in apps.get_model("los", "BorrowRequest").objects.filter(status="SIGNING"):
        agreement = Agreement.objects.create(
            request=request, sign_until=now + timedelta(days=DAYS)
        )
        Signature.objects.create(agreement=agreement, signer_id=request.user_id, number=0)
        pledges = Pledge.objects.filter(listing__request=request, status="ACTIVE")
        for number, pledge in enumerate(pledges.order_by("created_at"), start=1):
            Signature.objects.create(
                agreement=agreement, signer_id=pledge.lender_id, number=number, pledge=pledge
            )


class Migration(migrations.Migration):
    dependencies = [
        ("agreements", "0002_protect_agreements"),
        ("market", "0003_list_approved_requests"),
        ("core", "0003_demo_clock"),
    ]
    operations = [migrations.RunPython(open_agreements, migrations.RunPython.noop)]

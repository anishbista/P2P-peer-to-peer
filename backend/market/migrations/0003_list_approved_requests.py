from datetime import timedelta

from django.db import migrations
from django.utils import timezone


def list_approved(apps, schema_editor):
    """Requests that were approved before listings existed. They get a full listing time now."""
    clock = apps.get_model("core", "DemoClock").objects.first()
    now = clock.date if clock else timezone.localdate()
    days = apps.get_model("core", "PlatformSetting").objects.filter(scenario="", key="listing_days")
    days = int(days.values_list("value", flat=True).first() or 7)
    Listing = apps.get_model("market", "Listing")
    for request in apps.get_model("los", "BorrowRequest").objects.filter(status="LISTED"):
        Listing.objects.get_or_create(
            request=request,
            defaults={"opened_on": now, "open_until": now + timedelta(days=days)},
        )


class Migration(migrations.Migration):
    dependencies = [("market", "0002_protect_pledges"), ("core", "0003_demo_clock")]
    operations = [migrations.RunPython(list_approved, migrations.RunPython.noop)]

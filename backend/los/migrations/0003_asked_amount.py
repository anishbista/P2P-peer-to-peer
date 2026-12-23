from django.db import migrations, models


def copy_amount(apps, schema_editor):
    """Until now staff could not change an amount, so everyone got what they asked for."""
    for name in ("BorrowRequest", "LendRequest"):
        apps.get_model("los", name).objects.update(asked_amount=models.F("amount"))


class Migration(migrations.Migration):
    dependencies = [("los", "0002_protect_history")]
    operations = [
        *[
            migrations.AddField(
                model_name=name,
                name="asked_amount",
                field=models.DecimalField(max_digits=14, decimal_places=2, null=True),
            )
            for name in ("borrowrequest", "lendrequest")
        ],
        migrations.RunPython(copy_amount, migrations.RunPython.noop),
    ]

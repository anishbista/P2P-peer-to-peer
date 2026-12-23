from django.db import migrations


def give_roles(apps, schema_editor):
    """People approved before roles existed become borrowers and lenders, like everyone after."""
    Group = apps.get_model("auth", "Group")
    Application = apps.get_model("registration", "Application")
    groups = [Group.objects.get_or_create(name=name)[0] for name in ("Borrower", "Lender")]
    for application in Application.objects.filter(status="approved").select_related("user"):
        application.user.groups.add(*groups)


class Migration(migrations.Migration):
    dependencies = [
        ("registration", "0003_admin_review"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]
    operations = [migrations.RunPython(give_roles, migrations.RunPython.noop)]

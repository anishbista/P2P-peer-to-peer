from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

FEATURES = settings.BASE_DIR.parent / "docs" / "features"


def apps_without_page(folder: Path = FEATURES) -> list[str]:
    """Our apps whose folder (backend/<app>/) no feature page mentions."""
    text = "".join(
        page.read_text() for page in folder.glob("*.md") if not page.name.startswith("_")
    )
    ours = [
        app.label for app in apps.get_app_configs() if Path(app.path).parent == settings.BASE_DIR
    ]
    return [label for label in ours if f"backend/{label}/" not in text]


class Command(BaseCommand):
    help = "Fails when an app has no page in docs/features/."

    def handle(self, *args, **options):
        missing = apps_without_page()
        if missing:
            raise CommandError(f"No page in docs/features/ mentions: {', '.join(missing)}")
        self.stdout.write("Every app has a feature page.")

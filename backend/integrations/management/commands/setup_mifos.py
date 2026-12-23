from django.core.management.base import BaseCommand, CommandError

from core.exceptions import DomainError
from integrations.services import setup_mifos


class Command(BaseCommand):
    help = "Creates what Mifos needs: currency, products, trustee and escrow. Safe to run twice."

    def handle(self, *args, **options):
        try:
            items = setup_mifos()
        except DomainError as error:
            raise CommandError(error.message) from error
        for item in items:
            self.stdout.write(f"{'Created' if item.created else 'Already there'}: {item.name}")

from django.core.management.base import BaseCommand

from integrations.services import send_outbox
from registration.services import queue_missing_customers


class Command(BaseCommand):
    help = "Creates a Mifos customer for every approved user who has none. Safe to run twice."

    def handle(self, *args, **options):
        self.stdout.write(f"Approved users without a customer: {queue_missing_customers()}")
        for item in send_outbox():
            reason = f": {item.last_error}" if item.last_error else ""
            self.stdout.write(f"{item.get_status_display()}: item {item.pk} {item.action}{reason}")

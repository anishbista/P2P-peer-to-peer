import time

from django.core.exceptions import ObjectDoesNotExist
from django.core.management.base import BaseCommand
from django.db import DatabaseError, close_old_connections

from demo import showcase
from integrations.services import send_outbox
from money import services as money
from recovery import services as recovery
from reports import services as reports


class Command(BaseCommand):
    help = "Sends the changes that wait for Mifos. With --watch it keeps running, and also ends what is over and sends reminders."

    def add_arguments(self, parser):
        parser.add_argument("--watch", action="store_true", help="keep sending until stopped")
        parser.add_argument("--every", type=float, default=5, help="seconds between looks")

    def handle(self, *args, watch, every, **options):
        if not watch:
            self._send()
            return
        self.stdout.write("Sending changes to Mifos. Press Ctrl+C to stop.")
        self.stdout.flush()
        showcase.end_stopped()
        try:
            while True:
                close_old_connections()
                try:
                    self._send()
                    money.daily_work()
                    recovery.daily_work()
                    reports.daily_work()
                    showcase.work()
                except DatabaseError as error:
                    self.stderr.write(f"Database problem, trying again soon: {error}")
                except ObjectDoesNotExist as error:
                    # "Reset demo" removed something while we were working on it.
                    self.stderr.write(f"A record is gone, looking again: {error}")
                time.sleep(every)
        except KeyboardInterrupt:
            self.stdout.write("Stopped.")

    def _send(self):
        for item in send_outbox():
            reason = f": {item.last_error}" if item.last_error else ""
            self.stdout.write(f"{item.get_status_display()}: item {item.pk} {item.action}{reason}")
        self.stdout.flush()  # or a log file stays empty while it runs

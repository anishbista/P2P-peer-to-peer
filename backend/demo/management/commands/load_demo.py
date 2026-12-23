from django.core.management.base import BaseCommand, CommandError

from core.exceptions import DomainError
from demo.services import DEMO_PASSWORD, load_demo, reset_demo
from integrations.services import outbox_overview


class Command(BaseCommand):
    help = "Adds the demo people who are missing. With --reset, puts the whole demo at the start."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help='the same as "Reset demo"')

    def handle(self, *args, reset, **options):
        try:
            if reset:
                reset_demo(actor=None)
                self.stdout.write("The demo is back at the start.")
            else:
                self.stdout.write(f"Demo people added: {load_demo()}")
        except DomainError as error:
            raise CommandError(error.message) from error
        self.stdout.write(f"Their password in the app: {DEMO_PASSWORD}")
        self.stdout.write(f"Changes waiting for Mifos: {outbox_overview()['waiting']}")

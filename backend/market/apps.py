from django.apps import AppConfig


class MarketConfig(AppConfig):
    name = "market"
    verbose_name = "listings and pledges"

    def ready(self):
        from . import signals  # noqa: F401

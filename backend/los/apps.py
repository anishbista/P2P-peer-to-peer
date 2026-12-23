from django.apps import AppConfig


class LosConfig(AppConfig):
    name = "los"
    verbose_name = "borrow and lend requests"

    def ready(self):
        from . import signals  # noqa: F401

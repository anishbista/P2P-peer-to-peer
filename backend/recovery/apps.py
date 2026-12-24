from django.apps import AppConfig


class RecoveryConfig(AppConfig):
    name = "recovery"
    verbose_name = "late loans and losses"

    def ready(self):
        from . import signals  # noqa: F401

from django.apps import AppConfig
from django.db.models.signals import post_migrate


def load_first_rules(using, **kwargs):
    """After every migrate: load the rules from the seed file, only if there are none yet."""
    from django.db import connections

    from . import services
    from .models import Rule

    if Rule._meta.db_table in connections[using].introspection.table_names():
        services.load_rules()


class CdeConfig(AppConfig):
    name = "cde"
    verbose_name = "credit decisions"

    def ready(self):
        post_migrate.connect(load_first_rules, sender=self)

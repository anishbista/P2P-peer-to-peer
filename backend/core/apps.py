from django.apps import AppConfig
from django.db.models.signals import post_migrate


def load_start_values(using, **kwargs):
    """After every migrate: add missing settings and role groups. Changes nothing that exists."""
    from django.contrib.auth.models import Group
    from django.db import connections

    from . import services
    from .models import PlatformSetting, Role

    if PlatformSetting._meta.db_table not in connections[using].introspection.table_names():
        return
    services.load_settings()
    for role in Role.values:
        Group.objects.get_or_create(name=role)


class CoreConfig(AppConfig):
    name = "core"

    def ready(self):
        post_migrate.connect(load_start_values, sender=self)

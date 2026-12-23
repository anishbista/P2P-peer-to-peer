"""Keeps Mifos in step with our settings and users, wherever the change was made."""

from django.contrib.auth import get_user_model
from django.db.models.signals import pre_delete, pre_save
from django.dispatch import receiver

from core.signals import settings_changed
from registration.models import PersonalDetail

from . import services


@receiver(settings_changed)
def update_loan_product(sender, before, after, **kwargs):
    if services.product_terms(before) != services.product_terms(after):
        services.queue_product_terms(after)


def _differs(sender, instance, fields: list[str], update_fields) -> bool:
    """True when saving `instance` changes one of `fields` of a record that exists already."""
    if update_fields is not None and not set(fields) & set(update_fields):
        return False  # such as the "last login" that every login saves
    old = sender.objects.filter(pk=instance.pk).values(*fields).first()
    return old is not None and any(old[name] != getattr(instance, name) for name in fields)


@receiver(pre_save, sender=get_user_model())
def update_customer_phone(sender, instance, update_fields=None, **kwargs):
    if _differs(sender, instance, ["username"], update_fields):
        services.queue_customer_update(instance.pk)


@receiver(pre_save, sender=PersonalDetail)
def update_customer_name(sender, instance, update_fields=None, **kwargs):
    if _differs(sender, instance, ["first_name", "middle_name", "last_name"], update_fields):
        services.queue_customer_update(instance.application.user_id)


@receiver(pre_delete, sender=get_user_model())
def close_customer(sender, instance, **kwargs):
    # Before the delete, so that this and the sender lock their rows in the same order.
    services.queue_customer_close(instance.pk)

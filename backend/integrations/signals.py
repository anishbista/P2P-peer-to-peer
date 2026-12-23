"""Keeps the loan product in Mifos in step with our settings."""

from django.dispatch import receiver

from core.signals import settings_changed

from . import services


@receiver(settings_changed)
def update_loan_product(sender, before, after, **kwargs):
    if services.product_terms(before) != services.product_terms(after):
        services.queue_product_terms(after)

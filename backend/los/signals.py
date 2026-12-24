from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import Signal, receiver

from .models import RequestDocument

# Sent by `services.move`, inside its transaction, with `request` and the `old` status. Other apps
# listen, so the LOS does not need to know them.
request_moved = Signal()


@receiver(post_delete, sender=RequestDocument)
def delete_file(sender, instance, **kwargs):
    """The file goes together with its record, however the record is deleted."""
    storage, name = instance.file.storage, instance.file.name
    transaction.on_commit(lambda: storage.delete(name))

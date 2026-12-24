from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from los.models import BorrowRequest
from los.signals import request_moved

from . import services
from .models import Agreement


@receiver(request_moved, sender=BorrowRequest)
def follow_borrow_request(sender, request, old, **kwargs):
    services.follow(request)


@receiver(post_delete, sender=Agreement)
def delete_file(sender, instance, **kwargs):
    storage, name = instance.file.storage, instance.file.name
    if name:
        transaction.on_commit(lambda: storage.delete(name))

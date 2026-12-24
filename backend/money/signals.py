from django.dispatch import receiver

from los.models import BorrowRequest
from los.signals import request_moved

from . import services


@receiver(request_moved, sender=BorrowRequest)
def follow_borrow_request(sender, request, old, **kwargs):
    services.follow(request)

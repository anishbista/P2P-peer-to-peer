from django.dispatch import receiver

from los.signals import request_moved

from . import services


@receiver(request_moved)
def follow_borrow_request(sender, request, old, **kwargs):
    if request.kind == "borrow":
        services.follow(request, old)

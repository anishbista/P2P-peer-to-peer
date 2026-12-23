"""Deletes KYC photos together with their record, however the record is deleted."""

from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import FaceCheck, NidDocument, TdsCertificate

PHOTO_FIELDS = {NidDocument: "front_image", FaceCheck: "selfie", TdsCertificate: "image"}


@receiver(post_delete, sender=NidDocument)
@receiver(post_delete, sender=FaceCheck)
@receiver(post_delete, sender=TdsCertificate)
def delete_photo(sender, instance, **kwargs):
    photo = getattr(instance, PHOTO_FIELDS[sender])
    if photo:
        storage, name = photo.storage, photo.name
        transaction.on_commit(lambda: storage.delete(name))

"""The contract of a loan and who has signed it."""

import uuid

from django.conf import settings
from django.db import models

from los.models import BorrowRequest
from market.models import Pledge


def private_file_path(instance, filename):
    """Random name, so a stored file reveals nothing about the loan."""
    return f"agreements/{uuid.uuid4().hex}.pdf"


class Agreement(models.Model):
    """One PDF that everyone signs. A database trigger refuses another file or fingerprint."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.OneToOneField(
        BorrowRequest, on_delete=models.PROTECT, related_name="agreement"
    )
    # The last day to sign.
    sign_until = models.DateField()
    # Empty until Mifos has worked out the payments.
    file = models.FileField(upload_to=private_file_path, blank=True)
    # SHA-256 of the file: another letter in it gives another fingerprint.
    fingerprint = models.CharField(max_length=64, blank=True)
    made_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Agreement {self.pk}"


class Signature(models.Model):
    """The place of one person under an agreement. Once signed it can never change."""

    agreement = models.ForeignKey(Agreement, on_delete=models.PROTECT, related_name="signatures")
    signer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    # 0 is the borrower. Lenders are 1, 2, 3: the others know them only by this number.
    number = models.PositiveSmallIntegerField()
    # Null for the borrower.
    pledge = models.OneToOneField(
        Pledge, on_delete=models.PROTECT, null=True, blank=True, related_name="signature"
    )
    signed_at = models.DateTimeField(null=True, blank=True)
    # On the platform's date, which the demo clock can move.
    signed_on = models.DateField(null=True, blank=True)
    # Of the file this person signed.
    fingerprint = models.CharField(max_length=64, blank=True)
    reminded_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["agreement", "number"]
        constraints = [
            models.UniqueConstraint(fields=["agreement", "number"], name="one_signer_per_number"),
            models.UniqueConstraint(
                fields=["agreement", "signer"], name="one_signature_per_person"
            ),
        ]

    def __str__(self):
        return f"Signature {self.number} of {self.agreement}"

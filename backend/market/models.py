"""Approved borrow requests that lenders can see, and what lenders promise. No money moves here."""

import uuid

from django.conf import settings
from django.db import models

from los.models import BorrowRequest, LendRequest


class Listing(models.Model):
    """Has no status of its own: the borrow request has it."""

    # Not the id of the request, which only the borrower and staff know.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.OneToOneField(BorrowRequest, on_delete=models.PROTECT, related_name="listing")
    opened_on = models.DateField()
    # The last day lenders can pledge.
    open_until = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["open_until", "created_at"]

    def __str__(self):
        return f"Listing {self.pk}"


class Pledge(models.Model):
    """A promise of one lender for one loan. It uses up part of their lend request.

    A database trigger refuses every delete, except by "Reset demo", and every change except
    of how it ended.
    """

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        CANCELLED = "CANCELLED"  # by the lender
        RETURNED = "RETURNED"  # the loan did not happen
        LENT = "LENT"  # the borrower was paid: it is a share of a loan now

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    listing = models.ForeignKey(Listing, on_delete=models.PROTECT, related_name="pledges")
    lend_request = models.ForeignKey(LendRequest, on_delete=models.PROTECT, related_name="pledges")
    lender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(max_length=10, choices=Status, default=Status.ACTIVE)
    pledged_on = models.DateField()
    ended_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="pledge_above_zero"),
            models.UniqueConstraint(
                fields=["listing", "lender"],
                condition=models.Q(status="ACTIVE"),
                name="one_active_pledge_per_lender_and_loan",
            ),
        ]

    def __str__(self):
        return f"Pledge {self.pk}"

"""Every transfer we ask the bank or wallet for, and what they answered. The platform never holds
money: it only passes through the escrow accounts."""

import uuid

from django.conf import settings
from django.db import models

from integrations.outside.interface import Service
from loans.models import Loan
from los.models import BorrowRequest
from market.models import Pledge


class MoneyMove(models.Model):
    """One transfer. Its id is the key at the bank and in Mifos, so it can only happen once.

    A database trigger refuses every delete, except by "Reset demo", every change of what it is,
    and every change after it ended. A mistake is put right with an opposite move.
    """

    class Kind(models.TextChoices):
        FEE = "FEE", "Platform fee"
        SHARE = "SHARE", "Lender's share"
        PAYOUT = "PAYOUT", "Payout to the borrower"
        REFUND = "REFUND", "Share back to the lender"
        FEE_REFUND = "FEE_REFUND", "Fee back to the borrower"

    class Status(models.TextChoices):
        DUE = "DUE"  # the person has to press "Send"
        ASKED = "ASKED"  # the bank has not confirmed it yet
        DONE = "DONE"
        FAILED = "FAILED"
        DROPPED = "DROPPED"  # not needed any more; no money moved

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.ForeignKey(BorrowRequest, on_delete=models.PROTECT, related_name="moves")
    kind = models.CharField(max_length=10, choices=Kind)
    # Who pays, or who gets the money. The other side is always the platform or escrow.
    person = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    # Of a share and its refund.
    pledge = models.ForeignKey(
        Pledge, on_delete=models.PROTECT, null=True, blank=True, related_name="moves"
    )
    # The move this one gives back.
    gives_back = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True, related_name="refunds"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(max_length=10, choices=Status)
    # The last day to press "Send".
    pay_until = models.DateField(null=True, blank=True)
    asked_on = models.DateField(null=True, blank=True)
    ended_on = models.DateField(null=True, blank=True)
    reminded_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="move_above_zero"),
            models.UniqueConstraint(
                fields=["request", "kind"],
                condition=models.Q(kind__in=["FEE", "PAYOUT"]) & ~models.Q(status="FAILED"),
                name="one_fee_and_payout_per_request",
            ),
            models.UniqueConstraint(
                fields=["pledge"], condition=models.Q(kind="SHARE"), name="one_share_per_pledge"
            ),
            models.UniqueConstraint(
                fields=["gives_back"],
                condition=~models.Q(status="FAILED"),
                name="money_goes_back_once",
            ),
        ]

    def __str__(self):
        return f"Transfer {self.pk}"

    @property
    def service(self) -> Service:
        is_fee = self.kind in (self.Kind.FEE, self.Kind.FEE_REFUND)
        return Service.WALLET if is_fee else Service.BANK


class BankMessage(models.Model):
    """What the bank or wallet told us, as it came. Never changed."""

    class Outcome(models.TextChoices):
        USED = "USED", "Used"
        REPEATED = "REPEATED", "Came before, ignored"
        UNKNOWN = "UNKNOWN", "We did not ask for this"
        WRONG_AMOUNT = "WRONG_AMOUNT", "Another amount than we asked for"

    service = models.CharField(max_length=20, choices=Service)
    key = models.CharField(max_length=64)
    move = models.ForeignKey(
        MoneyMove, on_delete=models.PROTECT, null=True, blank=True, related_name="messages"
    )
    succeeded = models.BooleanField()
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    outcome = models.CharField(max_length=12, choices=Outcome)
    received_on = models.DateField()
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"Message {self.pk}"


class LenderShare(models.Model):
    """What one lender owns of a loan. Mifos knows only one owner per loan. Never changed."""

    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="shares")
    lender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="shares"
    )
    pledge = models.OneToOneField(Pledge, on_delete=models.PROTECT, related_name="share")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.UniqueConstraint(fields=["loan", "lender"], name="one_share_per_lender")
        ]

    def __str__(self):
        return f"Share {self.pk} of {self.loan}"

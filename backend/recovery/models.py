"""Loans that are given up, and what each lender lost. Late days are counted in `loans`."""

from django.conf import settings
from django.db import models

from loans.models import Loan
from money.models import LenderShare


class WriteOff(models.Model):
    """One staff member asks to give a loan up, another decides.

    A database trigger refuses every delete, except by "Reset demo", every change of what was
    asked, and every change after the decision.
    """

    class Status(models.TextChoices):
        WAITING = "WAITING"
        APPROVED = "APPROVED"
        REJECTED = "REJECTED"

    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="write_offs")
    status = models.CharField(max_length=10, choices=Status, default=Status.WAITING)
    reason = models.CharField(max_length=500)
    # Money lent that did not come back. When asked for, and once approved: on that day.
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    days_late = models.PositiveIntegerField()
    asked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    asked_on = models.DateField()
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    decided_on = models.DateField(null=True, blank=True)
    decision_note = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["loan"],
                condition=~models.Q(status="REJECTED"),
                name="one_write_off_per_loan",
            ),
            models.CheckConstraint(
                condition=models.Q(asked_by=None)
                | models.Q(decided_by=None)
                | ~models.Q(status="APPROVED")
                | ~models.Q(asked_by=models.F("decided_by")),
                name="write_off_needs_two_people",
            ),
        ]

    def __str__(self):
        return f"Write-off {self.pk} of {self.loan}"


class LossRecord(models.Model):
    """What one lender lost with a write-off. All of one add up to it exactly. Never changed: money
    that comes later is in `money.LenderPart`."""

    write_off = models.ForeignKey(WriteOff, on_delete=models.PROTECT, related_name="losses")
    share = models.OneToOneField(LenderShare, on_delete=models.PROTECT, related_name="loss")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gte=0), name="loss_not_below_zero")
        ]

    def __str__(self):
        return f"Loss {self.pk} of {self.share}"

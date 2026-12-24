"""The loan after the borrower was paid. Mifos keeps the account; this is our copy."""

from decimal import Decimal

from django.conf import settings
from django.db import models

from los.models import BorrowRequest


class Loan(models.Model):
    """A database trigger refuses every delete, except by "Reset demo"."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        LATE = "LATE"  # an instalment was not paid on its day
        DEFAULTED = "DEFAULTED"  # late for longer than the settings allow
        WRITTEN_OFF = "WRITTEN_OFF"  # counted as lost; whatever still comes is shared out
        CLOSED = "CLOSED"  # paid back completely

    MOVES = {
        Status.ACTIVE: {Status.LATE, Status.CLOSED},
        Status.LATE: {Status.ACTIVE, Status.DEFAULTED, Status.CLOSED},
        Status.DEFAULTED: {Status.WRITTEN_OFF, Status.CLOSED},
    }

    # The id of the borrow request, so both are easy to follow. Also our reference in Mifos.
    id = models.UUIDField(primary_key=True, editable=False)
    request = models.OneToOneField(BorrowRequest, on_delete=models.PROTECT, related_name="loan")
    borrower = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="loans"
    )
    status = models.CharField(max_length=12, choices=Status, default=Status.ACTIVE)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    rate_pct = models.DecimalField(max_digits=5, decimal_places=2)
    term_months = models.PositiveSmallIntegerField()
    monthly_amount = models.DecimalField(max_digits=14, decimal_places=2)
    # The day the bank confirmed that the borrower was paid.
    paid_out_on = models.DateField()
    closed_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Loan {self.pk}"


class Instalment(models.Model):
    """One line of the final schedule, copied from Mifos. A database trigger refuses changes."""

    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="instalments")
    number = models.PositiveSmallIntegerField()
    due_date = models.DateField()
    principal = models.DecimalField(max_digits=14, decimal_places=2)
    interest = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        ordering = ["loan", "number"]
        constraints = [
            models.UniqueConstraint(fields=["loan", "number"], name="one_instalment_per_number")
        ]

    def __str__(self):
        return f"Instalment {self.number} of {self.loan}"

    @property
    def amount(self) -> Decimal:
        return self.principal + self.interest

"""What was found and shown on one day. Everything else in this app is counted when asked for."""

from decimal import ROUND_HALF_UP, Decimal

from django.db import models


def share_of(part, whole) -> Decimal | None:
    """In percent with one decimal. None: there is nothing to divide."""
    if not whole:
        return None
    return (Decimal(part) * 100 / whole).quantize(Decimal("0.1"), ROUND_HALF_UP)


class Percentages:
    """For whatever has these four amounts: today's figures, and those saved for a month."""

    @property
    def late_pct(self) -> Decimal | None:
        """Of the money still out, the part in late loans."""
        return share_of(self.late_out, self.still_out)

    @property
    def lost_pct(self) -> Decimal | None:
        """Of all money ever lent."""
        return share_of(self.lost, self.lent)


class DailyCheck(models.Model):
    """One comparison of our books with Mifos. A database trigger refuses every change, and every
    delete except by "Reset demo"."""

    class Result(models.TextChoices):
        GOOD = "GOOD", "All good"
        UNKNOWN = "UNKNOWN", "Could not compare everything"
        PROBLEM = "PROBLEM", "Problem found"

    # On the platform's date, which the demo clock can move.
    checked_on = models.DateField()
    at = models.DateTimeField(auto_now_add=True)
    # As in StatusChange: removing staff must not need a change here. No id: by itself.
    actor_id = models.BigIntegerField(null=True, blank=True)
    actor = models.CharField(max_length=150)
    result = models.CharField(max_length=10, choices=Result)
    loans = models.PositiveIntegerField()  # how many were equal
    # [{"area", "level", "text"}], the problems first. Never names or phone numbers.
    findings = models.JSONField(default=list)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"Daily check {self.pk}"


class MonthlyFigure(Percentages, models.Model):
    """The public figures at the end of one month. Protected like a daily check."""

    # The first day of the month it is about.
    month = models.DateField(unique=True)
    # The day it was saved: the last day of the month, or later if nothing was running then.
    as_of = models.DateField()
    # As in `figures.PublicFigures`.
    loans = models.PositiveIntegerField()
    lent = models.DecimalField(max_digits=16, decimal_places=2)
    running = models.PositiveIntegerField()
    still_out = models.DecimalField(max_digits=16, decimal_places=2)
    late_loans = models.PositiveIntegerField()
    late_out = models.DecimalField(max_digits=16, decimal_places=2)
    defaulted_loans = models.PositiveIntegerField()
    written_off_loans = models.PositiveIntegerField()
    lost = models.DecimalField(max_digits=16, decimal_places=2)

    class Meta:
        ordering = ["-month"]

    def __str__(self):
        return f"Figures of {self.month:%Y-%m}"

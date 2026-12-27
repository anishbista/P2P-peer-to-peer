"""Borrow and lend requests. docs/LOS.md has the stages and who decides."""

import uuid

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models

from cde.models import Decision
from core.setting_fields import GRADES
from integrations.models import Consent


def private_file_path(instance, filename):
    """Random name, so a stored file reveals nothing about the user."""
    return f"requests/{uuid.uuid4().hex}.{instance.kind.lower()}"


class Request(models.Model):
    """What both kinds share. `status` changes only through `services.move`."""

    # Shared with the loan later, so both are easy to follow.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    # What counts from now on. Staff may approve less than was asked for.
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    asked_amount = models.DecimalField(max_digits=14, decimal_places=2)
    consents = models.ManyToManyField(Consent, related_name="+")
    # Why it was declined, or needs staff: [{"code", "text", "limits", "unknown"}]
    reasons = models.JSONField(default=list, encoder=DjangoJSONEncoder)
    # On the platform's date, which the demo clock can move.
    asked_on = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self._meta.verbose_name.capitalize()} {self.pk}"


class BorrowRequest(Request):
    kind = "borrow"

    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED"
        IN_REVIEW = "IN_REVIEW"
        NEEDS_INFO = "NEEDS_INFO"
        LISTED = "LISTED"
        SIGNING = "SIGNING"
        FUNDING = "FUNDING"
        PAID_OUT = "PAID_OUT"
        DECLINED = "DECLINED"
        CANCELLED = "CANCELLED"
        EXPIRED = "EXPIRED"
        REFUNDED = "REFUNDED"

    MOVES = {
        Status.SUBMITTED: {
            Status.LISTED,
            Status.IN_REVIEW,
            Status.DECLINED,
            Status.CANCELLED,
        },
        Status.IN_REVIEW: {
            Status.NEEDS_INFO,
            Status.LISTED,
            Status.DECLINED,
            Status.CANCELLED,
        },
        Status.NEEDS_INFO: {Status.IN_REVIEW, Status.CANCELLED},
        Status.LISTED: {Status.SIGNING, Status.EXPIRED, Status.CANCELLED},
        Status.SIGNING: {Status.FUNDING, Status.EXPIRED, Status.CANCELLED},
        Status.FUNDING: {Status.PAID_OUT, Status.REFUNDED},
    }

    status = models.CharField(max_length=12, choices=Status, default=Status.SUBMITTED)
    term_months = models.PositiveSmallIntegerField()
    purpose = models.CharField(max_length=100)
    # The last decision; null until the checks could be finished.
    decision = models.ForeignKey(
        Decision, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    # From Mifos: at the highest rate at first, at the rate offered once approved.
    rate_pct = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    monthly_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    total_interest = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    fee = models.DecimalField(max_digits=14, decimal_places=2)


class LimitCheck(models.Model):
    """A borrower asked how much they could borrow. No loan was asked for."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    # Made for the smallest loan. Its date is the date of the check.
    decision = models.OneToOneField(Decision, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"Limit check {self.pk}"


class LendRequest(Request):
    kind = "lend"

    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED"
        IN_REVIEW = "IN_REVIEW"
        NEEDS_INFO = "NEEDS_INFO"
        OPEN = "OPEN"
        USED_UP = "USED_UP"
        DECLINED = "DECLINED"
        CANCELLED = "CANCELLED"
        EXPIRED = "EXPIRED"

    MOVES = {
        Status.SUBMITTED: {Status.OPEN, Status.IN_REVIEW, Status.DECLINED, Status.CANCELLED},
        Status.IN_REVIEW: {Status.NEEDS_INFO, Status.OPEN, Status.DECLINED, Status.CANCELLED},
        Status.NEEDS_INFO: {Status.IN_REVIEW, Status.CANCELLED},
        Status.OPEN: {Status.USED_UP, Status.EXPIRED, Status.CANCELLED},
        # A pledge ended without a loan, so its amount came back.
        Status.USED_UP: {Status.OPEN, Status.EXPIRED},
    }

    status = models.CharField(max_length=12, choices=Status, default=Status.SUBMITTED)
    lowest_grade = models.CharField(max_length=3, choices=[(grade, grade) for grade in GRADES])
    longest_term_months = models.PositiveSmallIntegerField()
    # Each of L1 to L5: [{"code", "passed", "effect", "found"}]. "found" is for staff.
    checks = models.JSONField(default=list)
    # The last day it is open. Set when it opens.
    open_until = models.DateField(null=True, blank=True)


class StatusChange(models.Model):
    """One step of a request. A database trigger refuses every change, and every delete except
    by "Reset demo". The actor is not a foreign key: removing staff must not need a change here."""

    borrow_request = models.ForeignKey(
        BorrowRequest, on_delete=models.PROTECT, null=True, blank=True, related_name="history"
    )
    lend_request = models.ForeignKey(
        LendRequest, on_delete=models.PROTECT, null=True, blank=True, related_name="history"
    )
    old = models.CharField(max_length=12, blank=True)
    new = models.CharField(max_length=12)
    actor_id = models.BigIntegerField(null=True, blank=True)
    actor = models.CharField(max_length=150)
    note = models.CharField(max_length=500, blank=True)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(borrow_request__isnull=True)
                ^ models.Q(lend_request__isnull=True),
                name="status_change_of_one_request",
            )
        ]

    def __str__(self):
        return f"{self.old or 'New'} → {self.new}"


class Question(models.Model):
    """What staff asked, and the answer. The answer can hold personal details, so it is kept
    only here and never in the history or the audit log."""

    borrow_request = models.ForeignKey(
        BorrowRequest, on_delete=models.PROTECT, null=True, blank=True, related_name="questions"
    )
    lend_request = models.ForeignKey(
        LendRequest, on_delete=models.PROTECT, null=True, blank=True, related_name="questions"
    )
    text = models.CharField(max_length=400)
    # As in StatusChange: removing staff must not need a change here.
    asked_by_id = models.BigIntegerField()
    asked_by = models.CharField(max_length=150)
    asked_on = models.DateField()
    answer = models.TextField(max_length=1000, blank=True)
    answered_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(borrow_request__isnull=True)
                ^ models.Q(lend_request__isnull=True),
                name="question_about_one_request",
            )
        ]

    def __str__(self):
        return f"Question {self.pk}"

    @property
    def request(self):
        return self.borrow_request or self.lend_request


class RequestDocument(models.Model):
    """A file the user added to an answer. Private: only `portal.views.request_file` serves it."""

    class Kind(models.TextChoices):
        PDF = "PDF"
        JPEG = "JPEG"
        PNG = "PNG"

    question = models.ForeignKey(Question, on_delete=models.PROTECT, related_name="documents")
    kind = models.CharField(max_length=4, choices=Kind)
    file = models.FileField(upload_to=private_file_path)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pk"]

    def __str__(self):
        return f"File {self.pk}"

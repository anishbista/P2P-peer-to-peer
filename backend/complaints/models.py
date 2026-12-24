"""What app users complain about, and what staff answered."""

import uuid

from django.conf import settings
from django.db import models


class Complaint(models.Model):
    """The texts can hold personal details, so they are kept only here and never in the audit log.
    They go when the user is deleted."""

    class Topic(models.TextChoices):
        PAYMENT = "PAYMENT", "A payment"
        LOAN = "LOAN", "A loan or a request"
        ACCOUNT = "ACCOUNT", "Account or ID check"
        STAFF = "STAFF", "How I was treated"
        OTHER = "OTHER", "Something else"

    class Status(models.TextChoices):
        OPEN = "OPEN"
        ANSWERED = "ANSWERED"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="complaints"
    )
    topic = models.CharField(max_length=10, choices=Topic)
    text = models.TextField(max_length=1000)
    status = models.CharField(max_length=10, choices=Status, default=Status.OPEN)
    # Both on the platform's date, which the demo clock can move.
    sent_on = models.DateField()
    due_on = models.DateField()  # the last day to answer
    answer = models.TextField(max_length=1000, blank=True)
    # As in Question: removing staff must not need a change here.
    answered_by_id = models.BigIntegerField(null=True, blank=True)
    answered_by = models.CharField(max_length=150, blank=True)
    answered_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Complaint {self.pk}"

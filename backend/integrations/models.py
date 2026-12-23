from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models
from django.utils import timezone

from .mifos.interface import ACTIONS


class OutboxItem(models.Model):
    """One change for Mifos. Saved together with our own change, then sent until it arrives."""

    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting"
        SENT = "sent", "Sent"
        REFUSED = "refused", "Refused"

    # Names the action, so that asking for the same one twice saves it once.
    key = models.CharField(max_length=40, unique=True)
    # Items of one group are sent in order: a later one waits for the earlier ones.
    group = models.CharField(max_length=60, blank=True)
    action = models.CharField(max_length=40, choices=ACTIONS)
    # Money is kept as text, never as a float. No personal details: this row is never deleted.
    payload = models.JSONField(encoder=DjangoJSONEncoder)
    status = models.CharField(max_length=10, choices=Status, default=Status.WAITING, db_index=True)
    attempts = models.PositiveIntegerField(default=0)
    # Mifos repeats its old answer for a key it has refused, so a new try needs a new number.
    round = models.PositiveIntegerField(default=1)
    next_try_at = models.DateTimeField(default=timezone.now)
    last_error = models.CharField(max_length=500, blank=True)
    result = models.JSONField(encoder=DjangoJSONEncoder, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-pk"]
        indexes = [models.Index(fields=["group", "status"])]

    def __str__(self):
        return f"{self.action} {self.key}"

    @property
    def wire_key(self) -> str:
        """The idempotency key Mifos sees. It allows 50 characters."""
        return f"{self.key}-{self.round}"


class MifosCustomer(models.Model):
    """The number of a user's customer record in Mifos."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mifos_customers"
    )
    # The mock and the real Mifos each give their own numbers.
    mode = models.CharField(max_length=10)
    client_id = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "mode"], name="one_mifos_customer_per_user")
        ]

    def __str__(self):
        return f"{self.client_id} ({self.mode})"


class MockMifosRecord(models.Model):
    """What the mock Mifos remembers. Used only while MIFOS_MODE is "mock"."""

    kind = models.CharField(max_length=30)
    reference = models.CharField(max_length=60)
    data = models.JSONField(encoder=DjangoJSONEncoder, default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["kind", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["kind", "reference"], name="one_mock_record_each")
        ]

    def __str__(self):
        return f"{self.kind}: {self.reference}"

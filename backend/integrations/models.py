from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models
from django.utils import timezone

from .mifos.interface import ACTIONS
from .outside.interface import Service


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


class Consent(models.Model):
    """A user agreed to one kind of check. Saved before the check is made."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="consents"
    )
    service = models.CharField(max_length=20, choices=Service)
    purpose = models.CharField(max_length=200)
    agreed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"{self.get_service_display()}: {self.purpose}"


class ServiceCall(models.Model):
    """One check of a person. Holds how it ended, never what the service told us."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="service_calls"
    )
    consent = models.ForeignKey(Consent, on_delete=models.CASCADE, related_name="calls")
    service = models.CharField(max_length=20, choices=Service)
    outcome = models.CharField(max_length=20)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"{self.get_service_display()}: {self.outcome}"


class MockPerson(models.Model):
    """A demo person, and what the mock services know about them."""

    code = models.CharField(max_length=12, unique=True)
    # Empty after the user was deleted; "Reset demo" brings them back.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="mock_person",
    )
    nid_number = models.CharField(max_length=20)
    # As the National ID register has them.
    registered_name = models.CharField(max_length=180)
    date_of_birth = models.DateField()
    # bureau, income, bank and device, as in seed/demo_people.json
    world = models.JSONField(encoder=DjangoJSONEncoder)

    class Meta:
        ordering = ["code"]
        verbose_name_plural = "mock people"

    def __str__(self):
        return self.code


class MockFailure(models.Model):
    """A failure that staff switched on. No row: the mock works."""

    service = models.CharField(max_length=20, unique=True)
    failure = models.CharField(max_length=20)

    def __str__(self):
        return f"{self.service}: {self.failure}"


class MockPayment(models.Model):
    """A transfer or wallet payment inside the mock bank or wallet. Not our own books."""

    service = models.CharField(max_length=20, choices=Service)
    key = models.CharField(max_length=64)
    payer = models.CharField(max_length=60)
    payee = models.CharField(max_length=60)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    succeeded = models.BooleanField()
    message_on = models.DateField()
    # How often the message still has to be handed out.
    copies = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(fields=["service", "key"], name="one_mock_payment_per_key")
        ]

    def __str__(self):
        return f"{self.service} {self.key}"


class MockBalance(models.Model):
    """What an Admin put on a user's account at the mock bank. The newest one counts, plus the
    payments after it. Older ones stay, so it is clear what happened."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mock_balances"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    # Number of the last `MockPayment` before it: that one is already in the amount.
    after_payment = models.PositiveBigIntegerField()
    set_by = models.CharField(max_length=150)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"{self.user_id}: {self.amount}"

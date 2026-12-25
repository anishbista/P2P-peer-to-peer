"""Where the money of a person comes from and goes to."""

from django.conf import settings
from django.db import models

from integrations.outside.interface import Service

from .banks import BANKS


class PaymentAccount(models.Model):
    """One account of a person. Only banks today; a wallet would be another kind.

    A new one replaces the old one, which stays: transfers point to the account they used.
    """

    class Kind(models.TextChoices):
        BANK = "BANK", "Bank account"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payment_accounts"
    )
    kind = models.CharField(max_length=10, choices=Kind, default=Kind.BANK)
    provider = models.CharField(max_length=30)  # a code of `banks.py`
    # Only for the bank. Everyone else sees `ending`.
    number = models.CharField(max_length=20)
    # The name on the ID when it was added. The bank confirmed it.
    holder = models.CharField(max_length=180)
    added_on = models.DateField()
    replaced_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(replaced_on=None),
                name="one_payment_account_in_use",
            ),
            models.UniqueConstraint(
                fields=["kind", "provider", "number"],
                condition=models.Q(replaced_on=None),
                name="payment_account_of_one_person",
            ),
        ]

    def __str__(self):
        return f"Payment account {self.pk}"

    @property
    def ending(self) -> str:
        return self.number[-4:]

    @property
    def provider_name(self) -> str:
        return BANKS.get(self.provider, self.provider)

    @property
    def service(self) -> Service:
        """Who moves the money of this account."""
        return {self.Kind.BANK: Service.BANK}[self.kind]

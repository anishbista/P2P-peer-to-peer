from django.conf import settings
from django.db import models


class Role(models.TextChoices):
    """Each role is a Django group with this name."""

    BORROWER = "Borrower"
    LENDER = "Lender"
    REVIEWER = "Reviewer"
    FINANCE = "Finance"
    ADMIN = "Admin"
    AUDITOR = "Auditor"


APP_ROLES = [Role.BORROWER, Role.LENDER]
STAFF_ROLES = [Role.REVIEWER, Role.FINANCE, Role.ADMIN, Role.AUDITOR]


class PlatformSetting(models.Model):
    # Empty for settings that are the same in every scenario.
    scenario = models.CharField(max_length=30, blank=True)
    key = models.CharField(max_length=60)
    # Money and percentages are stored as text, so they never become floats.
    value = models.JSONField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scenario", "key"]
        constraints = [
            models.UniqueConstraint(fields=["scenario", "key"], name="one_value_per_setting")
        ]

    def __str__(self):
        return f"{self.scenario}: {self.key}" if self.scenario else self.key


class DemoClock(models.Model):
    """One row while the demo clock stands on a date. No row: follow the calendar."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    date = models.DateField()

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name="only_one_demo_clock")]

    def __str__(self):
        return str(self.date)


class DemoJob(models.Model):
    """Somebody asked for the two accounts with data. The helper program makes them."""

    class Status(models.TextChoices):
        WAITING = "WAITING", "Waiting for the helper program"
        RUNNING = "RUNNING", "Being made"
        DONE = "DONE", "Ready"
        FAILED = "FAILED", "Did not work"

    status = models.CharField(max_length=10, choices=Status, default=Status.WAITING)
    asked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    problem = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"{self.get_status_display()}, {self.pk}"


class AuditLog(models.Model):
    """Append-only: a database trigger refuses every update and delete.

    Holds plain ids instead of foreign keys, because deleting a user must not need
    a change here. Never store personal details: they could not be removed again.
    """

    at = models.DateTimeField(auto_now_add=True, db_index=True)
    actor_id = models.BigIntegerField(null=True, blank=True)
    actor = models.CharField(max_length=150)
    action = models.CharField(max_length=60, db_index=True)
    target = models.CharField(max_length=150)
    old_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)
    note = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-at", "-pk"]

    def __str__(self):
        return f"{self.action}: {self.target}"


class IdempotencyRecord(models.Model):
    """The answer to a POST that carried an Idempotency-Key, so a repeat gets it again."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name="+"
    )
    # "user:<id>", or "public" before sign-in: one person's key never meets another's.
    scope = models.CharField(max_length=40)
    key = models.CharField(max_length=64)
    path = models.CharField(max_length=200)
    fingerprint = models.CharField(max_length=64)
    status_code = models.PositiveSmallIntegerField(null=True, blank=True)
    # Emptied after a day, because it can hold personal details.
    body = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["scope", "key"], name="one_answer_per_key")]

    def __str__(self):
        return self.key


def is_app_user(user) -> bool:
    """Borrowers and lenders use the mobile API; staff use the web. Nobody uses both."""
    return user.is_authenticated and not (user.is_staff or user.is_superuser)

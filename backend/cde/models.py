from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


class RuleSet(models.Model):
    """One complete version of the rules. A change is a new version, never an edit."""

    class Status(models.TextChoices):
        WAITING = "waiting"
        ACTIVE = "active"
        OLD = "old"
        REJECTED = "rejected"

    # Given on approval, so the numbers in use have no gaps.
    version = models.PositiveIntegerField(null=True, blank=True, unique=True)
    status = models.CharField(max_length=10, choices=Status)
    # {"A": 85, ...}: the points each grade needs
    grades = models.JSONField()
    # What was changed, in words. Written once, when the change is asked for.
    changes = models.JSONField(default=list)
    note = models.CharField(max_length=500, blank=True)
    asked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    asked_at = models.DateTimeField(auto_now_add=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["status"],
                condition=models.Q(status__in=["active", "waiting"]),
                name="one_active_and_one_waiting_rule_set",
            )
        ]

    def __str__(self):
        return f"Version {self.version}" if self.version else f"Change {self.pk}"


class Rule(models.Model):
    """One rule in one version. Same fields as in seed/cde_rules.json. Never changed afterwards:
    a database trigger refuses it."""

    rule_set = models.ForeignKey(RuleSet, on_delete=models.PROTECT, related_name="rules")
    code = models.CharField(max_length=10)
    group = models.CharField(max_length=10)
    name = models.CharField(max_length=100)
    field = models.CharField(max_length=60)
    pass_if = models.JSONField(null=True, blank=True)
    max_points = models.PositiveSmallIntegerField(default=0)
    scale = models.JSONField(null=True, blank=True)
    bands = models.JSONField(null=True, blank=True)
    on_missing = models.CharField(max_length=20)
    reason = models.CharField(max_length=200)
    source = models.CharField(max_length=100)
    active = models.BooleanField()

    class Meta:
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(fields=["rule_set", "code"], name="one_rule_per_code")
        ]

    def __str__(self):
        return f"{self.code} {self.name}"


class Decision(models.Model):
    """One answer of the CDE, with everything it was based on. A database trigger refuses every
    change, and every delete except by "Reset demo"."""

    class Result(models.TextChoices):
        APPROVE = "APPROVE", "Approve"
        REVIEW = "REVIEW", "Staff review"
        DECLINE = "DECLINE", "Decline"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="decisions"
    )
    rule_set = models.ForeignKey(RuleSet, on_delete=models.PROTECT, related_name="decisions")
    # On the platform's date, which the demo clock can move.
    made_on = models.DateField()
    made_at = models.DateTimeField(auto_now_add=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    term_months = models.PositiveSmallIntegerField()
    scenario = models.CharField(max_length=20)
    facts = models.JSONField(encoder=DjangoJSONEncoder)
    # The platform settings at that moment.
    limits = models.JSONField(encoder=DjangoJSONEncoder)
    # The result of each rule.
    rules = models.JSONField(encoder=DjangoJSONEncoder)
    result = models.CharField(max_length=10, choices=Result)
    points = models.PositiveSmallIntegerField()
    grade = models.CharField(max_length=3)
    # [{"code": "R04", "text": "..."}]
    reasons = models.JSONField()
    offered_rate_pct = models.DecimalField(max_digits=5, decimal_places=2, null=True)
    approved_limit = models.DecimalField(max_digits=14, decimal_places=2, null=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"Decision {self.pk}: {self.get_result_display()}"

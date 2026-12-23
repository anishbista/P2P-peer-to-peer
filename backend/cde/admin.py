from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import Decision, Rule, RuleSet


@admin.register(RuleSet)
class RuleSetAdmin(ReadOnlyAdmin):
    """Ask for a change, and approve it, on the portal's Rules page."""

    list_display = ["__str__", "status", "asked_by", "asked_at", "decided_by", "decided_at"]
    list_filter = ["status"]
    list_select_related = ["asked_by", "decided_by"]


@admin.register(Rule)
class RuleAdmin(ReadOnlyAdmin):
    list_display = ["code", "name", "rule_set", "group", "active"]
    list_filter = ["group", "active", "rule_set"]
    list_select_related = ["rule_set"]
    search_fields = ["code", "name"]


@admin.register(Decision)
class DecisionAdmin(ReadOnlyAdmin):
    list_display = ["id", "user", "made_on", "result", "points", "grade", "amount", "rule_set"]
    list_filter = ["result", "grade", "scenario"]
    list_select_related = ["user", "rule_set"]
    search_fields = ["user__username"]

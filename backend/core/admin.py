from django.contrib import admin

from .models import AuditLog, DemoClock, DemoJob, IdempotencyRecord, PlatformSetting
from .services import record


class AuditedAdmin(admin.ModelAdmin):
    """Writes every add, change and delete made here to our audit log too."""

    def audit_target(self, obj) -> str:
        return f"{obj._meta.verbose_name} {obj.pk}"

    def _audit(self, request, action, obj, note=""):
        name = obj._meta.verbose_name
        record(request.user, f"admin.{action}", self.audit_target(obj), note=f"{name}{note}")

    def log_addition(self, request, obj, message):
        self._audit(request, "added", obj)
        return super().log_addition(request, obj, message)

    def log_change(self, request, obj, message):
        # Names of the changed fields only, never their values.
        parts = message if isinstance(message, list) else []
        fields = [name for part in parts for name in part.get("changed", {}).get("fields", [])]
        self._audit(request, "changed", obj, f": {', '.join(fields)}" if fields else "")
        return super().log_change(request, obj, message)

    def log_deletions(self, request, queryset):
        for obj in queryset:
            self._audit(request, "deleted", obj)
        return super().log_deletions(request, queryset)


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformSetting)
class PlatformSettingAdmin(ReadOnlyAdmin):
    """Change settings on the portal's Settings page: it checks and logs them."""

    list_display = ["key", "scenario", "value", "updated_at"]
    list_filter = ["scenario"]
    search_fields = ["key"]


@admin.register(DemoClock)
class DemoClockAdmin(ReadOnlyAdmin):
    """Move the clock on the portal's Demo tools page: it moves Mifos too."""

    list_display = ["date"]


@admin.register(DemoJob)
class DemoJobAdmin(ReadOnlyAdmin):
    """Ask for the two accounts on the portal's Demo tools page."""

    list_display = ["id", "status", "asked_by", "created_at", "started_at", "ended_at", "problem"]
    list_filter = ["status"]
    list_select_related = ["asked_by"]


@admin.register(AuditLog)
class AuditLogAdmin(ReadOnlyAdmin):
    list_display = ["at", "actor", "action", "target", "old_value", "new_value"]
    list_filter = ["action"]
    search_fields = ["actor", "target"]


@admin.register(IdempotencyRecord)
class IdempotencyRecordAdmin(ReadOnlyAdmin):
    """The saved answer is not shown: it can hold personal details."""

    list_display = ["key", "scope", "path", "status_code", "created_at"]
    search_fields = ["key", "path"]
    exclude = ["body", "fingerprint"]

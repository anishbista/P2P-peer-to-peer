from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group, User

from core.admin import AuditedAdmin
from core.models import is_app_user

from .models import LoginGuard

# Roles are changed in the portal, where the change is checked and logged.
admin.site.unregister(Group)
admin.site.unregister(User)


@admin.register(User)
class AccountAdmin(AuditedAdmin, UserAdmin):
    readonly_fields = ["is_staff", "is_superuser", "groups", "user_permissions"]

    def audit_target(self, user):
        return f"User {user.pk}" if is_app_user(user) else f"Staff {user.username}"


@admin.register(LoginGuard)
class LoginGuardAdmin(AuditedAdmin):
    """Delete a row to unlock that login at once."""

    list_display = ["username", "failures", "locked_until"]
    search_fields = ["username"]

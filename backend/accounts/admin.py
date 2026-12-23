from django.contrib import admin

from .models import LoginGuard


@admin.register(LoginGuard)
class LoginGuardAdmin(admin.ModelAdmin):
    """Delete a row to unlock that login at once."""

    list_display = ["username", "failures", "locked_until"]
    search_fields = ["username"]

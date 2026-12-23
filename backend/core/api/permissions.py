from rest_framework.permissions import IsAuthenticated

from core.models import is_app_user


class IsAppUser(IsAuthenticated):
    """Signed in, and not staff: staff work in the web portal only."""

    code = "staff_not_allowed"
    message = "Staff accounts work in the web portal, not in the app."

    def has_permission(self, request, view):
        return is_app_user(request.user)

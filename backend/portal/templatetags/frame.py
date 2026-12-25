from django import template

from core import services as core
from core.clock import today
from portal import navigation, search

register = template.Library()


@register.simple_tag(takes_context=True)
def frame(context):
    """What the sidebar and the top bar show. Empty for someone who is not signed in as staff."""
    request = context.get("request")
    user = getattr(request, "user", None)
    if user is None or not (user.is_authenticated and user.is_active and user.is_staff):
        return None
    match = request.resolver_match
    return {
        "groups": navigation.sidebar(user, match.url_name if match else ""),
        "can_search": search.can_search(user),
        "today": today(),
        "roles": ", ".join(sorted(core.roles_of(user))) or "No role yet",
    }

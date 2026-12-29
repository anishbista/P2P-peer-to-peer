"""The two looks of the portal. The app has the same ones: docs/DESIGN.md."""

COOKIE = "look"
LOOKS = {"danphe": "Danphe", "blue": "Blue"}
A_YEAR = 365 * 24 * 60 * 60


def look_of(request) -> str:
    """What this browser has chosen, or the first look."""
    chosen = request.COOKIES.get(COOKIE)
    return chosen if chosen in LOOKS else "danphe"


def other_look(request) -> dict:
    now = look_of(request)
    [(key, name)] = [item for item in LOOKS.items() if item[0] != now]
    return {"key": key, "name": name}

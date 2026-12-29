"""Business logic for core. Template views and API views both call these functions."""

import json
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.contrib.auth.models import Group
from django.db import transaction
from django.db.models import Q

from . import clock
from .exceptions import DomainError
from .models import APP_ROLES, STAFF_ROLES, AuditLog, PlatformSetting, Role, is_app_user
from .setting_fields import (
    APPROVAL_MODES,
    BASE_FIELDS,
    FIXED,
    LEGAL_MAX_RATE_PCT,
    LEGAL_SCENARIO,
    ORDER,
    SCENARIO_FIELDS,
    SettingField,
)
from .signals import settings_changed

ACTIVE_SCENARIO = "active_scenario"
SEED_FILE = settings.BASE_DIR.parent / "seed" / "platform_settings.json"


def get_health() -> dict:
    return {"status": "ok", "debug": settings.DEBUG}


# --- Audit log ---


def actor_name(user) -> str:
    """App users are named by id: their username is a phone number."""
    if user is None or not user.is_authenticated:
        return "System"
    return f"App user {user.pk}" if is_app_user(user) else user.username


def record(actor, action: str, target: str, *, old=None, new=None, note: str = "") -> AuditLog:
    """Call inside the same transaction as the change, so neither is saved alone."""
    return AuditLog.objects.create(
        actor_id=getattr(actor, "pk", None),
        actor=actor_name(actor),
        action=action,
        target=target[:150],
        old_value=old,
        new_value=new,
        note=note[:500],
    )


def list_audit(*, search: str = "", action: str = ""):
    entries = AuditLog.objects.all()
    if action:
        entries = entries.filter(action=action)
    for word in search.split():
        entries = entries.filter(Q(actor__icontains=word) | Q(target__icontains=word))
    return entries


def audit_actions() -> list[str]:
    return list(AuditLog.objects.order_by("action").values_list("action", flat=True).distinct())


# --- Roles ---


def roles_of(user) -> set[str]:
    if not user.is_authenticated or not user.is_active:
        return set()
    allowed = APP_ROLES if is_app_user(user) else STAFF_ROLES
    roles = set(user.groups.filter(name__in=allowed).values_list("name", flat=True))
    if user.is_superuser:
        roles.add(Role.ADMIN.value)
    return roles


def has_role(user, *roles: Role) -> bool:
    """An Admin may do everything the other staff can do."""
    mine = roles_of(user)
    return bool(mine & {role.value for role in roles}) or Role.ADMIN.value in mine


@transaction.atomic
def set_roles(user, roles, *, actor):
    """Replace all roles. App users get only app roles, and staff only staff roles."""
    allowed = {role.value for role in (APP_ROLES if is_app_user(user) else STAFF_ROLES)}
    new = {str(role) for role in roles}
    if not new <= allowed:
        raise DomainError("role_not_allowed", "This account cannot have that role.")
    old = set(user.groups.values_list("name", flat=True))
    if old == new:
        return
    if actor is not None and actor.pk == user.pk:
        raise DomainError("own_roles", "You cannot change your own roles.")
    user.groups.set([Group.objects.get_or_create(name=name)[0] for name in new])
    target = f"User {user.pk}" if is_app_user(user) else f"Staff {user.username}"
    record(actor, "roles.changed", target, old=sorted(old), new=sorted(new))


# --- Platform settings ---


def _parse(field: SettingField, raw):
    """Turn a stored or typed value into the type the code uses, or raise ValueError."""
    if field.kind == "text":
        return str(raw)
    if field.kind == "mode":
        if raw not in APPROVAL_MODES:
            raise ValueError("Choose one of the options.")
        return raw
    try:
        number = Decimal(str(raw))
    except InvalidOperation:
        raise ValueError("Enter a number.") from None
    if not number.is_finite():
        raise ValueError("Enter a number.")
    if field.kind == "whole":
        if number != number.to_integral_value():
            raise ValueError("Enter a whole number.")
        number = int(number)
    else:
        if number != round(number, 2):
            raise ValueError("Use at most 2 decimals.")
        number = round(number, 2)
    high = 100 if field.kind == "percent" else field.high
    if number < field.low:
        raise ValueError(f"Must be at least {field.low}.")
    if high is not None and number > high:
        raise ValueError(f"Must be at most {high}.")
    return number


def _store(value):
    return str(value) if isinstance(value, Decimal) else value


def _fields(scenario: str) -> dict[str, SettingField]:
    return SCENARIO_FIELDS if scenario else BASE_FIELDS


def _start_values(path) -> dict[tuple[str, str], object]:
    seed = json.loads(path.read_text(), parse_float=Decimal)
    values = {("", ACTIVE_SCENARIO): seed["active_scenario"]}
    for scenario, items in {"": seed["base"], **seed["scenarios"]}.items():
        for key, value in items.items():
            parts = value.items() if isinstance(value, dict) else [("", value)]
            for part, item in parts:
                name = f"{key}.{part}" if part else key
                values[scenario, name] = _store(_parse(_fields(scenario)[name], item))
    return values


def load_settings(path=SEED_FILE):
    """Add the settings that are missing. Never touches one that already has a value."""
    values = _start_values(path)
    PlatformSetting.objects.bulk_create(
        [PlatformSetting(scenario=s, key=k, value=v) for (s, k), v in values.items()],
        ignore_conflicts=True,
    )


@transaction.atomic
def restore_settings(*, actor):
    """Put every limit and the scenario back to the start values. For "Reset demo"."""
    values = _start_values(SEED_FILE)
    scenario = values.pop(("", ACTIVE_SCENARIO))
    update_settings({k: v for k, v in values.items() if k[1] not in FIXED}, actor=actor)
    switch_scenario(scenario, actor=actor)


def all_settings() -> dict[str, dict]:
    """Every value, by scenario. "" holds the ones shared by all scenarios."""
    values: dict[str, dict] = {}
    for row in PlatformSetting.objects.all():
        known = _fields(row.scenario).get(row.key)
        if known:
            values.setdefault(row.scenario, {})[row.key] = _parse(known, row.value)
        elif row.key == ACTIVE_SCENARIO:
            values.setdefault("", {})[ACTIVE_SCENARIO] = row.value
    return values


def platform_settings(scenario: str = "") -> dict:
    """The values in force now: the shared ones plus those of the active scenario.

    Name a scenario to see what would be in force there.
    """
    values = all_settings()
    current = dict(values[""])
    if scenario:
        if scenario not in values:
            raise DomainError("unknown_scenario", "Choose one of the scenarios.")
        current[ACTIVE_SCENARIO] = scenario
    rates = {}
    for key, value in values[current[ACTIVE_SCENARIO]].items():
        if key.startswith("rate_by_grade."):
            rates[key.removeprefix("rate_by_grade.")] = value
        elif key == "label":
            current["scenario_label"] = value
        else:
            current[key] = value
    return current | {"rate_by_grade": rates}


def public_settings() -> dict:
    """What the app may know, with the platform's date: the phone's own can differ."""
    return platform_settings() | {"today": clock.today()}


def scenario_notice() -> str:
    """Text for the label on every page, or "" while the legal scenario is on."""
    active = PlatformSetting.objects.filter(scenario="", key=ACTIVE_SCENARIO).first()
    if active is None or active.value == LEGAL_SCENARIO:
        return ""
    return PlatformSetting.objects.get(scenario=active.value, key="label").value


def _check_together(values: dict[str, dict]):
    """Rules that compare settings with each other."""
    base = values[""]
    for small, large in ORDER:
        if base[small] > base[large]:
            raise DomainError(
                "invalid_setting",
                f'"{BASE_FIELDS[small].label}" cannot be more than "{BASE_FIELDS[large].label}".',
                field=small,
            )
    for scenario, items in values.items():
        if not scenario:
            continue
        top = items["max_rate_pct"]
        if scenario == LEGAL_SCENARIO and top > LEGAL_MAX_RATE_PCT:
            raise DomainError(
                "invalid_setting",
                f"The law allows at most {LEGAL_MAX_RATE_PCT}% a year in this scenario.",
                field=f"{scenario}.max_rate_pct",
            )
        for key, rate in items.items():
            if key.startswith("rate_by_grade.") and rate > top:
                raise DomainError(
                    "invalid_setting",
                    "A grade's rate cannot be above the highest rate.",
                    field=f"{scenario}.{key}",
                )


@transaction.atomic
def update_settings(changes: dict[tuple[str, str], object], *, actor) -> int:
    """Save {(scenario, key): value} and log each real change. Returns how many changed."""
    rows = {(row.scenario, row.key): row for row in PlatformSetting.objects.select_for_update()}
    before = platform_settings()
    changed = 0
    for (scenario, key), raw in changes.items():
        field = _fields(scenario).get(key)
        row = rows.get((scenario, key))
        name = f"{scenario}.{key}" if scenario else key
        if field is None or row is None or key in FIXED:
            raise DomainError("unknown_setting", "This setting cannot be changed.", field=name)
        try:
            new = _parse(field, raw)
        except ValueError as error:
            raise DomainError("invalid_setting", str(error), field=name) from error
        if new == _parse(field, row.value):
            continue
        old, row.value = row.value, _store(new)
        row.save()
        record(actor, "setting.changed", name, old=old, new=row.value)
        changed += 1
    _check_together(all_settings())
    if changed:
        settings_changed.send(PlatformSetting, before=before, after=platform_settings())
    return changed


@transaction.atomic
def switch_scenario(scenario: str, *, actor):
    row = PlatformSetting.objects.select_for_update().get(scenario="", key=ACTIVE_SCENARIO)
    if scenario not in all_settings() or not scenario:
        raise DomainError("unknown_scenario", "Choose one of the scenarios.")
    if scenario == row.value:
        return
    before = platform_settings()
    old, row.value = row.value, scenario
    row.save()
    record(actor, "scenario.switched", ACTIVE_SCENARIO, old=old, new=scenario)
    settings_changed.send(PlatformSetting, before=before, after=platform_settings())


# --- What staff may open ---

PAGE_ROLES = {
    "dashboard": [Role.REVIEWER, Role.FINANCE],
    "users": [Role.REVIEWER],
    "requests": [Role.REVIEWER],
    "mifos": [Role.FINANCE],
    "escrow": [Role.FINANCE],
    "late": [Role.REVIEWER, Role.FINANCE],
    "check": [Role.FINANCE],
    "complaints": [Role.REVIEWER, Role.FINANCE],
    "rules": [Role.ADMIN],
    "settings": [Role.ADMIN],
    "audit": [Role.AUDITOR],
    "staff": [Role.ADMIN],
    "balances": [Role.ADMIN],
    "demo": [Role.ADMIN],
}


def may_open(user, page: str) -> bool:
    if page in ("demo", "balances") and not settings.DEMO_TOOLS:
        return False
    return user.is_authenticated and user.is_staff and has_role(user, *PAGE_ROLES[page])


def staff_menu(user) -> list[str]:
    return [page for page in PAGE_ROLES if may_open(user, page)]

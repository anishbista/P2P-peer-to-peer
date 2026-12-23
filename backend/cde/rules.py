"""What a rule may look like: the facts it may use, the numbers staff may change, and the checks."""

import copy
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from core.exceptions import DomainError

from .engine import POINTS, REVIEW, STOP, plain

MOST_POINTS = 100


@dataclass(frozen=True)
class Fact:
    label: str
    unit: str = ""
    # The range a limit for this fact must be in.
    low: int = 0
    high: int = 100_000_000


# The only facts a rule may use. Never add caste, religion, ethnicity, gender, marital status or
# home district, nor contacts, photos or messages from the phone (docs/CDE_RULES.md).
FACTS = {
    "user.kyc_status": Fact("Identity status"),
    "user.age_years": Fact("Age", "years", low=18, high=100),
    "bureau.is_blacklisted": Fact("On the blacklist"),
    "bureau.score": Fact("Credit score", low=60, high=960),
    "bureau.days_late_now": Fact("Days late elsewhere", "days"),
    "bureau.months_history": Fact("Credit history", "months"),
    "bureau.inquiries_90d": Fact("Credit applications in 90 days"),
    "bureau.active_loans": Fact("Active loans elsewhere"),
    "bureau.on_time_pct_12m": Fact("Paid on time in 12 months", "%", high=100),
    "application.p2p_total_after": Fact("Owed here with this loan", "NPR"),
    "application.term_months": Fact("Loan length", "months"),
    "application.rate_pct": Fact("Yearly interest", "%", high=100),
    "application.burden_pct": Fact("Share of income for instalments", "%", high=100),
    "income.monthly": Fact("Monthly income", "NPR"),
    "income.is_verified": Fact("Income confirmed"),
    "income.months_in_work": Fact("Time in work", "months"),
    "bank.name_match_pct": Fact("Bank name matches the ID", "%", high=100),
    "bank.balance_to_instalment": Fact("Bank balance in instalments", "times"),
    "bank.positive_months_6m": Fact("Months with money left, of 6", "months", high=6),
    "platform.days_late_now": Fact("Days late here", "days"),
    "platform.loans_repaid": Fact("Loans repaid here"),
    "device.other_accounts": Fact("Other accounts on this phone"),
}

OPERATORS = {"==": "", "<=": "at most", ">=": "at least"}
ON_MISSING = {STOP: [STOP, REVIEW, "SKIP"], REVIEW: [REVIEW, "SKIP"], POINTS: ["ZERO_POINTS"]}


@dataclass(frozen=True)
class Number:
    """A number in a rule that staff may change. The others come from the settings."""

    name: str
    label: str
    value: object


def _is_number(value) -> bool:
    return not isinstance(value, (bool, dict)) and _parsed(value) is not None


def _parsed(raw) -> Decimal | None:
    try:
        number = Decimal(str(raw))
    except InvalidOperation:
        return None
    return number if number.is_finite() else None


def numbers_of(rule) -> list[Number]:
    unit = FACTS[rule.field].unit
    unit = f" ({unit})" if unit else ""
    found = []
    if rule.pass_if:
        value = rule.pass_if["value"]
        if isinstance(value, list):
            for place, (item, label) in enumerate(zip(value, ["From", "To"], strict=True)):
                if _is_number(item):
                    found.append(Number(f"limit_{place}", label + unit, item))
        elif _is_number(value):
            label = OPERATORS[rule.pass_if["operator"]].capitalize() or "Exactly"
            found.append(Number("limit", label + unit, value))
    if rule.scale:
        found += [
            Number("scale_from", f"No points at{unit}", rule.scale["from"]),
            Number("scale_to", f"All points at{unit}", rule.scale["to"]),
        ]
    if rule.group == POINTS:
        found.append(Number("max_points", "Most points", rule.max_points))
    for place, band in enumerate(rule.bands or []):
        label = f"Line {place + 1}: {OPERATORS[band['operator']]}{unit}"
        found += [
            Number(f"band_{place}_value", label, band["value"]),
            Number(f"band_{place}_points", f"Line {place + 1}: points", band["points"]),
        ]
    return found


def with_numbers(rule, new: dict) -> dict:
    """The changed parts of `rule`, for {number name: typed value}."""
    known = {number.name for number in numbers_of(rule)}
    parts = {name: copy.deepcopy(getattr(rule, name)) for name in ("pass_if", "scale", "bands")}
    parts["max_points"] = rule.max_points
    for name, raw in new.items():
        if name not in known:
            raise DomainError("unknown_number", "This rule has no such number.", field=name)
        number = _parsed(raw)
        if number is None:
            raise DomainError("invalid_rule", "Enter a number.", field=name)
        if number != round(number, 2):
            raise DomainError("invalid_rule", "Use at most 2 decimals.", field=name)
        is_whole = number == number.to_integral_value()
        if name.endswith("points") and not is_whole:
            raise DomainError("invalid_rule", "Points must be a whole number.", field=name)
        value = int(number) if is_whole else str(number)
        match name.split("_"):
            case ["limit"]:
                parts["pass_if"]["value"] = value
            case ["limit", place]:
                parts["pass_if"]["value"][int(place)] = value
            case ["scale", end]:
                parts["scale"][end] = value
            case ["max", "points"]:
                parts["max_points"] = value
            case ["band", place, part]:
                parts["bands"][int(place)][part] = value
    return parts


def _unit(unit: str) -> str:
    return unit if unit in ("", "%") else f" {unit}"


def needs(condition: dict, unit: str, limits: dict) -> str:
    """ "at least 721", in words for staff."""

    def shown(item):
        if isinstance(item, bool):
            return "yes" if item else "no"
        if isinstance(item, dict):
            if "field" in item:
                return "the borrowing limit"
            item = limits[item["setting"]]
        return plain(item)

    value = condition["value"]
    unit = "" if isinstance(value, dict) and "field" in value else _unit(unit)
    if condition["operator"] == "between":
        return f"between {shown(value[0])} and {shown(value[1])}{unit}"
    exactly = "exactly" if condition["operator"] == "==" and _is_number(value) else ""
    return f"{OPERATORS[condition['operator']] or exactly} {shown(value)}{unit}".strip()


def describe(rule, limits: dict) -> str:
    unit = FACTS[rule.field].unit
    if rule.pass_if:
        return needs(rule.pass_if, unit, limits)
    if rule.scale:
        return (
            f"{plain(rule.scale['from'])} gives 0, {plain(rule.scale['to'])} gives "
            f"{rule.max_points}, evenly in between"
        )
    lines = [f"{needs(band, unit, limits)}: {band['points']} points" for band in rule.bands]
    return "; ".join([*lines, "otherwise 0"])


def uses_setting(rule) -> bool:
    return "setting" in str(rule.pass_if)


def check_rule(rule):
    """Refuse a rule that could not work, or that uses a fact nobody may use."""

    def refuse(message, field=None):
        raise DomainError("invalid_rule", f"Rule {rule.code}: {message}", field=field)

    if rule.field not in FACTS:
        refuse(f'the fact "{rule.field}" is not allowed.')
    if rule.on_missing not in ON_MISSING.get(rule.group, []):
        refuse("unknown group, or unknown answer to missing data.")
    fact = FACTS[rule.field]
    for number in numbers_of(rule):
        value = _parsed(number.value)
        is_points = number.name.endswith("points")
        low, high = (0, MOST_POINTS) if is_points else (fact.low, fact.high)
        if not low <= value <= high:
            refuse(f"must be between {plain(low)} and {plain(high)}.", number.name)
    if rule.group != POINTS:
        value = rule.pass_if["value"]
        typed = isinstance(value, list) and all(map(_is_number, value))
        if typed and _parsed(value[0]) > _parsed(value[1]):
            refuse('"From" cannot be more than "To".', "limit_0")
        return
    if rule.scale:
        if _parsed(rule.scale["from"]) >= _parsed(rule.scale["to"]):
            refuse('"No points at" must be below "All points at".', "scale_from")
        return
    for band in rule.bands:
        if band["points"] > rule.max_points:
            refuse("a line gives more than the most points.", "max_points")
    for place, (first, second) in enumerate(zip(rule.bands, rule.bands[1:], strict=False), 1):
        # The first matching line wins, so a line out of order would never be reached.
        up = _parsed(second["value"]) > _parsed(first["value"])
        if up != (second["operator"] == "<=") or first["value"] == second["value"]:
            refuse("the lines must go from best to worst.", f"band_{place}_value")
        if second["points"] >= first["points"]:
            refuse("each line must give fewer points than the one above.", f"band_{place}_points")


def check_rules(rules, *, most_active: int, active_before: int = 0):
    """`active_before`: with a lowered limit, going down in steps must stay possible."""
    for rule in rules:
        check_rule(rule)
    active = [rule for rule in rules if rule.active]
    if len(active) > most_active and len(active) > active_before:
        raise DomainError(
            "too_many_rules",
            f"At most {most_active} rules can be active, and this would make {len(active)}. "
            "Switch another rule off first.",
            field="active",
        )
    points = sum(rule.max_points for rule in active)
    if points > MOST_POINTS:
        raise DomainError(
            "invalid_rule",
            f"All rules together can give at most {MOST_POINTS} points, and this makes {points}.",
            field="max_points",
        )

"""The decision itself: facts, rules and limits in, decision out.

Pure on purpose: nothing here may read the database, the clock or a service, so the same input
always gives the same decision. `services.py` collects the facts and saves the result.
"""

from dataclasses import dataclass
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal, InvalidOperation

STOP, REVIEW, POINTS = "STOP", "REVIEW", "POINTS"
APPROVE, DECLINE = "APPROVE", "DECLINE"
PASSED, FAILED, SKIPPED, SCORED = "passed", "failed", "skipped", "scored"
NO_SCORE_GRADE = "NEW"
LIMIT_STEP = 1000  # the approved limit is rounded down to this many rupees


@dataclass(frozen=True)
class RuleResult:
    code: str
    group: str
    name: str
    field: str
    value: object  # the fact; None when it is unknown
    needed: list  # the numbers it was compared with
    outcome: str
    # What a failure leads to. Not always the group: unknown facts can have another effect.
    effect: str = ""
    points: int = 0
    max_points: int = 0
    reason: str = ""


@dataclass(frozen=True)
class Result:
    result: str
    points: int
    grade: str
    failed_stop: list[str]
    failed_review: list[str]
    reasons: list[dict]
    offered_rate_pct: Decimal | None
    approved_limit: Decimal | None
    rules: list[RuleResult]


def as_number(value):
    """Numbers become Decimal, also when they were saved as text. Anything else stays as it is."""
    if isinstance(value, bool) or value is None:
        return value
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return value


def plain(value) -> str:
    """10.00 -> 10, 50000 -> 50,000"""
    number = as_number(value)
    return f"{number.normalize():,f}" if isinstance(number, Decimal) else str(value)


def rupees(value) -> str:
    """An amount of money in a text: 25000.00 -> 25,000, and 2197.90 -> 2,197.90, never 2,197.9"""
    amount = Decimal(value)
    return f"{amount:,.0f}" if amount == amount.to_integral_value() else f"{amount:,.2f}"


def _limit(spec, facts: dict, limits: dict):
    if isinstance(spec, dict):
        return limits[spec["setting"]] if "setting" in spec else facts[spec["field"]]
    return spec


def _needed(condition: dict, facts: dict, limits: dict) -> list:
    value = condition["value"]
    return [_limit(item, facts, limits) for item in (value if isinstance(value, list) else [value])]


def _holds(operator: str, value, needed: list) -> bool:
    value, needed = as_number(value), [as_number(item) for item in needed]
    match operator:
        case "==":
            return value == needed[0]
        case "<=":
            return value <= needed[0]
        case ">=":
            return value >= needed[0]
        case "between":
            return needed[0] <= value <= needed[1]
    raise ValueError(f"Unknown operator: {operator}")


def _points(rule, value) -> int:
    if value is None:
        return 0
    if rule.scale:
        low, high = as_number(rule.scale["from"]), as_number(rule.scale["to"])
        share = min(max((as_number(value) - low) / (high - low), Decimal(0)), Decimal(1))
        return int((share * rule.max_points).quantize(Decimal(1), ROUND_HALF_UP))
    for band in rule.bands:
        if _holds(band["operator"], value, [band["value"]]):
            return band["points"]
    return 0


def _run(rule, facts: dict, limits: dict) -> RuleResult:
    value = facts[rule.field]
    about = {"code": rule.code, "group": rule.group, "name": rule.name}
    about |= {"field": rule.field, "value": value}
    if rule.group == POINTS:
        return RuleResult(
            **about,
            needed=[],
            outcome=SCORED,
            points=_points(rule, value),
            max_points=rule.max_points,
        )
    needed = _needed(rule.pass_if, facts, limits)
    if value is None:
        if rule.on_missing == "SKIP":
            return RuleResult(**about, needed=needed, outcome=SKIPPED)
        # The rule's own reason would claim something we do not know.
        reason = f"We have no information for this check: {rule.name}."
        return RuleResult(
            **about, needed=needed, outcome=FAILED, effect=rule.on_missing, reason=reason
        )
    if _holds(rule.pass_if["operator"], value, needed):
        return RuleResult(**about, needed=needed, outcome=PASSED)
    reason = rule.reason.format(*map(plain, needed))
    return RuleResult(**about, needed=needed, outcome=FAILED, effect=rule.group, reason=reason)


def comfortable_monthly(facts: dict, limits: dict) -> Decimal | None:
    """What the income still carries a month, after all instalments. None: income unknown."""
    fact = {key: as_number(value) for key, value in facts.items()}
    if fact["income.monthly"] is None:
        return None
    room = fact["income.monthly"] * as_number(limits["review_burden_pct"]) / 100
    room -= fact["bureau.existing_instalments"] or 0
    room -= fact.get("platform.open_instalments") or 0
    return max(room, Decimal(0))


def possible_limit(facts: dict, limits: dict) -> Decimal | None:
    """The smaller of what the cap leaves and what the income carries comfortably.

    An instalment grows evenly with the loan, so no interest formula is needed.
    """
    room = comfortable_monthly(facts, limits)
    if room is None:
        return None
    fact = {key: as_number(value) for key, value in facts.items()}
    by_income = fact["application.amount"] * room / fact["application.instalment"]
    by_cap = fact["application.borrower_cap"] - fact["platform.outstanding"]
    by_cap -= fact.get("platform.open_requests") or 0
    limit = (min(by_income, by_cap) / LIMIT_STEP).to_integral_value(ROUND_FLOOR) * LIMIT_STEP
    return max(limit, Decimal(0))


def _approved_limit(facts: dict, limits: dict) -> Decimal:
    """Rounding down must not contradict the loan just approved."""
    return max(possible_limit(facts, limits) or 0, as_number(facts["application.amount"]))


def decide(*, facts: dict, rules, grades: dict[str, int], limits: dict) -> Result:
    """Run every active rule, even after one fails, so the person sees all reasons at once.

    `facts` must hold every field the rules ask for, with None for what is unknown.
    """
    results = [_run(rule, facts, limits) for rule in rules if rule.active]
    failed_stop = [r.code for r in results if r.effect == STOP]
    failed_review = [r.code for r in results if r.effect == REVIEW]
    points = sum(r.points for r in results)
    if facts["bureau.score"] is None:
        grade = NO_SCORE_GRADE
    else:
        best_first = sorted(grades.items(), key=lambda item: -item[1])
        grade = next(name for name, needed in best_first if points >= needed)

    if failed_stop:
        result = DECLINE
    elif failed_review:
        result = REVIEW
    elif points >= limits["approve_at_points"]:
        # Without a credit score only staff may say yes.
        result = REVIEW if grade == NO_SCORE_GRADE else APPROVE
    elif points >= limits["review_at_points"]:
        result = REVIEW
    else:
        result = DECLINE

    approved = result == APPROVE
    reasons = [{"code": r.code, "text": r.reason} for r in results if r.outcome == FAILED]
    if not approved and not reasons:
        no_score = grade == NO_SCORE_GRADE
        text = "There is no credit score." if no_score else "Too few points in total."
        reasons = [{"code": "NO_SCORE" if no_score else "POINTS", "text": text}]
    highest = limits["max_rate_pct"]
    return Result(
        result=result,
        points=points,
        grade=grade,
        failed_stop=failed_stop,
        failed_review=failed_review,
        reasons=reasons,
        # Grade D has no rate of its own; it gets here only if staff lower the points needed.
        offered_rate_pct=limits["rate_by_grade"].get(grade, highest) if approved else None,
        approved_limit=_approved_limit(facts, limits) if approved else None,
        rules=results,
    )

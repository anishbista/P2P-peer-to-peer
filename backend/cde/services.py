"""The credit decision engine around `engine.py`: rule versions, facts and saved decisions."""

import json
from dataclasses import asdict, dataclass, replace
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import connection, transaction
from django.forms.models import model_to_dict
from django.utils import timezone

from core.clock import today
from core.exceptions import Conflict, DomainError, NotAllowed
from core.services import all_settings, platform_settings, record
from core.setting_fields import LEGAL_SCENARIO
from integrations import services as integrations
from integrations.outside.interface import BankReport, BureauReport, IncomeReport, Service
from loans import services as loans
from registration import services as registration
from registration.models import IncomeDetail

from .engine import POINTS, Result, as_number, decide
from .models import Decision, Rule, RuleSet
from .rules import FACTS, Fact, check_rules, describe, numbers_of, with_numbers

SEED_FILE = settings.BASE_DIR.parent / "seed" / "cde_rules.json"
RULE_FIELDS = [field.name for field in Rule._meta.fields if field.name not in ("id", "rule_set")]


# --- Rule versions ---


def _one_at_a_time():
    """Changes of the rules wait for each other. Ends with the transaction."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(2084)")


def _seed() -> tuple[dict, list[Rule]]:
    seed = json.loads(SEED_FILE.read_text())
    return seed["grades"], [Rule(**row) for row in seed["rules"]]


def _save_rules(rule_set: RuleSet, rules: list[Rule]):
    Rule.objects.bulk_create(
        [
            Rule(rule_set=rule_set, **{name: getattr(rule, name) for name in RULE_FIELDS})
            for rule in rules
        ]
    )


@transaction.atomic
def load_rules():
    """Make version 1 from the seed file. Does nothing when there are rules already."""
    _one_at_a_time()
    if RuleSet.objects.exists():
        return
    grades, rules = _seed()
    check_rules(rules, most_active=platform_settings()["max_active_rules"])
    first = RuleSet.objects.create(
        version=1,
        status=RuleSet.Status.ACTIVE,
        grades=grades,
        note="The first rules",
        decided_at=timezone.now(),
    )
    _save_rules(first, rules)


def active_rules() -> RuleSet:
    return RuleSet.objects.prefetch_related("rules").get(status=RuleSet.Status.ACTIVE)


def find_version(version: int) -> RuleSet | None:
    return rule_history().prefetch_related("rules").filter(version=version).first()


def waits_for(person) -> bool:
    """A change of the rules that this person may decide, because another Admin asked for it."""
    waiting = RuleSet.objects.filter(status=RuleSet.Status.WAITING)
    return waiting.exclude(asked_by=person).exists()


def waiting_change() -> RuleSet | None:
    return (
        RuleSet.objects.prefetch_related("rules")
        .select_related("asked_by")
        .filter(status=RuleSet.Status.WAITING)
        .first()
    )


def rule_history():
    """Every version that was ever in use, and the changes that were turned down."""
    return RuleSet.objects.exclude(status=RuleSet.Status.WAITING).select_related(
        "asked_by", "decided_by"
    )


def _changed_words(old: Rule, new: Rule) -> list[str]:
    words = []
    if old.active != new.active:
        words.append(f"{new.code} {new.name}: switched {'on' if new.active else 'off'}")
    before = {number.name: number for number in numbers_of(old)}
    for number in numbers_of(new):
        was = before[number.name].value
        if Decimal(str(was)) != Decimal(str(number.value)):
            words.append(f"{new.code} {new.name}, {number.label}: {was} → {number.value}")
    return words


@transaction.atomic
def ask_change(code: str, *, active: bool, numbers: dict, note: str, actor) -> RuleSet:
    """Prepare a new version in which one rule is different. It waits for another person."""
    _one_at_a_time()
    if waiting_change():
        raise Conflict("change_waiting", "Another change is waiting. Decide on that one first.")
    if not note.strip():
        raise DomainError("reason_required", "Say why this change is needed.", field="note")
    current = active_rules()
    rules, words = [], []
    for rule in current.rules.all():
        if rule.code == code:
            same = {name: getattr(rule, name) for name in RULE_FIELDS}
            new = Rule(**same | with_numbers(rule, numbers) | {"active": active})
            words = _changed_words(rule, new)
            rule = new
        rules.append(rule)
    if not words:
        raise DomainError("nothing_changed", "Nothing was changed.")
    _check(rules, current)
    change = RuleSet.objects.create(
        status=RuleSet.Status.WAITING,
        grades=current.grades,
        changes=words,
        note=note.strip()[:500],
        asked_by=actor,
    )
    _save_rules(change, rules)
    record(actor, "rules.change_asked", f"Rule change {change.pk}", new=words, note=change.note)
    return change


def _check(rules, current: RuleSet):
    check_rules(
        rules,
        most_active=platform_settings()["max_active_rules"],
        active_before=sum(rule.active for rule in current.rules.all()),
    )


def _find_waiting(pk: int) -> RuleSet:
    change = waiting_change()
    if change is None or change.pk != pk:
        raise Conflict("change_decided", "This change was already decided.")
    return change


def _put_in_use(rule_set: RuleSet, *, actor):
    old = active_rules()
    old.status = RuleSet.Status.OLD
    old.save(update_fields=["status"])
    rule_set.version = old.version + 1
    rule_set.status = RuleSet.Status.ACTIVE
    rule_set.decided_by = actor
    rule_set.decided_at = timezone.now()
    rule_set.save()
    record(
        actor,
        "rules.changed",
        str(rule_set),
        old=str(old),
        new=rule_set.changes,
        note=rule_set.note,
    )


@transaction.atomic
def approve_change(pk: int, *, actor) -> RuleSet:
    """Put the waiting version in use. Decisions already made keep their own version."""
    _one_at_a_time()
    change = _find_waiting(pk)
    if change.asked_by_id == actor.pk:
        raise NotAllowed("own_change", "Another Admin must approve a change you asked for.")
    # The settings can have changed since it was asked for.
    _check(change.rules.all(), active_rules())
    _put_in_use(change, actor=actor)
    return change


@transaction.atomic
def reject_change(pk: int, *, reason: str, actor) -> RuleSet:
    """Turn the waiting change down. The person who asked can take it back this way too."""
    _one_at_a_time()
    change = _find_waiting(pk)
    if not reason.strip():
        raise DomainError("reason_required", "Give a reason.")
    _reject(change, reason=reason.strip()[:500], actor=actor)
    return change


def _reject(change: RuleSet, *, reason: str, actor):
    change.status = RuleSet.Status.REJECTED
    change.decided_by = actor
    change.decided_at = timezone.now()
    change.decision_note = reason
    change.save()
    record(
        actor,
        "rules.change_rejected",
        f"Rule change {change.pk}",
        old=change.changes,
        note=change.decision_note,
    )


def _content(rule_set_grades: dict, rules) -> tuple:
    return rule_set_grades, [
        model_to_dict(rule, RULE_FIELDS) for rule in sorted(rules, key=lambda rule: rule.code)
    ]


@transaction.atomic
def restore_rules(*, actor):
    """For "Reset demo": the start rules again, as a new version, so no history is lost."""
    _one_at_a_time()
    if change := waiting_change():
        _reject(change, reason="The demo was reset.", actor=actor)
    current = active_rules()
    grades, rules = _seed()
    if _content(grades, rules) == _content(current.grades, current.rules.all()):
        return
    start = RuleSet.objects.create(
        status=RuleSet.Status.WAITING,
        grades=grades,
        changes=["All rules back to the start"],
        note="The demo was reset.",
        asked_by=actor,
    )
    _save_rules(start, rules)
    _put_in_use(start, actor=actor)


# --- Facts ---


@dataclass(frozen=True)
class OpenHere:
    """The person's other borrow requests that may still become loans: total and a month."""

    amount: Decimal = Decimal(0)
    monthly: Decimal = Decimal(0)


@dataclass(frozen=True)
class Reports:
    bureau: BureauReport
    income: IncomeReport
    bank: BankReport


def owed_here(user) -> Decimal:
    """What is left to repay on loans here."""
    return loans.owed_by(user)


def _has_salary_or_business(application) -> bool:
    income = getattr(application, "income", None)
    return bool(income) and income.source in (
        IncomeDetail.Source.SALARY,
        IncomeDetail.Source.BUSINESS,
    )


def borrower_cap(user, limits: dict) -> Decimal:
    """The most this person may owe here."""
    high = _has_salary_or_business(registration.get_application(user))
    cap = "borrower_cap_with_salary_or_business_account" if high else "borrower_cap_other"
    return Decimal(limits[cap])


def _platform_facts(user) -> dict:
    """What the user did here before."""
    return {
        "platform.outstanding": owed_here(user),
        "platform.days_late_now": loans.days_late_of(user),
        "platform.loans_repaid": loans.repaid_count(user),
    }


def _identity_facts(user, limits: dict) -> dict:
    application = registration.get_application(user)
    nid, personal = getattr(application, "nid", None), getattr(application, "personal", None)
    born = nid.date_of_birth if nid and nid.confirmed_at else None
    born = born or (personal.date_of_birth if personal else None)
    now = today()
    age = born and now.year - born.year - ((now.month, now.day) < (born.month, born.day))
    income = getattr(application, "income", None)
    return {
        # The rules file writes statuses in capitals.
        "user.kyc_status": application.status.upper(),
        "user.age_years": age,
        "user.income_source": income.source if income else None,
        "application.borrower_cap": borrower_cap(user, limits),
    }


def _ratio(part: Decimal, whole: Decimal) -> Decimal | None:
    """Two places, as in the seed file's expected results: staff see the number that is compared."""
    return (part / whole).quantize(Decimal("0.01"), ROUND_HALF_UP) if whole else None


def _facts_with_loans_here(
    user, *, amount: Decimal, instalment: Decimal, elsewhere, income, open_here: OpenHere
) -> dict:
    """What the person did and owes here, and what this loan would add to it."""
    platform = _platform_facts(user)
    # Of requests that may become loans, and of loans that run. The credit bureau knows neither.
    monthly_here = open_here.monthly + loans.monthly_of(user)
    return {
        **platform,
        # Not loans yet, but together they must not break a limit.
        "platform.open_requests": open_here.amount,
        "platform.open_instalments": monthly_here,
        "application.p2p_total_after": platform["platform.outstanding"] + open_here.amount + amount,
        "application.burden_pct": _ratio((elsewhere + monthly_here + instalment) * 100, income),
    }


def collect_facts(
    user,
    *,
    amount: Decimal,
    term_months: int,
    limits: dict,
    reports: Reports,
    open_here: OpenHere = OpenHere(),
) -> dict:
    """Everything the rules ask for, and the amounts it was worked out from. None: unknown."""
    bureau, income, bank = reports.bureau, reports.income, reports.bank
    rate = limits["max_rate_pct"]
    schedule = integrations.preview_schedule(amount=amount, rate_pct=rate, months=term_months)
    instalment = schedule.monthly_amount
    return {
        **_identity_facts(user, limits),
        **{f"bureau.{name}": value for name, value in asdict(bureau).items()},
        **{f"income.{name}": value for name, value in asdict(income).items()},
        **{f"bank.{name}": value for name, value in asdict(bank).items()},
        **_facts_with_loans_here(
            user,
            amount=amount,
            instalment=instalment,
            elsewhere=bureau.existing_instalments,
            income=income.monthly,
            open_here=open_here,
        ),
        "device.other_accounts": integrations.other_accounts_on_phone(user),
        "application.amount": amount,
        "application.term_months": term_months,
        "application.rate_pct": rate,
        "application.instalment": instalment,
        "bank.balance_to_instalment": _ratio(bank.average_balance, instalment),
    }


# --- Decisions ---


def _run(facts: dict, limits: dict, rule_set: RuleSet) -> Result:
    return decide(facts=facts, rules=rule_set.rules.all(), grades=rule_set.grades, limits=limits)


def _answer(user, *, facts: dict, limits: dict) -> Decision:
    """The decision on these facts by the rules in use. Not saved."""
    rule_set = active_rules()
    result = asdict(_run(facts, limits, rule_set))
    del result["failed_stop"], result["failed_review"]  # each rule's own result says it
    return Decision(
        user=user,
        rule_set=rule_set,
        made_on=today(),
        amount=facts["application.amount"],
        term_months=facts["application.term_months"],
        scenario=limits["active_scenario"],
        facts=facts,
        limits=limits,
        **result,
    )


def decide_for(
    user,
    *,
    amount: Decimal,
    term_months: int,
    consents: dict,
    open_here: OpenHere = OpenHere(),
) -> Decision:
    """Check a borrower for one loan and save the decision.

    `consents` holds one consent each for the bureau, income and bank check. When a service or
    Mifos does not answer this raises, and no decision is made: nobody is declined because of
    an outage. Do not call it inside a transaction that may be undone: see integrations._check.
    """
    limits = platform_settings()
    reports = Reports(
        bureau=integrations.check_bureau(user, consent=consents[Service.BUREAU]),
        income=integrations.check_income(user, consent=consents[Service.INCOME]),
        bank=integrations.check_bank_account(user, consent=consents[Service.BANK]),
    )
    facts = collect_facts(
        user,
        amount=amount,
        term_months=term_months,
        limits=limits,
        reports=reports,
        open_here=open_here,
    )
    decision = _answer(user, facts=facts, limits=limits)
    decision.save()
    return decision


def look_again(decision: Decision, *, open_here: OpenHere) -> Decision:
    """What the answer would be now, with today's loans, requests, rules and settings.

    Asks no service, so it needs no consent: what the bureau, the income and the bank check said
    stays as it was. For showing only. It is not saved, and it never decides about a loan.
    """
    user, old, limits = decision.user, decision.facts, platform_settings()
    amounts = ("application.instalment", "bureau.existing_instalments", "income.monthly")
    instalment, elsewhere, income = (as_number(old[name]) for name in amounts)
    facts = {
        **old,
        "application.amount": decision.amount,
        **_identity_facts(user, limits),
        **_facts_with_loans_here(
            user,
            amount=decision.amount,
            instalment=instalment,
            elsewhere=elsewhere or Decimal(0),
            income=income,
            open_here=open_here,
        ),
    }
    return _answer(user, facts=facts, limits=limits)


# --- Why this grade ---


@dataclass(frozen=True)
class Strength:
    code: str  # of the rule; the app translates it
    name: str
    level: str


STRONG, FAIR, WEAK, UNKNOWN = "STRONG", "FAIR", "WEAK", "UNKNOWN"
LOANS_HERE = "platform.loans_repaid"
# These depend on the loan that was asked for, not only on the person.
ABOUT_THE_LOAN = ("application.burden_pct", "bank.balance_to_instalment")


def _level(rule: dict) -> str:
    # Nobody has a record here before their first loan, so that is not a weakness.
    if rule["value"] is None or (rule["field"] == LOANS_HERE and not rule["value"]):
        return UNKNOWN
    percent = 100 * rule["points"] / rule["max_points"]
    return STRONG if percent >= 75 else FAIR if percent >= 40 else WEAK


def why_this_grade(decision: Decision, *, without: tuple = ()) -> list[Strength]:
    """How strong each part of the score is, in words. Never the borrower's own numbers.

    `without`: facts to leave out.
    """
    return [
        Strength(rule["code"], rule["name"], _level(rule))
        for rule in decision.rules
        if rule["group"] == POINTS and rule["max_points"] and rule["field"] not in without
    ]


def has_decisions(user) -> bool:
    return Decision.objects.filter(user=user).exists()


def forget_decisions(users):
    """For "Reset demo" only. The database refuses this delete without the switch."""
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL p2p.demo_reset = 'on'")
        Decision.objects.filter(user__in=users).delete()
        cursor.execute("SET LOCAL p2p.demo_reset = 'off'")


# --- Trying the rules, without saving anything ---


@dataclass(frozen=True)
class Trial:
    """A demo borrower and the loan they ask for."""

    name: str
    user: object
    amount: Decimal
    term_months: int

    def asking(self, amount: Decimal | None, term_months: int | None) -> "Trial":
        """The same person with another loan. Empty: what they asked for already."""
        return replace(
            self,
            amount=amount or self.amount,
            term_months=term_months or self.term_months,
        )


def try_person(trial: Trial, *, scenario: str, rule_sets: list[RuleSet]) -> tuple[dict, list]:
    """The facts and the result under each rule set. Works only for demo people."""
    limits = platform_settings(scenario)
    bureau, income, bank = integrations.demo_reports(trial.user)
    facts = collect_facts(
        trial.user,
        amount=trial.amount,
        term_months=trial.term_months,
        limits=limits,
        reports=Reports(bureau, income, bank),
    )
    return facts, [_run(facts, limits, rule_set) for rule_set in rule_sets]


def scenarios() -> dict[str, str]:
    """{name: label}, the legal one first."""
    names = sorted(filter(None, values := all_settings()), key=lambda name: name != LEGAL_SCENARIO)
    return {name: values[name]["label"] for name in names}


def compare_on(trials: list[Trial], old: RuleSet, new: RuleSet) -> list[dict]:
    """Old and new result of each demo borrower in each scenario."""
    rows = []
    for trial in trials:
        for scenario, label in scenarios().items():
            _, (before, after) = try_person(trial, scenario=scenario, rule_sets=[old, new])
            differs = (before.result, before.points, before.grade, before.reasons) != (
                after.result,
                after.points,
                after.grade,
                after.reasons,
            )
            rows.append(
                {
                    "name": trial.name,
                    "scenario": label,
                    "before": before,
                    "after": after,
                    "differs": differs,
                }
            )
    return rows


def described(rule_set: RuleSet, limits: dict) -> list[tuple[Rule, str]]:
    """Each rule with what it needs, in words."""
    return [(rule, describe(rule, limits)) for rule in rule_set.rules.all()]


def explained(decision: Decision) -> list[tuple[dict, str, Fact]]:
    """Each rule's result as it was saved, with what the rule needed then, and its fact."""
    words = {rule.code: words for rule, words in described(decision.rule_set, decision.limits)}
    return [(rule, words[rule["code"]], FACTS[rule["field"]]) for rule in decision.rules]

"""The pure function. No test here touches the database."""

import ast
import json
from decimal import Decimal
from pathlib import Path

import pytest

from cde import engine
from cde.engine import decide, rupees
from cde.models import Rule
from cde.rules import FACTS, check_rules
from cde.services import SEED_FILE
from core.services import SEED_FILE as SETTINGS_FILE

SEED = json.loads(SEED_FILE.read_text())
SETTINGS = json.loads(SETTINGS_FILE.read_text(), parse_float=Decimal)
LIMITS = SETTINGS["base"] | SETTINGS["scenarios"]["LEGAL_CAP"]
# Passes every rule and gets all 100 points.
BEST = {
    "user.kyc_status": "APPROVED",
    "user.age_years": 30,
    "bureau.is_blacklisted": False,
    "bureau.score": 960,
    "bureau.days_late_now": 0,
    "bureau.months_history": 48,
    "bureau.inquiries_90d": 0,
    "bureau.active_loans": 0,
    "bureau.on_time_pct_12m": 100,
    "bureau.existing_instalments": Decimal(0),
    "application.amount": Decimal(100000),
    "application.p2p_total_after": Decimal(100000),
    "application.borrower_cap": Decimal(500000),
    "application.term_months": 12,
    "application.rate_pct": Decimal(10),
    "application.instalment": Decimal("8791.59"),
    "application.burden_pct": Decimal("13.53"),
    "income.monthly": Decimal(65000),
    "income.is_verified": True,
    "income.months_in_work": 36,
    "bank.name_match_pct": 100,
    "bank.balance_to_instalment": Decimal(3),
    "bank.positive_months_6m": 6,
    "platform.outstanding": Decimal(0),
    "platform.days_late_now": 0,
    "platform.loans_repaid": 2,
    "device.other_accounts": 0,
}


def rules(**switches):
    return [Rule(**row | {"active": switches.get(row["code"], True)}) for row in SEED["rules"]]


def run(changes=None, *, limits=None, **switches):
    facts = BEST | (changes or {})
    return decide(
        facts=facts,
        rules=rules(**switches),
        grades=SEED["grades"],
        limits=LIMITS | (limits or {}),
    )


def test_engine_imports_nothing_that_could_reach_the_outside():
    tree = ast.parse(Path(engine.__file__).read_text())
    imports = [node for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]
    assert {node.module for node in imports} == {"dataclasses", "decimal"}


def test_the_best_borrower():
    result = run()
    assert (result.result, result.points, result.grade) == ("APPROVE", 100, "A")
    assert len(result.rules) == 25
    assert result.reasons == []
    assert result.offered_rate_pct == 10


# For each rule: the last value that passes, and the first one that fails.
@pytest.mark.parametrize(
    ("code", "good", "bad"),
    [
        ("R01", {"user.kyc_status": "APPROVED"}, {"user.kyc_status": "REJECTED"}),
        ("R02", {"user.age_years": 18}, {"user.age_years": 17}),
        ("R02", {"user.age_years": 65}, {"user.age_years": 66}),
        ("R03", {"bureau.is_blacklisted": False}, {"bureau.is_blacklisted": True}),
        ("R04", {"bureau.score": 721}, {"bureau.score": 720}),
        ("R05", {"bureau.days_late_now": 90}, {"bureau.days_late_now": 91}),
        (
            "R06",
            {"application.p2p_total_after": Decimal(500000)},
            {"application.p2p_total_after": Decimal("500000.01")},
        ),
        ("R07", {"application.term_months": 3}, {"application.term_months": 2}),
        ("R07", {"application.term_months": 36}, {"application.term_months": 37}),
        ("R08", {"application.rate_pct": 10}, {"application.rate_pct": Decimal("10.01")}),
        (
            "R09",
            {"application.burden_pct": Decimal(50)},
            {"application.burden_pct": Decimal("50.01")},
        ),
        ("R10", {"income.monthly": 20000}, {"income.monthly": Decimal("19999.99")}),
        ("R11", {"platform.days_late_now": 0}, {"platform.days_late_now": 1}),
        ("R12", {"bureau.months_history": 3}, {"bureau.months_history": 2}),
        (
            "R13",
            {"application.burden_pct": Decimal(40)},
            {"application.burden_pct": Decimal("40.01")},
        ),
        ("R14", {"bureau.inquiries_90d": 5}, {"bureau.inquiries_90d": 6}),
        ("R15", {"bureau.active_loans": 4}, {"bureau.active_loans": 5}),
        ("R16", {"income.is_verified": True}, {"income.is_verified": False}),
        ("R17", {"bank.name_match_pct": 90}, {"bank.name_match_pct": 89}),
        ("R18", {"device.other_accounts": 0}, {"device.other_accounts": 1}),
    ],
)
def test_edges_of_each_pass_rule(code, good, bad):
    passed, failed = run(good), run(bad)
    assert code not in passed.failed_stop + passed.failed_review
    group = next(row["group"] for row in SEED["rules"] if row["code"] == code)
    assert code in (failed.failed_stop if group == "STOP" else failed.failed_review)
    assert failed.result == ("DECLINE" if group == "STOP" else "REVIEW")
    assert "{" not in "".join(reason["text"] for reason in failed.reasons)


@pytest.mark.parametrize(
    ("code", "field", "points"),
    [
        ("R19", "bureau.score", {60: 0, 510: 20, 960: 40}),
        ("R20", "application.burden_pct", {30: 20, 31: 10, 40: 10, 41: 0}),
        ("R21", "income.months_in_work", {24: 10, 23: 6, 12: 6, 11: 3, 6: 3, 5: 0}),
        ("R22", "bureau.on_time_pct_12m", {98: 10, 97: 6, 90: 6, 89: 3, 80: 3, 79: 0}),
        ("R23", "bank.balance_to_instalment", {2: 10, 1: 5, 0: 0}),
        ("R24", "bank.positive_months_6m", {6: 5, 5: 3, 4: 3, 3: 0}),
        ("R25", "platform.loans_repaid", {2: 5, 1: 3, 0: 0}),
    ],
)
def test_points(code, field, points):
    for value, expected in points.items():
        result = run({field: value})
        assert next(r.points for r in result.rules if r.code == code) == expected, value


def test_unknown_facts_follow_each_rule():
    """The seed file says per rule what an unknown fact means."""
    for row in SEED["rules"]:
        result = run({row["field"]: None})
        mine = next(r for r in result.rules if r.code == row["code"])
        match row["on_missing"]:
            case "STOP":
                assert row["code"] in result.failed_stop
            case "REVIEW":
                assert row["code"] in result.failed_review
            case "SKIP":
                assert mine.outcome == "skipped"
            case "ZERO_POINTS":
                assert mine.points == 0
        if mine.reason:
            assert "no information" in mine.reason


def test_all_reasons_are_shown_at_once():
    result = run({"user.age_years": 70, "bureau.score": 400, "income.is_verified": False})
    assert (result.failed_stop, result.failed_review) == (["R02", "R04"], ["R16"])
    assert [reason["code"] for reason in result.reasons] == ["R02", "R04", "R16"]
    assert result.reasons[0]["text"] == "Borrowers must be between 18 and 65 years old."


def test_points_decide_when_no_rule_fails():
    weak = {
        "bureau.score": 721,
        "bureau.on_time_pct_12m": 0,
        "bank.balance_to_instalment": 0,
        "platform.loans_repaid": 0,
        "bank.positive_months_6m": 0,
    }  # 29 + 20 + 10 = 59
    result = run(weak)
    assert (result.result, result.points, result.grade) == ("REVIEW", 59, "C")
    assert result.reasons == [{"code": "POINTS", "text": "Too few points in total."}]
    result = run(weak | {"income.months_in_work": 0})
    assert (result.result, result.points, result.grade) == ("DECLINE", 49, "D")
    assert (result.offered_rate_pct, result.approved_limit) == (None, None)
    assert run(weak, limits={"approve_at_points": 59}).result == "APPROVE"


def test_without_a_score_only_staff_may_approve():
    result = run({"bureau.score": None}, limits={"approve_at_points": 60}, R12=False)
    assert (result.result, result.points, result.grade) == ("REVIEW", 60, "NEW")
    assert result.reasons[0]["code"] == "NO_SCORE"


def test_a_rule_that_is_off_does_not_run():
    result = run({"income.is_verified": False}, R16=False)
    assert result.result == "APPROVE"
    assert len(result.rules) == 24


def test_approved_limit():
    # 40% of 65,000 is 26,000 a month: 295,737 at this instalment, rounded down.
    assert run().approved_limit == 295000
    owes = {"platform.outstanding": 400000, "application.p2p_total_after": 500000}
    assert run(owes).approved_limit == 100000
    # Never below the loan that was just approved.
    odd = {"application.amount": Decimal(100500), "platform.outstanding": Decimal(399500)}
    assert run(odd).approved_limit == 100500


def test_no_rule_uses_a_forbidden_fact():
    words = "caste relig ethnic gender sex marital district province name_ contacts photo message"
    for field in FACTS:
        assert not [w for w in words.split() if w in field.replace("name_match", "")], field
    assert {row["field"] for row in SEED["rules"]} <= set(FACTS)
    check_rules(rules(), most_active=25)


@pytest.mark.parametrize(
    ("amount", "text"),
    [("25000.00", "25,000"), ("2197.90", "2,197.90"), ("0.01", "0.01"), ("1000000", "1,000,000")],
)
def test_amounts_in_a_text_have_two_decimals_or_none(amount, text):
    assert rupees(Decimal(amount)) == text

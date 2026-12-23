import json
from decimal import Decimal

import pytest
from django.db import DatabaseError, connection, transaction
from django.db.models import ProtectedError

from cde import services
from cde.engine import decide
from cde.models import Decision, Rule, RuleSet
from core.exceptions import DomainError
from core.models import AuditLog
from core.services import switch_scenario, update_settings
from demo import people
from demo import services as demo_tools
from integrations import services as integrations
from integrations.models import Consent, ServiceCall
from integrations.outside.interface import Service, ServiceUnavailable
from portal import services as portal

SEED = json.loads(people.SEED_FILE.read_text(), parse_float=Decimal)["borrowers"]
EXPECTED = [(row["id"], scenario) for row in SEED for scenario in row["expected"]]


def consents(user):
    checks = (Service.BUREAU, Service.INCOME, Service.BANK)
    return {service: integrations.give_consent(user, service, "To test") for service in checks}


def decide_on(trial):
    return services.decide_for(
        trial.user,
        amount=trial.amount,
        term_months=trial.term_months,
        consents=consents(trial.user),
    )


def change_and_approve(admins, code, *, active=True, **numbers):
    asker, approver = admins
    change = services.ask_change(code, active=active, numbers=numbers, note="Test", actor=asker)
    return services.approve_change(change.pk, actor=approver)


@pytest.mark.parametrize(("code", "scenario"), EXPECTED)
def test_demo_borrowers_get_their_expected_decision(borrowers, code, scenario):
    switch_scenario(scenario, actor=None)
    expected = next(row for row in SEED if row["id"] == code)["expected"][scenario]
    decision = decide_on(borrowers[code])
    failed = {
        effect: [rule["code"] for rule in decision.rules if rule["effect"] == effect]
        for effect in ("STOP", "REVIEW")
    }
    assert {
        "result": decision.result,
        "points": decision.points,
        "grade": decision.grade,
        "failed_stop": failed["STOP"],
        "failed_review": failed["REVIEW"],
        "instalment_at_max_rate": decision.facts["application.instalment"],
        "burden_pct": decision.facts["application.burden_pct"],
        "offered_rate_pct": decision.offered_rate_pct,
        "approved_limit": decision.approved_limit,
    } == {name: value for name, value in expected.items() if name != "los_status"}
    # "Try a person" gives the same, for a scenario that need not be switched on.
    switch_scenario("LEGAL_CAP", actor=None)
    _, (tried,) = services.try_person(
        borrowers[code], scenario=scenario, rule_sets=[services.active_rules()]
    )
    assert (tried.result, tried.points, tried.grade) == (
        decision.result,
        decision.points,
        decision.grade,
    )
    assert len(tried.rules) == 25


def test_a_saved_decision_explains_itself(borrowers):
    """Rules, facts and limits are all saved, so the same decision comes out again."""
    decision = Decision.objects.get(pk=decide_on(borrowers["DEMO-B02"]).pk)
    assert decision.scenario == "LEGAL_CAP"
    assert decision.reasons == [
        {"code": "R04", "text": "Your credit score is below the level needed today."}
    ]
    again = decide(
        facts=decision.facts,
        rules=decision.rule_set.rules.all(),
        grades=decision.rule_set.grades,
        limits=decision.limits,
    )
    assert (again.result, again.points, again.grade, again.reasons) == (
        decision.result,
        decision.points,
        decision.grade,
        decision.reasons,
    )


def test_a_26th_active_rule_is_refused(borrowers, admins, monkeypatch):
    grades, rules = services._seed()
    extra = Rule(**{name: getattr(rules[11], name) for name in services.RULE_FIELDS})
    extra.code, extra.active = "R26", False
    monkeypatch.setattr(services, "_seed", lambda: (grades, [*rules, extra]))
    services.restore_rules(actor=None)  # version 2 has 25 rules on, and R26 off
    with pytest.raises(DomainError) as error:
        services.ask_change("R26", active=True, numbers={}, note="More", actor=admins[0])
    assert error.value.code == "too_many_rules"
    assert "At most 25 rules can be active, and this would make 26" in error.value.message
    assert services.waiting_change() is None
    # With another one off, it fits.
    change_and_approve(admins, "R14", active=False)
    change_and_approve(admins, "R26", active=True)
    active = [rule.code for rule in services.active_rules().rules.all() if rule.active]
    assert (len(active), "R26" in active, "R14" in active) == (25, True, False)


def test_with_a_lowered_limit_rules_can_still_be_switched_off(db, admins):
    update_settings({("", "max_active_rules"): "20"}, actor=None)
    change_and_approve(admins, "R14", active=False)
    with pytest.raises(DomainError) as error:
        services.ask_change("R14", active=True, numbers={}, note="Back", actor=admins[0])
    assert error.value.code == "too_many_rules"


def test_a_new_rule_changes_only_new_decisions(borrowers, admins):
    maya = borrowers["DEMO-B06"]
    before = decide_on(maya)
    saved = Decision.objects.filter(pk=before.pk).values().get()
    new = change_and_approve(admins, "R12", limit="48")
    after = decide_on(maya)
    assert (before.result, after.result) == ("APPROVE", "REVIEW")
    assert Decision.objects.filter(pk=before.pk).values().get() == saved
    assert (before.rule_set.version, after.rule_set.version, new.version) == (1, 2, 2)
    old = before.rule_set.rules.get(code="R12")
    assert old.pass_if["value"] == 3


def test_the_database_refuses_changes(borrowers):
    decision = decide_on(borrowers["DEMO-B01"])
    for action in (
        lambda: Decision.objects.update(result="DECLINE"),
        lambda: decision.delete(),
        lambda: decision.save(),
        lambda: Rule.objects.filter(code="R04").update(active=False),
        lambda: Rule.objects.filter(code="R04").delete(),
        lambda: RuleSet.objects.all()._raw_delete("default"),
    ):
        with pytest.raises(DatabaseError), transaction.atomic():
            action()
    with pytest.raises(ProtectedError):
        decision.user.delete()


def test_a_user_with_a_decision_cannot_be_deleted(borrowers):
    decision = decide_on(borrowers["DEMO-B01"])
    with pytest.raises(DomainError) as error:
        portal.delete_user(decision.user.registration, actor=None)
    assert error.value.code == "has_lending_records"
    portal.set_active(decision.user.registration, actor=None, active=False)


@pytest.mark.parametrize("service", ["bureau", "income", "bank", "mifos"])
def test_no_answer_means_no_decision(borrowers, fail, service):
    fail(service, "no_reply")
    with pytest.raises(DomainError):
        decide_on(borrowers["DEMO-B01"])
    assert not Decision.objects.exists()


def test_checks_need_their_own_consent(borrowers):
    sita, maya = borrowers["DEMO-B01"], borrowers["DEMO-B06"]
    with pytest.raises(DomainError) as error:
        services.decide_for(
            sita.user, amount=sita.amount, term_months=12, consents=consents(maya.user)
        )
    assert error.value.code == "consent_required"
    assert not ServiceCall.objects.filter(user=sita.user).exists()


def test_trying_a_person_leaves_no_trace(borrowers, user, fail):
    kiran = borrowers["DEMO-B05"]
    counts = (Consent.objects.count(), ServiceCall.objects.count())
    current = services.active_rules()
    facts, _ = services.try_person(kiran, scenario="LEGAL_CAP", rule_sets=[current])
    assert facts["user.kyc_status"] == "IN_PROGRESS"
    assert (Consent.objects.count(), ServiceCall.objects.count()) == counts
    assert not Decision.objects.exists()
    # Nobody who signed up themselves may be looked up like this.
    stranger = services.Trial("Someone", user, Decimal(50000), 12)
    with pytest.raises(DomainError) as error:
        services.try_person(stranger, scenario="LEGAL_CAP", rule_sets=[current])
    assert error.value.code == "demo_only"
    fail("bureau", "no_reply")
    with pytest.raises(ServiceUnavailable):
        services.try_person(kiran, scenario="LEGAL_CAP", rule_sets=[current])


# --- Changing the rules ---


def test_another_person_must_approve(db, admins):
    asker, approver = admins
    change = services.ask_change(
        "R17", active=True, numbers={"limit": "85.5"}, note="Too strict", actor=asker
    )
    assert change.changes == ["R17 Bank account name matches, At least (%): 90 → 85.5"]
    assert services.active_rules().version == 1
    with pytest.raises(DomainError) as error:
        services.approve_change(change.pk, actor=asker)
    assert error.value.code == "own_change"
    with pytest.raises(DomainError) as error:
        services.ask_change("R14", active=False, numbers={}, note="Also", actor=approver)
    assert error.value.code == "change_waiting"
    services.approve_change(change.pk, actor=approver)
    assert services.active_rules().version == 2
    with pytest.raises(DomainError) as error:
        services.approve_change(change.pk, actor=approver)
    assert error.value.code == "change_decided"
    actions = AuditLog.objects.filter(action__startswith="rules.").values_list("action", "actor")
    assert list(actions) == [
        ("rules.changed", "second-admin"),
        ("rules.change_asked", "first-admin"),
    ]


def test_a_change_can_be_turned_down(db, admins):
    asker, approver = admins
    change = services.ask_change("R14", active=False, numbers={}, note="Try", actor=asker)
    with pytest.raises(DomainError):
        services.reject_change(change.pk, reason=" ", actor=approver)
    services.reject_change(change.pk, reason="No need", actor=approver)
    assert (services.active_rules().version, services.waiting_change()) == (1, None)
    own = services.ask_change("R14", active=False, numbers={}, note="Try", actor=asker)
    services.reject_change(own.pk, reason="My mistake", actor=asker)  # taken back
    assert RuleSet.objects.filter(status="rejected", version=None).count() == 2


@pytest.mark.parametrize(
    ("code", "numbers", "field"),
    [
        ("R17", {"limit": "abc"}, "limit"),
        ("R17", {"limit": "101"}, "limit"),
        ("R17", {"limit": "90.555"}, "limit"),
        ("R17", {"limit": "NaN"}, "limit"),
        ("R12", {"limit": "-1"}, "limit"),
        ("R02", {"limit_0": "17"}, "limit_0"),
        ("R02", {"limit_0": "60", "limit_1": "50"}, "limit_0"),
        ("R04", {"limit": "500"}, "limit"),  # comes from the settings
        ("R19", {"scale_from": "960"}, "scale_from"),
        ("R19", {"max_points": "41"}, "max_points"),  # 101 points in total
        ("R20", {"band_0_value": "45"}, "band_1_value"),  # line 2 would never be reached
        ("R20", {"band_1_points": "20"}, "band_1_points"),
        ("R20", {"band_0_points": "21"}, "max_points"),
        ("R20", {"band_0_points": "19.5"}, "band_0_points"),
    ],
)
def test_rules_that_cannot_work_are_refused(db, admins, code, numbers, field):
    with pytest.raises(DomainError) as error:
        services.ask_change(code, active=True, numbers=numbers, note="Test", actor=admins[0])
    assert error.value.field == field
    assert not services.waiting_change()


def test_a_change_needs_a_reason_and_a_difference(db, admins):
    for numbers, note, code in [
        ({"limit": "85"}, " ", "reason_required"),
        ({"limit": "90.00"}, "Same", "nothing_changed"),
    ]:
        with pytest.raises(DomainError) as error:
            services.ask_change("R17", active=True, numbers=numbers, note=note, actor=admins[0])
        assert error.value.code == code


def test_a_change_is_compared_on_the_demo_borrowers(borrowers, admins):
    current = services.active_rules()
    services.ask_change("R12", active=False, numbers={}, note="Test", actor=admins[0])
    rows = services.compare_on(list(borrowers.values()), current, services.waiting_change())
    assert len(rows) == 14
    # Without R12, Anita has only 41 points and no score.
    assert [(r["name"], r["after"].result) for r in rows if r["differs"]] == [
        ("Anita Demo", "DECLINE"),
        ("Anita Demo", "DECLINE"),
    ]


def test_a_loan_outside_all_limits_gets_reasons(borrowers):
    sita = borrowers["DEMO-B01"].asking(Decimal(600000), 48)
    decision = decide_on(sita)
    assert decision.result == "DECLINE"
    assert [reason["code"] for reason in decision.reasons] == ["R06", "R07"]


def test_loading_again_changes_nothing(db, admins):
    change_and_approve(admins, "R12", limit="6")
    services.load_rules()
    assert RuleSet.objects.count() == 2
    assert services.active_rules().version == 2


def test_reset_brings_the_first_rules_back(borrowers, admins):
    services.restore_rules(actor=None)
    assert RuleSet.objects.count() == 1  # nothing had changed
    decide_on(borrowers["DEMO-B06"])
    change_and_approve(admins, "R12", limit="48")
    services.ask_change("R14", active=False, numbers={}, note="Test", actor=admins[0])
    demo_tools.reset_demo(actor=None)
    now = services.active_rules()
    assert (now.version, now.rules.get(code="R12").pass_if["value"]) == (3, 3)
    assert services.waiting_change() is None
    assert [r.version for r in services.rule_history()] == [3, None, 2, 1]
    assert not Decision.objects.exists()
    # The switch for the reset is off again.
    decide_on(borrowers["DEMO-B06"])
    with pytest.raises(DatabaseError), transaction.atomic():
        Decision.objects.all().delete()
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_setting('p2p.demo_reset', true)")
        assert cursor.fetchone()[0] != "on"

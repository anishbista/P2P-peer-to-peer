"""Step 7: staff decide the requests that need a person. docs/LOS.md, "The staff queue"."""

from datetime import timedelta
from decimal import Decimal
from threading import Barrier, Thread

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection

from cde.models import Decision
from core.clock import today
from core.exceptions import DomainError
from core.models import AuditLog, DemoClock
from core.services import set_roles, switch_scenario, update_settings
from demo import services as demo_tools
from los import services
from los.models import BorrowRequest, LendRequest, Question, RequestDocument, StatusChange
from notify.models import Notification
from portal import services as portal
from registration.tests.conftest import image_file

PDF = b"%PDF-1.4 demo"


@pytest.fixture
def reviewer(db):
    user = get_user_model().objects.create_user("reviewer", is_staff=True)
    set_roles(user, ["Reviewer"], actor=None)
    return user


@pytest.fixture
def ask(app):
    """ask("DEMO-B03") sends what this person asks for, and gives their app and the request."""

    def send(code, **changes):
        sender = app(code)
        is_borrow = code.startswith("DEMO-B")
        answer = (sender.borrow if is_borrow else sender.lend)(**changes).json()
        return sender, services.find_request("borrow" if is_borrow else "lend", answer["id"])

    return send


def refused(code, action, *args, **kwargs):
    with pytest.raises(DomainError) as error:
        action(*args, **kwargs)
    assert error.value.code == code, error.value.message


def approve(request, amount, actor, reason="Payslip checked"):
    return services.approve(request, amount=Decimal(amount), reason=reason, actor=actor)


def test_only_those_who_need_a_person_wait(ask):
    names = {}
    for code in ("DEMO-B01", "DEMO-L01", "DEMO-B07", "DEMO-B03", "DEMO-L02", "DEMO-L03"):
        names[ask(code)[1].pk] = code
    ask("DEMO-B04")
    ask("DEMO-L05")
    found = [(names[r.pk], [reason["code"] for reason in r.reasons]) for r, _ in services.waiting()]
    assert found == [
        ("DEMO-B07", ["AMOUNT"]),
        ("DEMO-B03", ["R12"]),
        ("DEMO-L02", ["L3"]),
        ("DEMO-L03", ["L5"]),
    ]


def test_days_waiting_follow_the_platform_date(ask):
    ask("DEMO-B03")
    assert [days for _, days in services.waiting()] == [0]
    DemoClock.objects.create(date=today() + timedelta(days=3))
    assert [days for _, days in services.waiting()] == [3]


def test_anita_gets_50000_and_not_60000(ask, reviewer):
    anita, request = ask("DEMO-B03", amount="60000")
    may = services.approval_for(request)
    assert (may.highest, may.problem) == (50000, None)
    refused("amount_too_high", approve, request, "60000", reviewer)
    refused("amount_too_high", approve, request, "50000.01", reviewer)
    refused("amount_too_low", approve, request, "9999", reviewer)
    refused("reason_required", approve, request, "50000", reviewer, reason="  ")
    refused("reason_too_long", approve, request, "50000", reviewer, reason="x" * 401)
    assert BorrowRequest.objects.get().status == "IN_REVIEW"

    approve(request, "50000", reviewer, reason="The limit for a first loan")
    answer = anita.get(f"borrow-requests/{request.pk}/").json()
    assert (answer["status"], answer["amount"], answer["asked_amount"]) == (
        "LISTED",
        "50000.00",
        "60000.00",
    )
    # Worked out again by Mifos for the new amount.
    assert (answer["monthly_amount"], answer["fee"]) == ("4395.79", "1000.00")
    assert [r["text"] for r in answer["reasons"]] == ["The limit for a first loan"]
    line = AuditLog.objects.filter(action="borrow.status").first()
    assert (line.actor, line.new_value) == ("reviewer", "LISTED")
    assert line.note == "NPR 50,000 of NPR 60,000. The limit for a first loan"


def test_anita_with_exactly_50000(ask, reviewer):
    anita, request = ask("DEMO-B03")
    approve(request, "50000", reviewer)
    answer = anita.get(f"borrow-requests/{request.pk}/").json()
    assert (answer["status"], answer["rate_pct"]) == ("LISTED", "10.00")
    # A normal approval: the reason is for staff only.
    assert answer["reasons"] == []
    assert "Payslip" not in str(answer)
    assert AuditLog.objects.filter(action="borrow.status").first().note == "Payslip checked"


def test_the_starter_limit_counts_all_open_requests(ask, reviewer):
    update_settings({("", "max_open_borrow_requests"): "2"}, actor=None)
    approve(ask("DEMO-B03", amount="30000")[1], "30000", reviewer)
    _, second = ask("DEMO-B03", amount="30000")
    refused("amount_too_high", approve, second, "20000.01", reviewer)
    approve(second, "20000", reviewer)


def test_nirmala_and_a_smaller_amount(ask, reviewer):
    nirmala, request = ask("DEMO-B07")
    refused("amount_too_high", approve, request, "400001", reviewer)
    approve(request, "300000", reviewer)
    answer = nirmala.get(f"borrow-requests/{request.pk}/").json()
    assert (answer["amount"], answer["approved_limit"]) == ("300000.00", None)
    # What is approved counts from now on, not what was asked for.
    assert nirmala.get("borrow-requests/limits/").json()["max_amount"] == "200000.00"


@pytest.mark.parametrize("code", ["DEMO-B04", "DEMO-L05"])
def test_nobody_can_approve_bikash_or_kamal(ask, reviewer, code):
    _, request = ask(code)
    assert request.status == "DECLINED"
    refused("move_not_allowed", approve, request, "10000", reviewer)
    # Not even if a mistake put the request in front of staff.
    type(request).objects.update(status="IN_REVIEW")
    refused("stop_rule_failed", approve, request, "10000", reviewer)


def test_grade_d_is_not_accepted(ask, reviewer):
    _, request = ask("DEMO-B03")
    fields = {f.name: getattr(request.decision, f.name) for f in Decision._meta.fields}
    del fields["id"]
    request.decision = Decision.objects.create(**fields | {"grade": "D"})
    request.save()
    refused("grade_not_accepted", approve, request, "50000", reviewer)


def test_always_sends_sitas_next_request_to_staff(ask, reviewer):
    sita, first = ask("DEMO-B01")
    assert first.status == "LISTED"
    sita.post(f"borrow-requests/{first.pk}/cancel/")
    update_settings({("", "borrow_approval_mode"): "ALWAYS"}, actor=None)
    _, second = ask("DEMO-B01")
    assert [request.pk for request, _ in services.waiting()] == [second.pk]
    approve(second, "200000", reviewer)
    assert BorrowRequest.objects.get(pk=second.pk).status == "LISTED"


def test_staff_cannot_decide_their_own_request(ask, reviewer):
    _, request = ask("DEMO-B03")
    user = request.user
    refused("own_request", approve, request, "50000", user)
    refused("own_request", services.ask_question, request, text="?", actor=user)
    refused("own_request", services.decline, request, reason="No", actor=user)
    refused("own_request", services.run_again, request, actor=user)


def test_laxmi_opens_and_nabin_is_declined(ask, reviewer):
    laxmi, request = ask("DEMO-L02")
    approve(request, "350000", reviewer, reason="Part of it is explained")
    answer = laxmi.get(f"lend-requests/{request.pk}/").json()
    assert (answer["status"], answer["amount"]) == ("OPEN", "350000.00")
    assert answer["open_until"] == str(today() + timedelta(days=30))
    assert laxmi.get("lend-requests/limits/").json()["max_amount"] == "650000.00"

    nabin, request = ask("DEMO-L03")
    services.decline(request, reason="The other account is also a lender", actor=reviewer)
    answer = nabin.get(f"lend-requests/{request.pk}/").json()
    assert answer["status"] == "DECLINED"
    assert answer["reasons"][0]["code"] == "STAFF"
    assert answer["reasons"][0]["text"] == "The other account is also a lender"
    line = AuditLog.objects.filter(action="lend.status").first()
    assert (line.new_value, line.note) == ("DECLINED", "The other account is also a lender")


def test_the_lending_limit_is_checked_again(ask, reviewer):
    _, request = ask("DEMO-L02")
    update_settings({("", "lender_cap_total"): "250000"}, actor=None)
    refused("amount_too_high", approve, request, "400000", reviewer)
    approve(request, "250000", reviewer)


def test_a_blocked_person_cannot_be_approved(ask, reviewer):
    _, request = ask("DEMO-L02")
    portal.set_active(request.user.registration, actor=None, active=False)
    refused("role_missing", approve, request, "400000", reviewer)
    services.decline(request, reason="The account is blocked", actor=reviewer)


def test_no_approval_while_mifos_is_down(ask, reviewer, fail):
    _, request = ask("DEMO-B03")
    fail("mifos", "no_reply")
    refused("mifos_unavailable", approve, request, "50000", reviewer)
    assert BorrowRequest.objects.get().status == "IN_REVIEW"
    assert not Notification.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_two_staff_at_the_same_moment(ask, reviewer):
    _, request = ask("DEMO-B03")
    start, results = Barrier(2), []

    def decide(action):
        start.wait()
        try:
            action()
            results.append("done")
        except DomainError as error:
            results.append(error.code)
        finally:
            connection.close()

    actions = [
        lambda: approve(request, "50000", reviewer),
        lambda: services.decline(request, reason="No", actor=reviewer),
    ]
    threads = [Thread(target=decide, args=[action]) for action in actions]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(results) == ["done", "move_not_allowed"]
    assert Notification.objects.count() == 1


# --- A credit check that is out of date ---


def test_an_old_credit_check_must_run_again(ask, reviewer):
    _, request = ask("DEMO-B07")
    refused("decision_valid", services.run_again, request, actor=reviewer)
    DemoClock.objects.create(date=today() + timedelta(days=30))
    assert services.approval_for(request).problem is None  # the last valid day
    DemoClock.objects.update(date=today() + timedelta(days=1))
    refused("decision_out_of_date", approve, request, "400000", reviewer)
    request = services.run_again(request, actor=reviewer)
    assert (request.status, Decision.objects.count()) == ("IN_REVIEW", 2)
    approve(request, "400000", reviewer)


def test_another_scenario_needs_a_new_credit_check(ask, reviewer):
    switch_scenario("CAP_LIFTED", actor=None)
    update_settings({("", "borrow_approval_mode"): "ALWAYS"}, actor=None)
    ramesh, request = ask("DEMO-B02")
    assert request.status == "IN_REVIEW"
    switch_scenario("LEGAL_CAP", actor=None)
    refused("decision_out_of_date", approve, request, "150000", reviewer)
    # At the 10% cap his score is too low: no staff can change that.
    assert services.run_again(request, actor=reviewer).status == "DECLINED"
    answer = ramesh.get(f"borrow-requests/{request.pk}/").json()
    assert [reason["code"] for reason in answer["reasons"]] == ["R04"]
    assert Notification.objects.get().code == "borrow_declined"


def test_run_again_never_approves_by_itself(ask, reviewer):
    update_settings({("", "borrow_approval_mode"): "ALWAYS"}, actor=None)
    _, request = ask("DEMO-B01")
    update_settings({("", "borrow_approval_mode"): "WHEN_NEEDED"}, actor=None)
    DemoClock.objects.create(date=today() + timedelta(days=31))
    request = services.run_again(request, actor=reviewer)
    assert request.status == "IN_REVIEW"
    assert [reason["code"] for reason in request.reasons] == ["ALWAYS"]


def test_run_again_during_an_outage_changes_nothing(ask, reviewer, fail):
    _, request = ask("DEMO-B07")
    DemoClock.objects.create(date=today() + timedelta(days=31))
    fail("bureau", "no_reply")
    refused("provider_unavailable", services.run_again, request, actor=reviewer)
    assert BorrowRequest.objects.get().status == "IN_REVIEW"
    assert Decision.objects.count() == 1


# --- Questions, answers and files ---


def send_answer(sender, request, text="From selling land", files=(), key="k" * 32):
    return sender.client.post(
        f"/api/{request.kind}-requests/{request.pk}/answer/",
        {"text": text, "files": [SimpleUploadedFile(name, body) for name, body in files]},
        format="multipart",
        headers={"Idempotency-Key": key},
    )


def picture(kind="PNG"):
    return image_file(kind).read()


def test_question_and_answer(ask, reviewer, private_media):
    laxmi, request = ask("DEMO-L02")
    question = "Where does the money come from?"
    services.ask_question(request, text=question, actor=reviewer)
    answer = laxmi.get(f"lend-requests/{request.pk}/").json()
    assert answer["status"] == "NEEDS_INFO"
    assert [q["text"] for q in answer["questions"]] == [question]
    assert services.waiting() == []
    assert len(services.waiting("NEEDS_INFO")) == 1
    refused("move_not_allowed", approve, request, "400000", reviewer)

    files = [("Laxmi land.pdf", PDF), ("b.jpg", picture("JPEG"))]
    first = send_answer(laxmi, request, files=files)
    again = send_answer(laxmi, request, files=files)  # the first answer got lost on the way
    assert (first.status_code, first.json()) == (200, again.json())
    assert first.json()["status"] == "IN_REVIEW"
    assert first.json()["questions"][0] | {"asked_on": ""} == {
        "text": question,
        "asked_on": "",
        "answer": "From selling land",
        "answered_on": str(today()),
        "files": 2,
    }
    assert [d.kind for d in RequestDocument.objects.all()] == ["PDF", "JPEG"]
    # Neither the answer nor the file's own name leaves its place.
    assert "selling land" not in str(list(AuditLog.objects.values()))
    assert "selling land" not in str(list(StatusChange.objects.values()))
    assert not any("Laxmi" in d.file.name for d in RequestDocument.objects.all())
    assert "requests/" not in str(first.json())
    approve(request, "400000", reviewer)
    assert send_answer(laxmi, request, key="m" * 32).json()["code"] == "move_not_allowed"


def test_the_same_key_with_another_file_is_refused(ask, reviewer, private_media):
    laxmi, request = ask("DEMO-L02")
    services.ask_question(request, text="Why?", actor=reviewer)
    send_answer(laxmi, request, files=[("a.pdf", PDF), ("b.pdf", PDF)])
    other = send_answer(laxmi, request, files=[("a.pdf", PDF + b"x"), ("b.pdf", PDF)])
    assert other.json()["code"] == "idempotency_key_reused"


@pytest.mark.parametrize(
    ("text", "files", "code"),
    [
        ("  ", [], "invalid_input"),
        ("x" * 1001, [], "invalid_input"),
        ("ok", [("a.pdf", b"not a pdf")], "file_type"),
        ("ok", [("a.pdf", PDF), ("page.pdf", b"<html><script>")], "file_type"),
        ("ok", [("a.gif", picture("GIF"))], "file_type"),
        ("ok", [("a.png", picture()[:30])], "file_type"),
        ("ok", [("a.pdf", PDF + b"0" * services.MAX_FILE_BYTES)], "file_too_large"),
        ("ok", [("a.pdf", PDF)] * 4, "too_many_files"),
    ],
)
def test_answers_that_are_refused(ask, reviewer, private_media, text, files, code):
    laxmi, request = ask("DEMO-L02")
    services.ask_question(request, text="Why?", actor=reviewer)
    response = send_answer(laxmi, request, text, files)
    assert (response.status_code, response.json()["code"]) == (400, code)
    assert LendRequest.objects.get().status == "NEEDS_INFO"
    assert not RequestDocument.objects.exists()
    assert not [path for path in (private_media / "requests").glob("*")]


def test_nobody_answers_for_someone_else(ask, app, reviewer):
    _, request = ask("DEMO-L02")
    services.ask_question(request, text="Why?", actor=reviewer)
    assert send_answer(app("DEMO-L01"), request).status_code == 404


def test_a_question_can_be_followed_by_cancelling(ask, reviewer):
    laxmi, request = ask("DEMO-L02")
    services.ask_question(request, text="Why?", actor=reviewer)
    path = f"lend-requests/{request.pk}/cancel/"
    assert laxmi.post(path).json()["status"] == "CANCELLED"


def test_reset_removes_questions_files_and_messages(
    ask, reviewer, private_media, django_capture_on_commit_callbacks
):
    laxmi, request = ask("DEMO-L02")
    services.ask_question(request, text="Why?", actor=reviewer)
    send_answer(laxmi, request, files=[("a.pdf", PDF)])
    [file] = (private_media / "requests").glob("*.pdf")
    with django_capture_on_commit_callbacks(execute=True):
        demo_tools.reset_demo(actor=None)
    for model in (Question, RequestDocument, Notification, LendRequest):
        assert not model.objects.exists()
    assert not file.exists()

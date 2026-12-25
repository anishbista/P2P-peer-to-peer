"""Demo people who go through the real sign-up, and staff who use only the portal."""

import html
import re
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from rest_framework.test import APIClient

from agreements.models import Agreement
from agreements.tests.conftest import sign
from core.clock import today
from core.services import set_roles
from demo import people
from demo import services as demo_tools
from integrations import services as integrations
from integrations.models import MockPerson
from los.tests.conftest import App
from money import services as money
from money.models import MoneyMove
from money.tests.conftest import add_account
from registration.tests.conftest import image_file

D = Decimal
PASSWORD = "himal-river-42"


class Staff:
    """One staff member in a browser."""

    def __init__(self, name, *roles):
        user = get_user_model().objects.create_user(name, password="x", is_staff=True)
        set_roles(user, roles, actor=None)
        self.browser = Client()
        self.browser.force_login(user)

    def open(self, name, *args, **query) -> str:
        response = self.browser.get(reverse(f"portal:{name}", args=args), query)
        assert response.status_code == 200, (name, response.status_code)
        return response.content.decode()

    def press(self, name, *args, **data) -> str:
        """Press a button. Returns what the page then says on top."""
        response = self.browser.post(reverse(f"portal:{name}", args=args), data, follow=True)
        assert response.status_code == 200, (name, response.status_code)
        notices = re.findall(r'role="status">.*?</span> ([^<]+)<', response.content.decode())
        return html.unescape(" ".join(notices))


def sign_up(code: str) -> tuple[APIClient, "people.DemoPerson", object]:
    """The first screens, up to the ID card. The outside services already know the person."""
    person = next(p for p in people.demo_people() if p.code == code)
    client, phone = APIClient(), person.phone.removeprefix("+977")
    asked = {"phone": phone, "terms_accepted": True}
    assert client.post("/api/registration/otp/request/", asked, format="json").status_code == 200
    answer = client.post("/api/registration/otp/verify/", {"phone": phone, "code": "123456"})
    client.credentials(HTTP_AUTHORIZATION=f"Token {answer.json()['token']}")
    user = get_user_model().objects.get(username=person.phone)
    MockPerson.objects.create(
        code=code,
        user=user,
        nid_number=person.nid_number,
        registered_name=person.registered_name,
        date_of_birth=person.born(today()),
        world=person.world,
    )
    step(client, "put", "personal/", demo_tools._personal(person))
    step(client, "post", "nid/", {"front_image": image_file()}, "multipart")
    return client, person, user


def step(client, method, path, data, kind="json", status=200):
    response = getattr(client, method)(f"/api/registration/{path}", data, format=kind)
    assert response.status_code == status, (path, response.content)
    return response.json()


def finish_sign_up(client, person):
    step(client, "put", "nid/confirm/", demo_tools._id_card(person) | {"consent": True})
    step(client, "post", "face/", {"selfie": image_file()}, "multipart")
    step(client, "put", "income/", demo_tools._income(person))
    step(client, "post", "tds/skip/", {})
    step(client, "post", "submit/", {"declaration_accepted": True})
    step(client, "put", "biometric/", {"enabled": False})


class World:
    """Everyone who takes part in one story."""

    def __init__(self):
        integrations.setup_mifos()
        self.admin = Staff("admin", "Admin")
        self.reviewer = Staff("reviewer", "Reviewer")
        self.finance = Staff("finance", "Finance")

    def join(self, code: str) -> App:
        """Sign up in the app, be approved by staff, make a password and log in with it."""
        client, person, user = sign_up(code)
        finish_sign_up(client, person)
        assert "Approved" in self.reviewer.press("user-approve", user.registration.pk)
        made = client.post("/api/auth/password/", {"new_password": PASSWORD}, format="json")
        assert made.status_code == 200, made.content
        login = {"phone": person.phone.removeprefix("+977"), "password": PASSWORD}
        token = APIClient().post("/api/auth/login/", login, format="json").json()["token"]
        app = App(user, code)
        app.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return app

    def join_all(self, codes) -> list[App]:
        return [self.join(code) for code in codes]

    def next_month(self):
        assert self.admin.press("demo-clock", step="month") == "The date moved by a month."

    def fund(self, borrower: App, lenders: list[App]) -> dict:
        """From a listed loan to the payout: pledges, signatures, fee and shares."""
        request = borrower.get("borrow-requests/").json()["results"][0]
        assert request["status"] == "LISTED", request
        for lender in lenders:
            pledge_what_fits(lender, request["amount"])
        agreement = Agreement.objects.get(request=request["id"])
        for signer in [borrower, *lenders]:
            assert sign(signer, agreement).status_code == 200
        add_account(borrower)
        assert borrower.post(f"borrow-requests/{request['id']}/pay-fee/").status_code == 200
        money.work()
        for lender in lenders:
            send(lender)
        integrations.send_outbox()
        money.daily_work()
        loan = borrower.get(f"loans/{request['id']}/").json()
        return loan


def only_listing(lender: App) -> dict:
    (listing,) = lender.get("listings/").json()["results"]
    return listing


def pledge_what_fits(lender: App, _amount):
    listing = only_listing(lender)
    offer = lender.get(f"listings/{listing['id']}/").json()["offer"]
    data = {"amount": offer["highest"], "accepts_risk": True}
    answer = lender.post(f"listings/{listing['id']}/pledges/", data)
    assert answer.status_code == 201, answer.content


def send(lender: App):
    """Press "Send" for the share that is due."""
    pledges = lender.get("pledges/").json()["results"]
    waiting = [pledge for pledge in pledges if (pledge["payment"] or {}).get("can_pay")]
    assert waiting
    add_account(lender)
    assert lender.post(f"pledges/{waiting[0]['id']}/pay/").status_code == 200
    money.work()


def total(lenders, name) -> Decimal:
    return sum(D(app.get("lender/portfolio/").json()["totals"][name]) for app in lenders)


def everything_is_right(world: World):
    """After every story: the daily check finds nothing, and no money is left on the way."""
    integrations.send_outbox()
    page = world.finance.browser.post(reverse("portal:check-run"), follow=True).content.decode()
    assert "All good" in page.split("All checks")[0], page
    assert money.balance("lenders-escrow") == money.balance("borrowers-escrow") == 0
    assert not MoneyMove.objects.filter(status__in=["DUE", "ASKED"]).exists()


@pytest.fixture
def world(db, settings, tmp_path, monkeypatch, request):
    settings.MIFOS_MODE = "mock"
    settings.MEDIA_ROOT = tmp_path
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    return World()

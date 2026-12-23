import json
import uuid
from decimal import Decimal

import pytest
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from demo import people
from demo import services as demo_tools
from integrations.models import MockPerson

SEED = json.loads(people.SEED_FILE.read_text(), parse_float=Decimal)
ROWS = {row["id"]: row for row in [*SEED["borrowers"], *SEED["lenders"]]}


@pytest.fixture(autouse=True)
def mock_mode(settings):
    settings.MIFOS_MODE = "mock"


@pytest.fixture
def demo(db, monkeypatch):
    """The 19 demo people with a story."""
    story = [p for p in people.demo_people() if p.code.startswith("DEMO-")]
    monkeypatch.setattr(demo_tools, "demo_people", lambda: story)
    demo_tools.load_demo()


@pytest.fixture
def person(demo):
    return lambda code: MockPerson.objects.get(code=code).user


class App:
    """What the app of one demo person sends."""

    def __init__(self, user, code):
        self.user, self.row = user, ROWS[code]
        self.client = APIClient()
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def get(self, path):
        return self.client.get(f"/api/{path}")

    def post(self, path, data=None, key=None):
        headers = {"Idempotency-Key": key or uuid.uuid4().hex}
        return self.client.post(f"/api/{path}", data or {}, format="json", headers=headers)

    def borrow(self, **changes):
        return self.post("borrow-requests/", self.row["application"] | {"consent": True} | changes)

    def lend(self, **changes):
        return self.post("lend-requests/", self.row["lend_request"] | {"consent": True} | changes)


@pytest.fixture
def app(person):
    """app("DEMO-B01") is the app of Sita."""
    return lambda code: App(person(code), code)

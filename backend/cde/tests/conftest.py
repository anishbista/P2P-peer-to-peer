import pytest
from django.contrib.auth import get_user_model

from core.services import set_roles
from demo import people
from demo import services as demo_tools


@pytest.fixture(autouse=True)
def mock_mode(settings):
    settings.MIFOS_MODE = "mock"


@pytest.fixture
def borrowers(db, monkeypatch):
    """{code: Trial} of the seven demo borrowers."""
    seven = [p for p in people.demo_people() if p.code.startswith("DEMO-B")]
    monkeypatch.setattr(demo_tools, "demo_people", lambda: seven)
    demo_tools.load_demo()
    return dict(demo_tools.borrowers())


@pytest.fixture
def admins(db):
    """Two different Admins: one asks for a change, the other approves it."""
    pair = []
    for name in ("first-admin", "second-admin"):
        admin = get_user_model().objects.create_user(name, is_staff=True)
        set_roles(admin, ["Admin"], actor=None)
        pair.append(admin)
    return pair

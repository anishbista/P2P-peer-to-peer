"""The settings are worked out when Django starts, so each test starts a small Python of its own."""

import json
import os
import subprocess
import sys

import pytest
from django.conf import settings

from config.env import is_on

NAMES = [
    "DEBUG",
    "REGISTRATION_USE_MOCKS",
    "OUTSIDE_MODE",
    "DEMO_TOOLS",
    "MIFOS_VERIFY_TLS",
    "SESSION_COOKIE_SECURE",
    "CSRF_COOKIE_SECURE",
    "SECURE_PROXY_SSL_HEADER",
]
# Set to nothing, so the .env file of this computer cannot change the result.
OURS = ["DJANGO_DEBUG", "DEMO_SERVICES", "DJANGO_BEHIND_HTTPS", "MIFOS_VERIFY_TLS"]


def start(**given):
    code = (
        "import json, config.env; config.env.load_env = lambda path: None\n"
        "from config import settings as s\n"
        f"print(json.dumps({{n: getattr(s, n, None) for n in {NAMES}}}))"
    )
    env = {name: value for name, value in os.environ.items() if name not in OURS} | given
    done = subprocess.run(
        [sys.executable, "-c", code],
        cwd=settings.BASE_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout)


def test_on_a_developers_computer_nothing_has_to_be_set():
    found = start()
    assert found["DEBUG"] and found["REGISTRATION_USE_MOCKS"] and found["DEMO_TOOLS"]
    assert found["OUTSIDE_MODE"] == "mock"
    assert not found["MIFOS_VERIFY_TLS"]
    assert not found["SESSION_COOKIE_SECURE"]  # plain http on localhost must still log in


def test_without_development_mode_every_mock_is_off():
    found = start(DJANGO_DEBUG="0")
    assert not found["DEBUG"]
    assert not found["REGISTRATION_USE_MOCKS"] and not found["DEMO_TOOLS"]
    assert found["OUTSIDE_MODE"] == "off"
    assert found["MIFOS_VERIFY_TLS"]
    assert found["SECURE_PROXY_SSL_HEADER"] is None


def test_a_demo_on_a_server_has_the_mocks_but_not_development_mode():
    found = start(
        DJANGO_DEBUG="0", DEMO_SERVICES="1", DJANGO_BEHIND_HTTPS="1", MIFOS_VERIFY_TLS="0"
    )
    assert not found["DEBUG"]
    assert found["REGISTRATION_USE_MOCKS"] and found["DEMO_TOOLS"]
    assert found["OUTSIDE_MODE"] == "mock"
    assert not found["MIFOS_VERIFY_TLS"]
    assert found["SESSION_COOKIE_SECURE"] and found["CSRF_COOKIE_SECURE"]
    assert found["SECURE_PROXY_SSL_HEADER"] == ["HTTP_X_FORWARDED_PROTO", "https"]


def test_a_typing_mistake_stops_the_start(monkeypatch):
    monkeypatch.setenv("DEMO_SERVICES", "yes")
    with pytest.raises(ValueError, match="DEMO_SERVICES"):
        is_on("DEMO_SERVICES", otherwise=False)

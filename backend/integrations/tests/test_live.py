"""How the live client reads answers. A small local server plays Mifos, so none has to run."""

import json
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from integrations.mifos.interface import (
    CUSTOMER_CREATE,
    ESCROW_DEPOSIT,
    LENDERS_ESCROW,
    MifosRefused,
    MifosUnavailable,
)
from integrations.mifos.live import LiveMifos

pytestmark = pytest.mark.django_db  # for the demo clock

DEPOSIT = {
    "account": LENDERS_ESCROW,
    "amount": "100.10",
    "date": "2026-12-23",
    "reference": "move-1",
}


@pytest.fixture
def mifos(settings):
    """mifos.answers = [(status, headers, body), ...]; mifos.calls holds what was asked."""

    class Handler(BaseHTTPRequestHandler):
        def answer(self):
            size = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(size) or b"null")
            server.calls.append((self.command, self.path, dict(self.headers), body))
            status, headers, content = server.answers.pop(0)
            raw = content if isinstance(content, bytes) else json.dumps(content).encode()
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        do_GET = do_POST = do_PUT = answer

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.answers, server.calls = [], []
    thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    settings.MIFOS_URL = f"http://127.0.0.1:{server.server_port}/fineract-provider"
    yield server
    server.shutdown()
    server.server_close()


PAYMENT_TYPES = (200, {}, [{"id": 4, "name": "Cash"}, {"id": 1, "name": "Money Transfer"}])


def deposit():
    return LiveMifos().apply(ESCROW_DEPOSIT, DEPOSIT, key="move-1-1")


def test_a_change_carries_its_key_and_exact_amount(mifos):
    mifos.answers = [PAYMENT_TYPES, (200, {}, {"resourceId": 7})]
    assert deposit() == {"resourceId": 7}
    method, path, headers, body = mifos.calls[1]
    assert method == "POST"
    assert path.endswith(
        "/api/v1/savingsaccounts/external-id/lenders-escrow/transactions?command=deposit"
    )
    assert headers["Idempotency-Key"] == "move-1-1"
    assert headers["Fineract-Platform-Tenantid"] == "default"
    assert (body["transactionAmount"], body["paymentTypeId"]) == ("100.10", 1)
    assert (body["dateFormat"], body["locale"]) == ("yyyy-MM-dd", "en")


@pytest.mark.parametrize(
    ("status", "headers", "error", "replayed"),
    [
        (400, {}, MifosRefused, False),
        (403, {"x-served-from-cache": "true"}, MifosRefused, True),
        (500, {"x-served-from-cache": "true"}, MifosRefused, True),
        (500, {}, MifosUnavailable, None),
        (503, {}, MifosUnavailable, None),
        (425, {"x-served-from-cache": "true"}, MifosUnavailable, None),
        (401, {}, MifosUnavailable, None),
    ],
)
def test_no_and_unclear_are_kept_apart(mifos, status, headers, error, replayed):
    body = {"errors": [{"defaultUserMessage": "Not enough money."}]}
    mifos.answers = [PAYMENT_TYPES, (status, headers, body)]
    with pytest.raises(error) as caught:
        deposit()
    assert caught.value.message == f"{status}: Not enough money."
    assert getattr(caught.value, "replayed", None) is replayed


def test_a_page_instead_of_json_is_unclear(mifos):
    mifos.answers = [PAYMENT_TYPES, (200, {}, b"<html>")]
    with pytest.raises(MifosUnavailable):
        deposit()


def test_no_connection_is_unclear(settings):
    settings.MIFOS_URL = "http://127.0.0.1:1/fineract-provider"
    with pytest.raises(MifosUnavailable):
        deposit()


def test_business_date_comes_from_mifos_when_it_keeps_one(mifos):
    info = {"git": {"commit": {"id": {"describe": "1.16.1"}}}}
    mifos.answers = [
        (200, {}, info),
        (200, {}, {"enabled": True}),
        (200, {}, {"date": [2027, 1, 5]}),
    ]
    status = LiveMifos().status()
    assert (status.version, status.business_date) == ("1.16.1", date(2027, 1, 5))


def test_a_customer_is_only_name_phone_and_our_id(mifos):
    person = {"id": 1, "code": "legalFormType.person"}
    mifos.answers = [
        (200, {}, {"officeId": 1, "clientLegalFormOptions": [person]}),
        (200, {}, {"clientId": 9, "changes": {"mobileNo": "+9779812345678"}}),
    ]
    payload = {"customer": "user-12", "name": "Sita Rai", "phone": "+9779812345678"}
    assert LiveMifos().apply(CUSTOMER_CREATE, payload, key="k") == {"clientId": 9}
    body = mifos.calls[1][3]
    del body["activationDate"]
    assert body == {
        "fullname": "Sita Rai",
        "mobileNo": "+9779812345678",
        "externalId": "user-12",
        "officeId": 1,
        "legalFormId": 1,
        "active": True,
        "locale": "en",
        "dateFormat": "yyyy-MM-dd",
    }

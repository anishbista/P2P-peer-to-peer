from datetime import timedelta
from threading import Barrier, Thread

import pytest
from django.db import connection
from django.urls import reverse
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from core.models import IdempotencyRecord
from registration.models import NidDocument, OtpRequest
from registration.tests.conftest import advance, image_file

OTP = reverse("registration-api:otp-request")
KEY = "a" * 32
BODY = {"phone": "9812345678", "terms_accepted": True}


def post(path=OTP, data=BODY, key=KEY, client=None, fmt="json"):
    return (client or APIClient()).post(path, data, format=fmt, headers={"Idempotency-Key": key})


def test_same_post_twice_creates_one_record(db):
    first, second = post(), post()
    assert (first.status_code, second.status_code) == (200, 200)
    assert first.json() == second.json()
    assert second.headers["Idempotency-Replayed"] == "true"
    assert OtpRequest.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_same_post_at_the_same_moment_creates_one_record():
    start, answers = Barrier(4), []

    def send():
        start.wait()
        try:
            answers.append(post().status_code)
        finally:
            connection.close()

    threads = [Thread(target=send) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert answers == [200] * 4
    assert OtpRequest.objects.count() == 1


def test_key_cannot_be_reused_for_something_else(db):
    post()
    other = post(data=BODY | {"phone": "9812345679"})
    assert (other.status_code, other.json()["code"]) == (409, "idempotency_key_reused")


def test_failed_request_may_be_tried_again(db):
    assert post(data=BODY | {"phone": "12"}).status_code == 400
    assert not IdempotencyRecord.objects.exists()
    assert post().status_code == 200


def test_without_a_key_nothing_changes(db):
    assert APIClient().post(OTP, BODY, format="json").status_code == 200
    assert APIClient().post(OTP, BODY, format="json").json()["code"] == "otp_too_soon"


def test_bad_key(db):
    assert post(key="short").json()["code"] == "idempotency_key_required"


def test_photo_upload_is_repeated_safely(user):
    advance(user, "nid_upload")
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get(user=user).key}")
    path = reverse("registration-api:nid")
    assert (
        post(path, {"front_image": image_file()}, client=client, fmt="multipart").status_code == 200
    )
    before = NidDocument.objects.get().pk
    again = post(path, {"front_image": image_file()}, client=client, fmt="multipart")
    assert again.headers["Idempotency-Replayed"] == "true"
    assert NidDocument.objects.get().pk == before
    changed = post(path, {"front_image": image_file("JPEG")}, client=client, fmt="multipart")
    assert changed.status_code == 409


def test_answers_are_forgotten_after_a_day_but_keys_are_not(db):
    post()
    IdempotencyRecord.objects.update(created_at=timezone.now() - timedelta(days=2))
    post(data=BODY | {"phone": "9812345679"}, key="b" * 32)
    assert IdempotencyRecord.objects.get(key=KEY).body is None
    assert post().json()["code"] == "already_done"
    assert OtpRequest.objects.filter(phone="+9779812345678").count() == 1

from django.urls import reverse

from core import services


def test_get_health_service():
    assert services.get_health()["status"] == "ok"


def test_health_api(client):
    response = client.get(reverse("api-health"))
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_home_page(client, db):
    response = client.get(reverse("core:home"))
    assert response.status_code == 200
    assert b"Open admin portal" in response.content

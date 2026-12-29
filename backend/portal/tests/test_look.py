"""The two looks of the portal."""

import re

import pytest
from django.conf import settings
from django.urls import reverse

from core.looks import LOOKS

LOOK, PAGE = reverse("portal:look"), reverse("portal:users")
CSS = settings.BASE_DIR / "static" / "css"
APP = settings.BASE_DIR.parent / "mobile" / "lib" / "core" / "theme" / "look.dart"


@pytest.fixture
def staff(staff_client):
    return staff_client("Reviewer")


def test_danphe_until_someone_chooses(staff):
    page = staff.get(PAGE).content.decode()
    assert "look-blue.css" not in page
    assert "Change to the Blue look" in page


def test_the_browser_remembers_it(staff, client):
    response = staff.post(LOOK, {"look": "blue", "next": f"{PAGE}?q=sita"})
    assert response.url == f"{PAGE}?q=sita"
    page = staff.get(PAGE).content.decode()
    assert all(text in page for text in ["look-blue.css", "mark-blue.svg", "favicon-blue.svg"])
    staff.logout()
    client.cookies["look"] = "blue"
    assert "look-blue.css" in client.get(reverse("portal:login")).content.decode()
    client.cookies["look"] = "danphe"
    assert "look-blue.css" not in client.get(reverse("portal:login")).content.decode()


@pytest.mark.parametrize("page", ["https://evil.example/", "//evil.example", "", "javascript:x"])
def test_never_leads_to_another_site(staff, page):
    assert staff.post(LOOK, {"look": "blue", "next": page}).url == reverse("portal:home")


def test_an_unknown_look_changes_nothing(staff):
    assert "look" not in staff.post(LOOK, {"look": "<b>", "next": PAGE}).cookies
    staff.cookies["look"] = "<b>"
    assert staff.get(PAGE).context["look"] == "danphe"


def test_all_records_too(admin_client):
    admin_client.cookies["look"] = "blue"
    assert "look-blue.css" in admin_client.get(reverse("admin:index")).content.decode()


def css_colours(name):
    found = re.findall(r"--([a-z-]+): #([0-9A-F]{6});", (CSS / name).read_text())
    return {key.replace("-", ""): value for key, value in found}


@pytest.mark.parametrize("look", LOOKS)
def test_the_app_has_the_same_colours(look):
    [part] = re.findall(rf"static const {look} = Look\((.*?)\n  \);", APP.read_text(), re.DOTALL)
    app = {k.lower(): v for k, v in re.findall(r"(\w+): Color\(0xFF([0-9A-F]{6})\)", part)}
    web = css_colours("tokens.css") | (css_colours("look-blue.css") if look == "blue" else {})
    assert len(app) == 15
    assert {key: web.get(key) for key in app} == app

import pytest
from django.contrib.auth import get_user_model

from core.services import set_roles


@pytest.fixture
def staff_client(client, db):
    """staff_client("Auditor") is a browser signed in as staff with that role."""

    def sign_in(*roles):
        user = get_user_model().objects.create_user("staff-member", password="x", is_staff=True)
        set_roles(user, roles, actor=None)
        client.force_login(user)
        return client

    return sign_in

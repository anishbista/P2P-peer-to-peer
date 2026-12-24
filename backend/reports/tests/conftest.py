import pytest
from django.db import connection, transaction

from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from market.tests.conftest import lender, listed  # noqa: F401
from money.tests.conftest import paid, running, signed  # noqa: F401
from recovery.tests.conftest import defaulted, staff, written_off  # noqa: F401


@pytest.fixture
def wrong_number(db):
    """Change a record that the database protects, as only someone with full access could."""

    def change(record, **values):
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
            cursor.execute("SET LOCAL session_replication_role = 'replica'")  # no triggers
            type(record).objects.filter(pk=record.pk).update(**values)
            cursor.execute("SET LOCAL session_replication_role = 'origin'")

    return change

import pytest
from django.db import DatabaseError, transaction

from core import services
from core.models import AuditLog


@pytest.fixture
def entry(db):
    return services.record(None, "test.done", "Something", old=1, new=2)


def test_nobody_can_change_or_delete_a_line(entry):
    attempts = [
        lambda: AuditLog.objects.update(actor="someone else"),
        lambda: AuditLog.objects.all().delete(),
        entry.save,
        entry.delete,
    ]
    for attempt in attempts:
        with pytest.raises(DatabaseError, match="cannot be changed"), transaction.atomic():
            attempt()
    assert AuditLog.objects.get().actor == "System"


def test_search(entry):
    services.record(None, "other.done", "User 12")
    assert [e.target for e in services.list_audit(search="user 12")] == ["User 12"]
    assert [e.target for e in services.list_audit(action="test.done")] == ["Something"]

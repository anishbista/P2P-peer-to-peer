from django.db import migrations

PROTECT = """
CREATE FUNCTION recovery_never_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'A write-off and its losses cannot be changed or deleted';
END;
$$ LANGUAGE plpgsql;

-- The names of staff may still become empty, when their account is deleted.
CREATE TRIGGER recovery_writeoff_never_change
    BEFORE UPDATE ON recovery_writeoff
    FOR EACH ROW WHEN (
        (OLD.id, OLD.loan_id, OLD.reason, OLD.asked_on, OLD.created_at)
        IS DISTINCT FROM
        (NEW.id, NEW.loan_id, NEW.reason, NEW.asked_on, NEW.created_at)
        OR (NEW.asked_by_id IS NOT NULL AND NEW.asked_by_id IS DISTINCT FROM OLD.asked_by_id)
        OR (OLD.status <> 'WAITING' AND (
            (OLD.status, OLD.amount, OLD.days_late, OLD.decided_on, OLD.decision_note)
            IS DISTINCT FROM
            (NEW.status, NEW.amount, NEW.days_late, NEW.decided_on, NEW.decision_note)
            OR (NEW.decided_by_id IS NOT NULL
                AND NEW.decided_by_id IS DISTINCT FROM OLD.decided_by_id)
        ))
    )
    EXECUTE FUNCTION recovery_never_change();
CREATE TRIGGER recovery_lossrecord_never_change
    BEFORE UPDATE ON recovery_lossrecord
    FOR EACH ROW EXECUTE FUNCTION recovery_never_change();
-- "Reset demo" sets this switch for its own transaction: see recovery.services.forget_write_offs
CREATE TRIGGER recovery_writeoff_never_delete
    BEFORE DELETE ON recovery_writeoff
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION recovery_never_change();
CREATE TRIGGER recovery_lossrecord_never_delete
    BEFORE DELETE ON recovery_lossrecord
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION recovery_never_change();
"""
UNPROTECT = """
DROP TRIGGER recovery_lossrecord_never_delete ON recovery_lossrecord;
DROP TRIGGER recovery_writeoff_never_delete ON recovery_writeoff;
DROP TRIGGER recovery_lossrecord_never_change ON recovery_lossrecord;
DROP TRIGGER recovery_writeoff_never_change ON recovery_writeoff;
DROP FUNCTION recovery_never_change();
"""


class Migration(migrations.Migration):
    dependencies = [("recovery", "0001_initial")]
    operations = [migrations.RunSQL(PROTECT, UNPROTECT)]

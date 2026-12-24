from django.db import migrations

PROTECT = """
CREATE FUNCTION money_never_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'Money records cannot be changed or deleted. Add an opposite one';
END;
$$ LANGUAGE plpgsql;

-- A move can go on until it has ended. What it is never changes.
CREATE TRIGGER money_moneymove_never_change
    BEFORE UPDATE ON money_moneymove
    FOR EACH ROW WHEN (
        OLD.status IN ('DONE', 'FAILED', 'DROPPED') OR
        (OLD.id, OLD.request_id, OLD.kind, OLD.person_id, OLD.pledge_id, OLD.gives_back_id,
         OLD.amount)
        IS DISTINCT FROM
        (NEW.id, NEW.request_id, NEW.kind, NEW.person_id, NEW.pledge_id, NEW.gives_back_id,
         NEW.amount)
    )
    EXECUTE FUNCTION money_never_change();
CREATE TRIGGER money_bankmessage_never_change
    BEFORE UPDATE ON money_bankmessage
    FOR EACH ROW EXECUTE FUNCTION money_never_change();
CREATE TRIGGER money_lendershare_never_change
    BEFORE UPDATE ON money_lendershare
    FOR EACH ROW EXECUTE FUNCTION money_never_change();
-- "Reset demo" sets this switch for its own transaction: see money.services.forget_money
CREATE TRIGGER money_moneymove_never_delete
    BEFORE DELETE ON money_moneymove
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION money_never_change();
CREATE TRIGGER money_bankmessage_never_delete
    BEFORE DELETE ON money_bankmessage
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION money_never_change();
CREATE TRIGGER money_lendershare_never_delete
    BEFORE DELETE ON money_lendershare
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION money_never_change();
"""
UNPROTECT = """
DROP TRIGGER money_lendershare_never_delete ON money_lendershare;
DROP TRIGGER money_bankmessage_never_delete ON money_bankmessage;
DROP TRIGGER money_moneymove_never_delete ON money_moneymove;
DROP TRIGGER money_lendershare_never_change ON money_lendershare;
DROP TRIGGER money_bankmessage_never_change ON money_bankmessage;
DROP TRIGGER money_moneymove_never_change ON money_moneymove;
DROP FUNCTION money_never_change();
"""


class Migration(migrations.Migration):
    dependencies = [("money", "0001_initial")]
    operations = [migrations.RunSQL(PROTECT, UNPROTECT)]

from django.db import migrations

# As in 0002, with the two new columns of a move.
MOVE = """
DROP TRIGGER money_moneymove_never_change ON money_moneymove;
CREATE TRIGGER money_moneymove_never_change
    BEFORE UPDATE ON money_moneymove
    FOR EACH ROW WHEN (
        OLD.status IN ('DONE', 'FAILED', 'DROPPED') OR
        (OLD.id, OLD.request_id, OLD.kind, OLD.person_id, OLD.pledge_id, OLD.gives_back_id,
         OLD.amount{old})
        IS DISTINCT FROM
        (NEW.id, NEW.request_id, NEW.kind, NEW.person_id, NEW.pledge_id, NEW.gives_back_id,
         NEW.amount{new})
    )
    EXECUTE FUNCTION money_never_change();
"""
TABLE = """
CREATE TRIGGER {table}_never_change
    BEFORE UPDATE ON {table}
    FOR EACH ROW EXECUTE FUNCTION money_never_change();
-- "Reset demo" sets this switch for its own transaction: see money.services.forget_money
CREATE TRIGGER {table}_never_delete
    BEFORE DELETE ON {table}
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION money_never_change();
"""
UNDO_TABLE = """
DROP TRIGGER {table}_never_delete ON {table};
DROP TRIGGER {table}_never_change ON {table};
"""
TABLES = ["money_repayment", "money_lenderpart"]
PROTECT = MOVE.format(
    old=", OLD.repayment_id, OLD.part_id", new=", NEW.repayment_id, NEW.part_id"
) + "".join(TABLE.format(table=table) for table in TABLES)
UNPROTECT = MOVE.format(old="", new="") + "".join(UNDO_TABLE.format(table=t) for t in TABLES)


class Migration(migrations.Migration):
    dependencies = [("money", "0004_repayments")]
    operations = [migrations.RunSQL(PROTECT, UNPROTECT)]

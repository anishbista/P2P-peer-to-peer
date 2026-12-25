from django.db import migrations

# As in 0005. The account comes with the moment the bank is asked, and then stays.
MOVE = """
DROP TRIGGER money_moneymove_never_change ON money_moneymove;
CREATE TRIGGER money_moneymove_never_change
    BEFORE UPDATE ON money_moneymove
    FOR EACH ROW WHEN (
        OLD.status IN ('DONE', 'FAILED', 'DROPPED') OR {account}
        (OLD.id, OLD.request_id, OLD.kind, OLD.person_id, OLD.pledge_id, OLD.gives_back_id,
         OLD.amount, OLD.repayment_id, OLD.part_id)
        IS DISTINCT FROM
        (NEW.id, NEW.request_id, NEW.kind, NEW.person_id, NEW.pledge_id, NEW.gives_back_id,
         NEW.amount, NEW.repayment_id, NEW.part_id)
    )
    EXECUTE FUNCTION money_never_change();
"""
ACCOUNT = "(OLD.status <> 'DUE' AND OLD.account_id IS DISTINCT FROM NEW.account_id) OR"


class Migration(migrations.Migration):
    dependencies = [("money", "0006_moneymove_account")]
    operations = [migrations.RunSQL(MOVE.format(account=ACCOUNT), MOVE.format(account=""))]

from django.db import migrations

PROTECT = """
CREATE FUNCTION loans_never_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'A loan cannot be deleted, and its terms and schedule cannot be changed';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER loans_loan_never_change
    BEFORE UPDATE ON loans_loan
    FOR EACH ROW WHEN (
        (OLD.id, OLD.request_id, OLD.borrower_id, OLD.amount, OLD.rate_pct, OLD.term_months,
         OLD.monthly_amount, OLD.paid_out_on)
        IS DISTINCT FROM
        (NEW.id, NEW.request_id, NEW.borrower_id, NEW.amount, NEW.rate_pct, NEW.term_months,
         NEW.monthly_amount, NEW.paid_out_on)
    )
    EXECUTE FUNCTION loans_never_change();
CREATE TRIGGER loans_instalment_never_change
    BEFORE UPDATE ON loans_instalment
    FOR EACH ROW EXECUTE FUNCTION loans_never_change();
-- "Reset demo" sets this switch for its own transaction: see loans.services.forget_loans
CREATE TRIGGER loans_loan_never_delete
    BEFORE DELETE ON loans_loan
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION loans_never_change();
CREATE TRIGGER loans_instalment_never_delete
    BEFORE DELETE ON loans_instalment
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION loans_never_change();
"""
UNPROTECT = """
DROP TRIGGER loans_instalment_never_delete ON loans_instalment;
DROP TRIGGER loans_loan_never_delete ON loans_loan;
DROP TRIGGER loans_instalment_never_change ON loans_instalment;
DROP TRIGGER loans_loan_never_change ON loans_loan;
DROP FUNCTION loans_never_change();
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0001_initial")]
    operations = [migrations.RunSQL(PROTECT, UNPROTECT)]

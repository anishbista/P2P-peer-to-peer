from django.db import migrations

PROTECT = """
CREATE FUNCTION market_never_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'A pledge cannot be deleted, and only its end can be saved';
END;
$$ LANGUAGE plpgsql;

-- An active pledge can end, once. Nothing else about it changes.
CREATE TRIGGER market_pledge_never_change
    BEFORE UPDATE ON market_pledge
    FOR EACH ROW WHEN (
        OLD.status <> 'ACTIVE' OR
        (OLD.id, OLD.listing_id, OLD.lend_request_id, OLD.lender_id, OLD.amount, OLD.pledged_on)
        IS DISTINCT FROM
        (NEW.id, NEW.listing_id, NEW.lend_request_id, NEW.lender_id, NEW.amount, NEW.pledged_on)
    )
    EXECUTE FUNCTION market_never_change();
-- "Reset demo" sets this switch for its own transaction: see market.services.forget_market
CREATE TRIGGER market_pledge_never_delete
    BEFORE DELETE ON market_pledge
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION market_never_change();
"""
UNPROTECT = """
DROP TRIGGER market_pledge_never_delete ON market_pledge;
DROP TRIGGER market_pledge_never_change ON market_pledge;
DROP FUNCTION market_never_change();
"""


class Migration(migrations.Migration):
    dependencies = [("market", "0001_initial")]
    operations = [migrations.RunSQL(PROTECT, UNPROTECT)]

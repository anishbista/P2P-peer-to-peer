from django.db import migrations

PROTECT = """
CREATE FUNCTION los_never_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'The history of a request cannot be changed or deleted';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER los_statuschange_never_change
    BEFORE UPDATE ON los_statuschange
    FOR EACH ROW EXECUTE FUNCTION los_never_change();
-- "Reset demo" sets this switch for its own transaction: see los.services.forget_requests
CREATE TRIGGER los_statuschange_never_delete
    BEFORE DELETE ON los_statuschange
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION los_never_change();
"""
UNPROTECT = """
DROP TRIGGER los_statuschange_never_delete ON los_statuschange;
DROP TRIGGER los_statuschange_never_change ON los_statuschange;
DROP FUNCTION los_never_change();
"""


class Migration(migrations.Migration):
    dependencies = [("los", "0001_initial")]
    operations = [migrations.RunSQL(PROTECT, UNPROTECT)]

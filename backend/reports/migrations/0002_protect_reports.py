from django.db import migrations

TABLES = ["reports_dailycheck", "reports_monthlyfigure"]
FUNCTION = """
CREATE FUNCTION reports_never_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'A daily check and the figures of a month cannot be changed or deleted';
END;
$$ LANGUAGE plpgsql;
"""
TABLE = """
CREATE TRIGGER {table}_never_change
    BEFORE UPDATE ON {table}
    FOR EACH ROW EXECUTE FUNCTION reports_never_change();
-- "Reset demo" sets this switch for its own transaction: see reports.services.forget_reports
CREATE TRIGGER {table}_never_delete
    BEFORE DELETE ON {table}
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION reports_never_change();
"""
UNDO = """
DROP TRIGGER {table}_never_delete ON {table};
DROP TRIGGER {table}_never_change ON {table};
"""
PROTECT = FUNCTION + "".join(TABLE.format(table=table) for table in TABLES)
UNPROTECT = (
    "".join(UNDO.format(table=table) for table in TABLES) + "DROP FUNCTION reports_never_change();"
)


class Migration(migrations.Migration):
    dependencies = [("reports", "0001_initial")]
    operations = [migrations.RunSQL(PROTECT, UNPROTECT)]

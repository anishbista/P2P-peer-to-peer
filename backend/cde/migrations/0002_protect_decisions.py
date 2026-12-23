from django.db import migrations

PROTECT = """
CREATE FUNCTION cde_never_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'Rules in a version, and decisions, cannot be changed or deleted';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER cde_rule_never_change
    BEFORE UPDATE OR DELETE ON cde_rule
    FOR EACH ROW EXECUTE FUNCTION cde_never_change();
CREATE TRIGGER cde_ruleset_never_delete
    BEFORE DELETE ON cde_ruleset
    FOR EACH ROW EXECUTE FUNCTION cde_never_change();
CREATE TRIGGER cde_decision_never_change
    BEFORE UPDATE ON cde_decision
    FOR EACH ROW EXECUTE FUNCTION cde_never_change();
-- "Reset demo" sets this switch for its own transaction: see cde.services.forget_decisions
CREATE TRIGGER cde_decision_never_delete
    BEFORE DELETE ON cde_decision
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION cde_never_change();
"""
UNPROTECT = """
DROP TRIGGER cde_decision_never_delete ON cde_decision;
DROP TRIGGER cde_decision_never_change ON cde_decision;
DROP TRIGGER cde_ruleset_never_delete ON cde_ruleset;
DROP TRIGGER cde_rule_never_change ON cde_rule;
DROP FUNCTION cde_never_change();
"""


class Migration(migrations.Migration):
    dependencies = [("cde", "0001_initial")]
    operations = [migrations.RunSQL(PROTECT, UNPROTECT)]

from django.db import migrations

PROTECT = """
CREATE FUNCTION agreements_never_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'An agreement and its signatures cannot be changed or deleted';
END;
$$ LANGUAGE plpgsql;

-- The file is made once. After that nothing about the agreement changes.
CREATE TRIGGER agreements_agreement_never_change
    BEFORE UPDATE ON agreements_agreement
    FOR EACH ROW WHEN (
        OLD.fingerprint <> '' OR
        (OLD.id, OLD.request_id, OLD.sign_until) IS DISTINCT FROM
        (NEW.id, NEW.request_id, NEW.sign_until)
    )
    EXECUTE FUNCTION agreements_never_change();
-- A person signs once, in their own place.
CREATE TRIGGER agreements_signature_never_change
    BEFORE UPDATE ON agreements_signature
    FOR EACH ROW WHEN (
        OLD.signed_at IS NOT NULL OR
        (OLD.id, OLD.agreement_id, OLD.signer_id, OLD.number, OLD.pledge_id) IS DISTINCT FROM
        (NEW.id, NEW.agreement_id, NEW.signer_id, NEW.number, NEW.pledge_id)
    )
    EXECUTE FUNCTION agreements_never_change();
-- "Reset demo" sets this switch for its own transaction: see agreements.services
CREATE TRIGGER agreements_agreement_never_delete
    BEFORE DELETE ON agreements_agreement
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION agreements_never_change();
CREATE TRIGGER agreements_signature_never_delete
    BEFORE DELETE ON agreements_signature
    FOR EACH ROW WHEN (current_setting('p2p.demo_reset', true) IS DISTINCT FROM 'on')
    EXECUTE FUNCTION agreements_never_change();
"""
UNPROTECT = """
DROP TRIGGER agreements_signature_never_delete ON agreements_signature;
DROP TRIGGER agreements_agreement_never_delete ON agreements_agreement;
DROP TRIGGER agreements_signature_never_change ON agreements_signature;
DROP TRIGGER agreements_agreement_never_change ON agreements_agreement;
DROP FUNCTION agreements_never_change();
"""


class Migration(migrations.Migration):
    dependencies = [("agreements", "0001_initial")]
    operations = [migrations.RunSQL(PROTECT, UNPROTECT)]

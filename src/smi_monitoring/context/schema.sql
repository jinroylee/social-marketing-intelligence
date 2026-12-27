CREATE TABLE IF NOT EXISTS monitoring_alert_investigations (
    id uuid PRIMARY KEY,
    workspace_id text NOT NULL,
    request_id text NOT NULL,
    request_digest text NOT NULL,
    alert_kind text NOT NULL CHECK (alert_kind IN ('quantitative', 'semantic', 'semantic_shift')),
    alert_id uuid NOT NULL,
    query_result_id uuid NOT NULL REFERENCES knowledge_query_results(id),
    recent_dependencies jsonb NOT NULL,
    method_version text NOT NULL,
    include_synthetic boolean NOT NULL,
    explanation_withheld boolean NOT NULL DEFAULT FALSE,
    recorded_by text NOT NULL,
    actor_kind text NOT NULL,
    recorded_at timestamptz NOT NULL,
    UNIQUE (workspace_id, request_id)
);

-- S24 AC11: an installed table keeps its rows and gets the third alert kind. The block replaces
-- the CHECK of `alert_kind` only when it does not hold `semantic_shift`, so a second run changes nothing.
DO $$
DECLARE
    found text;
BEGIN
    SELECT c.conname INTO found FROM pg_constraint c
    WHERE c.conrelid = 'monitoring_alert_investigations'::regclass AND c.contype = 'c'
      AND pg_get_constraintdef(c.oid) LIKE '%alert_kind%' AND pg_get_constraintdef(c.oid) NOT LIKE '%semantic_shift%';
    IF found IS NOT NULL THEN
        EXECUTE format('ALTER TABLE monitoring_alert_investigations DROP CONSTRAINT %I', found);
        ALTER TABLE monitoring_alert_investigations ADD CONSTRAINT monitoring_alert_investigations_alert_kind_check
            CHECK (alert_kind IN ('quantitative', 'semantic', 'semantic_shift'));
    END IF;
END
$$;

CREATE TABLE IF NOT EXISTS runtime_instances (
    id UUID PRIMARY KEY,
    workspace_id TEXT NOT NULL,
    automation_id TEXT NOT NULL,
    configuration_digest TEXT NOT NULL,
    components TEXT[] NOT NULL,
    interval_seconds INTEGER NOT NULL CHECK (interval_seconds BETWEEN 1 AND 3600),
    backend_pid INTEGER NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    heartbeat_at TIMESTAMPTZ NOT NULL,
    last_tick_at TIMESTAMPTZ,
    last_successful_tick_at TIMESTAMPTZ,
    next_due_at TIMESTAMPTZ,
    stopped_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS runtime_instances_by_start ON runtime_instances(workspace_id, started_at DESC, id);
CREATE TABLE IF NOT EXISTS runtime_component_states (
    instance_id UUID NOT NULL REFERENCES runtime_instances(id),
    component TEXT NOT NULL,
    enabled BOOLEAN NOT NULL,
    state TEXT NOT NULL,
    reason TEXT,
    last_attempt_at TIMESTAMPTZ,
    last_success_at TIMESTAMPTZ,
    next_due_at TIMESTAMPTZ,
    PRIMARY KEY (instance_id, component)
);
CREATE TABLE IF NOT EXISTS runtime_maintenance_runs (
    id UUID PRIMARY KEY,
    workspace_id TEXT NOT NULL,
    instance_id UUID NOT NULL REFERENCES runtime_instances(id),
    started_at TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ NOT NULL,
    succeeded BOOLEAN NOT NULL,
    expired INTEGER NOT NULL,
    removed_orphan_files INTEGER NOT NULL,
    purged_interpretations INTEGER NOT NULL,
    datasets_reconciled INTEGER NOT NULL,
    remaining BOOLEAN NOT NULL,
    dataset_cursor TEXT
);
CREATE INDEX IF NOT EXISTS runtime_maintenance_runs_by_finish ON runtime_maintenance_runs(workspace_id, finished_at DESC, id);

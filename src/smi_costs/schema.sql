CREATE TABLE IF NOT EXISTS cost_scopes (
    workspace_id text NOT NULL,
    scope_id text NOT NULL,
    configuration jsonb NOT NULL,
    operator_id text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, scope_id)
);
CREATE TABLE IF NOT EXISTS cost_operations (
    id uuid PRIMARY KEY,
    workspace_id text NOT NULL,
    scope_id text NOT NULL,
    request_id text NOT NULL,
    actor_id text NOT NULL,
    actor_kind text NOT NULL CHECK (actor_kind IN ('human','automation')),
    method text NOT NULL,
    task_id uuid,
    attempt_id uuid,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (workspace_id, request_id),
    UNIQUE (workspace_id, id),
    FOREIGN KEY (workspace_id, scope_id) REFERENCES cost_scopes(workspace_id, scope_id),
    CHECK ((task_id IS NULL) = (attempt_id IS NULL))
);
CREATE TABLE IF NOT EXISTS cost_entries (
    workspace_id text NOT NULL,
    measurement_id text NOT NULL,
    operation_id uuid NOT NULL,
    kind text NOT NULL CHECK (kind IN ('usage','forecast','commitment','unknown','meter_failure')),
    body jsonb NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, measurement_id),
    FOREIGN KEY (workspace_id, operation_id) REFERENCES cost_operations(workspace_id, id)
);
CREATE TABLE IF NOT EXISTS cost_ceilings (
    workspace_id text NOT NULL,
    scope_id text NOT NULL,
    amount numeric NOT NULL CHECK (amount >= 0),
    paused boolean NOT NULL DEFAULT false,
    operator_id text NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, scope_id),
    FOREIGN KEY (workspace_id, scope_id) REFERENCES cost_scopes(workspace_id, scope_id)
);
CREATE TABLE IF NOT EXISTS cost_admissions (
    workspace_id text NOT NULL,
    operation_id uuid NOT NULL,
    max_units numeric NOT NULL CHECK (max_units >= 0),
    reserved_amount numeric,
    state text NOT NULL CHECK (state IN ('dispatched','settled','refused')),
    reason text,
    dispatched_by jsonb NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, operation_id),
    FOREIGN KEY (workspace_id, operation_id) REFERENCES cost_operations(workspace_id, id)
);
CREATE TABLE IF NOT EXISTS cost_route_controls (
    workspace_id text NOT NULL,
    adapter_id text NOT NULL,
    scope_id text NOT NULL,
    max_units numeric NOT NULL CHECK (max_units = 1),
    operator_id text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, adapter_id),
    FOREIGN KEY (workspace_id, scope_id) REFERENCES cost_scopes(workspace_id, scope_id)
);
CREATE TABLE IF NOT EXISTS cost_reconciliations (
    workspace_id text NOT NULL,
    reconciliation_id text NOT NULL,
    operation_id uuid NOT NULL,
    measurement_id text NOT NULL,
    body jsonb NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, reconciliation_id),
    UNIQUE (workspace_id, measurement_id),
    FOREIGN KEY (workspace_id, operation_id) REFERENCES cost_operations(workspace_id, id),
    FOREIGN KEY (workspace_id, measurement_id) REFERENCES cost_entries(workspace_id, measurement_id)
);
CREATE TABLE IF NOT EXISTS cost_meter_recoveries (
    workspace_id text NOT NULL,
    recovery_id text NOT NULL,
    operation_id uuid NOT NULL,
    body jsonb NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, recovery_id),
    FOREIGN KEY (workspace_id, operation_id) REFERENCES cost_operations(workspace_id, id)
);
-- One operator form request (S26): the request ID is idempotent and a changed body with the same ID is a conflict.
-- No row limit: one trusted local operator writes rows of under 1 KB. The readers check each column, so no CHECK here.
CREATE TABLE IF NOT EXISTS cost_scope_requests (
    workspace_id text NOT NULL,
    request_id text NOT NULL,
    scope_id text NOT NULL,
    definition text NOT NULL,
    definition_digest text NOT NULL,
    request_digest text NOT NULL,
    outcome text NOT NULL,
    operator_id text NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, request_id)
);

-- Preserve historical one-unit bindings while admitting the fixed ten-post X page.
ALTER TABLE cost_route_controls DROP CONSTRAINT IF EXISTS cost_route_controls_max_units_check;
ALTER TABLE cost_route_controls ADD CONSTRAINT cost_route_controls_max_units_check
    CHECK ((adapter_id = 'x-recent-search' AND max_units = 10) OR (adapter_id <> 'x-recent-search' AND max_units = 1));

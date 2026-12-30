-- Finite acquisition plans. These tables hold decisions, codes and support IDs. They hold no source text,
-- no provider handle, no credential and no amount of money.
CREATE TABLE IF NOT EXISTS acquisition_plans (
    id uuid PRIMARY KEY,
    workspace_id text NOT NULL,
    task_id uuid NOT NULL REFERENCES acquisition_tasks(id),
    revision integer NOT NULL CHECK (revision >= 1),
    method_version text NOT NULL,
    scope_digest text NOT NULL,
    capability jsonb,
    selection_policy jsonb,
    value_policy jsonb,
    recorded_by text NOT NULL,
    actor_kind text NOT NULL CHECK (actor_kind = 'automation'),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (task_id,revision)
);
CREATE TABLE IF NOT EXISTS acquisition_plan_steps (
    plan_id uuid NOT NULL REFERENCES acquisition_plans(id),
    number integer NOT NULL CHECK (number IN (1,2)),
    kind text NOT NULL CHECK (kind IN ('broad','detail')),
    route text NOT NULL,
    purpose text NOT NULL,
    field text,
    target jsonb,
    state text NOT NULL CHECK (state IN ('planned','selected','returned','completed','stopped')),
    reason text CHECK (reason IS NOT NULL OR state = 'planned'),
    stop_class text CHECK (stop_class IN ('sufficient_fresh','low_marginal_value','capability_unavailable','policy_denied',
        'hard_bound_exhausted','monetary_refusal','response_unknown','source_failed')),
    source_outcome text,
    field_support jsonb,
    field_state text CHECK (field_state IN ('observed','not_returned','unavailable')),
    estimate jsonb NOT NULL,
    bounds jsonb,
    avoidance jsonb,
    support jsonb NOT NULL,
    operation_id text,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (plan_id,number)
);
-- The counts of one detail response for each requested name. A step that an older build stored keeps null.
ALTER TABLE acquisition_plan_steps ADD COLUMN IF NOT EXISTS field_support jsonb;
-- One row for each state that a step reached. The first writer of a state wins.
CREATE TABLE IF NOT EXISTS acquisition_plan_decisions (
    plan_id uuid NOT NULL,
    step_number integer NOT NULL,
    state text NOT NULL,
    reason text CHECK (reason IS NOT NULL OR state = 'planned'),
    stop_class text,
    source_outcome text,
    estimate jsonb NOT NULL,
    avoidance jsonb,
    bounds jsonb,
    support jsonb NOT NULL,
    operation_id text,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (plan_id,step_number,state),
    FOREIGN KEY (plan_id,step_number) REFERENCES acquisition_plan_steps(plan_id,number)
);

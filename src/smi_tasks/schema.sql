CREATE TABLE IF NOT EXISTS enrichment_proposals (
    id uuid PRIMARY KEY,
    workspace_id text NOT NULL,
    request_id text NOT NULL,
    scope_digest text NOT NULL,
    scope jsonb NOT NULL,
    scope_version text NOT NULL,
    limits jsonb NOT NULL,
    manifest_path text NOT NULL,
    manifest_hash text NOT NULL,
    proposer_id text NOT NULL,
    proposer_kind text NOT NULL CHECK (proposer_kind IN ('human','automation')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(workspace_id,request_id)
);
CREATE TABLE IF NOT EXISTS enrichment_approvals (
    id uuid PRIMARY KEY,
    proposal_id uuid NOT NULL UNIQUE REFERENCES enrichment_proposals(id),
    workspace_id text NOT NULL,
    request_id text NOT NULL,
    scope_digest text NOT NULL,
    approver_id text NOT NULL,
    approver_kind text NOT NULL CHECK (approver_kind = 'human'),
    approved_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(workspace_id,request_id)
);
CREATE TABLE IF NOT EXISTS acquisition_tasks (
    id uuid PRIMARY KEY,
    workspace_id text NOT NULL,
    request_id text NOT NULL,
    request_digest text NOT NULL,
    origin text NOT NULL CHECK (origin = 'campaign'),
    campaign_id uuid NOT NULL REFERENCES campaigns(id),
    brief_id uuid NOT NULL REFERENCES campaign_briefs(id),
    initiator_id text NOT NULL,
    initiator_kind text NOT NULL CHECK (initiator_kind IN ('human','automation')),
    scope_version text NOT NULL,
    scope jsonb NOT NULL,
    limits jsonb NOT NULL,
    attempt_limit integer NOT NULL DEFAULT 1 CHECK (attempt_limit > 0),
    manifest_path text NOT NULL,
    manifest_hash text NOT NULL,
    status text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued','collecting','ingesting','publishing','completed','failed')),
    outcome text CHECK (outcome IN ('usable_update','partial_update','no_usable_update','failure')),
    coverage jsonb NOT NULL DEFAULT '{}',
    failure_phase text,
    failure_code text,
    submitted_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    UNIQUE (workspace_id,request_id)
);
CREATE TABLE IF NOT EXISTS acquisition_attempts (
    id uuid PRIMARY KEY,
    task_id uuid NOT NULL REFERENCES acquisition_tasks(id),
    number integer NOT NULL,
    run_id uuid NOT NULL UNIQUE REFERENCES ingestion_runs(id),
    producer_id text NOT NULL,
    producer_kind text NOT NULL CHECK (producer_kind = 'automation'),
    phases jsonb NOT NULL DEFAULT '["collecting"]',
    started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    UNIQUE(task_id,number)
);
-- A task-owned receipt commits with publication, before terminal acknowledgment.
CREATE TABLE IF NOT EXISTS acquisition_task_publications (
    task_id uuid NOT NULL REFERENCES acquisition_tasks(id),
    publication_id uuid NOT NULL REFERENCES knowledge_publications(id),
    PRIMARY KEY(task_id,publication_id)
);

ALTER TABLE acquisition_tasks ADD COLUMN IF NOT EXISTS schedule_occurrence_id uuid UNIQUE;

-- Explicit upgrade of the original campaign-only task contract. Existing rows
-- retain their required campaign/brief basis through the origin-basis check.
ALTER TABLE acquisition_tasks ADD COLUMN IF NOT EXISTS approval_id uuid UNIQUE REFERENCES enrichment_approvals(id);
ALTER TABLE acquisition_tasks ALTER COLUMN campaign_id DROP NOT NULL;
ALTER TABLE acquisition_tasks ALTER COLUMN brief_id DROP NOT NULL;
ALTER TABLE acquisition_tasks DROP CONSTRAINT IF EXISTS acquisition_tasks_origin_check;
ALTER TABLE acquisition_tasks ADD CONSTRAINT acquisition_tasks_origin_check CHECK (origin IN ('campaign','assistant','schedule'));
ALTER TABLE acquisition_tasks DROP CONSTRAINT IF EXISTS acquisition_tasks_origin_basis_check;
ALTER TABLE acquisition_tasks ADD CONSTRAINT acquisition_tasks_origin_basis_check CHECK (
    (origin = 'campaign' AND campaign_id IS NOT NULL AND brief_id IS NOT NULL AND approval_id IS NULL AND schedule_occurrence_id IS NULL)
    OR (origin = 'assistant' AND campaign_id IS NULL AND brief_id IS NULL AND approval_id IS NOT NULL AND schedule_occurrence_id IS NULL)
    OR (origin = 'schedule' AND campaign_id IS NULL AND brief_id IS NULL AND approval_id IS NULL AND schedule_occurrence_id IS NOT NULL)
);

-- Durable restart frontier; phase metadata contains no source values.
ALTER TABLE acquisition_tasks ADD COLUMN IF NOT EXISTS progress jsonb NOT NULL DEFAULT '{}';
ALTER TABLE acquisition_attempts ADD COLUMN IF NOT EXISTS resumed_by jsonb NOT NULL DEFAULT '[]';
ALTER TABLE acquisition_attempts ADD COLUMN IF NOT EXISTS publication_support jsonb;
ALTER TABLE acquisition_tasks DROP CONSTRAINT IF EXISTS acquisition_tasks_status_check;
ALTER TABLE acquisition_tasks ADD CONSTRAINT acquisition_tasks_status_check CHECK (status IN ('queued','collecting','ingesting','publishing','waiting','completed','failed'));

-- The backend owns a task-specific session lock; metadata alone grants no authority.
ALTER TABLE acquisition_tasks ADD COLUMN IF NOT EXISTS execution_id uuid;
ALTER TABLE acquisition_tasks ADD COLUMN IF NOT EXISTS execution_backend_pid integer;
ALTER TABLE acquisition_tasks ADD COLUMN IF NOT EXISTS execution_actor jsonb;
ALTER TABLE acquisition_attempts ADD COLUMN IF NOT EXISTS recovery_count integer NOT NULL DEFAULT 0;

-- Summaries remain bounded across safe polling and repeated process recovery.
UPDATE acquisition_attempts SET recovery_count=greatest(recovery_count,jsonb_array_length(resumed_by)),
    resumed_by=(SELECT coalesce(jsonb_agg(value ORDER BY n),'[]'::jsonb)
                FROM (SELECT value,n FROM jsonb_array_elements(resumed_by) WITH ORDINALITY AS e(value,n) ORDER BY n DESC LIMIT 20) recent),
    phases=(SELECT coalesce(jsonb_agg(value ORDER BY n),'[]'::jsonb)
            FROM (SELECT value,n FROM jsonb_array_elements(phases) WITH ORDINALITY AS e(value,n) ORDER BY n DESC LIMIT 100) recent);

-- One source-free completion identity commits with the terminal task outcome.
CREATE TABLE IF NOT EXISTS task_completion_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id uuid NOT NULL UNIQUE REFERENCES acquisition_tasks(id),
    created_at timestamptz NOT NULL
);

-- Upgrade completed tasks from before the inbox without changing their outcomes.
INSERT INTO task_completion_events(task_id,created_at)
SELECT id,coalesce(finished_at,submitted_at) FROM acquisition_tasks WHERE outcome IS NOT NULL ORDER BY id
ON CONFLICT (task_id) DO NOTHING;

-- One logical automatic enrichment disposition per immutable saved result.
CREATE TABLE IF NOT EXISTS campaign_discovery_requests (
    shortlist_id uuid PRIMARY KEY REFERENCES shortlist_revisions(id),
    workspace_id text NOT NULL,
    initiator_id text NOT NULL,
    initiator_kind text NOT NULL CHECK (initiator_kind IN ('human','automation')),
    status text NOT NULL CHECK (status IN ('not_needed','refused','submitted')),
    reason text,
    task_id uuid UNIQUE REFERENCES acquisition_tasks(id),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    CHECK ((status='submitted') = (task_id IS NOT NULL))
);

-- Explicit human regeneration owns a server-created recommendation retry identity.
CREATE TABLE IF NOT EXISTS campaign_regeneration_requests (
    workspace_id text NOT NULL,
    request_id text NOT NULL,
    event_id uuid NOT NULL REFERENCES task_completion_events(id),
    source_shortlist_id uuid NOT NULL REFERENCES shortlist_revisions(id),
    request_digest text NOT NULL,
    body jsonb NOT NULL,
    initiator_id text NOT NULL,
    producer_id text NOT NULL,
    ranked boolean NOT NULL,
    recommendation_request_id text NOT NULL UNIQUE,
    outcome jsonb,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(workspace_id,request_id)
);

ALTER TABLE acquisition_tasks ADD COLUMN IF NOT EXISTS supplementation jsonb;

-- source-free progress events. The admission transaction writes `accepted`; the worker writes
-- each other event in the transaction that commits its effect. `effect` is unique per task, so a
-- replayed commit writes no row. Each write keeps only the newest 1,000 events of its task.
CREATE TABLE IF NOT EXISTS task_progress_events (
    task_id uuid NOT NULL REFERENCES acquisition_tasks(id),
    sequence integer NOT NULL CHECK (sequence > 0),
    effect text NOT NULL,
    phase text NOT NULL,
    status text NOT NULL,
    outcome text,
    attempt_id uuid REFERENCES acquisition_attempts(id),
    attempt_number integer,
    execution_id uuid,
    code text,
    publication_id uuid,
    recorded_at timestamptz,
    PRIMARY KEY (task_id, sequence),
    UNIQUE (task_id, effect)
);

-- A task that is older than this table gets one `snapshot` event of its stored status and outcome; no other phase is backfilled.
INSERT INTO task_progress_events(task_id,sequence,effect,phase,status,outcome)
SELECT t.id,1,'snapshot','snapshot',t.status,t.outcome FROM acquisition_tasks t
WHERE NOT EXISTS (SELECT 1 FROM task_progress_events e WHERE e.task_id=t.id) ORDER BY t.id
ON CONFLICT DO NOTHING;

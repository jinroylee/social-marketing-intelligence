-- S29: channel versions, event registration, attention and email deliveries. No table holds a credential, a source text,
-- a query, a task purpose, a server reply or a rendered message; only notification_preferences holds the two addresses.
CREATE TABLE IF NOT EXISTS notification_preferences (
    workspace_id text NOT NULL,
    version integer NOT NULL CHECK (version > 0),
    state text NOT NULL CHECK (state IN ('active','disabled')),
    document jsonb NOT NULL,
    configuration_digest text NOT NULL,
    frontier_at timestamptz NOT NULL,
    recorded_by text NOT NULL,
    recorded_at timestamptz NOT NULL,
    PRIMARY KEY (workspace_id, version)
);
-- The position of the sweep over the full history of each event owner.
CREATE TABLE IF NOT EXISTS notification_sources (
    workspace_id text NOT NULL,
    owner_kind text NOT NULL CHECK (owner_kind IN ('task_completion','volume','controversy','engagement','semantic_shift')),
    sweep_before text,
    sweep_started_at timestamptz NOT NULL,
    sweep_completed_at timestamptz,
    reason text CHECK (reason IN ('owner_unavailable','notification_event_conflict','notification_reference_invalid')),
    PRIMARY KEY (workspace_id, owner_kind)
);
CREATE TABLE IF NOT EXISTS notification_events (
    id uuid PRIMARY KEY,
    workspace_id text NOT NULL,
    owner_kind text NOT NULL CHECK (owner_kind IN ('task_completion','volume','controversy','engagement','semantic_shift')),
    owner_event_id uuid NOT NULL,
    event_created_at timestamptz,
    outcome text NOT NULL CHECK (outcome IN ('usable_update','partial_update','no_usable_update','failure','alert_created')),
    subject_id uuid NOT NULL,
    email_disposition text NOT NULL CHECK (email_disposition IN ('planned','before_frontier','channel_inactive','event_time_unreadable')),
    registered_at timestamptz NOT NULL,
    UNIQUE (workspace_id, owner_kind, owner_event_id),
    UNIQUE (workspace_id, owner_event_id)
);
CREATE TABLE IF NOT EXISTS notification_attention (
    event_id uuid PRIMARY KEY REFERENCES notification_events(id),
    state text NOT NULL CHECK (state IN ('unread','read')),
    changed_by text,
    changed_at timestamptz NOT NULL
);
CREATE TABLE IF NOT EXISTS notification_deliveries (
    id uuid PRIMARY KEY,
    event_id uuid NOT NULL REFERENCES notification_events(id),
    channel text NOT NULL CHECK (channel IN ('email')),
    delivery_key text NOT NULL UNIQUE,
    message_id text NOT NULL UNIQUE,
    kind text NOT NULL CHECK (kind IN ('original','reissue')),
    original_id uuid REFERENCES notification_deliveries(id),
    number integer NOT NULL CHECK (number >= 0),
    preference_version integer NOT NULL,
    template_version text NOT NULL,
    body_digest text NOT NULL,
    state text NOT NULL CHECK (state IN ('waiting','sending','accepted','failed','uncertain','cancelled')),
    reason text CHECK (reason IN ('connection_failed','tls_failed','authentication_refused','protocol_unsupported','server_deferred','sender_refused',
        'recipient_refused','message_refused','interrupted_before_dispatch','acceptance_unknown','interrupted_after_dispatch','accepted',
        'attempt_limit_reached','recipient_disabled','recipient_replaced')),
    attempt_count integer NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
    next_attempt_at timestamptz,
    requested_by text,
    created_at timestamptz NOT NULL,
    finished_at timestamptz,
    CHECK ((kind = 'original') = (original_id IS NULL) AND (kind = 'original') = (number = 0)),
    UNIQUE (original_id, number)
);
CREATE UNIQUE INDEX IF NOT EXISTS notification_deliveries_one_original ON notification_deliveries (event_id, channel) WHERE kind = 'original';
CREATE INDEX IF NOT EXISTS notification_deliveries_due ON notification_deliveries (next_attempt_at, id) WHERE state = 'waiting';
CREATE TABLE IF NOT EXISTS notification_attempts (
    delivery_id uuid NOT NULL REFERENCES notification_deliveries(id),
    number integer NOT NULL CHECK (number > 0),
    state text NOT NULL CHECK (state IN ('prepared','dispatched','finished')),
    code text CHECK (code IN ('connection_failed','tls_failed','authentication_refused','protocol_unsupported','server_deferred','sender_refused',
        'recipient_refused','message_refused','interrupted_before_dispatch','acceptance_unknown','interrupted_after_dispatch','accepted')),
    receipt jsonb,
    prepared_at timestamptz NOT NULL,
    dispatched_at timestamptz,
    finished_at timestamptz,
    PRIMARY KEY (delivery_id, number)
);
CREATE TABLE IF NOT EXISTS notification_requests (
    workspace_id text NOT NULL,
    request_id text NOT NULL,
    command text NOT NULL CHECK (command IN ('mark_read','configure_channel','reissue')),
    request_digest text NOT NULL,
    receipt jsonb NOT NULL,
    actor_id text NOT NULL,
    recorded_at timestamptz NOT NULL,
    PRIMARY KEY (workspace_id, request_id)
);

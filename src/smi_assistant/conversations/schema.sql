-- S15 conversations. No table holds a source value, a finding, a model output or a copy of an answer field.
-- Integer ranges are checked by the readers, not by constraints: a value outside its range reads as unreadable.
CREATE TABLE IF NOT EXISTS assistant_conversations (
    id UUID PRIMARY KEY,
    workspace_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    request_digest TEXT NOT NULL,
    title TEXT,
    include_synthetic BOOLEAN NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('active','deleted','expired')),
    head INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    last_activity_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    removed_at TIMESTAMPTZ,
    deletion_request_id TEXT,
    deletion_digest TEXT,
    UNIQUE (workspace_id, request_id),
    UNIQUE (workspace_id, deletion_request_id)
);
CREATE INDEX IF NOT EXISTS assistant_conversations_rail ON assistant_conversations (workspace_id, actor_id, created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS assistant_conversations_expiry ON assistant_conversations (workspace_id, state, expires_at);

CREATE TABLE IF NOT EXISTS conversation_turns (
    id UUID PRIMARY KEY,
    conversation_id UUID NOT NULL REFERENCES assistant_conversations(id),
    workspace_id TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    request_id TEXT NOT NULL,
    request_digest TEXT NOT NULL,
    input TEXT NOT NULL,
    parent_turn_id UUID,
    context_max_turns INTEGER NOT NULL,
    context_max_bytes INTEGER NOT NULL,
    older_omitted_count INTEGER NOT NULL,
    context_digest TEXT,
    accepted_at TIMESTAMPTZ NOT NULL,
    preparation_started_at TIMESTAMPTZ,
    cancelled_at TIMESTAMPTZ,
    UNIQUE (conversation_id, ordinal),
    UNIQUE (workspace_id, request_id)
);

CREATE TABLE IF NOT EXISTS turn_context_members (
    turn_id UUID NOT NULL REFERENCES conversation_turns(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    member_turn_id UUID NOT NULL,
    member_ordinal INTEGER NOT NULL,
    disposition TEXT NOT NULL CHECK (disposition IN ('included','omitted','cancelled')),
    reason TEXT CHECK (reason IS NULL OR reason = 'context_byte_limit'),
    item_bytes INTEGER NOT NULL,
    answer_id UUID,
    PRIMARY KEY (turn_id, position)
);

CREATE TABLE IF NOT EXISTS conversation_drafts (
    conversation_id UUID PRIMARY KEY REFERENCES assistant_conversations(id),
    workspace_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    text TEXT,
    saved_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    expired_at TIMESTAMPTZ,
    request_id TEXT,
    request_digest TEXT,
    UNIQUE (workspace_id, request_id)
);

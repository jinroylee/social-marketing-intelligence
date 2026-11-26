-- Append-only locale preference revisions of each local actor (presentation state, never evidence or authority).
-- `locale` has no CHECK: readers treat any stored value other than 'en'/'ko' as unreadable and fall back to English.
CREATE TABLE IF NOT EXISTS review_locale_preferences (
    workspace_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    locale TEXT,
    request_id UUID NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, actor_id, version),
    UNIQUE (workspace_id, actor_id, request_id)
);

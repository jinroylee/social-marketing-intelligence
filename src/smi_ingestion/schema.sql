CREATE TABLE IF NOT EXISTS ingestion_runs (
    id UUID PRIMARY KEY,
    workspace_id TEXT NOT NULL DEFAULT 'local',
    manifest_path TEXT NOT NULL,
    manifest_hash TEXT NOT NULL,
    adapter_id TEXT NOT NULL,
    checkpoint JSONB NOT NULL DEFAULT '{"index":0}'::jsonb,
    limits JSONB NOT NULL,
    bytes_used BIGINT NOT NULL DEFAULT 0,
    requests_used INTEGER NOT NULL DEFAULT 0,
    records_used INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'running',
    input_complete BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE ingestion_runs ADD COLUMN IF NOT EXISTS workspace_id TEXT NOT NULL DEFAULT 'local';
ALTER TABLE ingestion_runs ADD COLUMN IF NOT EXISTS requests_used INTEGER NOT NULL DEFAULT 0;
ALTER TABLE ingestion_runs ADD COLUMN IF NOT EXISTS input_complete BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE ingestion_runs ADD COLUMN IF NOT EXISTS waiting JSONB;

CREATE TABLE IF NOT EXISTS source_observations (
    id UUID PRIMARY KEY,
    run_id UUID NOT NULL REFERENCES ingestion_runs(id),
    item_index INTEGER NOT NULL,
    source_item_key TEXT NOT NULL,
    adapter_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    format_version TEXT NOT NULL,
    reference TEXT NOT NULL,
    platform_hint TEXT,
    resource_kind_hint TEXT,
    native_id_hint TEXT,
    handle_hint TEXT,
    media_type TEXT NOT NULL,
    captured_at TIMESTAMPTZ,
    source_as_of TIMESTAMPTZ,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    policy JSONB NOT NULL,
    synthetic BOOLEAN NOT NULL,
    payload_hash TEXT NOT NULL,
    payload_path TEXT,
    coverage JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL DEFAULT 'pending',
    UNIQUE (run_id, item_index)
);

CREATE TABLE IF NOT EXISTS ingestion_issues (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id UUID NOT NULL REFERENCES ingestion_runs(id),
    observation_id UUID REFERENCES source_observations(id),
    code TEXT NOT NULL,
    message TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS canonical_entities (
    id UUID PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('account', 'content')),
    synthetic BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS external_identities (
    platform TEXT NOT NULL,
    namespace TEXT NOT NULL,
    kind TEXT NOT NULL,
    native_id TEXT NOT NULL,
    synthetic BOOLEAN NOT NULL,
    entity_id UUID NOT NULL REFERENCES canonical_entities(id),
    PRIMARY KEY (platform, namespace, kind, native_id, synthetic)
);

CREATE TABLE IF NOT EXISTS derivations (
    id UUID PRIMARY KEY,
    observation_id UUID NOT NULL REFERENCES source_observations(id),
    mapper_key TEXT NOT NULL,
    policy_version TEXT NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (observation_id, mapper_key, policy_version)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active_derivation ON derivations(observation_id) WHERE active;

CREATE TABLE IF NOT EXISTS field_assertions (
    id UUID PRIMARY KEY,
    derivation_id UUID NOT NULL REFERENCES derivations(id),
    entity_id UUID NOT NULL REFERENCES canonical_entities(id),
    field TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('observed', 'not_returned', 'unavailable', 'removed')),
    value JSONB,
    source_locator TEXT NOT NULL,
    reason TEXT,
    UNIQUE (derivation_id, entity_id, field, source_locator)
);

CREATE TABLE IF NOT EXISTS metric_observations (
    id UUID PRIMARY KEY,
    derivation_id UUID NOT NULL REFERENCES derivations(id),
    entity_id UUID NOT NULL REFERENCES canonical_entities(id),
    definition TEXT NOT NULL,
    native_name TEXT NOT NULL,
    value NUMERIC,
    raw_display TEXT,
    precision TEXT NOT NULL CHECK (precision IN ('exact', 'approximate')),
    unit TEXT NOT NULL,
    measured_at TIMESTAMPTZ,
    source_locator TEXT NOT NULL,
    UNIQUE (derivation_id, entity_id, definition, source_locator)
);

CREATE TABLE IF NOT EXISTS unresolved_candidates (
    id UUID PRIMARY KEY,
    derivation_id UUID NOT NULL REFERENCES derivations(id),
    kind TEXT NOT NULL,
    source_locator TEXT NOT NULL,
    reason TEXT NOT NULL,
    UNIQUE (derivation_id, kind, source_locator)
);

CREATE INDEX IF NOT EXISTS observation_run_status ON source_observations(run_id, status);
CREATE INDEX IF NOT EXISTS identity_entity ON external_identities(entity_id);

CREATE UNIQUE INDEX IF NOT EXISTS derivation_observation ON derivations(id, observation_id);

CREATE TABLE IF NOT EXISTS evidence_sets (
    workspace_id TEXT NOT NULL,
    dataset_id TEXT NOT NULL,
    digest TEXT NOT NULL,
    manifest JSONB NOT NULL,
    run_id UUID NOT NULL UNIQUE REFERENCES ingestion_runs(id),
    synthetic BOOLEAN NOT NULL,
    importer_version TEXT NOT NULL,
    imported_by TEXT NOT NULL,
    imported_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (workspace_id, dataset_id)
);

CREATE TABLE IF NOT EXISTS evidence_set_members (
    workspace_id TEXT NOT NULL,
    dataset_id TEXT NOT NULL,
    position INTEGER NOT NULL CHECK (position >= 0),
    origin_observation_id UUID NOT NULL,
    origin_run_id UUID NOT NULL,
    observation_id UUID NOT NULL UNIQUE REFERENCES source_observations(id),
    derivation_id UUID NOT NULL,
    PRIMARY KEY (workspace_id, dataset_id, position),
    UNIQUE (workspace_id, dataset_id, origin_observation_id),
    FOREIGN KEY (workspace_id, dataset_id) REFERENCES evidence_sets(workspace_id, dataset_id),
    FOREIGN KEY (derivation_id, observation_id) REFERENCES derivations(id, observation_id)
);

-- Imported runs already have an explicit workspace owner. Preserve it on upgrade.
UPDATE ingestion_runs r SET workspace_id=s.workspace_id FROM evidence_sets s WHERE s.run_id=r.id AND r.workspace_id<>s.workspace_id;

CREATE TABLE IF NOT EXISTS source_observation_dependencies (
    observation_id UUID PRIMARY KEY REFERENCES source_observations(id),
    owner_id TEXT NOT NULL,
    origin_id TEXT NOT NULL,
    native_id TEXT NOT NULL,
    policy_context_id TEXT NOT NULL,
    retain_until TIMESTAMPTZ NOT NULL,
    purged BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (owner_id, origin_id)
);

-- Retained literal index content has a permanent observation lifecycle marker.
ALTER TABLE source_observations ADD COLUMN IF NOT EXISTS retrieval_purged boolean NOT NULL DEFAULT FALSE;
ALTER TABLE field_assertions ADD COLUMN IF NOT EXISTS retrieval_terms text[] NOT NULL DEFAULT '{}';
ALTER TABLE field_assertions ADD COLUMN IF NOT EXISTS retrieval_version text;
ALTER TABLE field_assertions ADD COLUMN IF NOT EXISTS retrieval_limited boolean NOT NULL DEFAULT FALSE;
ALTER TABLE metric_observations ADD COLUMN IF NOT EXISTS retrieval_terms text[] NOT NULL DEFAULT '{}';
ALTER TABLE metric_observations ADD COLUMN IF NOT EXISTS retrieval_version text;
ALTER TABLE metric_observations ADD COLUMN IF NOT EXISTS retrieval_limited boolean NOT NULL DEFAULT FALSE;
CREATE INDEX IF NOT EXISTS field_retrieval_terms ON field_assertions USING gin(retrieval_terms);
CREATE INDEX IF NOT EXISTS metric_retrieval_terms ON metric_observations USING gin(retrieval_terms);

CREATE TABLE IF NOT EXISTS knowledge_graph_searches (
    id uuid PRIMARY KEY,
    workspace_id text NOT NULL,
    request_id text NOT NULL,
    request_digest text NOT NULL,
    query_result_id uuid NOT NULL REFERENCES knowledge_query_results(id),
    scope jsonb NOT NULL,
    method_version text NOT NULL,
    producer_id text NOT NULL,
    producer_kind text NOT NULL CHECK (producer_kind IN ('human', 'automation')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (workspace_id, request_id)
);

-- Page manifests: one row for each issued cursor. The state holds IDs, hop depths and counts only.
CREATE TABLE IF NOT EXISTS knowledge_graph_pages (
    id uuid PRIMARY KEY,
    workspace_id text NOT NULL,
    search_id uuid NOT NULL REFERENCES knowledge_graph_searches(id),
    kind text NOT NULL CHECK (kind IN ('seed', 'branch')),
    actor_id text NOT NULL,
    actor_kind text NOT NULL CHECK (actor_kind IN ('human', 'automation')),
    include_synthetic boolean NOT NULL,
    root_id text CHECK (root_id ~ '^[a-f0-9]{64}$'),
    branch_id text CHECK (branch_id ~ '^[a-f0-9]{64}$'),
    traversal_digest text NOT NULL,
    support_digest text NOT NULL,
    seed_pages integer NOT NULL CHECK (seed_pages >= 1),
    seed_ordinal integer CHECK (seed_ordinal >= 0),
    policy_frontier text NOT NULL,
    generation bigint NOT NULL CHECK (generation BETWEEN 0 AND 2147483647),
    method_version text NOT NULL,
    state jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    CHECK ((kind = 'seed') = (root_id IS NULL)),
    CHECK ((kind = 'seed') = (seed_ordinal IS NOT NULL)),
    CHECK ((kind = 'branch') = (branch_id IS NOT NULL))
);

-- Seed ordinal n + 1 of a search: one immutable S07 continuation result, pinned once.
CREATE TABLE IF NOT EXISTS knowledge_graph_seed_pages (
    search_id uuid NOT NULL REFERENCES knowledge_graph_searches(id),
    ordinal integer NOT NULL CHECK (ordinal >= 1),
    query_result_id uuid NOT NULL UNIQUE REFERENCES knowledge_query_results(id),
    source_cursor_id uuid NOT NULL UNIQUE REFERENCES knowledge_graph_pages(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (search_id, ordinal)
);

# Data model and ERD

## Implemented relational model

These modules own the physical schemas:

- [ingestion](../src/smi_ingestion/schema.sql)
- [shared knowledge](../src/smi_knowledge/schema.sql)
- [campaign decisions](../src/smi_campaigns/schema.sql)
- [campaign planning](../src/smi_campaigns/planning/schema.sql)
- [snapshot monitoring](../src/smi_monitoring/schema.sql)
- [recent X evidence](../src/smi_monitoring/recent/schema.sql)
- [quantitative alerts](../src/smi_monitoring/alerts/schema.sql)
- [semantic assessments](../src/smi_monitoring/semantic/schema.sql)
- [alert context](../src/smi_monitoring/context/schema.sql)
- [selected promotion](../src/smi_monitoring/promotion/schema.sql)
- [offline tasks](../src/smi_tasks/schema.sql)
- [registered keyword schedules](../src/smi_tasks/schedules/schema.sql)
- [discovery history](../src/smi_tasks/discovery/schema.sql)
- [offline costs](../src/smi_costs/schema.sql)
- [knowledge answers](../src/smi_assistant/schema.sql)
- [saved conversations](../src/smi_assistant/conversations/schema.sql)
- [assistant enrichment linkage](../src/smi_tasks/assistant/schema.sql)
- [inbox attention and email delivery](../src/smi_notifications/schema.sql)

A campaign is a marketing effort in which a brand asks creators to promote a product. In this system, a campaign is an internal planning record that a marketer (the end user) creates. A creator is a person, group or organization that publishes content on social platforms. Monitoring (market monitoring) is the continuous observation of public social media evidence about a market. Monitoring is independent of campaigns. The [glossary](../GLOSSARY.md) gives the full definitions of these terms.

The diagrams cover all 114 installed tables. They show primary keys, important foreign keys and ownership fields. The SQL is the authority for complete columns and constraints. The [reading guide](#reading-the-records) follows a real sample, and the [dictionary](#table-dictionary) explains every table. The linked schemas below also own graph manifests, periodic polling and operational review.

```mermaid
erDiagram
    ingestion_runs ||--o{ source_observations : captures
    ingestion_runs ||--o{ ingestion_issues : reports
    source_observations o|--o{ ingestion_issues : concerns
    source_observations ||--o{ derivations : interpreted_by
    source_observations ||--o| source_observation_dependencies : inherits
    source_observation_dependencies {
        uuid observation_id PK,FK
        text owner_id
        text origin_id
        text native_id
        text policy_context_id
        timestamptz retain_until
        boolean purged
    }
    canonical_entities ||--o{ external_identities : identified_by
    derivations ||--o{ field_assertions : produces
    canonical_entities ||--o{ field_assertions : described_by
    derivations ||--o{ metric_observations : produces
    canonical_entities ||--o{ metric_observations : measured_by
    derivations ||--o{ unresolved_candidates : reports
    ingestion_runs ||--o| evidence_sets : materializes
    evidence_sets ||--|{ evidence_set_members : pins
    source_observations ||--o| evidence_set_members : binds
    derivations ||--o| evidence_set_members : freezes

    ingestion_runs {
        uuid id PK
        text workspace_id
        text adapter_id
        text manifest_hash
        jsonb checkpoint
        jsonb waiting
        boolean input_complete
        jsonb limits
        text status
    }
    source_observations {
        uuid id PK
        uuid run_id FK
        int item_index
        text adapter_id
        text provider_id
        timestamptz captured_at
        timestamptz source_as_of
        timestamptz ingested_at
        jsonb policy
        boolean retrieval_purged
        boolean synthetic
        text payload_hash
        text payload_path
        jsonb coverage
    }
    ingestion_issues {
        bigint id PK
        uuid run_id FK
        uuid observation_id FK
        text code
    }
    canonical_entities {
        uuid id PK
        text kind
        boolean synthetic
    }
    external_identities {
        text platform PK
        text namespace PK
        text kind PK
        text native_id PK
        boolean synthetic PK
        uuid entity_id FK
    }
    derivations {
        uuid id PK
        uuid observation_id FK
        text mapper_key
        text policy_version
        boolean active
    }
    field_assertions {
        uuid id PK
        uuid derivation_id FK
        uuid entity_id FK
        text field
        text state
        jsonb value
        text source_locator
        text_array retrieval_terms
        text retrieval_version
        boolean retrieval_limited
    }
    metric_observations {
        uuid id PK
        uuid derivation_id FK
        uuid entity_id FK
        text definition
        text native_name
        numeric value
        text precision
        text unit
        timestamptz measured_at
        text_array retrieval_terms
        text retrieval_version
        boolean retrieval_limited
    }
    unresolved_candidates {
        uuid id PK
        uuid derivation_id FK
        text kind
        text source_locator
        text reason
    }
    evidence_sets {
        text workspace_id PK
        text dataset_id PK
        text digest
        jsonb manifest
        uuid run_id FK
        boolean synthetic
        text importer_version
        text imported_by
        timestamptz imported_at
    }
    evidence_set_members {
        text workspace_id PK, FK
        text dataset_id PK, FK
        int position PK
        uuid origin_observation_id
        uuid origin_run_id
        uuid observation_id FK
        uuid derivation_id FK
    }
```

## Identity, membership and time

- Canonical entities have only two kinds at this time: `account` and `content`. Their UUIDs are separate from native string identifiers. Synthetic evidence has separate identities, also when its native strings match real records.
- Field assertion states are `observed`, `not_returned`, `unavailable` and `removed`. Zero is a value, not a missing state. Current views can also report conflicts or aggregate unknowns.
- A derivation identifies one interpretation of one observation by one mapper and policy. Exactly one derivation for each observation can be active. Old derivations stay addressable.
- Dataset identity is `(workspace_id, dataset_id)`. It binds an immutable byte digest, a manifest and an import run. A member uses a composite foreign key to pin the local observation and a derivation of that observation.
- The original source observation UUIDs and run UUIDs are lineage metadata. They are not foreign keys into the local database. The system does not infer dataset membership from rows that have the same account or run date.
- `captured_at` is the source capture. `source_as_of` is a source time that the source reports separately, when it is known. `ingested_at` and `imported_at` are local record times. Metrics and publication assertions keep their own time semantics.
- The policy stays on the source observation. The system evaluates the policy at read time. A frozen member can stay addressable when its source content becomes unavailable.

## Implemented shared knowledge model

```mermaid
erDiagram
    knowledge_brands ||--o{ knowledge_products : markets
    knowledge_catalogs ||--o{ knowledge_runs : configures
    evidence_sets ||--o{ knowledge_runs : supports
    knowledge_runs ||--o{ knowledge_assertions : produces
    knowledge_query_results ||--o{ knowledge_query_members : preserves
    knowledge_query_results ||--o{ knowledge_graph_searches : projects
    knowledge_graph_searches ||--o{ knowledge_graph_pages : issues
    knowledge_graph_searches ||--o{ knowledge_graph_seed_pages : continues
    knowledge_query_results ||--o| knowledge_graph_seed_pages : pins
    knowledge_graph_pages ||--o| knowledge_graph_seed_pages : sources
    knowledge_publications ||--o{ knowledge_query_members : supplies
    source_observations ||--o{ knowledge_query_members : governs
    derivations ||--o{ knowledge_query_members : freezes
    knowledge_publications ||--|{ knowledge_publication_support : pins
    source_observations ||--o{ knowledge_publication_support : governs
    derivations ||--o{ knowledge_publication_support : freezes
    knowledge_publications ||--o{ knowledge_publication_interpretations : includes
    knowledge_assertions ||--o{ knowledge_publication_interpretations : interprets
    canonical_entities ||--o{ knowledge_assertions : interpreted_by
    field_assertions ||--o{ knowledge_assertions : supports
    source_observations ||--o{ knowledge_assertions : governs

    knowledge_query_pages {
        uuid id PK
        text workspace_id
        text context_digest
        text actor_id
        text actor_kind
        text purpose
        boolean include_synthetic
        text method_version
        jsonb state
    }
    knowledge_query_results {
        uuid id PK
        text workspace_id
        text request_id
        text request_digest
        text method_version
        jsonb query_scope
        text purpose
        boolean synthetic
        text producer_id
        text producer_kind
        jsonb coverage
        jsonb unknowns
        timestamptz queried_at
    }
    knowledge_graph_searches {
        uuid id PK
        text workspace_id
        text request_id
        text request_digest
        uuid query_result_id FK
        text method_version
        jsonb scope
        text producer_id
        text producer_kind
        timestamptz created_at
    }
    knowledge_graph_pages {
        uuid id PK
        text workspace_id
        uuid search_id FK
        text kind
        text actor_id
        text actor_kind
        boolean include_synthetic
        text root_id
        text branch_id
        text traversal_digest
        text support_digest
        int seed_pages
        int seed_ordinal
        text policy_frontier
        bigint generation
        text method_version
        jsonb state
        timestamptz created_at
        timestamptz expires_at
    }
    knowledge_graph_seed_pages {
        uuid search_id PK, FK
        int ordinal PK
        uuid query_result_id FK
        uuid source_cursor_id FK
        timestamptz created_at
    }
    knowledge_query_members {
        uuid result_id PK, FK
        int position PK
        uuid publication_id FK
        uuid observation_id FK
        uuid derivation_id FK
        uuid_array assertion_ids
        uuid_array metric_ids
        uuid_array interpretation_ids
        jsonb versions
    }
    knowledge_publications {
        uuid id PK
        text workspace_id
        text request_id
        text request_digest
        text method_version
        text producer_id
        text producer_kind
        boolean synthetic
        jsonb coverage
        timestamptz published_at
        bigint frontier_position UK
    }
    knowledge_publication_support {
        uuid publication_id PK, FK
        int position PK
        uuid observation_id FK
        uuid derivation_id FK
        uuid_array assertion_ids
        uuid_array metric_ids
        text content_version
    }
    knowledge_publication_interpretations {
        uuid publication_id PK, FK
        int position PK
        uuid interpretation_id FK
    }
    knowledge_brands {
        text workspace_id PK
        text brand_id PK
        text preferred_name
        text recorded_by
    }
    knowledge_products {
        text workspace_id PK, FK
        text product_id PK
        text brand_id FK
        text preferred_name
        text recorded_by
    }
    knowledge_catalogs {
        text workspace_id PK
        text catalog_id PK
        text digest
        jsonb document
        text recorded_by
        timestamptz recorded_at
    }
    knowledge_runs {
        uuid id PK
        text workspace_id FK
        text dataset_id FK "nullable for exact ingested support"
        jsonb support "nullable for frozen datasets"
        text catalog_id FK
        text method_version
        text request_id
        text recorded_by
        timestamptz recorded_at
        jsonb coverage
    }
    knowledge_assertions {
        uuid id PK
        uuid run_id FK
        uuid subject_id FK
        uuid source_assertion_id FK
        uuid observation_id FK
        text predicate
        jsonb value
        text basis
        int span_start
        int span_end
        text excerpt
        text review_status
        text support_state
        timestamptz recorded_at
    }
```

The membership of a publication pins exact observation, derivation, assertion and metric IDs. It also pins the IDs of interpretations that already exist. This membership is independent of frozen datasets. Automated tasks pin the catalog, digest, method and request selection, together with the exact prepared support of the attempt. The later fenced interpretation commit adds these items to the coverage JSON that already exists:

- Their interpretation run and claim IDs.
- The outcome.
- The actual producer of the commit.

Successful interpretation work and its task linkage use the same fenced transaction. Later, the publication and the receipt commit together. Before the publication transaction commits, the public interface of ingestion validates the assertion and metric arrays against their nominated derivation.

Publications keep their ordered membership, producer, method and original coverage. Current reads apply the source policy and do not copy source text. The workspace and request identity binds the payload and the producer. The workspace that owns the ingestion run sets the scope of fresh support and imported support. Upgrades keep the imported workspace context.

Query results keep the actual bounded selection, not only the query text. Their member rows keep exact source IDs and interpretation IDs. They also keep source-free metadata about method, publication and freshness. The publication owner reads the values again under the current policy. The public owner validates all membership against immutable publications. The source and derivation locks stay held until the result commits.

The workspace and request identity binds the scope, purpose, synthetic mode, method and producer. New publications and withdrawal cannot rewrite prior membership or original coverage. Current availability, supersession and age are separate read attributes. Query storage holds no raw source fact and no copy of an interpretation value.

Catalog documents pin aliases and product specificity that a human configures. A catalog is the configuration that lists brand, product and topic references with their aliases. A brand is the commercial name under which a company markets products. A product is an item or a product family of a brand. Business reference IDs, for example brand and product IDs, stay the same across catalog revisions.

A run has exactly one input variant: a frozen `dataset_id` or a source-free `support` array. The array contains ordered references to observations, derivations, assertions and metrics. The identity of a frozen run includes the workspace, dataset, catalog, method version and preparation request ID. A partial unique index applies the workspace, catalog, method and request identity only to runs with `support` input. The coverage of these runs contains the stable input digest and the synthetic mode. The system uses them to find conflicts from changed input.

An explicit new request creates a fresh run, also when the semantic configuration does not change. Retries keep the original run. Each interpretation points to its exact source caption assertion and its observation. A caption is the text that the author publishes with a social media post.

The source policy controls the permitted use and the retained copies of each interpretation. Withdrawal purges values and excerpts but keeps the support metadata. A separate lifecycle for semantic review and correction is future work.

## Implemented campaign model

```mermaid
erDiagram
    campaigns ||--|{ campaign_briefs : described_by
    campaigns ||--o{ comparison_drafts : evaluates
    campaign_briefs ||--o{ comparison_drafts : frames
    campaigns ||--o{ campaign_ranking_assessments : assesses
    campaign_briefs ||--o{ campaign_ranking_assessments : pins
    comparison_drafts ||--o| campaign_ranking_assessments : supplies
    shortlist_revisions o|--o| campaign_ranking_assessments : saves
    campaigns ||--o{ campaign_criteria_interpretations : interprets
    campaign_briefs ||--o{ campaign_criteria_interpretations : pins
    campaign_criteria_interpretations o|--o{ comparison_drafts : selected_as
    knowledge_runs o|--o{ comparison_drafts : supports
    knowledge_query_results o|--o{ comparison_drafts : pins_current_support
    comparison_drafts ||--o{ comparison_candidates : contains
    canonical_entities o|--o{ comparison_candidates : identifies
    comparison_candidates ||--o{ comparison_support : cites
    source_observations ||--o{ comparison_support : governs
    field_assertions o|--o{ comparison_support : supports
    knowledge_assertions o|--o{ comparison_support : interprets
    campaigns ||--o{ shortlist_revisions : records
    campaign_briefs ||--o{ shortlist_revisions : frames
    comparison_drafts ||--o{ shortlist_revisions : informs
    shortlist_revisions o|--o{ shortlist_revisions : curation_source
    shortlist_revisions ||--o{ shortlist_selections : selects
    comparison_candidates ||--o{ shortlist_selections : chosen_as

    campaigns {
        uuid id PK
        text workspace_id
        text owner_id
        text request_id
        text request_digest
        int brief_version
        int shortlist_version
        timestamptz created_at
    }
    campaign_briefs {
        uuid id PK
        uuid campaign_id FK
        int version
        jsonb document
        jsonb executable_profile
        text request_id
        text request_digest
        text recorded_by
        timestamptz recorded_at
    }
    campaign_criteria_interpretations {
        uuid id PK
        uuid campaign_id FK
        uuid brief_id FK
        text request_id
        text request_digest
        text requested_by
        text status
        text reason
        jsonb configuration
        uuid operation_id
        jsonb usage
        jsonb executable_profile
        timestamptz recorded_at
        timestamptz finished_at
    }
    campaign_ranking_assessments {
        uuid id PK
        uuid campaign_id FK
        uuid brief_id FK
        uuid comparison_id FK
        uuid shortlist_id FK
        text request_id
        text request_digest
        text producer_id
        uuid_array candidate_ids
        int expected_brief_version
        int expected_shortlist_version
        boolean include_synthetic
        text status
        text reason
        jsonb configuration
        uuid operation_id
        jsonb usage
        timestamptz recorded_at
        timestamptz finished_at
    }
    comparison_drafts {
        uuid id PK
        uuid knowledge_query_result_id FK
        uuid criteria_interpretation_id FK
        uuid campaign_id FK
        uuid brief_id FK
        uuid knowledge_run_id FK
        text dataset_id
        text dataset_digest
        text method_version
        text request_id
        text request_digest
        jsonb coverage
        text prepared_by
        text actor_kind
        timestamptz prepared_at
    }
    comparison_candidates {
        uuid id PK
        uuid comparison_id FK
        int position
        jsonb account_key
        uuid account_id FK
        text origin
        jsonb body
        jsonb ranking_input
        jsonb ranking_judgment
    }
    comparison_support {
        bigint id PK
        uuid candidate_id FK
        uuid observation_id FK
        uuid source_assertion_id FK
        uuid interpretation_id FK
    }
    shortlist_revisions {
        uuid id PK
        uuid source_shortlist_id FK
        uuid campaign_id FK
        uuid brief_id FK
        uuid comparison_id FK
        int version
        text status
        text request_id
        text request_digest
        text recorded_by
        text actor_kind
        text method_version
        text ordering
        jsonb selection_summary
        jsonb coverage_assessment
        timestamptz recorded_at
    }
    shortlist_selections {
        uuid id PK
        uuid revision_id FK
        uuid candidate_id FK
        int position
        text reason
        text reason_basis
        uuid_array support_ids
        jsonb acknowledged_unknowns
        boolean reason_withdrawn
    }
```

Campaign heads serialize the saves of briefs and shortlists. A campaign brief is the input record that a marketer writes to start campaign planning. It gives these items:

- The brand and product scope.
- The objective (the business goal of the campaign).
- The target market (the geographic market that the campaign is for).
- The platforms.
- At least one rule to select creators.

A shortlist (creator shortlist) is a saved, campaign-specific list of recommended or selected platform accounts, with reasons and evidence. Inclusion in a shortlist does not mean that the creator agreed to take part or has a contract. See the [glossary](../GLOSSARY.md) for the full definitions.

Uniqueness on revision and request separates a new automated recommendation or a new human decision from retries. `generated` revisions record these items:

- The actual automation kind and producer.
- The shortlist method.
- The comparison order.
- A source-free summary of candidates, selections, exclusions and deferrals.

Selection positions are unique in each revision. They pin one of these orders: the deterministic comparison order, the validated order of a model assessment, or an explicit human curation order. Curation is a human edit of the selected accounts and their order. The optional `source_shortlist_id` links a new curated revision to its exact current predecessor from the same campaign and comparison. The owner validates this link under the lock of the campaign head.

Curation records the human method, the human order and zero-based positions. It does not change the predecessor, and it does not invent a human confirmation. Historical source links stay null. Human draft and confirmed records that already exist keep their attribution, and their method, order, summary and positions stay null. The migration does not infer a historical order or review.

Each new brief atomically saves two items: the human document, with optional original prose, and its exact structured executable profile. The profile has stable criterion IDs, unknown policies and the installed versions for criteria, ranking and coverage. The profile has a one-to-one relation with its brief revision and contains its exact ID and version. Older rows keep a null profile. The system does not reconstruct their history. The current ranking of the profile is explicitly unranked, and its coverage is descriptive.

Comparisons pin the exact brief, profile and knowledge IDs, the dataset digest and the actual member IDs. Candidate keys keep the platform, namespace and native string identity. If a requested account is absent, it has no canonical account UUID. Explicit support rows bind copied bodies and automated or human reasons to their dependencies on source policy. A purge removes the copy that comes from the source. It does not remove the selected membership or the actor history.

`campaign_ranking_assessments` is a durable claim for one model call. The claim is for an exact comparison, brief, producer and request, with the expected heads and the assessed candidate IDs. Its optional shortlist link identifies a validated automatic save. Claims that failed or were interrupted have no saved fallback. The configuration pins the actual model, method, schema and ranking profile. Logical references to cost operations keep the cost ownership without cross-owner SQL.

The candidate columns `ranking_input` and `ranking_judgment` keep only the necessary governed input components and the validated structured judgments. They use the same cleanup as `comparison_support`. No transaction stays open during provider I/O. The final publication checks the pinned support and both heads again. The accounting of the reported consumption stays, also for results that are not usable. See [the ranking contract](campaigns.md#bounded-supported-llm-ranking).

`source_observation_dependencies` contains parent lifecycle metadata for temporary imported copies. Ingestion owns this table. `(owner_id, origin_id)` is unique. The parent capture deadline can only become earlier, and `purged` is permanent. The source policy expires at the earlier of two times: this deadline or the expiry of the parent policy.

Parent writes use a public ingestion port to update the linked observation and the canonical field and metric bodies atomically. Independent support reads in the scope of a workspace reconcile an expiry time that is in the past. The table contains no SQL dependency on the parent and no copied source wording.

## Recent X evidence tables

`monitoring_promotions` pins the exact ordered selection, the outcomes and the human attribution for each workspace and request. A monitoring promotion is a human selection of retained monitoring observations for the shared knowledge. Its `items` JSON stores only selected IDs, bounded state codes and links to sources, runs and publications. `monitoring_promoted_captures` owns one exact receipt for source and publication for each original recent capture.

Later requests use the same receipt again, and the receipt cannot grant current usability. All new effects and result receipts commit atomically. The [M2](local-review.md#alert-investigation-and-promotion-m2) reads IR3 and IR4 use these rows; a selection whose items all fail is a row with the outcome `unavailable`. See [the promotion contract](monitoring.md#selected-recent-evidence-promotion).

```mermaid
erDiagram
    monitoring_topics ||--|{ monitoring_topic_revisions : configures
    monitoring_topics ||--o{ monitoring_windows : collects
    monitoring_topic_revisions ||--o{ monitoring_windows : pins
    monitoring_windows ||--o{ monitoring_window_members : retains
    monitoring_windows ||--o{ monitoring_promotions : selects
    recent_x_observations ||--o| monitoring_promoted_captures : promotes
    ingestion_runs ||--o{ monitoring_promoted_captures : imported_as
    source_observations ||--o| monitoring_promoted_captures : source_copy
    knowledge_publications ||--o{ monitoring_promoted_captures : publishes
    monitoring_promotions {
        uuid id PK
        text workspace_id
        text request_id UK
        text request_digest
        uuid window_id FK
        text recorded_by
        timestamptz recorded_at
        text outcome
        jsonb items
    }
    monitoring_promoted_captures {
        text workspace_id PK
        uuid monitoring_observation_id PK,FK
        uuid run_id FK
        uuid observation_id FK
        uuid publication_id FK
    }
    recent_x_observations ||--o{ monitoring_window_members : appears_in
    monitoring_source_policies ||--o{ recent_x_observations : governs
    monitoring_windows ||--o{ monitoring_volume_assessments : detection
    monitoring_windows |o--o{ monitoring_volume_assessments : baseline
    monitoring_volume_assessments ||--|{ monitoring_detection_requests : reopens
    monitoring_volume_assessments ||--o| monitoring_alerts : alerts
    monitoring_windows ||--o{ monitoring_engagement_assessments : engagement_detection
    monitoring_windows |o--o{ monitoring_engagement_assessments : engagement_baseline
    monitoring_engagement_assessments ||--|{ monitoring_engagement_requests : reopens
    monitoring_engagement_assessments ||--o| monitoring_engagement_alerts : alerts
    monitoring_windows ||--o{ monitoring_semantic_assessments : semantic_input
    cost_operations |o--o| monitoring_semantic_assessments : meters
    monitoring_semantic_assessments ||--|{ monitoring_semantic_requests : reopens
    monitoring_semantic_assessments ||--o| monitoring_semantic_alerts : alerts
    monitoring_windows ||--o{ monitoring_semantic_shift_assessments : shift_detection
    monitoring_windows |o--o{ monitoring_semantic_shift_assessments : shift_baseline
    cost_operations |o--o| monitoring_semantic_shift_assessments : meters
    monitoring_semantic_shift_assessments ||--|{ monitoring_semantic_shift_requests : reopens
    monitoring_semantic_shift_assessments ||--o| monitoring_semantic_shift_alerts : alerts
    knowledge_query_results ||--o{ monitoring_alert_investigations : context
    monitoring_alerts |o..o{ monitoring_alert_investigations : logical_quantitative_alert
    monitoring_semantic_alerts |o..o{ monitoring_alert_investigations : logical_semantic_alert
    monitoring_semantic_shift_alerts |o..o{ monitoring_alert_investigations : logical_semantic_shift_alert
    monitoring_alert_investigations {
        uuid id PK
        text workspace_id
        text request_id UK
        text request_digest
        text alert_kind
        uuid alert_id
        uuid query_result_id FK
        jsonb recent_dependencies
        text method_version
        boolean include_synthetic
        boolean explanation_withheld
        text recorded_by
        text actor_kind
        timestamptz recorded_at
    }
    monitoring_semantic_assessments {
        uuid id PK
        text workspace_id
        uuid window_id FK
        text assessment_digest
        jsonb method
        jsonb configuration
        uuid_array input_observation_ids
        text input_digest
        text status
        text outcome
        text reason
        jsonb limitations
        jsonb judgments
        boolean support_purged
        uuid operation_id FK
        jsonb usage
        text recorded_by
        text actor_kind
        timestamptz recorded_at
        timestamptz finished_at
    }
    monitoring_semantic_requests {
        text workspace_id PK
        text request_id PK
        text request_digest
        uuid assessment_id FK
    }
    monitoring_semantic_alerts {
        uuid id PK
        uuid assessment_id FK
        uuid notification_id
        timestamptz created_at
    }
    monitoring_semantic_shift_assessments {
        uuid id PK
        text workspace_id
        uuid detection_window_id FK
        uuid baseline_window_id FK
        text assessment_digest
        jsonb method
        jsonb configuration
        uuid_array detection_input_ids
        uuid_array baseline_input_ids
        text input_digest
        text status
        text outcome
        text reason
        jsonb limitations
        jsonb validation
        jsonb judgments
        boolean support_purged
        uuid operation_id FK
        jsonb usage
        text recorded_by
        text actor_kind
        timestamptz recorded_at
        timestamptz finished_at
    }
    monitoring_semantic_shift_requests {
        text workspace_id PK
        text request_id PK
        text request_digest
        uuid assessment_id FK
    }
    monitoring_semantic_shift_alerts {
        uuid id PK
        uuid assessment_id FK,UK
        uuid notification_id UK
        timestamptz created_at
    }
    monitoring_source_policies {
        text workspace_id PK
        text context_id PK
        int version
        jsonb document
        text recorded_by
        timestamptz recorded_at
    }
    monitoring_topics {
        uuid id PK
        text workspace_id
        text topic_key
        int version
    }
    monitoring_topic_revisions {
        uuid id PK
        uuid topic_id FK
        int version
        jsonb document
        text request_id
        text request_digest
        text recorded_by
        timestamptz recorded_at
    }
    monitoring_windows {
        uuid id PK
        uuid topic_id FK
        uuid revision_id FK
        timestamptz window_start
        timestamptz window_end
        jsonb coverage
        jsonb acquisition
        text collected_by
        timestamptz imported_at
    }
    recent_x_observations {
        uuid id PK
        text workspace_id FK
        text capture_id
        text native_id
        text source_reference
        text capture_key
        text capture_digest
        jsonb acquisition
        jsonb missing_fields
        text policy_context_id FK
        timestamptz captured_at
        timestamptz published_at
        timestamptz metric_measured_at
        timestamptz imported_at
        timestamptz retain_until
        jsonb body
        text purged_reason
    }
    monitoring_window_members {
        uuid window_id PK,FK
        uuid observation_id PK,FK
    }
    monitoring_volume_assessments {
        uuid id PK
        text workspace_id
        uuid detection_window_id FK
        uuid baseline_window_id FK
        text pair_digest
        jsonb method
        text outcome
        jsonb limitations
        text recorded_by
        text actor_kind
        timestamptz recorded_at
    }
    monitoring_detection_requests {
        text workspace_id PK
        text request_id PK
        text request_digest
        uuid assessment_id FK
    }
    monitoring_alerts {
        uuid id PK
        uuid assessment_id FK
        uuid notification_id
        timestamptz created_at
    }
    monitoring_engagement_assessments {
        uuid id PK
        text workspace_id
        uuid detection_window_id FK
        uuid baseline_window_id FK
        text pair_digest
        jsonb method
        text input_digest
        text outcome
        jsonb limitations
        text recorded_by
        text actor_kind
        timestamptz recorded_at
    }
    monitoring_engagement_requests {
        text workspace_id PK
        text request_id PK
        text request_digest
        uuid assessment_id FK
    }
    monitoring_engagement_alerts {
        uuid id PK
        uuid assessment_id FK,UK
        uuid notification_id UK
        timestamptz created_at
    }
    monitoring_x_withdrawals {
        text workspace_id PK
        text native_id PK
        text withdrawn_by
        timestamptz withdrawn_at
    }
```

The [recent schema](../src/smi_monitoring/recent/schema.sql) is independent of canonical entities, knowledge runs, knowledge publications, campaigns and scheduled keywords. Uniqueness on topic and end keeps one logical poll when the configuration changes. The original configuration, coverage and acquisition stay pinned. Uniqueness on workspace and source capture uses the native identity and the original source time, not a fixture label. Thus, a later import cannot restore a purged copy or refresh its first import.

The current policy is a mutable versioned overlay. The original acquisition records its policy version. Native withdrawal tombstones control future captures, and they do not need a foreign key from an observation. The system purges copies of body text and metrics permanently. The permitted identities, original times, coverage and audit history stay. See [the contract](monitoring.md#bounded-offline-recent-x-evidence) for policy reconciliation and for the finite limits on topics, revisions, files, windows, observations, retention and timelines.

The [quantitative alert schema](../src/smi_monitoring/alerts/schema.sql) pins exact references to the original detection window and baseline window. It also pins the source-free method, configuration, outcome and limitations. Uniqueness on workspace and pair digest prevents duplicate assessments and alerts for the same windows and configuration. Separately, workspace and request receipts reject a reuse with a changed actor or input. A supported threshold crossing inserts the one-to-one alert and a unique local notification identity. These inserts use the same transaction as the assessment and the request.

This schema stores no copied caption, metric or numerical comparison. Current claims reopen the original windows through a public read of the recent owner. This read uses the transaction of the caller and occurs under the policy lock of the owner. Thus, a source denial, expiry or withdrawal hides the whole comparison but keeps the history.

The alert owner does not read task tables or recent tables privately. The inbox N1 shows the alerts through public composition. See [the quantitative contract](monitoring.md#configured-quantitative-volume-assessments) for the finite caps on history and requests.

S23 note: the [engagement schema](../src/smi_monitoring/engagement/schema.sql) adds three tables and changes no installed table. `monitoring_engagement_assessments` pins the detection window, the nullable baseline window, the pair digest, the method document (the version and the eleven fields of the definition), the input digest, the outcome (`significant_change`, `no_change` or `not_assessable`), the limitations and the attribution. Uniqueness on workspace and pair digest gives one assessment for one pair and method document. `monitoring_engagement_requests` keeps one receipt for each workspace and request ID. `monitoring_engagement_alerts` has one alert and one unique notification ID for each `significant_change` assessment, in the same transaction. The tables store no metric value, text, author or native ID: a read calculates the median likes again from the current windows. See [the engagement contract](monitoring.md#matched-age-native-engagement).

S24 note: the [semantic shift schema](../src/smi_monitoring/semantic/shift/schema.sql) adds three tables. `monitoring_semantic_shift_assessments` pins the detection window, the nullable baseline window, the assessment digest, the method document (the versions, the prompt digest and the four fields of the definition), the model configuration, the detection and baseline input IDs in the order of the observation UUID text, the input digest, the status, the outcome (`possible_semantic_shift`, `no_shift_signal`, `snapshot_only` or `not_assessable`), the reason, the limitations, the validation checks, the judgments, `support_purged`, the cost operation and usage, and the attribution. Uniqueness on workspace and assessment digest gives one assessment for one pair, method and model configuration. A stored judgment has exactly `observation_id`, `code`, `language`, `start` and `end`. `monitoring_semantic_shift_requests` keeps one receipt for each workspace and request ID. `monitoring_semantic_shift_alerts` has one alert and one unique notification ID for each `possible_semantic_shift` assessment, in the finalization transaction. The tables store no source text, quote, native ID, count, share or change value: a read computes the summaries and the comparison again from the stored judgments and the pinned definition. A readable loss of one input stores an empty judgment list and sets `support_purged`. S24 also changes one installed constraint: the CHECK of `monitoring_alert_investigations.alert_kind` accepts `quantitative`, `semantic` and `semantic_shift`. The migration replaces the CHECK only when it does not hold `semantic_shift`, and it changes no row. See [the semantic shift contract](monitoring.md#provisional-semantic-shift-with-a-baseline).

The [semantic schema](../src/smi_monitoring/semantic/schema.sql) pins these items:

- One exact window.
- The full prepared input IDs and the digest.
- The configured bounded method, schema and model for quality controversy. A quality controversy is a public dispute in posts about the quality of a product.
- The operator attribution.
- The no-reissue claim status.
- The shared usage and cost operation.

Uniqueness on the window, method and model configuration owns the first assessment. Exact request receipts also protect against reuse with a different actor or input. Successful provisional positions contain only source-free IDs, fixed labels and quote offsets. A supported configured signal inserts its one-to-one semantic alert and a unique local notification identity. Both inserts use the same finalization transaction.

All actual inputs, also unresolved text, control dispatch, finalization and reopen through the public lock port of the recent policy. If the system observes a loss, it clears every dependent judgment permanently. It keeps the historical outcome, the lineage and the identity of the unavailable alert. Excerpts always come from the current permitted values of the original source. The schema stores no copied factual narrative.

Claims that are interrupted or uncertain cannot dispatch again automatically. Final metered usage can stay without a usable finding. See [the semantic contract](monitoring.md#bounded-provisional-quality-controversy-assessments).

The [alert-context schema](../src/smi_monitoring/context/schema.sql) keeps these items:

- A logical typed alert reference. The alert owners are mutually exclusive and stay separate.
- A foreign key to its exact KB query result.
- The IDs of the original recent window and capture dependencies.
- The method, actor and time.
- A permanent flag that shows that the explanation is withheld.

Uniqueness on workspace and request binds the alert, actor, method and synthetic scope. Query writes and context writes use the same source-owner locks and one transaction. The original source facts and KB facts stay with their owners.

The schema stores no copied source prose and no selected numeric explanation. New publications need a new investigation. A dependency loss withholds the explanation but does not replace the original membership. The [M2](local-review.md#alert-investigation-and-promotion-m2) reads IR1 and IR2 use these rows; a damaged stored value gives the unreadable state and sets no withheld flag. S22 adds no table and no column. See [the context contract](monitoring.md#existing-kb-alert-investigations).

## Periodic recent X collection tables

The [polling schema](../src/smi_monitoring/polling/schema.sql) owns source-free recurring authority and one-use attempts. It reads no recent SQL or cost SQL privately. Public transaction ports of the recent owner pin the source configuration and permissions, and they commit the window on the actual ownership session. Public accounting owns monetary admission and settlement. The operation reference is an equivalent acquisition identity, independent of KB tasks.

```mermaid
erDiagram
    monitoring_topic_revisions ||--o{ monitoring_poll_activations : authorizes
    monitoring_poll_activations ||--o{ monitoring_poll_occurrences : initiates
    monitoring_topic_revisions ||--o{ monitoring_poll_occurrences : pins
    monitoring_windows |o--o{ monitoring_poll_occurrences : records
    monitoring_source_cooldowns {
        text route PK
        timestamptz next_allowed_at
    }
    monitoring_poll_activations {
        uuid id PK
        text workspace_id
        text topic_key
        uuid topic_revision_id FK
        integer topic_version
        jsonb configuration
        text request_id UK
        text request_digest
        timestamptz next_window_end
        text activated_by
        timestamptz activated_at
        boolean enabled
        timestamptz checked_at
        timestamptz disabled_at
    }
    monitoring_poll_occurrences {
        uuid id PK
        uuid activation_id FK
        text workspace_id
        text topic_key
        timestamptz window_end
        uuid topic_revision_id FK
        text state
        jsonb acquisition
        text reason
        uuid operation_id
        uuid window_id FK
        text initiated_by
        text actor_kind
        text dispatched_by
        timestamptz recorded_at
    }
```

`monitoring_poll_activations` pins the exact topic revision, route, version, query mode and bounds. The workspace and request pair is unique. A partial unique index permits one enabled activation for each workspace and topic. Only the next interval, the fair-visit time, the enabled state and the stop time `disabled_at` change. The stop writes `disabled_at` one time. It is null for an enabled activation and for a stop before S21. A successor activation keeps the prior authority.

`monitoring_poll_occurrences` has a workspace, topic and end identity that is unique across activations. Each row keeps the original revision and initiator, a source-free bounded acquisition receipt, the dispatch state and reason, the cost reference and the original window. Exact lookup uses all of the retained history, not only the newest 100 that the presentation shows. The system keeps at most 100 activations and 1000 attempts for each topic.

`monitoring_source_cooldowns` is a single lower bound for the next admission, with the route as the key. In the installed PostgreSQL schema, all workspaces share it. Admission moves it forward atomically, and source quota responses can only make it longer. This coordination does not include other installations or use by external apps. These tables store no raw response, caption, pagination token or credential.

The recent observation key also pins the actual identity of the live response and the native ID. The original capture time and measurement time stay unknown. Local retrieval time never replaces source time. Offline source-time identities that already exist do not change. See [the collection contract](monitoring.md#gated-periodic-live-recent-x).

## Continuous runtime tables

The [runtime schema](../src/smi_runtime/schema.sql) stores source-free process records only. Owners keep their work tables and their lock tables. The runtime never writes task, schedule, polling, alert or evidence rows directly.

```mermaid
erDiagram
    runtime_instances ||--o{ runtime_component_states : reports
    runtime_instances ||--o{ runtime_maintenance_runs : records
    runtime_instances {
        uuid id PK
        text workspace_id
        text automation_id
        text configuration_digest
        text_array components
        integer interval_seconds
        integer backend_pid
        timestamptz started_at
        timestamptz heartbeat_at
        timestamptz last_tick_at
        timestamptz last_successful_tick_at
        timestamptz next_due_at
        timestamptz stopped_at
    }
    runtime_component_states {
        uuid instance_id PK, FK
        text component PK
        boolean enabled
        text state
        text reason
        timestamptz last_attempt_at
        timestamptz last_success_at
        timestamptz next_due_at
    }
    runtime_maintenance_runs {
        uuid id PK
        text workspace_id
        uuid instance_id FK
        timestamptz started_at
        timestamptz finished_at
        boolean succeeded
        integer expired
        integer removed_orphan_files
        integer purged_interpretations
        integer datasets_reconciled
        boolean remaining
        text dataset_cursor
    }
```

`runtime_instances` has one row for each started process. The row keeps the configured automation, the configuration digest, the enabled components, the interval, the PostgreSQL backend that holds the instance session lock, the heartbeat, the last tick and the last tick with zero failed items. A clean stop sets `stopped_at`. A process death leaves `stopped_at` empty and releases the session lock, so health reports the instance as `stale`.

`runtime_component_states` has one row for each component name of each instance: `schedule`, `tasks`, `polling`, `volume`, `engagement`, `notifications` and `maintenance`. The state and the reason come from the closed runtime registry. A disabled component has the state `disabled`.

`runtime_maintenance_runs` records each maintenance run with its counts of changed items, `remaining` and the dataset cursor of the knowledge stage. The newest successful run sets the next maintenance time. None of these tables has a JSON column, a source value, a payload path, a DSN or a credential.

## Inbox attention and email delivery tables

The [notification schema](../src/smi_notifications/schema.sql) has seven tables (S29). The owner is `smi_notifications`. An event row names the event of another owner by its kind and ID and has no foreign key to that owner.

```mermaid
erDiagram
    notification_events ||--|| notification_attention : "has a read state"
    notification_events ||--o{ notification_deliveries : "gets emails"
    notification_deliveries o|--o{ notification_deliveries : "is sent again as"
    notification_deliveries ||--o{ notification_attempts : "is tried by"
    notification_preferences {
        text workspace_id PK
        integer version PK
        text state
        jsonb document
        text configuration_digest
        timestamptz frontier_at
        text recorded_by
        timestamptz recorded_at
    }
    notification_sources {
        text workspace_id PK
        text owner_kind PK
        text sweep_before
        timestamptz sweep_started_at
        timestamptz sweep_completed_at
        text reason
    }
    notification_events {
        uuid id PK
        text workspace_id
        text owner_kind
        uuid owner_event_id
        timestamptz event_created_at
        text outcome
        uuid subject_id
        text email_disposition
        timestamptz registered_at
    }
    notification_attention {
        uuid event_id PK,FK
        text state
        text changed_by
        timestamptz changed_at
    }
    notification_deliveries {
        uuid id PK
        uuid event_id FK
        text channel
        text delivery_key UK
        text message_id UK
        text kind
        uuid original_id FK
        integer number
        integer preference_version
        text template_version
        text body_digest
        text state
        text reason
        integer attempt_count
        timestamptz next_attempt_at
        text requested_by
        timestamptz created_at
        timestamptz finished_at
    }
    notification_attempts {
        uuid delivery_id PK,FK
        integer number PK
        text state
        text code
        jsonb receipt
        timestamptz prepared_at
        timestamptz dispatched_at
        timestamptz finished_at
    }
    notification_requests {
        text workspace_id PK
        text request_id PK
        text command
        text request_digest
        jsonb receipt
        text actor_id
        timestamptz recorded_at
    }
```

- An event is unique by workspace, owner kind and owner event ID, and also by workspace and owner event ID. A second registration changes nothing.
- A partial unique index permits one delivery of the kind `original` for each event and channel. A reissue names its original and has the next number.
- `delivery_key` and `message_id` are unique. A delivery pins the preference version, the template version and the digest of its message.
- A preference version is a new row. The newest version of a workspace is the current one. `frontier_at` is the activation frontier.
- Only `notification_preferences.document` holds the two email addresses. No table of this owner holds a credential, a source text, a query, a task purpose, a server reply text or a rendered message.
- The retention removes attempt rows and send-again request rows after `retention_days`. The event, attention, delivery and preference rows stay, so an old event gets no second planned email.

## Monitoring and planning tables

```mermaid
erDiagram
    monitoring_investigations ||--|{ investigation_scopes : scopes
    monitoring_investigations ||--o{ insight_revisions : answers
    investigation_scopes ||--o{ insight_revisions : asks
    knowledge_runs ||--o{ insight_revisions : informs
    insight_revisions ||--o{ insight_findings : contains
    insight_findings ||--|{ insight_support : cites
    source_observations ||--o{ insight_support : governs
    field_assertions ||--o{ insight_support : supports
    knowledge_assertions o|--o{ insight_support : interprets
    campaigns ||--o{ measurement_plan_revisions : plans
    campaign_briefs ||--o{ measurement_plan_revisions : describes
    shortlist_revisions ||--o{ measurement_plan_revisions : anchors
    campaigns ||--o{ decision_note_revisions : learns
    shortlist_revisions ||--o{ decision_note_revisions : receives
    decision_note_revisions ||--o{ decision_note_support : depends_on
    source_observations ||--o{ decision_note_support : governs
    field_assertions o|--o{ decision_note_support : supports
    knowledge_assertions o|--o{ decision_note_support : interprets

    monitoring_investigations {
        uuid id PK
        text workspace_id
        text owner_id
        int scope_version
        int insight_version
        text request_id
        text request_digest
        timestamptz created_at
    }
    investigation_scopes {
        uuid id PK
        uuid investigation_id FK
        int version
        jsonb document
        text request_id
        text request_digest
        text recorded_by
        timestamptz recorded_at
    }
    insight_revisions {
        uuid id PK
        uuid investigation_id FK
        uuid scope_id FK
        uuid knowledge_run_id FK
        int version
        text dataset_id
        text dataset_digest
        text method_version
        jsonb coverage
        jsonb limitations
        text request_id
        text request_digest
        text prepared_by
        text actor_kind
        timestamptz prepared_at
    }
    insight_findings {
        uuid id PK
        uuid insight_id FK
        int position
        jsonb body
    }
    insight_support {
        bigint id PK
        uuid finding_id FK
        uuid observation_id FK
        uuid source_assertion_id FK
        uuid interpretation_id FK
    }
    measurement_plan_revisions {
        uuid id PK
        uuid campaign_id FK
        uuid brief_id FK
        uuid shortlist_id FK
        int version
        jsonb document
        text status
        text request_id
        text request_digest
        text recorded_by
        timestamptz recorded_at
    }
    decision_note_revisions {
        uuid id PK
        uuid campaign_id FK
        uuid shortlist_id FK
        int version
        text text
        text basis
        uuid_array support_ids
        text request_id
        text request_digest
        text recorded_by
        timestamptz recorded_at
    }
    decision_note_support {
        bigint id PK
        uuid note_id FK
        uuid observation_id FK
        uuid source_assertion_id FK
        uuid interpretation_id FK
    }
```

Monitoring has no foreign key to campaigns. Its scope heads and insight heads keep an independent history of questions and answers. An insight (market insight) is a versioned finding that answers a monitoring investigation. Finding bodies contain text and counts from the sample. The system can purge them and keep the support and attribution metadata.

Plans pin a brief and the relevant shortlist, and they stay proposed. A plan is a measurement plan: a proposal for how to measure the result of a campaign. Notes pin historical shortlists, and they conservatively inherit the dependencies of the selected sources. A note is a decision note: human feedback or learning about a campaign. The system derives the version heads of plans and notes under campaign locks.

## Product domain model

This conceptual model shows the accepted domain. These parts are implemented:

- Evidence.
- Brand and Product references.
- Human campaign decisions, plans and notes.
- Snapshot monitoring.
- Bounded offline recent-X evidence.
- Configured quantitative alerts and provisional quality-controversy alerts, with local notifications.

Bounded alert context from the existing KB is also implemented. A provisional semantic shift method with a comparable baseline is implemented (S24). Creator associations, richer explanation, and actual outcomes and attribution are accepted future design. An outcome is a measured business result of a campaign, for example sales. Attribution is the method that connects such a result to a campaign or a creator.

Operational ranking, automatic shortlist persistence, bounded spending controls and recorded live schedule authority are installed, as their current contracts describe. The physical diagrams describe implemented tables. These include the task execution ownership and the independent synthetic accounting below.

```mermaid
erDiagram
    Brand ||--o{ Product : markets
    PlatformAccount ||--o{ Content : authors_under
    Creator ||--o{ AccountAssociation : associated_through
    PlatformAccount ||--o{ AccountAssociation : associated_through
    Campaign ||--|{ BriefRevision : described_by
    BriefRevision ||--o{ ComparisonDraft : evaluated_by
    EvidenceSet ||--o{ ComparisonDraft : supports
    ComparisonDraft ||--o{ CandidateJudgment : contains
    PlatformAccount ||--o{ CandidateJudgment : evaluated_by
    Campaign ||--o{ ShortlistRevision : records
    ComparisonDraft ||--o{ ShortlistRevision : informs
    ShortlistRevision ||--o{ SelectedAccount : selects
    PlatformAccount ||--o{ SelectedAccount : selected_as
    Campaign ||--o{ MeasurementPlanRevision : plans
    ShortlistRevision ||--o{ DecisionNote : receives
    MonitoringInvestigation ||--o{ InsightRevision : answered_by
    EvidenceSet ||--o{ InsightRevision : supports
```

Semantic assertions connect interpretations of a Brand, Product or topic to exact references to source assertions and spans. They include the basis, method and review context. Shared knowledge owns these relationships. Campaign decisions own the revisions of briefs, comparisons and shortlists. A platform account is an identity on one social platform, for example a TikTok account. The same platform account can be in many campaign-specific comparisons, and this does not make it globally “discovered” or “selected.”

An optional Creator association has its own evidence, role and applicable interval. An identity correction does not rewrite historical selected account IDs. Monitoring can produce an insight without a campaign, and a campaign can start without an insight.

## Implemented offline task model

```mermaid
erDiagram
    keyword_schedules ||--|{ keyword_schedule_configurations : versions
    keyword_schedules ||--o{ keyword_schedule_occurrences : records
    keyword_schedule_configurations ||--o{ keyword_schedule_occurrences : authorizes
    acquisition_tasks o|--o| keyword_schedule_occurrences : acknowledges
    keyword_schedules ||--o{ scheduled_post_days : accounts_for
    keyword_schedule_configurations ||--o{ scheduled_post_days : sets_cap
    scheduled_post_days ||--o{ scheduled_post_admissions : consumes
    keyword_schedule_occurrences ||--o{ scheduled_post_admissions : admits
    source_observations ||--o| scheduled_post_admissions : maps_atomically
    scheduled_post_days {
        text workspace_id PK, FK
        date accounting_day PK
        text accounting_timezone
        timestamptz day_start
        timestamptz day_end
        int allowance_version FK
        int allowance_limit
    }
    scheduled_post_admissions {
        uuid observation_id PK, FK
        uuid occurrence_id FK
        text workspace_id FK
        date accounting_day FK
        text platform
        text namespace
        text native_id
        boolean synthetic
        text disposition
    }
    keyword_schedules {
        text workspace_id PK
        text accounting_timezone
        int current_version
        timestamptz last_tick_at
    }
    keyword_schedule_configurations {
        text workspace_id PK, FK
        int version PK
        jsonb document
        jsonb route_authority
        text digest
        text operator_id
        timestamptz recorded_at
        text request_id
        text request_digest
    }
    keyword_schedule_occurrences {
        uuid id PK
        text workspace_id FK
        int configuration_version FK
        text keyword_key
        date accounting_day
        jsonb context
        text initiator_id
        text initiator_kind
        text status
        text reason
        uuid task_id FK
        timestamptz recorded_at
    }
    shortlist_revisions ||--o| campaign_discovery_requests : assesses_enrichment
    acquisition_tasks o|--o| campaign_discovery_requests : enriches
    campaigns ||--o{ acquisition_tasks : authorizes
    campaign_briefs ||--o{ acquisition_tasks : pins
    enrichment_proposals ||--o| enrichment_approvals : receives
    enrichment_approvals o|--o| acquisition_tasks : authorizes_assistant
    task_completion_events ||--o{ campaign_regeneration_requests : offers_action
    shortlist_revisions ||--o{ campaign_regeneration_requests : preserves_source
    acquisition_tasks ||--o| task_completion_events : completes
    acquisition_tasks ||--o{ acquisition_attempts : executes
    acquisition_tasks ||--o{ task_progress_events : reports
    acquisition_attempts o|--o{ task_progress_events : attempts
    acquisition_tasks ||--o| discovery_history : explains_avoidance
    acquisition_tasks ||--o{ acquisition_plans : plans
    acquisition_plans ||--|{ acquisition_plan_steps : orders
    acquisition_plan_steps ||--|{ acquisition_plan_decisions : decides
    discovery_history o|--o{ discovery_history : cites_prior_retrieval
    knowledge_publications o|--o{ discovery_history : identifies_usable_basis
    discovery_history {
        uuid task_id PK,FK
        bigint sequence UK
        text workspace_id
        text query_key
        jsonb query_scope
        jsonb retrieval_context
        jsonb policy
        text decision
        text reason
        text freshness
        uuid prior_task_id FK
        uuid prior_publication_id FK
        timestamptz decided_at
        jsonb support
        uuid publication_id FK
        jsonb usable_publication_ids
        boolean processing_complete
        text outcome
        jsonb failure
        timestamptz completed_at
    }
    ingestion_runs ||--o| acquisition_attempts : records
    acquisition_tasks ||--o{ acquisition_task_publications : receipts
    knowledge_publications ||--o{ acquisition_task_publications : makes_usable
    campaign_discovery_requests {
        uuid shortlist_id PK, FK
        text workspace_id
        text initiator_id
        text initiator_kind
        text status
        text reason
        uuid task_id FK
        timestamptz recorded_at
    }
    enrichment_proposals {
        uuid id PK
        text workspace_id
        text request_id
        text scope_digest
        jsonb scope
        text scope_version
        jsonb limits
        text manifest_path
        text manifest_hash
        text proposer_id
        text proposer_kind
        timestamptz created_at
    }
    enrichment_approvals {
        uuid id PK
        uuid proposal_id FK
        text workspace_id
        text request_id
        text scope_digest
        text approver_id
        text approver_kind
        timestamptz approved_at
    }
    acquisition_tasks {
        uuid id PK
        text workspace_id
        text request_id
        text request_digest
        text origin
        uuid campaign_id FK
        uuid brief_id FK
        uuid approval_id FK
        uuid schedule_occurrence_id
        text initiator_id
        text initiator_kind
        text scope_version
        jsonb scope
        jsonb limits
        int attempt_limit
        text manifest_path
        text manifest_hash
        text status
        text outcome
        jsonb progress
        uuid execution_id
        int execution_backend_pid
        jsonb execution_actor
        jsonb coverage
        jsonb supplementation
        text failure_phase
        text failure_code
        timestamptz submitted_at
        timestamptz finished_at
    }
    acquisition_plans {
        uuid id PK
        text workspace_id
        uuid task_id FK
        int revision
        text method_version
        text scope_digest
        jsonb capability
        jsonb selection_policy
        jsonb value_policy
        text recorded_by
        text actor_kind
        timestamptz created_at
    }
    acquisition_plan_steps {
        uuid plan_id PK, FK
        int number PK
        text kind
        text route
        text purpose
        text field
        jsonb target
        text state
        text reason
        text stop_class
        text source_outcome
        jsonb field_support
        text field_state
        jsonb estimate
        jsonb bounds
        jsonb avoidance
        jsonb support
        text operation_id
        timestamptz updated_at
    }
    acquisition_plan_decisions {
        uuid plan_id PK, FK
        int step_number PK, FK
        text state PK
        text reason
        text stop_class
        text source_outcome
        jsonb estimate
        jsonb avoidance
        jsonb bounds
        jsonb support
        text operation_id
        timestamptz recorded_at
    }
    acquisition_attempts {
        uuid id PK
        uuid task_id FK
        int number
        uuid run_id FK
        text producer_id
        text producer_kind
        jsonb phases
        jsonb resumed_by
        int recovery_count
        jsonb publication_support
        timestamptz started_at
        timestamptz finished_at
    }
    campaign_regeneration_requests {
        text workspace_id PK
        text request_id PK
        uuid event_id FK
        uuid source_shortlist_id FK
        text request_digest
        jsonb body
        text initiator_id
        text producer_id
        boolean ranked
        text recommendation_request_id UK
        jsonb outcome
        timestamptz recorded_at
    }
    task_completion_events {
        uuid id PK
        uuid task_id FK, UK
        timestamptz created_at
    }
    acquisition_task_publications {
        uuid task_id PK, FK
        uuid publication_id PK, FK
    }
    task_progress_events {
        uuid task_id PK, FK
        int sequence PK
        text effect UK
        text phase
        text status
        text outcome
        uuid attempt_id FK
        int attempt_number
        uuid execution_id
        text code
        uuid publication_id
        timestamptz recorded_at
    }
```

Before task admission returns, it persists these items:

- The exact schedule occurrence, the campaign and brief basis, or the proposal and approval basis.
- The configuration.
- The resource limits.

Proposal IDs identify immutable supplied revisions. Each revision pins the purpose, the refresh, fill or expansion intent, the subject, search and input scope, the route and configuration, and the limits. Approval records the configured human, the exact digest and the request identity. One proposal permits at most one approval, and one approval permits at most one task.

The origin-basis constraint requires one of these bases:

- For campaign tasks: a campaign and a brief.
- For assistant tasks: an approval, with no campaign and no brief.
- For scheduled tasks: a schedule occurrence, with no campaign, no brief and no approval.

The migration keeps the original rows that have only a campaign. The workspace and request identity binds the full scope and the initiator. Only these items are installed: schedule, campaign and assistant origins that the server establishes, and the synthetic routes for supplied references and query discovery.

Discovery (keyword discovery) is a search for source records with an explicit query, subject scope and time window. Discovery uses the JSONB ownership that already exists. In a proposal or task, `scope.discovery` pins the query, the subject IDs and a half-open publication-time window. `scope.execution_digest` binds the complete selection, route, limits and path. `source_observations.coverage.discovery` keeps the permitted source-owned lineage of query, route, method and selection, and bounded corpus counts. Task coverage keeps sanitized counts and unknown market coverage.

The query route uses the JSONB ownership of scope and coverage that already exists. Registered schedules add their separate configuration and occurrence tables above. Legacy scopes and hashes do not change. Actor roles come from trusted server configuration, separate from submitted identity metadata.

Attempts keep the exact run IDs, the initial automation producers, the recovery actors, the committed phases and the exact prepared selection of source support. Task and publication links are receipts that the task owns. They commit atomically with the actual publication, before the terminal acknowledgment. Task data copies no source wording. Publication reads under the current policy stay responsible for values.

Publication support has a source-owned `content_version` fingerprint. This fingerprint compares the capture, mapping and selection identity across new run UUIDs, and it does not copy payloads. Denied or superseded support does not suppress a publication that is newly usable. See [the task contract](tasks.md) for the installed lifecycle and recovery limits. Task `progress` records the durable frontier of phases and observations.

A publication can commit before the task acknowledgment. In that case, the publication owner reopens it by request identity. It does this only after it validates the task receipt, the exact prepared support and the source-owned lineage of attempt and run.

For an ingestion run, `waiting` stores only a bounded pair of reason and resumability. The opaque operation handle stays in its checkpoint. Waits with no observation and their request usage commit together. These columns upgrade rows that already exist, and they do not change the IDs or the authority basis of those rows.

Task `execution_id`, `execution_backend_pid` and `execution_actor` identify the latest claim. This metadata grants no ownership by itself. The task-specific session lock of the exact backend determines the running state. Owner transactions validate the execution ID and the nonterminal task under the row lock of the task. They use that same connection for all dependent owner mutations. Disconnected sessions become recoverable, and this does not create another attempt.

`recovery_count` keeps the total number of handoffs. `resumed_by` keeps the most recent 20 actors, and `phases` keeps the most recent 100 entries. Migration truncates legacy arrays. It keeps the original producer, the IDs, the exact support and the total known recovery count. See [ADR 0005](adr/0005-task-session-effect-ownership.md).

A terminal outcome, the attempt completion and one `task_completion_events` row commit on the same fenced task connection. A task and publication receipt, if one exists, already committed atomically with its publication on that session. The receipt survives a lost terminal acknowledgment. The event has one unique task reference and keeps only a source-free identity and time. Migration and workspace reconciliation backfill legacy terminal tasks idempotently.

`task_progress_events` (S13) holds the source-free progress events of a task. The primary key is (`task_id`, `sequence`), and `sequence` is above 0. UNIQUE (`task_id`, `effect`) makes a replay of the same commit write no row. `attempt_id` refers to `acquisition_attempts`. `publication_id` has no foreign key: the receipt in `acquisition_task_publications` owns that link. The admission transaction writes `accepted`, and the worker writes each other event in the owner transaction of its effect. The same transaction deletes the events of the task that are older than the newest 1,000. The migration writes one `snapshot` event (`sequence` 1, `recorded_at` null) for each task that has no event, and no other historical phase. The table holds no source text, path, provider handle or error text. See [progress events](tasks.md#progress-events).

Inbox messages read the immutable outcome and coverage from the task. They read the current display and support state from the publication owner. They keep historical counts and withhold publication links that are unavailable. See [the completion contract](tasks.md#durable-completion-inbox).

## Implemented offline accounting model

```mermaid
erDiagram
    cost_scopes ||--o{ cost_operations : classifies
    cost_operations ||--o{ cost_entries : records
    cost_scopes ||--o| cost_ceilings : controls
    cost_scopes ||--o{ cost_route_controls : binds
    cost_operations ||--o| cost_admissions : dispatches
    cost_operations ||--o{ cost_reconciliations : reconciles
    cost_entries ||--o| cost_reconciliations : final_measurement
    cost_operations ||--o{ cost_meter_recoveries : recovers
    cost_scopes ||--o{ cost_scope_requests : selects
    cost_scope_requests {
        text workspace_id PK
        text request_id PK
        text scope_id
        text definition
        text definition_digest
        text request_digest
        text outcome
        text operator_id
        timestamptz recorded_at
    }
    cost_reconciliations {
        text workspace_id PK, FK
        text reconciliation_id PK
        uuid operation_id FK
        text measurement_id UK, FK
        jsonb body
        timestamptz recorded_at
    }
    cost_meter_recoveries {
        text workspace_id PK, FK
        text recovery_id PK
        uuid operation_id FK
        jsonb body
        timestamptz recorded_at
    }
    cost_ceilings {
        text workspace_id PK, FK
        text scope_id PK, FK
        numeric amount
        boolean paused
        text operator_id
        timestamptz updated_at
    }
    cost_route_controls {
        text workspace_id PK, FK
        text adapter_id PK
        text scope_id FK
        numeric max_units
        text operator_id
        timestamptz created_at
    }
    cost_admissions {
        text workspace_id PK, FK
        uuid operation_id PK, FK
        numeric max_units
        numeric reserved_amount
        text state
        text reason
        jsonb dispatched_by
        timestamptz updated_at
    }
    cost_scopes {
        text workspace_id PK
        text scope_id PK
        jsonb configuration
        text operator_id
        timestamptz created_at
    }
    cost_operations {
        uuid id PK
        text workspace_id FK
        text scope_id FK
        text request_id
        text actor_id
        text actor_kind
        text method
        uuid task_id
        uuid attempt_id
        timestamptz created_at
    }
    cost_entries {
        text workspace_id PK, FK
        text measurement_id PK
        uuid operation_id FK
        text kind
        jsonb body
        timestamptz recorded_at
    }
```

`cost_scopes.configuration` explicitly persists these immutable items:

- The provider and service.
- The classification as metered or forecast-only.
- The currency.
- The UTC period.
- The unit, the rate version and the rate, where applicable.
- The explicit provider-reported measurement basis, for provider scopes that opt in.

Default synthetic documents keep their historical shape. The table keeps the human who configured the scope and the time. Scope identity is local to the workspace. A changed configuration causes a conflict.

`cost_operations` pins one workspace and request identity to that scope and to the actual actor and method. It also pins both exact task and attempt IDs, or neither of them. Task references are logical. The injected resolver of the public task owner validates them, not a cross-owner foreign key or direct SQL. This keeps the module dependencies acyclic. It also gives equivalent model attribution without a task.

`cost_entries` has a measurement identity that is unique in the workspace and a composite foreign key on operation and workspace. `kind` separates usage, forecast, declared outstanding commitment, unknown and meter failure. The body stores canonical exact decimal strings, the actual recorder, the provenance and the measurement time. Usage adds the unit, rate and version, the derived amount, and the synthetic or provider-reported basis. Provider usage keeps source-free counts of tokens, cache and reasoning. Final operator reports stay distinct from verified invoices, and forecasts need assumptions.

Repeated identities reconcile one time. A reuse with changes causes a conflict and does not overwrite history. Totals stay separate for each operation, currency and period, and missing categories stay unknown. Declared commitments stay outstanding until an explicit final reconciliation names them. Independent usage does not retire them.

`cost_ceilings` holds the current trusted amount and pause control for that exact immutable scope of currency and period. `cost_route_controls` permanently binds one route to one scope and to its declared bound for one attempt. The route is either of the two installed synthetic offline routes or the single live keyword route. Live source scopes need an explicit provider basis, and they keep admissions that have no final usage.

`cost_scope_requests` (S26) has one row for each request ID of the S1 scope selection (SC1). The row keeps the definition name, the definition digest, the request digest, the outcome (`configured` or `unchanged`), the operator and the time. `configure_scope_request` writes it in the same transaction as the scope. The same request ID with another request digest is a conflict, and the row is never changed after its outcome. The table has no foreign key to `cost_scopes` (the scope ID is logical) and no row limit: one trusted local operator writes rows of less than 1 KB. The readers check each column, so the table has no CHECK constraint.

`cost_admissions` has one row for each operation. The row has a bounded reservation, a dispatched, settled or refused state, a reason and the actual dispatcher. The scope row serializes ledger writes, decisions and settlement across connections. No transaction stays open during external I/O.

Automatic adapter settlement appends usage and replaces only its own dispatched reservation. Final reconciliation can also resolve declarations and uncertainty that it names explicitly. Uncertainty after a session loss keeps the liabilities and pauses replay.

`cost_reconciliations` binds an event identity that is unique in the workspace to one final usage entry. Its immutable body also binds exact named targets: admissions, declarations and uncertainty. The row keeps the operator, the final outcome, the report evidence and provenance, and the reconciliation time. The final measurement is unique in each workspace across reconciliation events. The system validates explicit targets under the scope lock. If an equal measurement already exists, it keeps its original recorder.

Reconciliation changes the active totals. It does not update or delete the entry audit. `cost_meter_recoveries` keeps these items:

- A health-check identity that is unique in the workspace.
- The exact IDs of failures that are already reconciled.
- The operator.
- The evidence and provenance.
- The recovery time.

No amount and no dispatch permission come from it. A meter failure without recovery still blocks the scope after final usage.

Both new tables use composite references on workspace and operation. Accounting keeps no dependency on tasks. See [the accounting contract](costs.md#final-synthetic-reconciliation-and-meter-recovery).

## Operational relationships and persistence invariants

This conceptual view gives a summary of the [operational requirements](functional-requirements.md). Its names are domain roles, not more SQL tables. Other parts of this document show the physical records for these items:

- Tasks and publications.
- Automatic deterministic and model shortlists.
- Coverage and schedules.
- Monitoring and alerts.
- Selected promotion.
- Configured spending controls.

Broader semantic research, verified commercial billing and actual measurement are future capabilities in the [roadmap](roadmap.md).

```mermaid
erDiagram
    KeywordSubscription o|--o{ AcquisitionTask : schedules
    CoverageAssessment o|--o{ AcquisitionTask : requests
    AcquisitionTask ||--o{ AcquisitionAttempt : executes
    AcquisitionAttempt ||--o{ SourceObservation : captures
    AcquisitionTask ||--o{ KnowledgePublication : produces
    KnowledgePublication ||--o{ PublishedSupport : exposes
    SourceObservation ||--o{ PublishedSupport : supports
    BriefRevision ||--o{ RankedRecommendation : requests
    PublishedSupport }o--o{ RankedRecommendation : supports
    RankedRecommendation ||--o{ ShortlistRevision : saved_as
    RankedRecommendation ||--o| CoverageAssessment : assesses
    ShortlistRevision ||--o{ OptionalHumanReview : receives
    AcquisitionTask ||--o{ CompletionNotification : reports
    MonitoringTopic ||--o{ DetectionWindow : configures
    DetectionWindow ||--o{ MonitoringObservation : observes
    DetectionWindow ||--o{ AnomalyAlert : detects
    MonitoringObservation }o--o{ AnomalyAlert : supports
    MonitoringObservation o|--o{ SourceObservation : selectively_promoted_to
    KnowledgePublication }o--o{ AnomalyAlert : supplies_existing_context
    AnomalyAlert ||--o{ AlertNotification : reports
    AcquisitionAttempt ||--o{ SpendMeasurement : incurs
    SpendScope ||--o{ SpendMeasurement : accounts_for
    SpendScope ||--o{ SpendCeiling : constrains
    SpendScope ||--o{ SpendForecast : forecasts
```

The task origin shows the difference between scheduled discovery, automatic campaign coverage and approved assistant enrichment. Assistant tasks need their exact approval, which is bound to the scope. The optional approval relationship does not let a task of a different origin pretend to be an approved assistant task. Attempts and publications keep retries, actual membership, failures and the difference between retrieved knowledge and usable knowledge.

The system can save a ranked recommendation automatically as a shortlist revision. The revision has its producer and method, order, rationale, support and gaps. Optional human review is separate from persistence. The system does not invent a human record for an automatic save. A stable account identity and an ingested, permitted observation that supports it admit an incomplete profile to ranking. An account profile is the public data of a social media account.

The installed deterministic `recommend` operation and the bounded supported `recommend_ranked` operation save ordered `generated` revisions automatically. Richer semantic assessment and the usefulness of the ranking for humans are not validated and are future work. See the [automatic persistence contract](campaigns.md#automatic-deterministic-shortlist-persistence).

Monitoring observations and alert support have their own bounded lifecycle and source policy. Selected promotion does not need every X post to become a full KB entity. Detection windows keep the context of baseline, method, time and coverage. An alert investigation can read publications that already exist, and it does not start external acquisition.

Spend measurements keep actual derived charges separate from forecasts. They include the currency, the unit and rate versions, the accounting periods, the attribution to task and attempt, and the meter provenance. Configured metered scopes have ceilings and coordinated in-flight commitments and reconciliation. Portions that the system cannot meter keep forecasts. These future commercial relationships do not extend the installed bounded synthetic enforcement to unbounded or delayed provider charges. They also do not prescribe particular ceiling amounts.

Campaign criteria attempts pin the exact immutable input of the brief. They keep the sanitized outcome, configuration and usage, and only a validated generated profile. `operation_id` is a logical reference to the accounting owner, without a cross-owner SQL foreign key. Comparison drafts can pin one interpretation that succeeded.

A null value keeps the original path of the human structured profile. Campaign SQL and cost SQL stay with their owners. See [the interpretation contract](campaigns.md#bounded-natural-language-interpretation).

Provider cost provenance uses the same physical accounting tables. Explicit final reconciliation on a provider basis and meter recovery keep the named targets, the immutable original rates, the overage visibility and the one-use dispatch. They do not relabel synthetic evidence. Accounting reports its generic declared premise for a bounded provider contract. The interpretation configuration owns the exact verified provenance of snapshot, input and output.

Current-KB comparison drafts pin `knowledge_query_result_id`. Their legacy `knowledge_run_id`, `dataset_id` and `dataset_digest` are null. A database check requires exactly one of these source modes. Frozen drafts keep their original run and dataset fields and a null query link.

Draft coverage includes the immutable actual execution profile. `comparison_support.source_assertion_id` and `decision_note_support.source_assertion_id` are nullable for account support that has only metrics. The observation and the linked query manifest keep the exact metric and derivation identities.

`shortlist_revisions.coverage_assessment` pins the sufficiency policy, the clock, the exact input references of comparison and candidates, and the historical scalar results. The governed comparison stays the owner of the inputs. The current support health withholds coverage inputs and results. `campaign_discovery_requests` owns one unique immutable disposition for each shortlist. Its optional unique task commits atomically with the submitted admission. A refusal because of source or configuration creates no task, and it never removes the saved recommendation.

The task scope JSON pins these items:

- The human brief.
- The shortlist, the coverage clock and profile.
- The catalog digest.
- The explicit derivation, query, subject and window.
- The executable configuration.

See [automatic coverage](campaigns.md#automatic-coverage-and-discovery).


Regeneration is an explicit marketer request to assess the current knowledge again and to save a successor shortlist revision. `campaign_regeneration_requests` keeps these items for one explicit human action:

- The exact source-free body and digest.
- The actual initiator and automation producer.
- The exact references to the completion and the original shortlist.
- The saved method choice.
- A unique nested recommendation identity that the server owns.

The claim commits before the assessment. No lock or transaction stays open during model I/O. The nullable `outcome` holds only the status, IDs, reason and cost link. It never holds candidate bodies or source bodies. Completed retries reopen the same result before the checks of the current context. Unfinished receipts reopen the campaign-owned assessment and save that already exist.

The outcome ID links the saved successor. The successor keeps the campaign-owned immutable support, order and producer, and the head fencing. Notifications contain only identity, task and time. See [regeneration](campaigns.md#explicit-regeneration-after-discovery).


The schedule owner keeps one fixed accounting timezone for each workspace. It also keeps the immutable configuration JSON, the digests and the operator times. Each occurrence has a composite foreign key to the configuration. It also has a unique key on workspace, local date and keyword, independent of configuration edits. Its exact UTC day bounds, cadence, publication window and allowance version stay in `context`. Its optional task FK binds the submitted task atomically.

Tasks keep the unique logical `schedule_occurrence_id` and the immutable `scope.schedule`. Public admission validates it through the schedule owner, not through SQL on a foreign table. Origin constraints keep schedule authority separate from the exact campaign basis and the human approval basis. Refused dispositions persist without a task. `pending` is local to the transaction.

The `scheduled_post_days` row belongs to the schedule owner. It is the key for the shared consumption of a workspace and day, and for the effective configuration cap. `scheduled_post_admissions` records one disposition for each observation. A partial unique index prevents a second successful new admission with the same day, platform, namespace, native and synthetic identity. The canonical owner supplies locked identity knowledge through its public admission callback. Only schedule SQL is in this schema.

Admission and canonical effects use the same fenced worker transaction. Skipped observations keep no canonical derivation. Cap edits keep the used history and the historical day bounds. Known refresh and dedup dispositions do not debit the usage of new posts. The system bootstraps legacy day metadata from the latest configuration before its recorded day end. It does not invent a debit for the time before enforcement.

The optional immutable `route_authority` pins the exact live route, version, manifest, limits and policy of an explicit activation. A null value keeps offline authority, independent of the process configuration. The configuration digest and the occurrence context keep that binding. The schema adds no new schedule identity or allowance identity. See [the schedule contract](tasks.md#registered-offline-keyword-schedule).

`smi_tasks.discovery` owns `discovery_history`. The table has one decision for each task. Its monotonic sequence gives the order of prior retrievals, independent of capture dates and clock dates. These are immutable decision inputs:

- The exact query and window.
- The input, provider and format.
- The manifest, route and bounds.
- The mapper and canonical-processing context.

The JSON support stores only exact source IDs. Source captures, namespace and native identities and metric definitions stay with ingestion, and the system reads them under the current policy.

Links to prior and usable publications explain usable evidence. They are separate from the optional actual publication receipt of this task. `processing_complete` requires these conditions:

- Complete eligible support for every retrieved observation.
- Successful completion with no failure.
- No remainder.

Daily exclusions and partial work cannot certify a whole query. Decisions commit before I/O, and completion is part of the task and event transaction. Freshness that is based on capture never uses `completed_at` or publication or import times. Old task scopes and results do not change. See [the avoidance contract](tasks.md#capture-based-discovery-avoidance).


### Live keyword persistence extensions

The physical ERD above does not change: this extension adds no new table or column. `acquisition_tasks.scope` can pin the live keyword adapter, provider and schema, the exact approved query and independent bounds. `discovery_history.retrieval_context` keeps the live mapper key at the time of the decision and an explicit unknown response hash, not a fictitious identity of an offline corpus. The derivation has the key of the mapper that made the values. `ingestion_runs.checkpoint` owns the opaque snapshot ID, the phase, the monotonic step and the UTC not-before time. Source-free wait metadata shows resumability and the totals of bytes and requests. It never shows credentials or opaque handles.

The existing `bytes_used` now includes the bytes of HTTP responses with no observation, atomically with those checkpoints. If the original source capture and measurement dates are absent, they stay null. Separate source coverage records the retrieval time, the returned and eligible counts, and the names of unavailable fields.

`cost_route_controls` identifies the configured live source scope and the declared bound for each attempt: one unit, or 10 units for `brightdata-tiktok-detail` (S28). After source responses, `cost_admissions.state='dispatched'` stays an outstanding conservative liability. Final usage is absent until an explicit final reconciliation on a provider basis.

`source_observations.coverage` can contain a terminal failed or canceled provider-status observation with zero returned records. It cannot create canonical facts or a knowledge publication. Exact references to support, receipts and history that the task owns keep their physical relationships. See [the live task interface](tasks.md#gated-live-on-demand-keyword-tasks).

### Source capability and selection persistence

The physical ERD above does not change: S11 adds no new table or column. It adds JSON keys only:

- `acquisition_tasks.scope.capability` holds `registry_version`, `route` and `entry_digest` for each new discovery task. `acquisition_tasks.scope.selection_policy` holds the seven policy keys when the operator configured a policy. The execution digest covers both keys. A supplied-reference (`fixture-json`) row is read as `not_applicable`. A discovery row without `capability` is read as `legacy_unrecorded`.
- `keyword_schedule_configurations.route_authority` holds the same two keys for a live schedule activated after this change.
- S16 adds `keyword_schedule_configurations.request_id` and `request_digest`. Both are null for a version saved before S16 and for a version that the trusted Python `configure` saves. `request_id` holds the D1 request identity (`d1:configure:<id>` or `d1:activation:<id>`), and `request_digest` the digest of the received body. The partial unique index `keyword_schedule_configuration_request` on `(workspace_id, request_id)` (where `request_id` is not null) makes one request identity name one version: an exact replay returns the saved version, and another body is `schedule_request_conflict`.
- `discovery_history.retrieval_context` holds `selection_policy` and `capability`. A row without them counts as no policy and the version-1 baseline pin.
- `ingestion_runs.checkpoint.selection` holds `policy_digest`, `ranked` (source positions) and `omitted` (pairs of source position and omission reason). It holds no source text or metric value.
- `source_observations.coverage.discovery` of a ranked observation holds `priority`, `selection_policy`, `selection_rank` and `rank_inputs`.

The `acquisition_tasks.scope`, `ingestion_runs.checkpoint` and rank-inputs reads decode these stored values tolerantly: an oversized number or a too-deep value gives `unreadable` or a null member, not an exception. The discovery history read (`DiscoveryHistory.read`) of `discovery_history.retrieval_context` and the older evidence read still use the default decoder. A stored number of more than 4,300 digits there makes `AcquisitionTasks.read` raise. This is the known issue S11-HG3, for a later ticket.

### Acquisition plan persistence

The [plan schema](../src/smi_tasks/plans/schema.sql) owns three tables (S27). `AcquisitionPlan` writes them only through the fenced transaction of the task.

- `acquisition_plans` holds one row for each keyword task for which a worker prepared a plan. These tasks have no row: a task that finished before S27, an old task whose attempt already had prepared publication support, and a task that ended before its plan, for example with `source_capability_changed` or `task_configuration_changed`. UNIQUE (`task_id`, `revision`) makes a repeat write nothing. S27 writes only revision 1. The row pins the scope digest, the capability, the selection policy and the value policy.
- `acquisition_plan_steps` holds the present state of step 1 (`broad`) and step 2 (`detail`). `target` holds the approved profile URL and native ID of the detail step. `field_support` holds the counts of the detail response for each requested name, the reasons of the unresolved rows and the names that the kind does not support (S28). It is null for each step from before S28, and the migration fills no old row.
- `acquisition_plan_decisions` holds one append-only row for each state that a step reached. The key (`plan_id`, `step_number`, `state`) makes the first writer win.

`support` holds lists of exact support IDs, at most 100 in each list. The tables hold no source wording, nickname value (the display name of an account), credential, provider snapshot handle or amount of money. The [task contract](tasks.md#acquisition-plans) gives the states and the reads.

`acquisition_tasks.supplementation` is a legacy column. Tasks from before S27 have their old nickname decision there. The code reads it and never writes it. A new task has NULL there.

`scope.profile_supplement` pins the exact approved reference and native ID. `scope.supplementation_policy` pins the trusted configuration of fields and values. It is part of the execution digest and of the recorded schedule route authority. A plan creates no extra task, attempt, ingestion run or publication receipt. The original ingestion frontier and the cumulative bounds cover both routes. Canonical observations and derivations stay separate, with their own namespaces and unknown capture dates.

Current task reads reopen the health of supplementary support through ingestion. They do not cache the permission. See [the contract](tasks.md#one-missing-profile-nickname).

## Bounded knowledge answers

The [assistant schema](../src/smi_assistant/schema.sql) owns one durable claim for each workspace and request. The question is human input. The output that depends on sources stores only exact UUID selections and fixed limitation codes. The query, knowledge and evidence owners keep the full actual source membership, versions, coverage and policy-aware values.

```mermaid
erDiagram
    knowledge_query_results ||--o{ knowledge_answers : pins_inputs
    cost_operations o|--o| knowledge_answers : meters
    knowledge_answers {
        uuid id PK
        text workspace_id
        text request_id UK
        text request_digest
        text question
        text requested_by
        uuid query_result_id FK
        boolean include_synthetic
        uuid_array input_support_ids
        boolean input_truncated
        uuid_array selected_support_ids
        text status
        text reason
        text limitation
        jsonb configuration
        uuid operation_id FK
        jsonb usage
        timestamptz recorded_at
        timestamptz finished_at
        timestamptz question_removed_at
    }
```

`input_support_ids` records every actual fact of the model input, also support that the model did not select. `query_result_id` keeps the full original query manifest. The immutable configuration pins the method, schema, model, measurement and bounds. Claims commit before I/O, and exact retries never dispatch again. Shared cost admission checks the exact current support under source locks until the dispatch commits. Then finalization checks it again.

If the current process or display permission is lost, or support is lost, the system withholds the entire derived selection. It does not rewrite the historical context of model, input and accounting. The system reads values again each time. Thus, the answer table has no cache of source text to purge. See [the answer interface](knowledge.md#bounded-free-form-knowledge-answers).

S15 adds the nullable column `knowledge_answers.question_removed_at` (`ADD COLUMN IF NOT EXISTS`). Only the answer of a conversation turn (a `request_id` that starts with `k1:turn:`) can get it. When a human deletes the conversation or the conversation expires, `KnowledgeAssistant.remove_question` sets `question` to the empty text and sets `question_removed_at`. In the same transaction, `KnowledgeQueries.remove_question_words` sets `query_scope.text` to `""` and `query_scope.logical_terms` to `[]` in the pinned `knowledge_query_results` row of that answer (a `request_id` that starts with `answer:`). It adds no key and changes no other key. The status, the support IDs, the usage, the cost operation and `scope_digest` do not change. The answer configuration of a turn with context also records `context_version`, `context_digest`, `context_items` and `context_bytes`. It records no context text.

## Saved conversations

The [conversation schema](../src/smi_assistant/conversations/schema.sql) (S15) owns the saved conversations of the knowledge assistant. A conversation is one thread of questions of one human in one workspace. A turn is one human question in that thread. The answer of a turn is the `knowledge_answers` row with `request_id = 'k1:turn:<turn_id>'`. No conversation table holds a source value, a finding, a model output or a copy of an answer field.

```mermaid
erDiagram
    assistant_conversations ||--o{ conversation_turns : holds
    assistant_conversations ||--o| conversation_drafts : keeps
    conversation_turns ||--o{ turn_context_members : examines
    conversation_turns o|--o| knowledge_answers : "request_id k1:turn"
    assistant_conversations {
        uuid id PK
        text workspace_id
        text actor_id
        text request_id UK
        text request_digest
        text title
        boolean include_synthetic
        text state
        integer head
        timestamptz created_at
        timestamptz last_activity_at
        timestamptz expires_at
        timestamptz removed_at
        text deletion_request_id UK
        text deletion_digest
    }
    conversation_turns {
        uuid id PK
        uuid conversation_id FK
        text workspace_id
        integer ordinal
        text request_id UK
        text request_digest
        text input
        uuid parent_turn_id
        integer context_max_turns
        integer context_max_bytes
        integer older_omitted_count
        text context_digest
        timestamptz accepted_at
        timestamptz preparation_started_at
        timestamptz cancelled_at
    }
    turn_context_members {
        uuid turn_id PK,FK
        integer position PK
        uuid member_turn_id
        integer member_ordinal
        text disposition
        text reason
        integer item_bytes
        uuid answer_id
    }
    conversation_drafts {
        uuid conversation_id PK,FK
        text workspace_id
        integer version
        text text
        timestamptz saved_at
        timestamptz expires_at
        timestamptz expired_at
        text request_id UK
        text request_digest
    }
```

A conversation has the `state` `active`, `deleted` or `expired`. Its `head` is the ordinal of the last turn (0 to 500; 0 when it has no turn). `UNIQUE (conversation_id, ordinal)` makes each ordinal occur one time. A member row records one prior turn that the context window examined: `disposition` is `included`, `omitted` (with `reason` `context_byte_limit`) or `cancelled`. A member row keeps no copy of the member input. A draft row has its own `version`, so a draft save never changes `head`. The readers check the integer ranges, not the constraints: a value outside its range reads as unreadable.

A deletion or an expiry removes the human text from every table in one transaction for each conversation. It deletes the turns, the member rows and the draft. It sets `title` to null, `state` to `deleted` or `expired`, and `removed_at`. It removes the question of each turn answer and the question words of its pinned query, as described above. The answers, the cost operations, the enrichment journeys and the tasks stay. An expired draft of a conversation that stays gets `text` null and `expired_at`. See [the conversation contract](knowledge.md#saved-conversations).


## Assistant enrichment linkage

The [task-side assistant schema](../src/smi_tasks/assistant/schema.sql) links the saved answer of a human to an exact proposal through public owners. The relationships of proposals, approvals, tasks, publications and completions do not change.

```mermaid
erDiagram
    knowledge_answers ||--o{ assistant_enrichment_requests : motivates
    enrichment_proposals o|--o| assistant_enrichment_requests : exact_saved_revision
    assistant_enrichment_requests {
        uuid id PK
        text workspace_id
        text request_id UK
        text request_digest
        uuid answer_id FK
        text requester_id
        boolean include_synthetic
        text gap
        jsonb proposal_body
        text proposal_request_id UK
        uuid proposal_id FK,UK
        timestamptz created_at
    }
```

One workspace and request pins these items in its digest:

- The original answer and requester.
- The fixed gap code.
- The exact body of intent, query, subject and window that a human supplied.
- The synthetic visibility.

The body contains a source-free template purpose, not copied evidence or the prose of a model answer. A fresh nested request commits before the proposal save. The nullable `proposal_id` permits recovery after either of the two save boundaries. The parent owner resolves that exact request, which is bound to the proposer, and it does not bind saved route files again.

Approval and submission keep their original request identities and task bounds. The schema adds no copy of completions and no cache of source values or permissions. The application composes exact task and event reads with answer and publication support under the current policy. See [the public contract](tasks.md#assistant-knowledge-gap-enrichment).

The implemented `knowledge_graph_searches` table stores only human filter input, the requester and an exact query-result ID. Node labels, relationship values and evidence are transient public-reader projections under the current policy. Multi-hop selection and filter controls of `read` stay in navigation URLs. `KnowledgeGraph.page` adds two tables. `knowledge_graph_pages` holds one source-free page manifest for each issued cursor: its bindings, policy frontier, 900-second expiry and a `state` with only entity IDs, relationship IDs, hop depths and counts. Expired rows stay. `knowledge_graph_seed_pages` pins seed ordinal n + 1 of a search one time, to one S07 continuation query result. The schema adds no second store for raw facts or edges. See [the graph contract](knowledge.md#governed-entity-graph) and [Branch and seed pages](knowledge.md#branch-and-seed-pages).

## Task pipeline projection

`TaskLineage` adds no table or physical relationship. The progress events of S13 are in `task_progress_events`, which the task owner writes; TR4 does not read them. It composes identities that already exist: `acquisition_tasks` → `acquisition_attempts` → `ingestion_runs` → `source_observations` → `derivations`. It also composes the exact prepared support and the `acquisition_task_publications` receipt → `knowledge_publications`/`knowledge_publication_support`.

`cost_operations` keeps its logical task and attempt references. At creation, the public resolver of the task owner validates them, not a cross-owner accounting import or an SQL foreign key. The system reopens the current permissions, the derivation health and the accounting state independently. It persists no copied source text and no synthetic successful pipeline row. See [the task lineage contract](tasks.md#read-only-task-pipeline-lineage) for the finite history limits and the independent semantics of the committed frontier.

## Operational quality review records

The [review schema](../src/smi_review/quality/schema.sql) adds two tables that review owns. Result IDs are logical references. Public owners in the scope of a workspace resolve them, without cross-owner SQL.

```mermaid
erDiagram
    operational_review_packets ||--o{ operational_review_records : receives
    operational_review_packets {
        uuid id PK
        text workspace_id
        text request_id UK
        text request_digest
        text result_kind
        uuid result_id
        boolean include_synthetic
        jsonb manifest
        text exported_by
        timestamptz exported_at
    }
    operational_review_records {
        uuid id PK
        uuid packet_id FK
        integer version UK
        text request_id UK
        text request_digest
        jsonb attribution
        jsonb body
        boolean purged
        timestamptz recorded_at
    }
```

The workspace and request digest of a packet pins the result kind and ID, the exporter and the explicit synthetic visibility. Its immutable manifest contains the source-free reviewed membership, the complete original input dependencies and the lineage of method, model and result. Exported text is a fresh public-reader projection, and this manifest never stores it. Record request identities and serial versions are local to the packet. The packet lock assigns up to 50 revisions. Thus, the latest review does not depend on the wall-clock order.

A workspace admits at most 5,000 packets, but exact retries stay recoverable at either of the two limits. The explicit reviewer, translator, method and time and the reviewed IDs stay in the attribution.

Annotation bodies contain translations, labels, ambiguity, material errors and corrections, and optional human measurements of usefulness and tasks. Reconciliation under the current policy hides bodies if any input is lost. If retention is lost, it permanently sets every retained packet annotation to null and leaves `purged` tombstones. These system times of export and record do not replace the actual times of human review and tasks. See [the review contract](evaluation.md#operational-result-review-packets).

## Locale preference

The [preference schema](../src/smi_review/preferences/schema.sql) adds one append-only table that review owns. It holds presentation state only, never evidence or authority.

```mermaid
erDiagram
    review_locale_preferences {
        text workspace_id PK
        text actor_id PK
        integer version PK
        text locale
        uuid request_id UK
        timestamptz recorded_at
    }
```

Each save appends the next version for one `(workspace_id, actor_id)`. `request_id` is unique for that actor, so an exact retry finds its original version. `locale` has no check constraint: a reader treats a value other than `en` or `ko` as unreadable and uses English.

## Reading the records

| Kind | Example | What it means |
| --- | --- | --- |
| Observed source information | A captured caption contains `ヒーロークッション`. The post showed 1,875 views (the number of times that the platform showed or played the post). | The source reported this information at a specific time. It does not independently verify the claims of the author. |
| Derived interpretation | A configured alias maps that caption span to the Hero Cushion product family (a group of product variants under one product name). | A named method interpreted source text. Its evidence, configuration and provisional status stay visible. |
| Human input or decision | A marketer selects the account for more investigation and acknowledges that the audience geography is unknown. The audience geography is the countries where the people who follow or view the account live. | An attributable human judgment. It does not become an observed fact or a measured outcome. |

Many of the tables exist to keep these kinds separate. A caption, an interpretation of that caption and a decision based on that interpretation need different owners and histories.

```mermaid
flowchart TD
    A[Captured source observations] --> B[Account and post identities, fields and metrics]
    B --> C[Evidence set: exact observations and normalization versions]
    C --> D[Rule-based caption interpretations]
    E[Human reference catalog] --> D
    D --> F[Independent investigation and snapshot findings]
    D --> G[Campaign account comparison]
    H[Human campaign brief] --> G
    G --> I[Generated recommendation or human shortlist revision]
    I --> J[Proposed measurement plan and human notes]
```

Investigations and campaigns are separate uses of shared evidence. An investigation does not automatically start a campaign, and a campaign does not need an earlier investigation.

### Follow one real sample post

The first record in [the frozen sample](../examples/curated/jp-kbeauty-tiktok-2026-10-05/observations.json) gives these values:

| Item | Captured sample value |
| --- | --- |
| TikTok handle | `guga9791` |
| Native account ID | `6819904612390634498` |
| Native post ID | `7549049550934166804` |
| Published | 2025-09-12 04:07:52 UTC |
| Captured | 2026-10-05 04:15:22 UTC |
| Caption fragments | `APRILSKINのヒーロークッション（21）`, `#pr` |
| Sampled metrics | 1,875 views, 27 likes, 1 comment, 0 shares |

These are historical sample values, not current TikTok counts. Views, likes, comments and shares are engagement metrics: counts of how users react to a post. Zero shares is an observed zero. If a fee (the payment that a creator asks for a post) is unknown, it stays unknown, not zero.

In the sample and the table dictionary below, `O1`, `D1`, `P1`, `A1` and similar labels are shortcuts for database UUIDs, not literal stored IDs.

1. **Capture:** `source_observations` stores the acquisition metadata, capture time, permission policy and retained-payload reference of O1. The permitted payload bytes are in the evidence directory. For this offline import, the payload is the exported JSON record, not the original TikTok HTML.
2. **Identity:** `canonical_entities` contains account A1 and post P1. `external_identities` connects them to the native string IDs of TikTok. The system records a mutable handle (the user name that the account owner can change) separately. The handle does not define the account identity.
3. **Normalization:** `derivations` records that mapper `snapshot-json:v1` interpreted O1 as D1 with canonical policy `canonical-v1`. `field_assertions` records the caption, URL, publication time and author account for P1. It also records the observed handle for A1. `metric_observations` contains four count records. The views record uses definition `tiktok.web.views.v1` and value `1875`.
4. **Fixed input:** `evidence_set_members` pins O1 and D1 in the selected dataset. The original observation IDs and run IDs of the export stay as lineage, together with the new local IDs.
5. **Interpretation:** When a preparation request occurs, the catalog maps `ヒーロークッション` to product `aprilskin-hero-cushion`. The current rules find the first occurrence at caption character range `[66, 75)`. The start is inclusive and the end is exclusive. The rules record a product-family mention with stance `not_assessed`. The stance is the attitude of the author to the product. A second occurrence in a hashtag is another supported span. The caption also contains a literal PR marker, which is a tag that shows sponsored content. This method does not change `(21)` into a verified shade interpretation. A shade is a color variant of a cosmetic product.
6. **Campaign use:** With the [example brief](../examples/campaigns/hero-cushion-brief.json), the account has literal support for two criteria: the product mention and the kana script (Japanese characters). The audience geography for Japan stays unknown. The brief supplies this account, and the dataset also contains it. Thus, its comparison origin is `both`.
7. **Human decision:** A marketer can write “Investigate this account because its sampled post mentions Hero Cushion,” cite support, acknowledge unknowns and confirm an exploratory shortlist. That text is an example of a decision. The sample import does not save this decision.
8. **Planning:** A later plan can propose a check of matched orders when seller data is available. Matched orders are sales orders that a matching rule connects to the campaign. Seller data is the order data of the merchant that sells the product. A note can say to defer a commercial commitment, for example a contract with the creator, until audience and fee information is available. Neither creates sales results.

The import of the sample loads source evidence and curation annotations. It does not automatically prepare knowledge, create a campaign or save a decision. Curation annotations are development annotations with a separate label. The extraction rules read source captions and the registered catalog.

### What an evidence set does

An **evidence set is a named, fixed collection of inputs for an analysis**. It is like the input manifest of an analysis: “Use precisely these captured observations, with these normalization versions.”

For the repository sample:

```text
evidence_sets
  workspace_id: local
  dataset_id: jp-kbeauty-tiktok-public-video-sample-2026-10-05
  digest: fingerprint of the exact exported file bytes
  manifest: format, namespace, expected membership and import information

evidence_set_members
  member 0 -> observation O1 + derivation D1 + original source IDs
  member 1 -> observation O2 + derivation D2 + original source IDs
  ...19 selected observations from 17 accounts in total
```

The set row describes the collection. Member rows specify its exact contents. They refer to the imported evidence and do not store another complete copy of the caption for each campaign. The current importer creates those local observations and member bindings together.

If membership is not fixed, a result that queried “all posts currently in the database” can change each time new posts arrive. If the derivation is not pinned, a parser update can silently change the meaning of an old analysis. The set prevents both substitutions. A changed export needs an explicit new dataset ID. The importer rejects changed bytes under the existing ID.

One evidence set can support many knowledge runs, investigations and campaign comparisons. Each result records which subset its scope actually used.

An ingestion run answers **which acquisition/import job ran**. An evidence set answers **which exact inputs this analysis may use**. A shortlist answers **which accounts were recommended or selected for the campaign**. The current pilot records automatic recommendations with a deterministic or model order, and human selections. These are different objects.

Fixed membership does not freeze the permission to display evidence. Current source permissions can make a member unavailable, and downstream explanations must obey that change. Corrections can also mark pinned support for review. They do not silently replace it. See the [evidence-set contract](evidence-sets.md) and the [policy ADR](adr/0002-pinned-support-current-policy.md).


## Versions and timestamps


- A **capture time** says when the source was observed. A **publication time** says when the post was published. An **import time** says when the local application recorded the export. A **knowledge publication time** says when an exact ingested selection became available. It does not refresh a source capture. An import of an old post today does not make it a new post or a fresh measurement.
- A **derivation version** identifies how a source observation was normalized. A **knowledge run** identifies how its caption was interpreted with a catalog and method. A **brief revision** identifies which human question was asked. A **shortlist revision** identifies a saved set of recommendations or selections and its producer. The producer is explicitly automation or a human, and the legacy human order is not recorded. These are different histories.
- A **digest** is a fingerprint. The system uses it to find changed bytes or changed content of a request or configuration. It is not a relevance score.
- A **request ID** lets a retried save or preparation return its existing result. Thus, the retry does not accidentally create another result. An **expected version** makes an outdated form fail visibly, and the form does not overwrite newer work.
- Historical references are stable. Permission and support health stay current. Versions do not grant permanent access to source wording.


## Table dictionary


Most implemented tables hold records that support evidence, versions and explanations. They do not hold separate user workflows. JSONB columns hold structured documents, for example a brief or a candidate judgment. UUID references connect those documents to their exact sources.

The examples below describe row shapes. The campaign and investigation examples are only illustrations, and the sample load alone does not create them. The [physical ERD](data-model.md) and the linked SQL show the full columns and relationships.

### Acquisition, normalization and fixed inputs — 12 tables

Owner: [`smi_ingestion`](../src/smi_ingestion/schema.sql), with [`evidence_sets`](../src/smi_ingestion/evidence_sets/__init__.py).

| Table | What one row stores | Example |
| --- | --- | --- |
| `ingestion_runs` | One acquisition or import job that a workspace owns: the adapter, input manifest, limits, resource use, checkpoint, optional provider wait reason and resumability, and status. | The offline job that imports all 19 sample observations. Its local run is different from the original collection runs of the export. |
| `source_observation_dependencies` | For a promoted source observation: the one-way parent identity, native ID, policy context, earliest retention deadline and permanent purge state. | Independent KB reads enforce the original monitoring withdrawal and expiry. They do not read the promotion receipt for this. |
| `source_observations` | One captured source response or imported record, with the acquisition lineage, times, policy, payload hash and path, and coverage. | O1: the captured `guga9791` post record. |
| `ingestion_issues` | A reported problem for a run and, optionally, for an observation. | An adapter failure code and a sanitized message. |
| `canonical_entities` | A stable internal UUID for an account or a content item. It does not hold a complete mutable profile. | A1 is an account, and P1 is its post. This table has no implemented Creator or person entity. |
| `external_identities` | A native identity tuple that maps to an internal entity. The tuple has the platform, namespace, kind, native string ID and synthetic flag. | `tiktok / web:public / account / 6819904612390634498 / false` maps to A1. |
| `derivations` | The normalization of one observation by one mapper and policy version, with a current or history status. | D1 normalizes O1 with `snapshot-json:v1`. This is source normalization. It is not the run that extracts product mentions. |
| `field_assertions` | One field value, or an explicit missing or removal state, connected to an entity, a derivation and a source location. | The caption of P1 from `$.caption`. The handle of A1 from `$.author.handle`. An assertion means “the source reported this.” |
| `metric_observations` | One metric value from a source, with its definition, native name, precision, unit and time. | P1 has `tiktok.web.views.v1 = 1875` at capture. It is not a sales result. |
| `unresolved_candidates` | A normalization item that normalization could not establish, with the reason and the source location. | A source account reference without sufficient native identity information. These are not campaign candidate accounts. |
| `evidence_sets` | One named, immutable dataset registration: the manifest, byte digest, local import run, and actor and time. | The 19-post sample dataset. |
| `evidence_set_members` | One ordered dataset member. It pins its local observation and derivation and the original source IDs. | Member 0 binds O1/D1 to the original exported observation reference. |

### Task admission, schedules and outcomes — 18 tables

Owner: [`smi_tasks`](../src/smi_tasks/schema.sql). See the [public task contract](tasks.md).

| Table | What one row stores | Example |
| --- | --- | --- |
| `enrichment_proposals` | An immutable supplied revision. It has the purpose and the refresh, fill or expansion intent. It has the subject, search and input scope, with an explicit discovery publication window. It also has the exact digest of route and limits, and the proposer. | Save a proposal and do not submit acquisition. |
| `enrichment_approvals` | The exact approval of a workspace, revision and digest by one configured human, with the original retry identity. | Approval A authorizes at most one task for proposal P. |
| `campaign_regeneration_requests` | An explicit regeneration request from a human, with the actual producer and the exact completion, original shortlist and body. It also has the retry identity of the assessment that the server owns, and source-free outcome links. | Reopen one saved successor after restart. A discovery completion alone keeps the old result unchanged. |
| `campaign_discovery_requests` | One immutable automatic enrichment disposition for each saved shortlist. It has the attributed initiator, and a refusal because of source or configuration or the exact submitted task. | A thin or empty supported result stays available while its associated task is queued, running or cost waiting. |
| `keyword_schedules` | The stable accounting timezone of the workspace, the current configuration head and the last observed tick. | Separate from monitoring. Local days that start at midnight keep exact UTC bounds. |
| `keyword_schedule_configurations` | Immutable versions of keywords and settings, the digest, and the actual operator and time. | Up to ten current registered keywords. Edits keep earlier authority. |
| `scheduled_post_days` | Fixed bounds for the workspace and day, the effective cap and version, and the shared admission identity. | Cap edits keep used posts. Historical days keep their applicable configuration. |
| `scheduled_post_admissions` | For each observation, a new, refresh, dedup, excluded or ineligible disposition under a scheduled occurrence. | Successful new identities and canonical effects commit together. Raw request, record and cost use stays independent. |
| `keyword_schedule_occurrences` | One disposition for each workspace, day and keyword key, with the exact context of configuration, day, window and allowance, and an optional task. | Refusals and task history survive restarts and edits. The system does not replay missed days. |
| `discovery_history` | The exact context of the discovery query, input and processing, the policy, the prior basis and the capture-based avoidance decision. It also has the referenced support, the usable publications and the failure or outcome. | A fresh complete repeat can make zero source calls without a new publication. Old or unknown capture time, quota exclusions and failures stay eligible. The current policy controls the detail of source identity and time. |
| `acquisition_tasks` | A configured schedule, campaign or approved assistant task, bound to a workspace and request. It has the exact scope of brief, approval and configuration, the initiator and hard limits. It has the latest execution ID and session owner, and the durable progress of commits and waits. It also has the outcome, and the sanitized coverage and failure. | The system accepts the task now. It executes the task separately through a configured local capability for supplied references or keyword discovery. Its active PostgreSQL ownership lock shows the difference between running work and recoverable work. |
| `acquisition_plans` | The finite plan of one keyword task (S27), with the pinned scope digest, capability and policies, and the worker that wrote it. | The worker writes it before the first request. The approved scope stays the authority. |
| `acquisition_plan_steps` | The present state of the broad step and of the optional detail step, with the reason, the stop class, the estimate, the bounds, the counts of the detail response (`field_support`), the comparison and the support IDs. | Step 2 stops with `field_already_supported` and `sufficient_fresh`. The broad evidence still publishes. |
| `acquisition_plan_decisions` | One append-only decision for each state that a step reached, with the database time. | A recovery adds no second row for a state. |
| `acquisition_attempts` | One attributable worker attempt, with the exact ingestion run and the total recovery count. It has the most recent 20 recovery actors and 100 phases, the prepared support IDs and the times. | Worker B resumes the same run and support of Worker A after a disconnected session. A late Worker A cannot commit local effects. A valid subset can publish, and the failed remainder stays visible. |
| `acquisition_task_publications` | A receipt that the task owns. It commits atomically with its exact knowledge publication. | Task T produced publication P. Recovery checks the prepared support and run lineage. Public request text and fetch-only input create no receipt. |
| `task_completion_events` | One source-free event identity, task and time that commits with a terminal outcome. Each task has one unique event. | Reopen a usable, partial, no-update or failure result in **Inbox** after restart, with historical coverage and current permitted publication links. |
| `task_progress_events` | One source-free progress event of a task: the `sequence` (PK with the task), the unique effect identity, the phase, the stored status and outcome, the attempt and execution, a closed code, a publication ID and the transaction time. A task keeps its newest 1,000 events. | T1 polls TR3 from its last cursor and shows `accepted`, `collecting`, `evidence_committed` and `publication_committed`. A legacy task shows one `snapshot` event. |

### Cost accounting — 9 tables

Owner: [`smi_costs`](../src/smi_costs/schema.sql). See the [public accounting contract](costs.md).

| Table | What one row stores | Example |
| --- | --- | --- |
| `cost_scopes` | The immutable configuration of a workspace and scope: the provider and service, classification, currency and period, and unit, rate and version. It also has the synthetic default or an explicit provider-reported basis, and the human who configured it, with the time. | The simulated unit rate of an operator for one accounting month. It does not invent a commercial price. |
| `cost_operations` | A stable workspace and request identity, with the actual actor and method, the configured scope and an optional validated exact pair of task and attempt. | A synthetic model operation without a task, or a measurement attributed to the original worker attempt. |
| `cost_entries` | A measurement identity that is unique in the workspace, the operation and a distinct kind: usage, forecast, declared commitment, unknown or meter failure. It also has exact decimal inputs, and the provenance, time and recorder. Provider usage adds source-free counts of tokens, cache and reasoning. | Three synthetic units at 0.125 derive 0.375. Forecasts and unresolved declared commitments stay separate. |
| `cost_ceilings` | The current trusted amount of the scope, the pause state, and the human who configured it, with the time. The scope sets the currency and period. | A synthetic allowance of 0.125 admits one bounded request that costs 0.125. |
| `cost_route_controls` | An immutable route binding for the workspace, the exact cost scope and the declared dispatch bound. `x-recent-search` and `brightdata-tiktok-detail` have 10 units. Each other route has one unit. | Every campaign or approved-assistant worker reopens the configured guard after restart. |
| `cost_scope_requests` | One request ID of the S1 scope selection: the definition name and digest, the request digest, the outcome, the operator and the time (S26). | The spending operator selected the definition `MODEL` with request R; a replay of R gives `duplicate`. |
| `cost_admissions` | One bounded dispatch for each operation, with the reserved amount, the dispatched, settled or refused state, the reason and the actual dispatcher. | A lost response keeps its commitment. Final reconciliation keeps the operation settled and does not permit another call. |
| `cost_reconciliations` | An immutable workspace and event identity, the exact operation and final measurement, and the named liability targets. It also has the final outcome, the operator, the report evidence and provenance, and the time. | A final report of 0.125 replaces a named reservation of 0.25. Its bill cannot release another portion. |
| `cost_meter_recoveries` | An immutable workspace and health-check identity, the exact operation and the IDs of failures that are already reconciled. It also has the operator, the health evidence and provenance, and the time. | Late usage settles the accounting, but the scope stays blocked until an explicit recovery of meter health. |

### Shared business vocabulary, interpretations, publication, queries and graph — 14 tables

Owner: [`smi_knowledge`](../src/smi_knowledge/schema.sql) and its [graph manifest](../src/smi_knowledge/graph/schema.sql).

| Table | What one row stores | Example |
| --- | --- | --- |
| `knowledge_brands` | A stable brand reference that a human supplies for a workspace, with the preferred name. | `aprilskin` → APRILSKIN. |
| `knowledge_products` | A product reference that a human supplies, with the brand association and the preferred name. | `aprilskin-hero-cushion`, associated with `aprilskin`. This is not automatically a purchasable SKU (stock keeping unit: one sellable variant of a product). |
| `knowledge_catalogs` | An immutable configuration document that contains brand, product and topic references and aliases, with its digest and recorder. | `beauty-caption-lexicon-v1` maps `ヒーロークッション` to the Hero Cushion family. Topics are in this document. No separate topic table exists. |
| `knowledge_runs` | One preparation against an exact frozen dataset or against ingested support. It has the catalog, method and request identity, the source-free coverage, and the recorder and time. | K1 ran `caption-literal-rules-v1` over the sample with the beauty catalog. |
| `knowledge_assertions` | One derived typed interpretation, with a source caption assertion, an exact character span, a value, a provisional review status and a support state. | “Span `[66,75)` is a family-level Hero Cushion mention,” with support from the caption of P1. |
| `knowledge_publications` | One committed bounded selection, with the workspace and request identity, method, actual producer, coverage and publication time. | A source-only update can publish an ingested account when profile attributes stay unknown. |
| `knowledge_publication_support` | One ordered exact observation and derivation, with its selected assertion and metric IDs. | Publication member 0 pins O1/D1 and does not extend its frozen dataset. |
| `knowledge_publication_interpretations` | One selected interpretation ID that already exists, in publication order. | A provisional caption mention is usable with its exact original source dependency. |
| `knowledge_graph_searches` | One source-free manifest of an entity search: the exact query result, the human filters, the requester, and the selection method and time. | A saved graph search with a transient bounded traversal reopens exact support under the current process, display and retention policy. It does not cache labels or edges. |
| `knowledge_graph_pages` | One source-free page manifest; its ID is the cursor. It binds the search, actor, synthetic mode, root, traversal digest, generation, method version, policy frontier and expiry, and holds a `state` of IDs, hop depths and counts. | A branch page of root A1 with `relationship_limit=1` issues a cursor that continues the traversal; after a withdrawal the cursor gives `restart_required`. |
| `knowledge_graph_seed_pages` | One pinned seed ordinal n + 1 of a search: the S07 continuation query result and the cursor that pinned it. | The cursor of seed ordinal 0 pins ordinal 1; a repeated cursor reuses it. |
| `knowledge_query_results` | One bounded current query, with the workspace and request identity, purpose, filters, producer, original coverage and time. | Q1 searches recent committed publications and keeps an explicit incomplete-market limit. |
| `knowledge_query_pages` | One immutable, source-free continuation state of a query (references and keysets), bound to the workspace, context digest, actor, purpose, synthetic mode and method version. Its UUID is the public cursor. | Page 1 of Q1 issues a cursor; the next search with that cursor continues after the last member of page 1. |
| `knowledge_query_members` | One ordered actual selection of source and interpretation, with the versions of method, publication and freshness. It has no copy of source values. | Q1 member 0 pins O1/D1 and specific published assertion and interpretation IDs. A later withdrawal redacts its values. |

These tables are shared vocabulary and supported interpretations. They are not a vector database, the memory of an LLM or the internal reasoning log of an agent.

### Campaign questions, comparisons and decisions — 9 tables

Owner: [`smi_campaigns`](../src/smi_campaigns/schema.sql).

| Table | What one row stores | Example |
| --- | --- | --- |
| `campaigns` | A campaign workspace that a human owns, with the current version counters of the brief and shortlist. | C1: an investigation of potential Hero Cushion accounts for Japan. |
| `campaign_briefs` | One immutable human question, optional original prose and a snapshot of the structured executable profile. The snapshot is pinned to this exact brief and version. The row has the author and time. Older rows keep a null profile. | Brief v1: stable criteria for product, script and audience, unknown policies, `structured-caption-criteria-v1`, an unranked order and descriptive coverage of fixed observations. |
| `campaign_ranking_assessments` | One assessment claim for an exact brief and the current KB, with the actual automation and the bounded profile of model, method, schema and ranking. It also has the usage and cost linkage, the status and an optional saved shortlist. | Completed retries reopen. Interrupted attempts never dispatch again. Required unknowns can defer all accounts without a model call. |
| `campaign_criteria_interpretations` | One attempt to interpret the original prose of an exact brief. It has the human who requested it, the generated provenance and the sanitized outcome. It has the explicit model, measurement basis, weight and bounds. It also has the usage and a logical reference to a cost operation. The system cannot silently retry or assess attempts that failed or were interrupted. | Additions that Responses generated keep the human constraints. The concrete provider HTTP is opt-in. The software tests use simulated connections. In the live probe of 2026-12-29 and 2026-12-30, seven model requests of the product succeeded, which does not establish live readiness. |
| `comparison_drafts` | For one prepared comparison: the exact brief and an optional immutable criteria interpretation that was selected explicitly. It has a frozen knowledge run, dataset and digest or a current-KB query-result link. It also has the actual method and execution profile, the coverage, and the preparation actor and time. | Compare brief v1 against K1 with `campaign-caption-comparison-v1`. |
| `comparison_candidates` | One account in that comparison: the native key, the origin relative to the campaign, the order, and the structured criterion judgments and unknowns. After an assessment, it also has the governed exact ranking inputs and the validated judgments. | A1: origin `both`. The product mention is satisfied, and the audience is unknown. The deterministic encounter order is unranked. A separately validated model assessment records the order of relative fit. |
| `comparison_support` | The dependencies of a candidate on observations, field assertions and optional knowledge interpretations. | The judgment for A1 depends on the caption interpretation of O1 and on the author identity assertion. Support that has only metrics can omit a field assertion, and its query manifest pins the metric IDs. |
| `shortlist_revisions` | One immutable generated, draft or confirmed event, pinned to a brief and comparison. It has the actual producer and time, an optional method, order and selection outcome, and a nullable exact curation-source revision. Generated coverage pins its explicit policy and clock, the comparison input references, the counts and the reasons. Legacy and human coverage is not recorded. The legacy human order and source are not recorded. | Shortlist v1, which a named marketer confirmed. |
| `shortlist_selections` | One selected candidate, with a generated position and rationale or a human curation position and reason, the cited interpretation IDs and separate human acknowledgements. Legacy human positions stay null. Generated gaps and support reopen through the pinned comparison. | A1 is selected for more investigation. Fees and audience stay unknown. |

### Bounded free-form KB answers — 1 table

Owner: [`smi_assistant`](../src/smi_assistant/schema.sql).

| Table | What one row stores | Example |
| --- | --- | --- |
| `knowledge_answers` | The human question and request identity, the pinned query, all actual model-input IDs and the source-free selected IDs. It also has the fixed uncertainty, the immutable model, method and bounds, the attributable usage and cost, and the outcome. `question_removed_at` records the removal of the question of a conversation turn answer. | A model selects observed source values that are relevant to a question. If any input is withdrawn, the system withholds the derived selection and does not rewrite history. |

A question in the conversation screen needs no enrichment approval. It selects exact published findings with dates and explicit limits. It gives no semantic search, no unconstrained synthesis and no independent verification. A supported gap offers these separate items:

- An exact scope of keyword, subject and window.
- A review of the saved proposal.
- An actual human approval.
- An immediate task status.
- A durable actual completion.

A model or configuration failure alone offers no acquisition gap. Only a later explicit question uses publications that are newly usable. Read [the answer contract](knowledge.md#bounded-free-form-knowledge-answers).

### Conversations — 4 tables

Owner: [`smi_assistant.conversations`](../src/smi_assistant/conversations/schema.sql).

| Table | What one row stores | Example |
| --- | --- | --- |
| `assistant_conversations` | One saved thread of one human actor: the create request identity, the optional title, the synthetic choice, the state, the head, the activity and expiry times, and the deletion request identity. | A marketer opens a thread with the title "Aster launch". A deletion sets the title to null and keeps the row with the state `deleted`. |
| `conversation_turns` | One human question of a thread: the ordinal, the send request identity, the exact input, the context bounds at acceptance, the count of older turns outside the window, the context digest and the acceptance, preparation and cancellation times. It holds no answer value. | Turn 2 asks "What about price claims?". Its answer is the `knowledge_answers` row with the request ID `k1:turn:<turn_id>`. |
| `turn_context_members` | One prior turn that the context window of a turn examined: its position, turn and ordinal, the disposition and reason, the item bytes and the answer ID that was fixed at preparation. It holds no copy of the prior question. | Turn 1 is `included` in the context of turn 2. A long older turn is `omitted` with `context_byte_limit`. |
| `conversation_drafts` | The one unsent composer text of a thread, with its own version, the save and expiry times and the request identity of the last save. | The marketer types a note and leaves. The note is there after a server restart until the draft retention ends. |

### Recent X evidence, alerts and context — 20 tables

| Table | Purpose | Example |
| --- | --- | --- |
| `monitoring_source_policies` | The current source permission, with its version | It is permitted to display the offline sample until an explicit denial or expiry. |
| `monitoring_topics` | A stable topic key and the current revision | The cushion topic stays independent of campaign keywords. |
| `monitoring_topic_revisions` | The original settings for query, cadence, window, records and retention | An edited query does not replace a prior window. |
| `monitoring_windows` | An explicit frozen interval, the acquisition and the original coverage | The 10:00–11:00 sample is a selected baseline. |
| `recent_x_observations` | The original capture with native identity and source time, and a governed body or tombstone | Repeated captures of one post are not new volume. |
| `monitoring_window_members` | The original membership of a capture in a window | Detail reopens the original evidence, not newer captures. |
| `monitoring_x_withdrawals` | A permanent attributable withdrawal of a native post | Later fixture aliases cannot restore a removed post. |
| `monitoring_volume_assessments` | The source-free configured method, the exact pair, and the outcome and limitations | The assessment keeps a missing baseline and makes no spike claim. A spike is a sudden increase in post volume. |
| `monitoring_detection_requests` | An exact retry receipt for actor, input and configuration | A repeated browser request reopens its assessment. |
| `monitoring_alerts` | Atomic identities of the volume alert and the durable local notification | A supported threshold crossing in the sample shows one time in the inbox. |
| `monitoring_engagement_assessments` | The source-free engagement method document and definition, the exact pair, the input digest, and the outcome and limitations | A median of 3 likes that becomes 15 likes at one post age is a sample signal, not population growth. |
| `monitoring_engagement_requests` | An exact retry receipt for actor and input | A repeated MC7 request reopens its assessment. |
| `monitoring_engagement_alerts` | Atomic identities of the engagement alert and the durable local notification | The inbox shows one "X engagement alert" for a crossing. |
| `monitoring_semantic_assessments` | The exact original window, all prepared input IDs and the digest, the method, model and bounds, a no-reissue claim, fixed positions and spans, and usage | A provisional signal of a possible quality controversy has no baseline and no verified controversy claim. |
| `monitoring_semantic_requests` | An exact retry identity for actor, window and configuration | A retry cannot call the model again. |
| `monitoring_semantic_alerts` | Atomic identities of the semantic alert and a unique local notification | A distinct semantic inbox message survives as unavailable history after the loss of any input. |
| `monitoring_semantic_shift_assessments` | The detection and baseline windows, the input IDs and digest, the method document and definition, the model configuration, a no-reissue claim, the validation checks, fixed codes, languages and spans, and usage | A coded negative share of 25% (2/8 posts) that becomes 62.5% (5/8 posts) is a provisional signal, not verified public opinion. |
| `monitoring_semantic_shift_requests` | An exact retry receipt for actor and assessment | A repeated MC8 request reopens its assessment and makes no second call. |
| `monitoring_semantic_shift_alerts` | Atomic identities of the semantic shift alert and the durable local notification | The inbox shows one "Semantic shift X alert" for a crossing in either direction. |
| `monitoring_alert_investigations` | The exact alert kind and identity, the KB query result, the original recent dependencies and a permanent marker that shows a withheld explanation | New KB publications do not replace old context. Missing context stays a gap. |

The system derives current numerical comparisons and semantic quotations from permitted original support. Evidence that is denied, expired or withdrawn leaves visible unavailable history. See the [quantitative](monitoring.md#configured-quantitative-volume-assessments) and [semantic](monitoring.md#bounded-provisional-quality-controversy-assessments) monitoring contracts.

### Independent questions and snapshot answers — 5 tables

Owner: [`smi_monitoring`](../src/smi_monitoring/schema.sql).

| Table | What one row stores | Example |
| --- | --- | --- |
| `monitoring_investigations` | A standalone investigation that a human owns, with the current version counters of the scope and insight. | I1 asks which Hero Cushion mentions occur in the sample. |
| `investigation_scopes` | One immutable question, selected references, market context, platforms and optional date and language constraints. | Hero Cushion, TikTok, the intended JP context and no required language filter. |
| `insight_revisions` | For one prepared answer: the exact scope, knowledge run, dataset and digest, method, coverage and limitations. | Answer v1 with `caption-snapshot-summary-v1`. |
| `insight_findings` | One structured, source-dependent finding in an answer. | The frozen fixture supports Hero Cushion mentions in six distinct selected posts. This is not an estimate of market share (the part of all sales in a market that one brand has) or of growth. |
| `insight_support` | The dependencies of a finding on observations, field assertions and optional interpretations. | The caption mentions and author assertions that are the basis for the count of those distinct posts and accounts. |

### Measurement intent and human learning — 3 tables

Owner: [`smi_campaigns.planning`](../src/smi_campaigns/planning/schema.sql).

| Table | What one row stores | Example |
| --- | --- | --- |
| `measurement_plan_revisions` | A plan that a human proposed, connected to an exact campaign brief and shortlist. It has the outcome definition, the intended source, the assumptions for matching and attribution, and the gaps. | Propose matched orders and returns-adjusted revenue (revenue minus the value of returned products) if seller records become available. The status stays `proposed`, and the table stores no measured results. |
| `decision_note_revisions` | One human note connected to a historical shortlist, with the author and time and optional citations. | “Defer commitment until audience and fee information is obtained.” |
| `decision_note_support` | The source dependencies of the note. They come from the selected candidates and from explicit citations. | If the selected evidence becomes unavailable, copied note text cannot bypass its policy. |

Support tables answer “what does this explanation depend on?” They let the system inspect, hide or purge dependent copies when permissions change. They are not more copies of the original source text. Permitted history and membership can stay while the system withholds text. The [architecture](architecture.md#policy-and-operational-limits) document gives the implemented deletion limits.

### Selected promotion and periodic X collection — 5 tables

Owners: [promotion](../src/smi_monitoring/promotion/schema.sql) and [polling](../src/smi_monitoring/polling/schema.sql).

| Table | What one row stores | Example |
| --- | --- | --- |
| `monitoring_promotions` | An exact selection with actor, request and window, an immutable digest, the outcome and a receipt for each item. | Promote selected captures without another provider request. A retry reopens the original partial or usable results. |
| `monitoring_promoted_captures` | One link from a workspace and original capture to its normal ingestion run, source observation and publication. | A different promotion request cannot duplicate the same capture or bring back withdrawn support. |
| `monitoring_poll_activations` | Explicit operator authority for one topic revision and version, with the exact configuration of route, bounds and policy. It also has the next window end, the enabled state and the stop time `disabled_at`. | Runtime enablement alone cannot activate recurring collection. A topic edit needs fresh recorded authority. |
| `monitoring_poll_occurrences` | One stable attempt for a workspace, topic and window end, with the original activation and actor and the acquisition state. It also has the reason, the actual dispatcher, the cost operation and an optional committed window. | An uncertain dispatched attempt keeps its liability. After restart, it gets no second HTTP request. |
| `monitoring_source_cooldowns` | One next-request time for the whole route. In the installed schema, all workspaces share it. | The X route enforces local spacing and the provider cooldown. It does not claim coordination with other installations. |

### Assistant enrichment linkage — 1 table

Owner: [`smi_tasks.assistant`](../src/smi_tasks/assistant/schema.sql).

| Table | What one row stores | Public use |
| --- | --- | --- |
| `assistant_enrichment_requests` | One human request. It links the original answer, the fixed gap code and the explicit keyword, subject and window input to a fresh nested proposal request. It also links them to the exact immutable revision of that request. | Reopen the pending scope. Review and approve one time. Follow the task and the actual completion. Source values are not copied, and the old answer does not change. |

### Operational quality review — 2 tables

Owner: [`smi_review.quality`](../src/smi_review/quality/schema.sql).

| Table | What one row stores | Example |
| --- | --- | --- |
| `operational_review_packets` | One exact selection of a saved result, bound to a workspace and request. It has a source-free manifest of membership, full input and method, the synthetic context, and the exporter and time. | A recommendation, answer or semantic-alert packet reopens the original governed text. The export supplies no review judgment. |
| `operational_review_records` | An attributable serial annotation revision, with the retry identity and digest, the governed body and a permanent purge marker. | Up to 50 actual human submissions keep the full denominator, the translator and method, the labels, the corrections and the optional measured usefulness. Unavailable support cannot count as supported. |

### Locale preference — 1 table

Owner: [`smi_review.preferences`](../src/smi_review/preferences/schema.sql).

| Table | What one row stores | Example |
| --- | --- | --- |
| `review_locale_preferences` | One append-only locale revision of one local actor, with its request ID and time. | The marketer switches to 한국어; the next page opens in Korean. |

### Continuous runtime — 3 tables

Owner: [`smi_runtime`](../src/smi_runtime/schema.sql).

| Table | What one row stores | Example |
| --- | --- | --- |
| `runtime_instances` | One started runtime process: the automation, the configuration digest, the enabled components, the interval, the PostgreSQL backend that holds the session lock, the heartbeat, the tick times and the stop time. | A process that starts with a 60-second interval writes one row; a clean stop sets `stopped_at`. |
| `runtime_component_states` | The state of one component (`schedule`, `tasks`, `polling`, `volume`, `engagement`, `notifications` or `maintenance`) of one instance, with the reason and the attempt, success and due times. | A disabled `polling` component has the state `disabled`. |
| `runtime_maintenance_runs` | One maintenance run of one instance, with its counts of changed items, `remaining` and the dataset cursor of the knowledge stage. | A run that purges two interpretations records `purged_interpretations = 2`. |

### Inbox attention and email delivery — 7 tables

Owner: [`smi_notifications`](../src/smi_notifications/schema.sql).

| Table | What one row stores | Example |
| --- | --- | --- |
| `notification_preferences` | One version of the email channel: active or disabled, a copy of the channel document, its digest, the frontier, the person and the time. | The operator activates the channel; version 1 is `active`. |
| `notification_sources` | The position of the slow walk through the full history of one event owner, with the last problem of that owner. | The walk of `volume` completed at 09:00. |
| `notification_events` | One registered event of a task or an alert, with its outcome and its email decision. | A finished task has the outcome `usable_update` and the decision `planned`. |
| `notification_attention` | The read state of one event, with the person and the time of the last change. | The marketer marks an alert as `read`. |
| `notification_deliveries` | One planned email of one event: its identities, its pinned versions, its state and its number of attempts. | A delivery waits for its second attempt after `server_deferred`. |
| `notification_attempts` | One attempt of one delivery: the times before and after the content left, the code and a receipt with the reply number. | Attempt 1 has the code `accepted` and the reply 250. |
| `notification_requests` | One request ID of an inbox or channel command, with its digest and its receipt. | A repeated activation reads its saved receipt. |

### Literal retrieval storage

`source_observations.retrieval_purged` permanently prevents a rebuild of the retained literal index of that observation. Field rows and metric rows own bounded, versioned, deduplicated term arrays and limitation flags, with core GIN overlap indexes. Metric rows index only the native identity. The ingestion migration backfills eligible rows under source locks. Source lifecycle reconciliation clears all derivation arrays atomically with the tombstone.

`knowledge_publications.frontier_position` is a unique identity. The system allocates it under the workspace publication lock, with CACHE 1 and an index on workspace and frontier. It freezes the actual committed membership, independent of publication timestamps. `knowledge_query_pages` stores an immutable, source-free state of references and keysets that is bound to the context. The public cursor is only its UUID.

The query column `query_scope` holds the pins and controls for compiler, normalization, ranking, index and context. Coverage records the work, the bounds and the next token. The page state contains no source timestamps, scores or excerpts. Query members that already exist stay exact owner references. [Decision](adr/0024-governed-literal-retrieval.md).


The query scope JSON also pins optional inclusive source-publication bounds, separate from capture controls. If both publication keys are absent, they stay omitted for compatibility with existing requests and contexts. Compiler v2 records bounded generated interests and overflow diagnostics in the same scope. The change backfills no table, column or historical scope. Candidate inspection shows a source-free publication-window predicate, not copied dates.

The immutable `knowledge_query_results.query_scope` JSON pins an optional automatic `matching_profile`, together with the context of compiler, normalization, index, ranking and function words. New automatic scopes use verification by observed human fields and native ID. Historical profiles that are absent stay absent, and they keep their broad semantics of selected values. Cursor context digests include a recorded profile. This adds no table, column, term-index version or migration. One exception to the immutability (S15): the deletion or expiry of a conversation sets `query_scope.text` to `""` and `query_scope.logical_terms` to `[]` for the saved query of each of its turn answers (`KnowledgeQueries.remove_question_words`). The other pins, the members and `scope_digest` stay. See [question removal](knowledge.md#question-removal).

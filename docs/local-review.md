# Local marketer review

[`smi_review`](../src/smi_review/__init__.py) gives independent investigation and campaign workflows. These workflows use the public interfaces for monitoring, campaigns and planning, knowledge and frozen evidence. A campaign is the internal context in which a marketer plans a coordinated, time-limited promotion of a brand (the commercial identity under which a company sells products) or of a product. The [glossary](../GLOSSARY.md) defines this term and the other domain terms. PostgreSQL owns the saved revisions. Browser state is not durable.

This document describes the current local browser application. The application saves shortlists automatically, in a deterministic order or in a bounded model order, and it keeps human selections separate. A shortlist is the saved list of candidate creator accounts that a marketer considers for a campaign. A creator (also called an influencer) is a person or an organization that publishes content on social platforms. A platform account is the identity of a creator on one platform.

The installed browser also gives bounded extractive KB answers and an explicit follow-up from a knowledge gap to approved enrichment. Bounded X alerts, graph traversal, the task screen T1 with its progress timeline and the task lineage inspector are also installed. The [target operational UI](functional-requirements.md) adds broader autonomous research, semantic monitoring and operational exploration.

## Knowledge search

The navigation has a link to `GET /knowledge/search`. This is a bounded literal query form. It has these controls:

- Filters for text, platform, subject UUID and capture time.
- An optional freshness threshold.
- A member limit of 1–100.

**Search and preserve result** sends a same-origin, CSRF-protected `POST /knowledge/search`. Then the server redirects to `GET /knowledge/results/RESULT_ID`. A new computation needs process permission and display permission through `KnowledgeQueries`. The browser does not supply the actor identity or the process authority. The search does not start external research or an approval.

After a restart, a result page reopens the exact actual support. The page shows these items:

- The producer and the query method.
- The original scope and coverage.
- The publication and source versions.
- Each missing field.
- The current health.

Freshness by capture age stays separate from withdrawal and supersession. Results show the truncation of the publication scan and the truncation of the result. They also show an explicit limit for incomplete market coverage.

Later publications can appear in a new search, but an old result keeps its membership. For a denied or superseded source, the page shows the IDs and the status without source text. Synthetic inputs need the explicit development checkbox, and a reopen of the result needs `?include_synthetic=yes`. See the [query contract](knowledge.md#bounded-current-knowledge-queries) for limits and filter semantics.

## Knowledge publications

The main navigation has a link to `/knowledge/publications`. This page lists only committed, nonsynthetic publications in the local workspace. `/knowledge/publications/PUBLICATION_ID` reopens the exact selected observations and derivations, the assertion and metric IDs, and optional existing caption interpretations (claims about the text that an author publishes with a social media post). The page shows the actual producer, the publication and source times, the mapper and interpretation versions, the original coverage, the current support health and the unknown fields. For denied or superseded support, the page shows metadata without source text. Later publications do not replace this historical selection.

Publication is an explicit trusted operation. A trusted caller does it through `KnowledgePublications.publish` or through the `smi-ingest publish-knowledge` CLI that the [knowledge contract](knowledge.md#explicit-knowledge-publication) describes. A read of a detail page does not acquire evidence and does not publish anything. The existing form protections and actor boundaries apply without change.

## Campaign decisions

S12 moves the campaign decision journey into the client workspace of `GET /` and onto versioned `/api/v1` routes. A marketer creates a campaign brief, gets a shortlist that the server saves automatically, can curate it, and can regenerate it after new knowledge arrives. A campaign brief is the input record that a marketer writes to start campaign planning. A shortlist is the saved list of candidate creator accounts for a campaign. Curation means that a human selects and orders the accounts of a shortlist. The [glossary](../GLOSSARY.md) defines these terms.

`smi_review.decisions.DecisionWorkspace` composes the public owner calls of `CampaignStore`, `CampaignRecommendations`, `AcquisitionTasks`, `CompletionInbox` and `KnowledgeStore`. It holds no SQL. The legacy campaign form pages are retired; [Retired legacy routes](#retired-legacy-routes) gives the replacements. The [campaign contract](campaigns.md#campaign-decision-routes) gives the owner calls behind each route.

### Decision screens

The bundled module `decisions.mjs` reads the URL query and opens one screen below the campaign detail. Beside `locale`, `campaign` and `candidate`, the query has these keys: `view`, `brief`, `interpretation`, `comparison`, `shortlist` and `offer`. Each selection adds one history entry. A reload and a server restart open the same screen again. An ID key (`campaign`, `brief`, `interpretation`, `comparison`, `shortlist` or `offer`) with a value that is not a canonical UUID shows the not-found text and sends no API request. This applies to each ID key, also when the selected screen does not use that key.

| `view` | Screen | Routes |
| --- | --- | --- |
| no `view`, with `campaign` | Campaign history: brief versions, shortlist revisions and comparisons, in pages, with a link to each, and the newest ranking assessments with their status, reason, configuration, cost link and saved shortlist | R10, R11, R19 |
| `new-brief` | Brief form that starts a campaign. The catalog is a choice of the registered catalogs, and the default catalog is filled in. The form offers the brands, products and criterion values of the chosen catalog by name, and starts with the first brand, its first product and one required relevance criterion. The typed ID fields stay. A note shows when a list is truncated. With no catalog, the screen shows the offline setup commands and no form | R18, R1 |
| `edit-brief` | Brief form that revises the current brief | R2 |
| `interpretation` | Exact brief, model route state, interpretation history, model configuration, cost link and usage of one interpretation, **Use this interpretation**, **Compare current knowledge** and **Recommend and save** | R9, R17, R12, R3, R4, R5 |
| `comparison` | One page of comparison candidates; with `shortlist`, also the curation dialog | R13, R6 |
| `shortlist` | Saved shortlist with method, producer, support, gaps, coverage, discovery disposition, discovery task state and successor links | R14, R7 |
| `offer` | Regeneration offer and its action history | R15, R8 |

The person chooses the recommendation method, `deterministic` or `ranked`. The form has no preselected method. The curation dialog selects, orders and gives reasons. It also accepts an empty selection. It saves only after an explicit confirmation. It has no draft save. The comparison and shortlist screens each open one `createFreshness` view (`comparison:<uuid>`, `shortlist:<uuid>`). They show governed values only in its `show` callback. A command keeps every draft field, request ID and selection after a 409. A failure after a possible effect keeps the command handle and shows `decisions.uncertain`. The catalog has the `decisions.*` namespace in EN and KO.

### Decision routes

All routes are under `/api/v1` and use the S04 and S10 transport rules ([D2](#d2-versioned-adapters-and-transport)). Path IDs are canonical UUIDs. Another value gives 400 `invalid_request` before an owner call. A route accepts no query key except the keys in this table. `synthetic` is `true` or `false`, at most one time, and the default is `false`.

| Row | Route | Purpose |
| --- | --- | --- |
| R1 | `POST /api/v1/campaigns` | Start a campaign with a brief (human) |
| R2 | `POST /api/v1/campaigns/{campaign_id}/briefs` | Revise the brief (human) |
| R3 | `POST /api/v1/campaigns/{campaign_id}/interpretations` | Interpret the natural-language criteria of the exact brief (human) |
| R4 | `POST /api/v1/campaigns/{campaign_id}/comparisons` | Prepare a current-knowledge comparison (server automation) |
| R5 | `POST /api/v1/campaigns/{campaign_id}/recommendations` | Recommend and save a shortlist, then record the discovery disposition (server automation) |
| R6 | `POST /api/v1/shortlists/{shortlist_id}/curations` | Save a confirmed human curation of this shortlist (human) |
| R7 | `POST /api/v1/shortlists/{shortlist_id}/discovery-admission` | Record a missing discovery admission one time (server automation) |
| R8 | `POST /api/v1/regeneration-offers/{event_id}/accept` | Accept a regeneration offer and save one successor (human initiator, server automation producer) |
| R9 | `GET /api/v1/briefs/{brief_id}` | Exact brief version, source-free |
| R10 | `GET /api/v1/campaigns/{campaign_id}/briefs` | Brief history page, `cursor` and `limit`, source-free |
| R11 | `GET /api/v1/campaigns/{campaign_id}/shortlists` | Shortlist history page, `cursor` and `limit`, source-free |
| R12 | `GET /api/v1/interpretations/{interpretation_id}` | One interpretation and its `selectable` flag, source-free |
| R13 | `GET /api/v1/comparisons/{comparison_id}` | One candidate page of a comparison, `synthetic`, `cursor` and `limit`, governed |
| R14 | `GET /api/v1/shortlists/{shortlist_id}` | Saved shortlist, disposition and ranking assessment, one page of selected items, `synthetic`, `cursor`, `limit` 1–23 (default 20), governed |
| R15 | `GET /api/v1/regeneration-offers/{event_id}` | Regeneration offer, source-free |
| R16 | `GET /api/v1/regenerations/{request_id}` | Outcome of one regeneration request, source-free |
| R17 | `GET /api/v1/briefs/{brief_id}/interpretations` | Interpretation history page of one brief, `cursor` and `limit`, source-free |
| R18 | `GET /api/v1/brief-options` | Default catalog and catalog IDs of a new brief, and the brands, products, topics and markers of one catalog. The optional query key `catalog_id` chooses the catalog; without it, the read uses the default catalog when it is registered. Source-free (S12-P1, S12-P4) |
| R19 | `GET /api/v1/campaigns/{campaign_id}/comparisons` | Comparison history page of one campaign, `cursor` and `limit`, and the 20 newest ranking assessments, source-free (S12-P2, S12-P3) |

A read returns `content_state: "source_free"`, with a null `frontier` and `display_valid_until`, or, for R13 and R14, `content_state: "governed"`, with the owner metadata of every support row of every candidate. A read writes no new row and makes no assessment. The installed retention removal of expired or withdrawn content during a read stays. A stored JSON value that the loader cannot decode, that nests deeper than 32 or that has a key of the wrong type becomes `{"state": "unreadable", "code": <code>}`, and the other keys stay. A stored count is readable only as an integer from 0 to 9,007,199,254,740,991. A current-knowledge candidate body is readable only when its `source_dates` is a list of objects, each with `captured_at` null or an ISO time with a timezone; else the item is `candidate_body_unreadable`. A read decodes only the stored values that it returns or uses: R12 reads the interpretation profile, configuration and usage, and R15 reads no brief document, profile or interpretation JSON. Every S12 reply is at most 1,048,576 bytes, and no S12 read answers 500 for size (S12-R3-B1). Each read measures its `data` with the response serialization against the room that the envelope leaves. When a stored item or value cannot fit, the read answers 200 and shows that item or value as `{"state": "unreadable", "code": <code>}`, the largest values first, and the identity keys of an item stay. A capped list of a read (R9 `interpretations`, R15 `campaign.interpretations` and `actions`, R18 `catalogs`, `brands`, `products`, `topics` and `markers`, R19 `ranking_assessments`) stays a list: the values of its items other than the identity keys become unreadable first, and an item leaves the list, oldest first, only when that is not sufficient. The count does not change, and the truncated flag is set after the budget: true when the list holds fewer items than the count. Only stored data that no command admits can need this: every S12 command refuses a body string with U+0000 or with a lone surrogate, with 400 `invalid_request` and the reason `invalid_brief` (R1, R2), `invalid_selection` (R6) or null (the other commands), and saves nothing.

R9 returns the exact brief `document`, the `executable_profile` (null for a legacy brief), the version, the author and `current_brief_version`. It lists the newest 20 interpretation outcomes, newest first, with `interpretation_count` and `interpretations_truncated`. R9 returns `original_input` in full. R9 also returns `interpretation_route` `{status, execution_mode, reason}`: the current server state of the interpretation model route, `configured` with `simulated` or `provider`, or `unavailable` with its owner code. It is not a saved value, so a restart with another configuration changes it. R12 returns the saved `configuration` `{model, model_version, method_version, schema_version, execution}`, the cost `operation_id` and the `usage` token counts of the interpretation; each is null when the attempt saved none (for example, `model_route_unavailable`). R14 returns one page of the saved selection in rank order, the producer, the `method_label` (`automated_deterministic_unranked`, `automated_model_ranked`, `human_curated` or `unrecorded`), `selection_summary`, `coverage_assessment`, the ranking assessment, `source_shortlist_id`, `successor_shortlist_ids`, `current_shortlist_version` and `disposition`. `disposition.task` is null unless a discovery task exists; else it is `{execution_state, outcome, reason}` from `AcquisitionTasks.read`: the execution state (`queued`, `running`, `waiting`, `recoverable` or `completed`), the outcome (null while there is none) and the progress or failure code. The query keys are `synthetic`, `cursor` and `limit`, each at most one time. `limit` is 1 to 23 (default 20). `cursor` is the `next_cursor` of the previous page: the rank index (0 to 2,147,483,647) of its last item. `selected_count` counts all selected items, and `next_cursor` is null on the last page. A page holds at most `limit` items, and fewer when the next item would make the response larger than 1,048,576 bytes. A page always holds at least one item. When a page stops early, `next_cursor` is the rank index of its last item, so the next page starts at the first item that it did not hold. With the largest valid input, one item and the page header always fit in 1,048,576 bytes. R14 sends the criteria one time, as `data.criteria` at the top of each page, in the same item shape as R13: `{criterion_id, label, kind, value, required, operator, unknown_handling, importance}`. `data.executable_profile` holds the other profile keys and no `criteria`. Each `rationale` item refers to a criterion by its ID: `{criterion_id, state, review_status, acknowledged}`, in criteria order. `acknowledged` is true when the revision acknowledges the unknown criterion. `gaps` and `acknowledged_unknowns` hold no `criterion:<id>` code; the judgment with that ID and the state `unknown` states that gap. The full unknown list of an item is its `gaps`, then `criterion:<id>` for each judgment with the state `unknown`. Each selected item has `gaps`, and `gaps` always holds `fees` and `audience_geography` while the item is available. R13 sends the criteria one time at the top of the page. Each candidate item refers to a criterion by its ID and has one judgment for each criterion: `satisfied`, `not_satisfied_on_evidence` or `unknown`.

R13 and R14 also return `result_statement`, with the ten keys `decision`, `population`, `market_coverage`, `source_coverage`, `time_window`, `method_versions`, `evidence`, `uncertainty`, `freshness` and `limits`. `limits` always holds `bounded_current_knowledge`, `no_audience_fee_or_sales_evidence`, `no_creator_availability`, `no_campaign_effectiveness` and `synthetic_support_excluded`, and `unranked_order` for the deterministic method. A withdrawn input sets the values that depend on it to null, and the keys stay. Synthetic support never counts in a comparison or a successor that an S12 command makes.

### Commands, receipts and errors

A command body has exactly the four keys `request_id`, `target`, `expected_head` and `payload`. Another key or a missing key gives 400 `invalid_request`. A two-head `expected_head` is `{"brief_version": int, "shortlist_version": int}`. Each head is an integer from 1 (`brief_version`) or 0 (`shortlist_version`) to 9,007,199,254,740,991, the largest integer that the client reads exactly. A head outside that range, or a head that is not an integer, gives 400 `invalid_request` and saves nothing. No body field selects an actor, a producer, a model, a provider, a cost control or an acquisition authority. A payload with `include_synthetic` gives 400 `invalid_request`; every S12 command uses `include_synthetic=False`.

- R4, R5 and R8 select the interpretation explicitly: `interpretation_id` null uses the human profile, and an ID uses that succeeded interpretation of the same current brief. Nothing selects an interpretation by default.
- R5 `payload.method` is required and is `deterministic` or `ranked`. Another value, `null` or no key gives 400 with the reason `invalid_recommendation_method`. The server has no default method. R8 uses the saved method of the original shortlist.
- R6 refuses a selection whose `support_ids` or `acknowledged_unknowns` holds the same string more than once, with 400 `invalid_request` and the reason `invalid_selection`, before any owner call, and saves nothing.
- R6 saves only when `payload.confirmed` is `true`. Without it, R6 gives 400 with the reason `human_review_acknowledgement_required` and saves nothing. When the configured reviewer is not a human actor, R6 gives 503 `configuration_required` with the reason `human_action_required`. No S12 route lets an agent or an automation caller set `confirmed`. S12 adds no agent tool.

A command with a new `request_id` saves one record and returns 200 with `kind: "command"` and a `receipt`. A receipt holds only IDs, versions, statuses and codes. The same `request_id` with the same body returns the original receipt with `receipt.status: "duplicate"`, also after a restart. It makes no new assessment, model call or task admission. The same `request_id` with a changed body gives 409 `conflict` with a `*_request_conflict` reason. The body is the `target`, the `expected_head` and the `payload`, so a replay with another head is a changed body. One request ID names one command in the workspace. When another command, the other R5 method or another campaign holds the `request_id`, the command gives 409 `conflict` with the request-conflict reason of the command that was sent, before any head check, model call or write: R1 and R2 `campaign_request_conflict`, R3 `criteria_interpretation_request_conflict`, R4 `comparison_request_conflict`, R5 `shortlist_request_conflict` (`deterministic`) or `ranking_request_conflict` (`ranked`), R6 and R7 `shortlist_request_conflict`, R8 `campaign_regeneration_request_conflict`. Only the same command with the same body is a replay. A stale `expected_head` gives 409 `conflict` with the reason `brief_version_conflict` or `shortlist_version_conflict`, and the integers `error.expected_head` (the sent value) and `error.current_head` (the current value). A refused command changes no row.

| Row | Receipt |
| --- | --- |
| R1 | `status` (`created` or `duplicate`), `campaign_id`, `brief_id`, `brief_version` |
| R2 | `status` (`revised` or `duplicate`), `brief_id`, `brief_version` |
| R3 | `status` (the interpretation status), `interpretation_id`, `reason` |
| R4 | `status` (`prepared` or `duplicate`), `comparison_id` |
| R5 | Deterministic: `status` (`generated` or `duplicate`), `shortlist_id`, `version`, `disposition`. Ranked: `status`, `assessment_id`, `shortlist_id`, `version`, `reason`, `disposition`; a ranked status other than `succeeded` saves no shortlist |
| R6 | `status` (`confirmed` or `duplicate`), `shortlist_id`, `version` |
| R7 | `disposition` |
| R8 | `status`, `regeneration_request_id`, `successor_shortlist_id`, `reason`, `disposition` |

Each error of a request whose method and path match an S12 route has `error.reason`: one code of [the closed list](#campaign-reasons) or null. The error codes and the client registry do not change. The mapping is:

- 404 `not_found`, retry `same-read`: each owner code that ends in `not_found`. The reason is the code when it is in the list, else null (for example `knowledge_catalog_not_found` for an unknown `catalog_id`).
- 409 `conflict`, retry `new-human-request`: the head conflicts, the `*_request_conflict` reasons, `campaign_regeneration_unavailable` and `comparison_support_changed`.
- 409 `conflict`, retry `exact-local-resume`: `ranking_in_progress_or_uncertain`.
- 400 `invalid_request`, retry `new-human-request`: each listed `invalid_*` reason and the listed brief and selection reasons. An owner code that starts with `invalid_` and is not in the list gives the reason null.
- 503 `configuration_required`: `human_action_required`, `automation_action_required` and `campaign_task_authority_required`.
- 503 `unavailable`, retry `same-read`, reason null: a database error and each other owner code.

The client maps each reason through one finite map (`REASON_TEXT`) with EN and KO text. An unknown reason shows the `unavailable` text. A refusal of the transport layer before the router (Host, Origin, body length, media type, unreadable body) also has `error.reason` (null) when an S12 route has the same method and path. A refusal on another path keeps its exact error object.

### Campaign reasons

The closed reason list is `smi_review.decisions.faults.REASONS`:

- Not found: `brief_brand_not_found`, `campaign_not_found`, `campaign_brief_not_found`, `criteria_interpretation_not_found`, `comparison_not_found`, `shortlist_not_found`, `ranking_assessment_not_found`, `campaign_discovery_completion_not_found`, `campaign_regeneration_not_found`, `completion_event_not_found`.
- Conflict: `brief_version_conflict`, `shortlist_version_conflict`, `campaign_request_conflict`, `criteria_interpretation_request_conflict`, `comparison_request_conflict`, `shortlist_request_conflict`, `ranking_request_conflict`, `campaign_regeneration_request_conflict`, `campaign_regeneration_unavailable`, `comparison_support_changed`, `ranking_in_progress_or_uncertain`.
- Brief bounds and brief validation: `invalid_brief`, `invalid_brief.catalog_id`, `invalid_brief.brand_id`, `invalid_brief.objective`, `invalid_brief.target_market`, `invalid_brief.product_ids`, `invalid_brief.platforms`, `invalid_brief.criteria`, `invalid_brief.criterion`, `invalid_brief.criterion_id`, `invalid_brief.criterion_label`, `invalid_brief.criterion_kind`, `invalid_brief.criterion_value`, `invalid_brief.criterion_policy`, `invalid_brief.known_accounts`, `invalid_brief.known_account`, `invalid_brief.known_account_platform`, `invalid_brief.known_account_namespace`, `invalid_brief.known_account_kind`, `invalid_brief.known_account_native_id`, `invalid_brief.context`, `invalid_brief.original_input`, `invalid_brief.window_order`, `invalid_brief_window`, `brief_window_requires_timezone`, `brief_product_scope_invalid`, `duplicate_brief_criterion`, `duplicate_known_account`.
- Other request validation: `invalid_campaign_request_id`, `invalid_expected_brief_version`, `invalid_shortlist_version`, `invalid_selection`, `invalid_selection_support`, `invalid_selection_unknowns`, `invalid_selection_order`, `invalid_recommendation_method`, `invalid_regeneration_request_id`, `invalid_interpretation_cursor`, `invalid_comparison_cursor`, `duplicate_selected_account`, `selection_not_in_comparison`, `selection_reason_or_support_unavailable`, `selection_requires_relevance_support`, `selection_unknowns_not_acknowledged`, `selection_requirement_not_met`, `selection_support_not_permitted`, `criteria_interpretation_not_executable`, `human_review_acknowledgement_required`.
- Configuration: `human_action_required`, `automation_action_required`, `campaign_task_authority_required`.

### Decision limits

- History pages (R10, R11, R17 and R19): `limit` is from 1 to 50, default 20, newest first. The R10 and R11 `cursor` is the decimal version of the last item, an integer from 1 to 2,147,483,647. The R17 `cursor` is the ID of the last interpretation of the same brief. The R19 `cursor` is the ID of the last comparison of the same campaign; another comparison ID gives 400 with the reason `invalid_comparison_cursor`.
- Lists inside a read have a cap and a count: R9 and R15 list 20 interpretations, R15 20 actions, R18 50 catalogs (`catalog_count`, `catalogs_truncated`) and 50 brands, products, topics and markers of one catalog (`brand_count`, `product_count`, `topic_count`, `marker_count` and the truncated flag of each), and R19 the 20 newest ranking assessments by record time (`ranking_assessment_count`, `ranking_assessments_truncated`). Each truncated flag is true when the list holds fewer items than its count, after the reply budget. R18 gives `default_catalog_id`: the configured default catalog, else the first registered catalog, else null. R18 gives `catalog_id`: the catalog of the `catalog_id` query key, else the default catalog when it is registered, else null with empty lists. An unknown `catalog_id` is 404 `not_found`, and a stored catalog that the catalog owner cannot read is 503 `unavailable`. A brand item is `{brand_id, name}`, a product item `{product_id, name, brand_id, specificity}`, a topic item `{topic_id, name}` and a marker item `{marker}` (`kana`, `pr_marker`, `qoo10_reference`, the values that the caption rules give). The read sends no alias.
- Comparison pages (R13): `limit` is from 1 to 23, default 20. The `cursor` is the decimal candidate position of the last item, from 0 to 2,147,483,647, the same domain as the other paged reads; a cursor after the last candidate gives an empty page. A current-knowledge comparison has at most 100 candidates. A frozen-dataset comparison can have more, and its pages walk all of them. Each page is at most 1,048,576 bytes. A page holds at most `limit` candidates, and fewer when the next candidate would make the response larger than 1,048,576 bytes. A page always holds at least one candidate. When a page stops early, `next_cursor` is the position of its last candidate, so the next page starts at the first candidate that it did not hold.
- Text cut: governed reads cut each human or source text value to 500 code points. Source-free reads cut to 2,000 code points. The object that holds a cut value lists its key in `truncated_fields`. R9 never cuts `original_input` (at most 20,000 code points). No read cuts an ID, a code or a date: `publication_from`, `publication_to` and the stored `requested_publication_from` and `requested_publication_to` come back unchanged. In R13, each `account_key` field value is cut to 100 code points.
- Brief bounds (R1 and R2): `objective`, `target_market` and each `context` value have at most 2,000 code points. `original_input` has at most 20,000 code points. A criterion `label` and `value` have at most 500 code points, and a criterion `id` has at most 100 code points. `catalog_id`, `brand_id`, each product ID and each known-account field have at most 100 code points, and each platform has at most 50 code points. A brief has at most 50 criteria, 50 product IDs, 10 platforms and 100 known accounts. `context` has only the keys `campaign_dates`, `budget`, `currency` and `audience_detail`. A longer value or list gives 400 with the reason `invalid_brief.<field>`. The API never cuts brief input. R1 and R2 also refuse a brief whose exact read (R9) would pass 1,048,576 bytes with room for the 20 interpretation outcomes that R9 lists, with 400 `invalid_request` and the reason `invalid_brief`, and save nothing (S12-R3-C2). Thus the exact read of every saved brief is at most 1,048,576 bytes.
- Current-knowledge comparisons (R4) keep the scan bound of 5,000 combined metadata or candidate inspections and the limit of 100 support members or accounts.

### Save first, then discovery disposition

R5 saves the shortlist and commits it before the discovery admission. When the admission then fails for any reason, R5 still returns 200 with the saved shortlist and `disposition: {status: "not_recorded"}`. `allowed_actions` then holds `retry_discovery_admission`, and `data.links` holds the R7 path. The disposition statuses are `not_needed`, `refused` (with the stored reason), `submitted` (with `task_id`), `not_recorded` and `not_applicable` (a human revision).

R7 records an admission only when the disposition is `not_recorded`. In every other state it returns 200 with the current disposition and changes nothing. R7 never makes a second admission. A repeated R5, a repeated R7 or both leave one disposition row and at most one task. When the campaign authority of the automation is missing, R7 gives 503 `configuration_required` with the reason `campaign_task_authority_required` and records no disposition.

### Regeneration offer

A coverage discovery task that ends with a usable or partial update gives one completion event. R15 shows the offer: the event and task IDs, the completion kind, `source_shortlist_id`, the current brief and heads, the succeeded interpretations of the current brief, the saved method and the action history. `allowed_actions` holds `accept_regeneration` only while the offer is current and no successor exists. The offer never changes the saved shortlist.

R8 with the current heads saves one successor `generated` shortlist with the saved method of the original. An event has at most one successor. A later R8 of the same event with a new `request_id` and the current heads returns `receipt.status: "duplicate"` with the first `regeneration_request_id` and the same `successor_shortlist_id`. An R8 with old heads gives 409 `shortlist_version_conflict`. A ranked original with no model configuration gives the outcome `blocked`, no successor and no deterministic fallback. The inbox links to the offer screen (`view=offer`).

### Retired legacy routes

After the parity tests, these legacy routes return 404:

| Retired route | Replacement |
| --- | --- |
| `GET /campaigns/new`, `POST /campaigns` | `/?view=new-brief` with R18 (default catalog, catalog choice, brand, product and value choices, starting document, setup guidance) and R1 |
| `GET /campaigns/{id}` | `/?campaign=<id>` (campaign history) with R10, R11 and R19; the campaign detail links to the interpretation screen of the newest brief (`campaigns.openPage`), which has the route state of R9 and the comparison and recommendation actions |
| `GET /campaigns/{id}/edit`, `POST /campaigns/{id}/briefs` | `/?view=edit-brief&campaign=<id>` and R2 |
| `POST /campaigns/{id}/interpretations` | The interpretation screen and R3 |
| `POST /campaigns/{id}/current-comparisons` | The interpretation screen and R4 |
| `POST /campaigns/{id}/recommendations`, `POST /campaigns/{id}/ranked-recommendations` | The interpretation screen and R5 with `method` |
| `GET /comparisons/{id}` | `/?view=comparison&comparison=<id>` and R13; the inspector shows the original source link and marks each caption as translation pending |
| `POST /comparisons/{id}/shortlists` | The curation dialog and R6 |
| `GET /shortlists/{id}` | `/?view=shortlist&shortlist=<id>` and R14 with the discovery task state |
| `GET /inbox/{id}/regenerate`, `POST /inbox/{id}/regenerate` | `/?view=offer&offer=<id>` with R15 and R8 |

The frozen-dataset comparison stays. Its form moves to the legacy page `GET /campaigns/{id}/dataset-comparison`. `POST /campaigns/{id}/comparisons` keeps its body and status, and its success redirect goes to `/?campaign=<id>&view=comparison&comparison=<comparison_id>`. The draft save of the legacy curation form is dropped on purpose. R6 saves only confirmed human revisions. An unconfirmed draft stays available only through the owner operation `save_shortlist` and the `smi-ingest save-shortlist` command. The inbox pages keep their routes, and their links go to the new screen URLs. Since S30, `/campaigns/{id}/planning` serves the P1 shell, and the P1 campaign view links to the new screen URLs ([P1](#measurement-and-learning-and-the-p1-screen)). S13 replaces the task pages with the task screen T1 ([task routes retired by S13](#task-routes-retired-by-s13)). The inbox offer link opens `/?view=offer&offer=<event_id>`. The campaign history screen links to the task form, the P1 campaign view and the dataset-comparison page.

### Developer checks

Run these commands from the repository root. The first command runs the shared static checks, which include the docs freshness check. The second command checks the EN and KO catalogs and the reason map. The third command runs the Node tests of the decision screens.

```bash
uv run --locked python tools/check.py --static
node tools/check_client.mjs
node --test tests/client/decisions.test.mjs tests/client/decisions-catalog.test.mjs
```

The database tests of the S12 routes are in `tests/test_decisions_commands.py`, `tests/test_decisions_history.py` and `tests/test_decisions_regeneration.py`. They need the test PostgreSQL of [development](development.md).

## Run the application

Start PostgreSQL and load the offline inputs one time:

```bash
docker compose up -d --wait postgres
uv sync --locked
uv run smi-ingest migrate
uv run smi-ingest import-snapshot examples/curated/jp-kbeauty-tiktok-2026-10-05/snapshot-manifest.json
uv run smi-ingest register-catalog examples/catalogs/beauty-v1.json
uv run smi-review --actor local-marketer
```

Open `http://127.0.0.1:8765`. To use a different local port, use `--port`. `SMI_DATABASE_URL` and `SMI_DATABASE_SCHEMA` select an existing local database and schema, as in the ingestion CLI. The server start does not migrate, import or contact a source. If the setup is missing, the application shows a visible setup or error state. The preparation uses deterministic caption rules and sends no provider or model request.

The server binds only to `127.0.0.1`. The named reviewer is trusted local application context. It is not a login to a hosted account. Human actions use that actor, which the server configures. Caption and comparison preparation uses a separate automation actor. Browser input cannot supply the actor identity or kind, and it cannot directly set the persisted confirmation status.

## Marketer workflow

The steps below describe what the marketer (the end user) does in the browser and what the system does in response. The marketer starts at `/`, selects a campaign in the index and opens its detail. Below the detail, the [decision screens](#decision-screens) show the campaign history, the brief, the comparison, the shortlist and the regeneration offer. The brief in step 1 uses these marketing terms:

- The objective is the result that the campaign must get, for example more sales.
- The target market is the geographic market that the campaign addresses.
- The audience is the people who follow or view a creator.
- A handle is the account name on a platform. The account owner can change it.

1. **Create a brief.** On the brief form (`view=new-brief`), the marketer chooses a registered catalog, the brand and products, the objective, the target market, the platforms and the visible criteria. A brief for a full brand can have an empty product list. Optional dates, budget, currency and audience detail stay human inputs or unknowns. For known accounts, the marketer must give the exact platform, namespace and native IDs, not mutable handles.
2. **Prepare a comparison.** On the interpretation screen, the marketer can select a succeeded interpretation with **Use this interpretation**, or keep the human criteria. Then **Compare current knowledge** prepares a comparison of the current knowledge for the exact brief. For a loaded frozen dataset, the legacy page `GET /campaigns/{id}/dataset-comparison` prepares a new rule-based knowledge run and a comparison, and then opens the comparison screen. Request identities make retries safe. The screen shows the method, the preparation time and the retrieval bounds.
3. **Inspect account support.** The screen shows the origin of each candidate relative to the campaign: known, retrieved or both. The criterion judgments separate literal support, contradicted exclusions and unknowns. The marketer opens the evidence inspector with **Inspect the evidence** to examine the original permitted captions, the highlighted supported spans, the source links, the publication and capture dates, the capture age and the acquisition lineage. The support-reference details show the exact observation and assertion IDs. External sources are links, and the application does not embed or fetch them.
4. **Recommend and save.** The marketer chooses the method, deterministic or ranked, and selects **Recommend and save**. The server saves a generated shortlist at once and then records the discovery disposition. The shortlist screen shows the method, the producer, the support, the gaps and the coverage.
5. **Curate and confirm (optional).** From a saved shortlist, **Curate this shortlist** opens the curation dialog on the comparison screen. The marketer selects accounts, puts them in order and writes a human reason for each inclusion. The marketer cites relevance support and acknowledges each recorded unknown. The explicit confirmation of the reviewer is necessary for the save. The store also enforces current support, required criteria and expected versions, and a change to browser controls does not bypass those checks. A confirmed empty selection records a deferral.
6. **Reopen or revise.** The campaign history lists every brief version and every saved shortlist revision. A saved shortlist keeps the exact brief, the selected account set, the producer or reviewer, the time and the references. After the marketer revises the brief, the marketer must prepare a new comparison or recommendation before the next shortlist save. Older records stay available in the history.

Catalog reference values identify the meaning that a criterion requests. A mention of a product family does not show a variant (for example one shade of a cosmetic product). `script_evidence` with `kana` does not show Japanese language or the geography of the audience. Under this method, fees, availability, sales effectiveness (how much a promotion increases sales) and the complete account history stay unknown. The application labels human reason text as human supplied, not as independently verified.

Translations and language adjudication are pending. The application shows the original texts and a provisional status. It does not imply a translator or validated Japanese-original semantics. A separate evaluation examines the actual usefulness to marketers.

## Independent investigation and campaign planning

Open **Investigations**. It is not necessary to start a campaign first. Save the scope (product, topic, market and platform) and the optional constraints on publication and language. Choose a dataset and prepare a pinned snapshot insight. An insight is a versioned finding that answers an investigation, with its evidence, times and coverage limits. Findings show the counts of distinct posts and accounts, the literal support, the original captions and the limits.

The scope and answer history stays after a restart. If the system cannot assess a language requirement, the page shows this requirement and does not silently ignore it. If the support for a finding is unavailable, the page also withholds the aggregate matching counts. See [monitoring](monitoring.md).

From the campaign history, the link **Measurement plans and decision notes** opens the P1 campaign view at `/campaigns/{id}/planning` ([P1](#measurement-and-learning-and-the-p1-screen)). A measurement plan is a proposal for how to measure the objective of the campaign. A proposed plan pins the current brief and a relevant saved shortlist. It records the source and owner, the product, listing and currency, the period and baseline, the matching and attribution, and the gaps. Attribution assigns a result, for example a sale, to the campaign or the content that caused it. A decision note records human feedback for any relevant historical shortlist, also for a generated revision that has no human review.

Plans stay proposed and have no outcomes (measured campaign results). Notes inherit the policy of the selected source. Separate expected version heads and request IDs protect both histories. P1 saves plans through LC1 and notes through LC2. See [planning](planning.md).

## Optional shortlist curation

Curation means that a human selects and orders the accounts of a shortlist. On a saved generated or human shortlist, **Curate this shortlist** opens the curation dialog of its comparison (`view=comparison` with `comparison` and `shortlist`). In the dialog, the marketer does these steps:

- Select accounts.
- Put the selected accounts in order.
- Write the human reasons.
- Cite permitted relevance support.
- Acknowledge the declared unknowns.
- Confirm the review.

**Save the confirmed shortlist** sends R6 (`POST /api/v1/shortlists/{shortlist_id}/curations`) with the source shortlist ID in the path, the retry identity and the expected source head. The order of `selections` sets the saved positions. The save creates an attributed human successor with the method label `human_curated`. It does not change the original recommendation, and it calls no model and no source. R6 has no draft save. If a user reopens an older source, the dialog does not change its target to the current head. A stale save gives 409 and keeps the selection, the reasons and the request ID. The application withholds unavailable or purged reasons from saved shortlists and from error states. A saved curation links to its source revision.

Existing human records without a source or an order keep their historical meaning.

## Save, failure and support behavior

Commands and forms carry a stable request ID and the expected prior version. After a successful command, the screen opens the saved database record. A retry returns the original revision. A stale or changed request fails visibly. A recoverable error in a brief or a selection keeps the submitted edits and their original expected version, so a conflict cannot silently become an overwrite. Before a successor save, open the campaign history to examine the current head.

Pages and governed reads use the current display-policy readers. If candidate support is denied or superseded, the page withholds captions, copied explanations and saved reasons. A retention withdrawal purges copies through campaign and knowledge reconciliation. If support is unavailable, an error page also withholds submitted reasons that depend on the source. Selected references, the saved order and producer metadata stay. A recovery of permission does not reconstruct purged explanations.

The [campaign contract](campaigns.md) defines the durable invariants for policy and versions.

The server accepts only its loopback Host, same-origin writes and its CSRF token in the form or the header. Form requests and versioned JSON requests have bounded body and field counts. The server escapes data for HTML and limits source links to HTTP(S). Responses use `no-store` and a restrictive content policy. Static routes serve only bundled CSS and JavaScript.

A server restart rotates the form token. To get a new form, reopen the saved record. These are local application boundaries. Remote hosting and authentication are not implemented.

Responses use `Referrer-Policy: same-origin`. With this policy, same-origin form submissions keep the Origin that the server requires, and external navigation gets no referrer. With `no-referrer`, the browser serializes the origins of non-CORS form POSTs as `null` under the [Fetch Origin-header algorithm](https://fetch.spec.whatwg.org/#append-a-request-origin-header). The server continues to reject null and foreign origins. They are not exceptions to the same-origin check. After a change to the server policy, reload the forms to get the current document policy and token.

An HTTP boundary error tells the user that the server did not save the request. It gives two recovery actions: **Open campaign workspace** and **Create a brief**. These links use the loopback address that the server configures. They do not depend on the submitted Host, Origin, Referer or path values. The server does not reflect rejected form contents, and it does not resubmit them automatically.

## Implemented routes and ownership

| Route | Purpose |
| --- | --- |
| `GET /proposals/new`, `POST /proposals` | Supply an immutable scope (purpose, intent, subject, search and configuration) before acquisition; the save redirects to the A1 address |
| `GET /proposals`, `GET /proposals/{id}`, `GET /knowledge/answers/{id}/enrichment/new`, `GET /assistant-enrichments/{id}` | Shell with the A1 screen: proposal list, scope review, approval, submission and the journey ([A1](#research-proposals-and-the-a1-screen)) |
| `GET /costs`, `GET /costs/{id}`, `GET /tasks/{id}/costs` | Shell with the S1 spending screen: the overview with the scope selection, the operation view and the task view ([S1](#spending-and-the-s1-screen)). An unknown, foreign or malformed ID also gets the shell (HTTP 200), and the screen shows the not-found text |
| `GET /inbox`, `GET /inbox/{id}` | Shell with the inbox screen N1: the list of the task completions and the monitoring alerts, the view of one event and the email channel ([N1](#inbox-and-email-channel-n1)). An unknown or malformed ID also gets the shell (HTTP 200), and the screen shows the not-found text |
| NR1 to NR3: `GET /api/v1/inbox`, `GET /api/v1/inbox/{event_id}`, `GET /api/v1/notifications/channel` | S29 inbox and channel reads ([N1](#inbox-and-email-channel-n1)) |
| NC1 to NC3: `POST /api/v1/inbox/{event_id}/attention`, `POST /api/v1/notifications/channel`, `POST /api/v1/notifications/deliveries/{delivery_id}/reissue` | S29 read state, channel and send-again commands ([N1](#inbox-and-email-channel-n1)) |
| `GET /knowledge/questions`, `GET /knowledge/conversations/{id}`, `GET /knowledge/answers/{id}` | Shell with the conversation screen: the rail, the log, the composer, the sources of each turn and the standalone answer ([conversations](#conversations-and-the-k1-screen)). An unknown or malformed ID also gets the shell (HTTP 200), and the screen shows the not-found text |
| CR1 to CR4: `GET /api/v1/conversations`, `GET /api/v1/conversations/{conversation_id}`, `GET /api/v1/conversation-turns/{turn_id}`, `GET /api/v1/answers/{answer_id}` | S15 conversation reads ([K1 reads](#k1-reads)) |
| CC1 to CC6: `POST /api/v1/conversations`, `POST /api/v1/conversations/{conversation_id}/turns`, `POST /api/v1/conversation-turns/{turn_id}/answer`, `POST /api/v1/conversation-turns/{turn_id}/cancellation`, `POST /api/v1/conversations/{conversation_id}/draft`, `POST /api/v1/conversations/{conversation_id}/deletion` | S15 conversation commands ([K1 commands](#k1-commands)) |
| `GET /tasks`, `GET /tasks/{id}` | Shell with the task screen T1: the filtered task list and the timeline of one task ([T1](#task-screen-t1)). An unknown or malformed task ID also gets the shell (HTTP 200), and T1 shows the not-found text |
| `GET /campaigns/{id}/tasks/new`, `POST /campaigns/{id}/tasks` | Configured campaign task submission. The POST redirects (303) to `/tasks/{id}` |
| `GET /api/v1/tasks`, `GET /api/v1/tasks/{task_id}`, `GET /api/v1/tasks/{task_id}/events`, `GET /api/v1/tasks/{task_id}/lineage` | S13 task reads TR1 to TR4 ([task reads](#task-reads)) |
| `GET /knowledge/search`, `POST /knowledge/search`, `GET /knowledge/results/{id}` | Bounded knowledge query and exact saved support under the current display policy |
| `GET /knowledge/publications`, `GET /knowledge/publications/{id}` | Committed publication metadata and exact permitted support |
| `GET /` | Shell with the client campaign index, campaign detail, evidence inspector and [decision screens](#decision-screens); the `campaign`, `candidate`, `view`, `brief`, `interpretation`, `comparison`, `shortlist` and `offer` query keys select the open screens |
| `GET /api/v1/campaigns` | Source-free keyset page of campaign heads and input counts |
| `GET /api/v1/campaigns/{campaign_id}` | Source-free campaign detail with the candidates of each comparison |
| `GET /api/v1/evidence/candidates/{candidate_id}` | Governed inspector read of one comparison candidate |
| `POST /api/v1/preferences/locale` | Save the locale preference of the local actor |
| `GET /api/v1/source-capabilities`, `GET /api/v1/source-capabilities/{route_id}` | Source-free capability entries and readiness facets of the installed source routes |
| `GET /knowledge/graph` | Shell with the graph screen ([knowledge graph](#knowledge-graph)). `GET /knowledge/graph/{id}` answers 303 to `/knowledge/graph?search=<canonical UUID>` |
| GC1: `POST /api/v1/graph/searches` | Save a graph search ([knowledge graph](#knowledge-graph)) |
| GR1: `GET /api/v1/graph/searches/{search_id}` | Source-free header of a saved graph search |
| `GET /api/v1/graph/searches/{search_id}/pages` | Governed seed or branch page of a saved graph search |
| R1 to R8: `POST /api/v1/campaigns`, `POST /api/v1/campaigns/{campaign_id}/briefs`, `POST /api/v1/campaigns/{campaign_id}/interpretations`, `POST /api/v1/campaigns/{campaign_id}/comparisons`, `POST /api/v1/campaigns/{campaign_id}/recommendations`, `POST /api/v1/shortlists/{shortlist_id}/curations`, `POST /api/v1/shortlists/{shortlist_id}/discovery-admission`, `POST /api/v1/regeneration-offers/{event_id}/accept` | S12 campaign decision commands ([decision routes](#decision-routes)) |
| R9 to R19: `GET /api/v1/briefs/{brief_id}`, `GET /api/v1/campaigns/{campaign_id}/briefs`, `GET /api/v1/campaigns/{campaign_id}/shortlists`, `GET /api/v1/interpretations/{interpretation_id}`, `GET /api/v1/comparisons/{comparison_id}`, `GET /api/v1/shortlists/{shortlist_id}`, `GET /api/v1/regeneration-offers/{event_id}`, `GET /api/v1/regenerations/{request_id}`, `GET /api/v1/briefs/{brief_id}/interpretations`, `GET /api/v1/brief-options`, `GET /api/v1/campaigns/{campaign_id}/comparisons` | S12 campaign decision reads |
| `GET /campaigns/{id}/dataset-comparison`, `POST /campaigns/{id}/comparisons` | Legacy frozen-dataset form: prepare rule-based knowledge and a comparison, with optional explicit selection of a visible saved interpretation. The success redirect opens the comparison screen |
| `GET /investigations`, `GET /investigations/new`, `POST /investigations` | List of independent investigations, and scope creation by a human |
| `GET /investigations/{id}`, `GET /investigations/{id}/edit`, `POST /investigations/{id}/scopes` | Scope and answer history, and a revised question |
| `POST /investigations/{id}/insights`, `GET /insights/{id}` | Rule-based snapshot preparation and permitted finding panels |
| `GET /learning`, `GET /campaigns/{id}/planning`, `GET /learning/packets/{id}` | Shell with the P1 measurement and learning screen: the campaign list and packets, the campaign view with plans, notes and packet export, and the packet preview ([P1](#measurement-and-learning-and-the-p1-screen)). An unknown, foreign or malformed ID also gets the shell (HTTP 200), and the screen shows the not-found text. `POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` are retired (404, no row) |
| LR1 to LR5: `GET /api/v1/learning/campaigns/{campaign_id}`, `GET /api/v1/learning/campaigns/{campaign_id}/plans`, `GET /api/v1/learning/campaigns/{campaign_id}/notes`, `GET /api/v1/learning/packets`, `GET /api/v1/learning/packets/{packet_id}` | S30 measurement and learning reads ([P1 reads](#p1-reads)) |
| LC1 to LC3: `POST /api/v1/learning/campaigns/{campaign_id}/plans`, `POST /api/v1/learning/campaigns/{campaign_id}/notes`, `POST /api/v1/learning/packets` | S30 plan, note and packet export commands ([P1 commands](#p1-commands)) |

`CampaignStore.campaign_page`, `read_campaign_overview` and the comparison and shortlist metadata in `read_campaign` give navigation without copied reasons. `KnowledgeStore.list_catalogs` lists human configuration. `EvidenceSetReader.list_sets` lists dataset metadata, and by default it excludes synthetic data. Each interface checks the configured workspace. The application does not query or write the tables of another module.

The HTTP boundary returns these responses:

- Visible validation errors.
- `409` for version or request conflicts.
- `404` for missing records.
- Sanitized `503` for database or setup failures.
- `403` for Host or origin failures.
- `413` or `415` for oversized or unsupported request bodies.

The checks of the domain store stay authoritative after every command and every form submission.

The brief form (R1 and R2) saves optional original prose from the marketer together with stable structured criteria. The interpretation screen (R9) and the brief history (R10) reopen the exact saved executable profile, the brief ID and version, the criteria policies, the installed caption method, the unranked order and the descriptive coverage versions. Prose and structured needs stay human input. Without source support, the audience, the commercial terms and the sales stay unknown. A stale revision gives 409 and the form keeps the submitted prose, the criterion IDs and the retry and version context. A historical brief from before profiles existed reports visibly that no profile was recorded.

See the [campaign profile contract](campaigns.md#implemented-briefs-and-actors).

## Accepted future application surfaces

The [campaign decision screens](#campaign-decisions) are installed. They show the deterministic or bounded model order, the KB support, the rationale, the unknowns and freshness, the exact attribution, the discovery disposition and the explicit regeneration offer. Simulated verification does not establish live receipts or human usefulness. Human review of these screens in a browser stays with S25/S35.

The installed assistant accepts free-form KB questions, as the sections below describe. A saved gap can generate a fixed purpose template for review and approval. The template has an exact keyword, subject and time scope that a human supplies. Supplied proposals keep their separate surface. Approval occurs before task submission, and the server binds the scope of the approval.

Show the acknowledgment, the status and the completion notifications. Answers use published knowledge, not raw tool responses that the system fetched recently. Pauses at the spending ceiling and partial or failed ingestion are visible, independently of the approval state.

The installed surfaces for bounded X volume alerts and provisional quality-controversy alerts (alerts about a possible public dispute about product quality) show the original window support, the method and model configuration, the history and the uncertainty. Bounded investigations of existing KB context are installed for these two methods. The provisional semantic shift alerts (S24) have the same surfaces and the same investigation. Richer explanations stay future work. A graph explorer searches, filters and traverses permitted entities and relationships, with source details.

A pipeline and lineage view connects tasks, attempts, runs, failures, observations, transformations, KB publications and attributable cost information. The bounded graph, the task screen T1 with its event timeline and the task lineage inspector are installed. Broader exploration stays target behavior.

## Offline acquisition submission and status

To configure supplied-reference fixture JSON, start with `smi-review --offline-manifest examples/synthetic/json-manifest.json`. For bounded offline keyword discovery, use `examples/synthetic/keyword-discovery-manifest.json`. The campaign history screen (`/?campaign=CAMPAIGN_ID`) links to `/campaigns/CAMPAIGN_ID/tasks/new`. The form shows the exact current brief, the configured references, the digest and the limits. `POST /campaigns/CAMPAIGN_ID/tasks` accepts only the purpose, the request identity and the current brief. The server constructs its named human actor and the campaign origin.

The server rejects supplied origin, actor, approval or collector fields. The existing Origin, Host and CSRF protection applies. A submission redirects immediately to `/tasks/TASK_ID` and does not fetch anything. After a recoverable validation, request or version error, the form shows the escaped purpose and the original request identity again. A stale form keeps its recognized historical campaign brief and links to the current brief for a new submission. If the brief is not recognized, the server replaces it with the current scope that it reads, and it shows a visible error.

Submitted origin, actor, approval and route fields never become hidden authority.

`/tasks` shows one page of the workspace tasks through TR1: 25 tasks by default, newest first, with filters and a next-page control. `/tasks/TASK_ID` shows the task state, the progress timeline, the task facts and the links. Both stay available after a restart, without configured route access. [The task screen T1](#task-screen-t1) gives the details.

To execute at most one admitted task, run `smi-ingest run-offline-task TASK_ID` separately. Published source values reopen through the current policy. T1 holds no copied source text. To recover interrupted committed work, repeat the same worker command with the same task ID. The execution metadata separates queued, running, recoverable, waiting and completed ownership, independently of the committed phase. Waiting progress shows its sanitized reason and shows if a resume is safe.

If many workers compete, each task keeps one owner, and other tasks progress independently. A disconnected worker cannot commit late local effects. **Inbox** reopens one durable completion for each terminal task at `/inbox` or `/inbox/EVENT_ID`. It separates usable, partial, no-update and failure results, the historical publication coverage and the current permitted support. It withholds unavailable publication links, but the task history stays navigable. It stores no copied source wording or purpose text.

Migration and reconciliation cover older terminal tasks. The optional email channel sends source-free messages about these events ([N1](#inbox-and-email-channel-n1)). Configured synthetic monetary admission shows the waiting reasons and the allowance in the task progress. **Costs** shows the separate source-free synthetic accounting below. See [the owning task contract](tasks.md).


**Proposals** opens the list and the form for supplied proposals. A save of the purpose, the intent (refresh, fill or expansion) and the subject and search fields commits an immutable revision. This revision has the configured fixture route, the exact references and the limits, and the save submits no task. `/proposals/ID` visibly reopens the workspace, the proposer, the scope digest and the bounds. The search scope can extend outside the scheduled keywords. The supplied-reference capability reports why keyword discovery is unavailable.

With the keyword fixture capability, the form needs one caption query, exact subjects and explicit inclusive and exclusive publication timestamps. Before approval, the review shows the saved method, scope and configuration. When a query route is configured, the campaign task form links to this explicit proposal journey. See [the discovery contract](tasks.md#bounded-offline-keyword-discovery).

The A1 screen reviews the saved proposal. The approval (AC2) needs the displayed scope digest and an explicit confirmation. The named human of the server must have its configured approver role. The submission (AC3) is a separate command with the saved approval. Model text and submitted origin, actor or scope fields give no authority. Identical retries are safe. After a restart when only the approval exists, A1 offers the submission. A saved approval cannot create a second task with a new request ID. See [A1](#research-proposals-and-the-a1-screen).

After a restart, A1 and the task screen keep the exact attribution and the links in both directions, without route configuration. A materially different scope needs a new proposal and a new approval. A recoverable proposal error keeps these values in editable fields: the escaped purpose, the intent, the subjects, the searches, the discovery time window and the request identity. An approval or submission error keeps the request ID of the A1 command for an exact retry. The server derives the CSRF token and the authority.

Saved conversations are installed (S15, see [conversations](#conversations-and-the-k1-screen)). Each turn answer is a bounded extractive selection. Fluent synthesis, generated factual prose, streaming and inferred executable scope stay future work.


## Spending and the S1 screen

S26 replaces the legacy cost pages with the S1 screen. `GET /costs`, `GET /costs/{id}` and `GET /tasks/{id}/costs` serve the shell `views.spending_shell` (`[data-spending]` with `data-spending-view` `overview`, `operation` or `task` and the ID attribute of the view). The shell reads the path segment with `uuid.UUID`, so an uppercase, braced, 32-hex or `urn:uuid:` spelling gives the canonical lowercase ID. Another segment stays escaped, and the screen shows the not-found text without a read. The page titles stay "Usage and costs", "Cost detail" and "Task costs". `/costs/`, `/costs/{id}/`, `/tasks/{id}/costs/` and `HEAD` keep the statuses that they had before S26. The shell holds no cost value.

| Route | Result |
|---|---|
| `GET /api/v1/spending` (SR1) | The trusted definitions with their state and allowance, the other stored scopes and `spending_operator` |
| `GET /api/v1/spending/operations` (SR2) | Pages of operation summaries of all scopes, newest first (`scope`, `cursor`, `limit` 1–100, default 25) |
| `GET /api/v1/spending/operations/{operation_id}` (SR3) | One operation with its entries, reconciliations, meter recoveries, unresolved identities, allowance view and result statement |
| `GET /api/v1/spending/tasks/{task_id}` (SR4) | The newest 100 operation summaries of one existing task and the allowance view of each scope |
| `POST /api/v1/spending/scopes` (SC1) | Select one named trusted definition (spending operator only) |

[Usage and spending control](costs.md#the-s1-reads-and-the-scope-selection) gives the fields, bounds, reasons and the SC1 check order.

The overview view shows each definition with its state, its allowance and its result statement, the other stored scopes and the first SR2 page with **Load more**. The scope form shows only for the spending operator: one choice of a definition with `can_configure` true, the definition document as read-only text and one submit control. Without the role, the form shows that only the spending operator can select a definition. The operation view shows SR3: the provider and service, the classification, the currency and period, the actor and method, the optional exact task and attempt, the units and versioned rate, and the provenance and time of each measurement. The task view shows SR4 and a link that opens the `task_lineage` inspector (`?lineage=<task_id>`). Each value shows as text through `spendingDisplay`.

The operation view labels synthetic measured amounts with **No commercial charge**. A provider-reported operation shows **Provider-reported usage valued at explicit configured rates. Final commercial charge is not established by this report.** Forecasts, assumptions and declared outstanding commitments have separate amounts. Missing amounts show **Unknown**. Explicit unknown coverage and meter failures stay visible, and they do not change the classification. Controlled metered operations show **Enforced synthetic monetary ceiling**, with the authoritative scope allowance and the status of the one-use operation admission. Forecast and uncontrolled operations show **No enforced monetary ceiling**.

The operation view and the task view show the known charge bounds, the current billing state and the meter health. They give no zero-overshoot guarantee for delayed or unbounded charges. The operation view keeps the original entries, the named final reconciliations, the unresolved identities and the separate attestations of health recovery. Task waiting progress is historical. An accounting resolution alone does not recover a missing response and does not complete the task.

The one browser form is the S1 scope selection, which records one named trusted definition. There is no rate, ceiling or measurement form and no recovery form, and the screen starts no paid calls or worker execution. Configure and record through the trusted public [accounting operations](costs.md). Migration installs their schema.

The reads go through the shared freshness controller: one key for SR1, one key for each open SR2 page, one for SR3 and one for SR4. The pure reducer `reduceSpending` of `spending-form.mjs` and its `offers` give the form state. An SC1 result that is not known keeps its request ID and body until the operator sends the same request again or discards it.

## Inbox and email channel (N1)

S29 replaces the English inbox pages with the screen N1. `GET /inbox` and `GET /inbox/{id}` serve the shell `views.inbox_shell` (`[data-inbox]` with `data-inbox-view` `list` or `event` and `data-event-id`). The shell reads the segment with `uuid.UUID`, looks up nothing and holds no event value. An unknown or malformed ID gets HTTP 200, and the screen shows the not-found text. `/inbox/{id}` accepts the ID of a task completion event and the notification ID of an alert.

N1 shows one list of the five event owners, newest first, in pages of 25: the task completions and the volume, controversy, engagement and semantic shift alerts. Each event has five separate parts: the outcome, the history, the current availability, the read state and the email. A change of one part does not change another part. A failure of one owner shows a note, and the events of the other owners stay.

| Route | Result |
| --- | --- |
| `GET /api/v1/inbox` (NR1) | One page of events with `next_cursor` and the state of each event owner. The one query key is `cursor` |
| `GET /api/v1/inbox/{event_id}` (NR2) | One event with its deliveries, their attempts and the result statement |
| `GET /api/v1/notifications/channel` (NR3) | The channel state, the addresses, the counts and at most 25 deliveries that need a person |
| `POST /api/v1/inbox/{event_id}/attention` (NC1) | Set one event to `read` or `unread` |
| `POST /api/v1/notifications/channel` (NC2) | Activate the running channel configuration, or disable the channel (notification operator) |
| `POST /api/v1/notifications/deliveries/{delivery_id}/reissue` (NC3) | Plan one new delivery (notification operator) |

NR1 and NR2 are governed reads over the owner metadata of their items. NR3 and each receipt are source-free. Only NR3 gives the sender and the recipient address. When NR3 fails, N1 keeps the last channel values until the maximum display age ends, and then it withholds them and offers no channel command. No reply gives the host, the port, the user name or the credential. A stored value that cannot be read is `{state: "unreadable", code: "inbox_value_unreadable"}`. No read writes a row, and no command opens a connection to a mail server.

A command body is `{request_id, payload}`. The payload of NC1 is `{state}`. The payload of NC2 is `{action, configuration_digest, expected_version}`. The payload of NC3 is empty. An equal repeated request gives the saved receipt with the status `duplicate`. Another body with the same request ID gives 409.

| Reason | HTTP status |
| --- | --- |
| `notification_operator_required` | 503, for NC2 and NC3 |
| `invalid_notification_payload` | 400 |
| `inbox_event_not_found` | 404, for NR2 and NC1 |
| `delivery_not_found` | 404, for NC3 |
| `notification_request_conflict` | 409 |
| `channel_version_changed` | 409, for NC2 |
| `channel_configuration_changed` | 409, for NC2 |
| `channel_not_configured` | 409, for NC2 |
| `channel_not_active` | 409, for NC2 `disable` and for NC3 |
| `channel_route_disabled` | 409, for NC2 `activate` |
| `channel_operation_unauthorized` | 409, for NC2 `activate` |
| `channel_credential_missing` | 409, for NC2 `activate` |
| `channel_cost_accounting_uninstalled` | 409, for NC2 `activate` |
| `delivery_not_reissuable` | 409, for NC3 |
| `reissue_limit_reached` | 409, for NC3 |

The inspector kind `outcome_link` shows one event beside the list. It shows the same parts as the event view, and a link to the event view in place of the **Send again** control. The channel panel shows the state, the version, the frontier, the two addresses, the counts and the controls that apply. Without the notification operator setting, it shows the state and no control.

The screen says that an email was accepted, not that it arrived. An accepted email is not proof of receipt. Actual delivery validation belongs to S31. The [operator guide](user-guide.md#25-inbox-and-email-notifications) gives the states, the reasons and the steps. The [task contract](tasks.md#durable-completion-inbox) gives the completion events.

## Measurement and learning and the P1 screen

S30 replaces the old server page of `/campaigns/{id}/planning` with the P1 screen. A measurement plan is a proposal for how to measure the objective of a campaign. A decision note records human feedback or learning for a saved shortlist. An operational quality review packet is an exact saved result that a reviewer reviews for language and relevance. See the [glossary](../GLOSSARY.md) for these terms.

Three addresses serve the shell `views.learning_shell`: `/learning` (view `index`), `/campaigns/{id}/planning` (view `campaign`, with `data-campaign-id`) and `/learning/packets/{id}` (view `packet`, with `data-packet-id`). The shell is `[data-learning]` with `data-learning-view` and `data-revalidation-interval-seconds`, and the page title is "Measurement and learning". The shell reads the ID segment with `uuid.UUID`, so an uppercase, braced, 32-hex or `urn:uuid:` spelling gives the canonical lowercase ID. Another segment stays escaped as it arrives, and the screen shows the not-found text without a read. An unknown campaign or packet, or one of another workspace, also gets the shell; its read gives 404, and the screen shows the not-found text. `/learning/`, `/learning/packets`, `/learning/packets/`, another path under `/learning/` and `/campaigns/{id}/planning/` give the 404 page. `HEAD` keeps the status that it had before S30. A query key on a shell address has no effect, except `locale` for that one page. The shell holds no plan, note or packet value. The `learning` navigation destination opens `/learning`. On `/campaigns/{id}/planning`, the campaigns destination stays the current page.

`smi_review.learning_reads.LearningReads` serves five reads and three commands. It calls only the planning owner `CampaignPlanning` and the quality owner `OperationalReviews`, holds no SQL and registers each route through `decisions.reply` (the reply budget of 1,048,576 bytes and the admission check). See [planning](planning.md#p1-screen-s30) and [evaluation](evaluation.md#p1-packet-export-and-preview-s30) for the owner operations.

### P1 reads

| Route | Data |
| --- | --- |
| `GET /api/v1/learning/campaigns/{campaign_id}` (LR1) | The current brief (`brief_id`, `version`, `objective`, `product_ids`), the 50 newest shortlists by version, `shortlist_count` (all shortlists of the campaign), `shortlists_truncated`, `plan_head`, `note_head` and `allowed_actions` (`save_plan`, `add_note`, `export_packet`). Each shortlist has `shortlist_id`, `version`, `status`, `brief_id`, `actor_kind`, `method_version`, `source_mode`, `selected_count`, `export_offered` and `packet_count`. Source-free |
| `GET /api/v1/learning/campaigns/{campaign_id}/plans` (LR2) | A page of plan revisions, newest first (`cursor`, `limit` 1–20, default 10). Each plan has `plan_id`, `version`, `brief_id`, `shortlist_id`, `status` `proposed`, `outcome_access` `not_verified`, `outcomes` null, the 12 plan fields in `document`, `recorded_by` and `recorded_at`. Source-free |
| `GET /api/v1/learning/campaigns/{campaign_id}/notes` (LR3) | A page of decision notes, newest first (`cursor`, `limit` 1–20, default 10). Each note has `note_id`, `version`, `shortlist_id`, `basis` `human_supplied`, `support_state` (`available`, `review_required` or `unavailable`), `text` (only when `available`, else null), `support_ids`, `recorded_by` and `recorded_at`. Governed |
| `GET /api/v1/learning/packets` (LR4) | A page of the packets of the workspace, newest first by `(exported_at, packet_id)` (`campaign`, `cursor`, `limit` 1–50, default 20). No packet exported with `--include-synthetic`. Source-free |
| `GET /api/v1/learning/packets/{packet_id}` (LR5) | The packet preview: the result, the exporter, the recording status, the capped lists `membership` (200), `records` (50), `review_items` (200) and `sources` (100) with their counts and truncated flags, `denominators`, `quality`, `label_counts`, `submission` `operator_tool` and `truncated_fields`. Governed |

`save_plan` is in `allowed_actions` when a shortlist of any age has the current brief and the brief document is readable. `add_note` is there when the campaign has a shortlist. `export_packet` is there when a shown shortlist has `export_offered`: `status` `generated`, `source_mode` `current_knowledge` and a `selected_count` above 0. No read item holds a request ID.

Each read accepts only its listed query keys, each at most one time. Another key or a repeated key gives 400 `invalid_request`. `limit` is ASCII decimal digits with no sign and no leading zero, in its range. A path ID is a canonical lowercase UUID; a bad path ID and an unknown record give the same 404 (`campaign_not_found` or `operational_review_not_found`). The LR2 and LR3 cursor is the version of the last item of the previous page, from 1 to 2,147,483,647. The LR4 cursor is the packet ID of the last item, and LR4 `campaign` is a canonical lowercase UUID. Another cursor gives 400 `invalid_learning_cursor`.

A read writes no row. The installed retention purge stays on LR3 and LR5. A stored value that its producer does not write reads as `{state: "unreadable", code: "learning_value_unreadable"}` at its own leaf, with HTTP 200; no P1 read answers 503 for a damaged value. LR2 and LR3 show a stored value in full, also above the P1 bounds. Only a value that alone cannot fit the reply becomes the marker. A page stops before the next item would not fit, and `next_cursor` then names its last item.

LR3 is governed by the owners of the shortlists of the notes on its page (frontier key `shortlist:<shortlist_id>`). A shortlist with no support row counts as available. LR5 is governed by `support` and `knowledge` for a recommendation or an answer, and by `recent_x` for a semantic alert. A lost display or retention permission gives governed data with null leaves. A note keeps `recorded_by`, `recorded_at` and `support_ids`, and its `text` is null. A packet keeps `exported_by`, `exported_at` and the reviewer, version and purge flag of each record; `sources[].texts` is empty and `review_items` is null. A withheld read (`data` holds only the metadata `{selection, reason}`) occurs only for broken owner metadata or an expired lease. The screen then shows the withheld text and no attribution.

### P1 commands

Each command needs the CSRF token (`X-CSRF-Token`) and the Origin check. The LC1 and LC2 body has exactly `request_id` (a canonical lowercase UUID), `expected_head` (a JSON integer from 0 to 2,147,483,647) and `payload`. The LC3 body has exactly `request_id` and `payload`.

| Route | Payload | Receipt status |
| --- | --- | --- |
| `POST /api/v1/learning/campaigns/{campaign_id}/plans` (LC1) | `brief_id`, `shortlist_id` and `plan` (the 12 plan fields) | `proposed` or `duplicate`, with `plan_id` and `version` |
| `POST /api/v1/learning/campaigns/{campaign_id}/notes` (LC2) | `shortlist_id`, `text` and `support_ids` | `recorded` or `duplicate`, with `note_id` and `version` |
| `POST /api/v1/learning/packets` (LC3) | `result_kind` (`recommendation`, `answer` or `semantic_alert`) and `result_id` | `exported` or `duplicate`, with `packet_id` |

The P1 parser checks these bounds before the owner call. The bounds count the code points of the value as it arrives, and the owner stores the value unchanged.

- `objective` and `outcome_definition`: 1 to 2,000 code points, not blank.
- Each of the eight optional plan text fields: null, or 1 to 2,000 code points and not blank.
- `product_ids`: 0 to 50 unique items, each 1 to 200 code points and not blank.
- `gaps`: 1 to 20 unique items, each 1 to 500 code points and not blank.
- The note `text`: 1 to 4,000 code points, not blank.
- `support_ids`: 0 to 100 unique canonical lowercase UUIDs.

A blank text is empty or holds only the 29 white-space code points of Python `str.isspace`. A value outside a bound, a key outside the body or payload set and the keys `recorded_by`, `reviewer`, `basis`, `status`, `outcomes`, `outcome_access`, `include_synthetic`, `quality`, `verified`, `observed` and `target` at any level give 400 `invalid_learning_payload`. A body string with U+0000 or a lone surrogate gives 400 `invalid_request` with the reason `invalid_learning_payload`.

Every command writes as the server human actor with `include_synthetic=False`. No body field selects an actor. A server actor that is not human gives 503 `configuration_required` with the reason `human_action_required`. The owner request ID is `p1:plan:`, `p1:note:` or `p1:packet:` followed by the request ID. One request ID names one command on one target: the same request ID on another command or on another campaign gives 409 `learning_request_conflict`. An exact replay gives the first receipt with `duplicate`. A replay with a changed body (also `expected_head`) or by another actor gives `planning_request_conflict` (LC1, LC2) or `review_request_conflict` (LC3). A refused command keeps no claim. A version conflict carries no head detail.

LC3 writes no review record. P1 has no command that records, edits or deletes a review; a reviewer uses `tools/operational_quality.py record` ([ADR 0027](adr/0027-p1-packet-preview-without-browser-review-records.md)).

### P1 reasons

The `error.reason` of a P1 route is one code of `P1_REASONS` (28 codes) or null.

- 404 `not_found`: `campaign_not_found`, `campaign_brief_not_found`, `shortlist_not_found`, `operational_review_not_found`, `knowledge_answer_not_found`, `monitoring_semantic_alert_not_found`, `synthetic_evidence_excluded`.
- 409 `conflict`, retry `new-human-request`: `planning_request_conflict`, `learning_request_conflict`, `review_request_conflict`, `measurement_plan_version_conflict`, `decision_note_version_conflict`, `brief_version_conflict`, `planning_reference_mismatch`, `decision_note_support_unavailable`, `review_support_unavailable`, `review_requires_current_kb_recommendation`, `review_result_support_unavailable_or_empty`.
- 409 `conflict`, retry `operator-reconciliation`: `learning_state_unreadable`, `operational_review_packet_limit`.
- 400 `invalid_request`: `measurement_product_scope_invalid`, `measurement_plan_requires_gaps`, `invalid_measurement_plan`, `invalid_decision_note`, `invalid_decision_note_support`, `invalid_learning_payload`, `invalid_learning_cursor`.
- 503 `configuration_required`: `human_action_required`.

The owner code `invalid_measurement_plan.<field>` gives `invalid_measurement_plan`. `planning_state_unreadable` and `operational_review_state_unreadable` give `learning_state_unreadable`. Another owner failure (a database error, a missing table or an unlisted owner code) is 503 `unavailable` with reason null.

### P1 screen

- `learning.mjs` mounts on `[data-learning]`. The pure reducer `reduceLearning` of `learning-form.mjs` and its `offers` give the form state, and `learning-display.mjs` gives every visible value. Every text comes from the `learning.*` keys of `catalogs.mjs` in EN and KO.
- The campaign view shows the link back to the campaign history, the fixed notice that the measurement is proposed only, the status region, the plan form (when `save_plan` is offered), the note form (when `add_note` is offered), the plan history (LR2 pages), the note history (LR3 pages), the packets of the campaign (LR4 with `campaign`) and one export control for each shortlist with `export_offered`. Each plan shows "proposed" and that no outcome is measured. Each note shows that a human supplied it.
- The plan form starts from the newest plan of the current brief, else from the brief objective with empty fields. Products are separated by commas, and gaps are one on each line. A blank optional field is sent as null. For a new plan, the gap field shows two default gap sentences in the UI locale. An untouched default gap follows a locale change until the user edits the gap field. The stored gap text is the text that the form shows at the save. Stored text is original human input, and the system does not translate it later.
- The note form selects one of the 50 newest shortlists. When the campaign has more, the form says so with the count of all shortlists. The note form has no citation picker and sends `support_ids` `[]`.
- An export control of a shortlist with packets shows their count and the loaded packets of that shortlist, and it sends LC3 only after a confirmation.
- The index view shows the packets of the workspace (LR4) and the campaign list of `GET /api/v1/campaigns` (20 for each page, with a "more" control), with a link to each `/campaigns/{id}/planning`.
- The packet view shows the LR5 preview and the fixed text that names `tools/operational_quality.py record`. It has no review control.
- One command of a form is in flight at a time. When the result is not known, the form offers only **Send the same request again** and **Discard**; the resend sends the same request ID and body, and a saved request gives `duplicate`. A refusal or a conflict keeps the draft, shows the reason text in the status region and drops the request ID, so the next save makes a new one. The draft also keeps the head that it started from. Thus, after a version conflict, a new save of the same draft gives the same conflict: the user must select **Discard**, and the next LR1 read then gives the current head. For a note, `decision_note_support_unavailable`, `planning_reference_mismatch` and `shortlist_not_found` also remove the note text from the draft. The drafts and an unknown send stay across the three views and Back, until a page load.
- The reads go through the shared freshness controller with one key for each open read: LR1, each open LR2 and LR3 page, each open LR4 page, LR5 and each open page of the campaign list. After a receipt, the screen reads LR1 and the first page of the list again, and "more" loads the later pages again in order.
- After a rebuild, the focus goes to the same control, else to the heading of its form, else to the status region.
- No action contacts a creator, publishes, buys media or changes an external campaign.

### Routes retired by S30

`POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` answer 404 and write no row, for each spelling of the campaign segment. `GET /campaigns/{id}/planning` serves the P1 shell instead of the old server page, and the old planning view module is removed. The facts of the old page are in LR1 to LR3 and the P1 campaign view: `tests/client/learning-parity.test.mjs` and `tests/test_s30_parity.py` test the items P01–P74 against the recorded base renders of `tests/fixtures/s30/`. Three facts are dropped on purpose (S30-G44). An unknown or malformed campaign gets the 200 shell and the not-found text, not the 404 page. The note form lists the 50 newest shortlists and states the count of all shortlists. A refused form keeps the typed text in the draft.

## Bounded campaign criteria

The interpretation screen shows the generated criteria beside the original human constraints, with the exact brief, the status, the reason and the producer. The interpretation read (R12) does not return the model, method, schema or cost link of an interpretation. **Use this interpretation** explicitly chooses a succeeded interpretation of the current brief for the next comparison or recommendation. The generation never starts a comparison or an acquisition. The trusted `ReviewApp` composition accepts `ResponsesRoute`, `ResponsesTransport` and a credential. By default, `ResponsesHTTPTransport` is disabled. Only an explicit `enabled=True` provider configuration can dispatch. Its model bounds are `verified`, or they are `operator_declared` and the product did not check them.

No environment credential or browser field enables it. With the standard startup, R3 records a `blocked` interpretation with the reason `model_route_unavailable`. The software tests use simulated external connections. In the bounded live probe of 2026-12-29 and 2026-12-30, seven model requests of the product succeeded, which does not establish live readiness or human model quality. The page itself claims no account readiness and no human quality result.

R3 keeps the Origin, CSRF and server actor controls, and it accepts only the request, the brief and the brief version. The server rejects authority and configuration fields. A stale request gives 409 and the screen keeps the retry context. Saved outcomes reopen after a restart, and synthetic costs stay different from costs that a provider reports. These states are visible: failure, blocked, refused, incomplete, stale, meter and uncertain. This includes interrupted attempts, and the system does not silently issue them again.

See [the exact contract](campaigns.md#bounded-natural-language-interpretation).

R5 composes automatic coverage discovery that saves first, for the deterministic and the ranked method. Coverage shows if the supported candidate set meets the policy of the campaign for quantity, relevance and freshness. The shortlist screen shows the immutable coverage policy, clock and reasons, the disposition and the exact task link. If the source or the configuration refuses, the screen shows the durable refusal. The server gives its preparation automation a distinct configured campaign role. Commands cannot select authority, scope, route, cost controls or coverage thresholds.

A GET reopens the shortlist and does not submit or evaluate again. Existing supported and empty results stay visible while the work is queued, running or cost-waiting. Task completion never changes the shortlist history. See [automatic coverage](campaigns.md#automatic-coverage-and-discovery).


## Explicit discovery regeneration

A usable or partial completion of automatic campaign discovery links to the exact task, the original shortlist and the currently permitted publication. Its regeneration link opens the offer screen (`view=offer`), which reads R15 (`GET /api/v1/regeneration-offers/{event_id}`). This screen shows the event and its outcome, the task link, the source shortlist link, the current brief ID and heads, a link that opens the brief and its criteria on the interpretation screen, the succeeded interpretations of the current brief, the saved method (deterministic or ranked) and the action history. R15 lists the 20 newest succeeded interpretations and the 20 newest actions, newest first. `campaign.interpretation_count` and `action_count` count all entries, and `campaign.interpretations_truncated` and `actions_truncated` are true when the list holds fewer (S12-R3-B3). A no-update or failure completion offers no new evidence. Unavailable exact publication support also offers no new evidence. GET requests for the inbox and the offer never assess or replace a shortlist.

**Regenerate and save a successor** sends R8 (`POST /api/v1/regeneration-offers/{event_id}/accept`) with same-origin, CSRF and Host protection. It accepts only the request and current-brief identity, the expected brief and shortlist heads, and an optional, explicitly selected saved interpretation. The server keeps the actual named human and the preparation automation. It uses the method of the original saved recommendation. A successful assessment saves automatically and links the new revision. Human confirmation stays separate.

If the model is unavailable, fails or is uncertain, the screen shows this state and uses no deterministic fallback.

An exact duplicate request returns the same outcome after a restart, also after later changes to the brief or the support. An event has at most one successor, so a new request for an event that has a successor returns that successor as a duplicate. A stale brief or head gives 409 with both heads, and the screen keeps the request and the selection. A reload of the offer gives the current heads for a deliberate new request. When the result of a request is not known, the screen keeps the request ID and offers to send the same request again. R16 (`GET /api/v1/regenerations/{request_id}`) reads the outcome of one request. The original and the successor stay available in the campaign history and in the action history of the completion.

The server checks the publication and support policy again. It copies no source wording into notifications, action records or error responses. See [the operation contract](campaigns.md#explicit-regeneration-after-discovery).


## Scheduled discovery and the D1 screen

S16 replaces the old `/schedules` settings page with the discovery operations screen D1. Scheduled discovery is the recurring keyword discovery that a schedule operator authorizes (see the [glossary](../GLOSSARY.md)). `GET /schedules` serves the shell (`views.discovery_shell`). The client module `discovery.mjs` mounts on `[data-discovery]`, and the settings form is the pure reducer of `schedule-form.mjs`. `smi_review.schedule_reads.ScheduleReads` serves three reads and three commands. It calls only the public owners `ScheduledDiscovery`, `AcquisitionTasks` and `RuntimeStore`, holds no SQL and registers each route through `decisions.reply` (the reply budget of 1,048,576 bytes and the admission check). See [the owner contract](tasks.md#registered-offline-keyword-schedule).

To give the named local human the schedule operator role, start with `smi-review --schedule-operator --offline-manifest examples/synthetic/keyword-discovery-manifest.json --offline-route-version offline-keyword-v1`. The default startup does not give this role. Then the screen shows the operator-required text and no control. Scheduled keywords stay independent of monitoring topics.

### D1 reads

| Route | Data |
| --- | --- |
| `GET /api/v1/schedules` (DR1) | The schedule: `version`, `accounting_timezone`, `cadence`, `catch_up`, `last_tick_at`, `mode` (`offline`, `live`, or null before the first save), `live_authority` (`state` and `reason`), `current` (the document, digest, operator, time and route authority of the current version), `defaults`, `keyword_limit`, `accounting_timezones` (the closed list of 597 time zones), the shared day `allowance` (or null), the 100 occurrences of the newest days with the status and outcome of each task (`occurrence_count`, `occurrences_truncated`), the newest 20 versions (`configuration_count`, `configurations_truncated`), `route_basis` (route, version, limits, selection policy and `trend`) and `schedule_operator`. `allowed_actions` holds `configure_schedule`, `change_activation` and `tick_schedule` when the operator can use them |
| `GET /api/v1/schedules/configurations/{version}` (DR2) | One version: the document, digest, operator, time, route authority and mode. `{version}` is a decimal integer from 1 |
| `GET /api/v1/runtime/health` (DR3) | The newest 20 instances of `smi-runtime run` (the state `running`, `stale` or `stopped`, the times, the next due time and each component), `instance_count`, `instances_truncated`, the last maintenance run, `next_due` and `checked_at` |

Each D1 read and each receipt is source-free. A read writes no row. A stored value of a wrong type or out of range, a damaged value (an integer of more than 4,300 digits) and a value nested deeper than 32 levels (at any depth, with the same result on each supported Python version) read as `{state: "unreadable", code: "schedule_value_unreadable"}`, and the other fields read normally. A stored document above the document bound reads as that value as a whole; a damaged field counts as that value in the measure. Such a document is also unreadable state: DC1, DC2 (both directions), DC3 and the runtime tick refuse with `schedule_state_unreadable` and write nothing. The trusted Python owner `ScheduledDiscovery.configure` (which accepts a document up to the owner field limits) is the recovery path: it saves a new current document within the bound. A stored daily allowance outside 1 to 100,000 reads as that value, also in the allowance panel of a day without a day row (`limit` and `remaining`), and save, activation and tick treat it as unreadable state. A schedule head that names a version with no row is also unreadable state: DC3 and the runtime tick refuse with `schedule_state_unreadable` and write nothing. A `route_authority` whose mode is unreadable (damaged, too deep, not an object, an empty object, an object without `route` or with an empty `route`) reads as that value in the `route_authority` field of DR1 and DR2 and in `mode`. A damaged or too deep `route_authority` reads `mode` as that value; DC1, DC2 `live`, DC3 and the runtime tick then refuse with `schedule_state_unreadable` before any write. After `uv run --locked smi-ingest migrate`, these reads run against a local server:

```bash
uv run --locked smi-review --config pilot.toml
curl -s http://127.0.0.1:8765/api/v1/schedules
curl -s http://127.0.0.1:8765/api/v1/runtime/health
```

### D1 commands

Each command body has exactly `request_id` (a canonical lowercase UUID), `payload` and, for DC1 and DC2, `expected_head` (the version that the client read). The CSRF token (`X-CSRF-Token`, from `GET /api/v1/bootstrap`) and the Origin check apply.

| Route | Payload | Receipt status |
| --- | --- | --- |
| `POST /api/v1/schedules/configuration` (DC1) | `timezone`, `daily_at` (`HH:MM`), `lookback_days` (1–30), `daily_allowance` (1–100,000) and `keywords` (at most 10 keywords, each with `key`, `query` and `subject_ids`; the document is at most 262,144 bytes) | `saved` or `duplicate` |
| `POST /api/v1/schedules/activation` (DC2) | `mode` (`live` or `offline`) and `confirmed` (must be `true`) | `activated`, `deactivated` or `duplicate` |
| `POST /api/v1/schedules/tick` (DC3) | `{}` | `acknowledged` |

A receipt has `status`, `version`, `mode`, `created_occurrence_ids`, `missed_days_not_replayed` and `no_occurrence_reason` (`no_keywords`, `before_daily_at`, `already_created_today` or null). DC1 saves only an offline version. While the schedule is live, DC1 answers 409 `schedule_live_activation_active`: deactivate first. Only DC2 `live` records live authority, and it needs the trusted live mutation gate (`--enable-live-discovery`). DC3 acknowledges at most ten due occurrences of the current day with the server clock. It never executes the worker; use the separate bounded task command or `smi-runtime run`. No D1 read, DC1 or DC2 creates an occurrence, a task, a proposal, an approval or a cost operation. No payload sets the actor, the workspace, the route, the route authority, the clock or the origin. For DC1 and DC2, an exact replay of a request ID returns `duplicate` with the saved version, and the same request ID with another body is a request conflict. DC3 requires its `request_id` and does not store it. A retry is idempotent by day and keyword: it returns `acknowledged` with no new occurrence (`already_created_today` on the same day).

### D1 reasons

The `error.reason` of a D1 route is one code of `D1_REASONS` (22 codes) or null.

- 404 `not_found`: `schedule_configuration_not_found`.
- 409 `conflict`, retry `new-human-request`: `schedule_configuration_conflict` (with `expected_head` and `current_head`), `schedule_request_conflict`, `schedule_accounting_timezone_fixed`, `schedule_live_activation_active`, `schedule_activation_unchanged`, `keyword_schedule_unconfigured`, `live_schedule_route_required`.
- 409 `conflict`, retry `operator-reconciliation`: `schedule_clock_regressed`, `schedule_state_unreadable`.
- 400 `invalid_request`: `invalid_schedule_request`, `invalid_schedule_head`, `invalid_keyword_schedule`, `invalid_keyword_schedule_timezone`, `schedule_keyword_limit_exceeded`, `schedule_document_too_large`, `schedule_activation_confirmation_required`, `invalid_schedule_configuration_version`.
- 503 `configuration_required`: `schedule_operator_authority_required`, `schedule_tick_authority_required`, `live_discovery_disabled`, `offline_task_route_unconfigured`.

Another owner code that ends in `not_found` is 404 with reason null, and another code that starts with `invalid_` is 400 with reason null. Every other failure is 503 `unavailable` with reason null.

### D1 screen

- The screen shows the settings form, the activation panel, the due tasks panel, the shared allowance, the occurrences, the version history, the route capability, the selection basis and the runtime health. Reads go through freshness: DR1 (key `schedule`), DR3 (key `runtime-health`) and the capability read (key `source-capabilities`). The screen reads each one again at each revalidation, and it has no other poll. A DR2 read starts when the operator opens a version.
- Before the first save, the form starts from DR1 `defaults`: UTC, 09:00, 7 days and 50 new posts. These values become authority only after a save. The first save fixes the time zone. Keywords are rows with the key, the query and the subject IDs (one for each line). An integer field keeps the typed text and shows an error, and then the screen sends nothing.
- The screen offers an action only when DR1 `allowed_actions` holds it. A live schedule shows that a settings save is blocked until deactivation. **Activate live** and **Deactivate** need the confirmation check box.
- One command is in flight at a time. When the result of a command is not known, the screen offers only the check of the recorded state and the exact resend with the same request ID and body. The resend sends that command also after an edit of the form, and the edits stay (S16-R2-C2); without `configure_schedule` the resend of a save sends nothing. A save conflict keeps the edits and offers **Load the current version** and **Keep my edits and save again**. When a read shows that the save is blocked (another tab activated the live route), **Keep my edits and save again** sends nothing and the conflict and both actions stay. The first later DR1 read that allows the save ends the conflict; the next save then carries the version of that read as `expected_head`. A command other than a save keeps a save conflict. While the result of that command is not known, the conflict text stays, but its actions do not show and do nothing; they show again after a successful check. A **Load the current version** read that arrives in that state keeps the edits and the conflict (S16-R4-C4). A recovery read (**Load the current version** or **Keep my edits and save again**) that is older than the newest DR1 read of the form changes nothing: the recovery uses the newest read, its document, its version and its allowed actions.
- An edit made while a command is in flight, while its result is not known, or after its receipt and before the next DR1 read stays when a DR1 read arrives. The read replaces such an edit only when the edits equal the document of that read; this is also true for an edit back to the earlier stored value (S16-R2-C3). Another command sent before that read does not end this rule, and a refusal or a conflict of the other command does not end it. The rule ends at the first DR1 read that started after the receipt and that arrives while no command is in flight or unknown. A DR1 read whose version is below the version of a receipt started before the receipt: it changes nothing, so the form never goes back below the receipt version (S16-R3-C1).
- A form that differs from the stored document asks before the page leaves (`beforeunload`). The client keeps no browser storage.
- Each time shows in the accounting time zone with the zone name. When the browser refuses the zone, the time shows in UTC with a note.
- The runtime health panel is current when the last DR3 read succeeded within the screen stale bound: 3 × the runtime interval (`defaults.runtime_interval_seconds`) plus the revalidation interval. Otherwise the panel shows that it is not current, and each instance and component value shows as "last recorded". The shell gives both intervals in seconds as `data-runtime-interval-seconds` and `data-revalidation-interval-seconds`.
- The activation panel shows the schedule switch and the state of the runtime instances. Stopped instances with an equal schedule switch value share one line. This line shows the switch value, the stopped state, the newest "last recorded" time of these instances and their number in the list of the DR3 reply. A line for one instance has no number. Each running instance and each stale instance has its own line. An instance with a state, a switch value or a "last recorded" time that cannot be read also has its own line. The runtime health panel keeps one block for each instance.
- An occurrence with a task links to the task screen `/tasks/{task_id}`, and **Inspect lineage** opens the task lineage in the shared inspector (`?lineage=<task_id>`).

Every visible text comes from the `discovery.*` keys of `catalogs.mjs` in EN and KO, through the one display schema `DISCOVERY_DISPLAY`. The `discovery` navigation destination keeps `/schedules`.

### Routes retired by S16

`POST /schedules` and `POST /schedules/tick` answer 404 and write no row. `GET /schedules` serves the D1 shell instead of the old settings page, and the old settings view module is removed. Its facts are in DR1, DR2 and the D1 screen (`tests/test_discovery_parity.py`, with the fixtures of `tests/fixtures/s16/`). The JSON blocks of the old page are dropped: each value shows as a labelled field. The route authority of a live version shows each key that the owner records, also the supplementation policy and the discovery policy (S16-R3-C6). Versions older than the newest 20 are not reachable on the screen.

### Allowance and task details

Scheduled canonical ingestion enforces the configurable daily new-post admission allowance atomically. The D1 allowance panel separates the used and remaining allowance, the known refreshes, the deduplicated identities and the exclusions from throughput, costs, request counts and yield for each keyword. The review server starts no daemon, provider activation or external cron. The separate `smi-runtime run` process can tick the schedule under its configured automation. See [the owning contract](tasks.md#registered-offline-keyword-schedule).

The D1 allowance panel and the task detail panels show the configured new-post limit for the shared day, the used and remaining allowance, the counts (deduplicated, known refresh, ineligible and limit-excluded) and the actual task limits. Overlap, source coverage, invalid or denied records, or independent caps can cause fewer records. A decrease of the cap keeps the earlier usage. The task authority stays immutable, and the separate allowance panel reopens the current enforcement. See [the schedule contract](tasks.md#registered-offline-keyword-schedule).

Task details show the retrieval history of discovery, the freshness and policy at decision time, the exact query and processing context, and the governed identity and time metadata of captures. The page labels the navigation to earlier tasks and publications separately from the actual publication links of this task. A skip explicitly reports that it created no new publication. Current permissions can withhold its old basis. The policy and the processing revision are trusted Python configuration, and they are not in the submitted form fields. See [capture-based avoidance](tasks.md#capture-based-discovery-avoidance).


The [live keyword route](source-integrations.md#bounded-live-tiktok-keyword-discovery) needs `--enable-live-discovery` on the trusted server before a proposal save or a new task submission. This flag controls admission only. The separate worker still needs the operation, source-use, credential and cost gates. The existing navigation of tasks, history and publications does not read a manifest at app construction, and it continues to work after source inputs are removed. Live pages separate provider fields and unknown capture and final charges from synthetic fixture data. Browser fields cannot enable execution.

The live proposal form, if configured, can include one exact profile URL and native ID for the detail step. Before human approval, the review shows the pinned policy for the field and the value. Form fields cannot give runtime profile authorization, and they cannot select another field or route. T1 shows the decision, the reason and the present support counts of each step in the section "Acquisition plan". Publication pages keep separate namespaces, nickname support and explicit unknown profile attributes and equivalence. See [the bounded contract](tasks.md#one-missing-profile-nickname).

The form shows one sentence for the configured policy (S28):

| Policy | Sentence |
| --- | --- |
| `nickname` | Optional nickname supplementation: approve one exact profile URL and stable native ID. The discovered identity must corroborate this target. Profile support retains its own namespace; account equivalence remains unestablished. |
| `profile_metrics` | Optional profile counts: approve one exact profile URL and stable native ID. The plan requests one profile record with the follower, following, like and video counts. The returned identity must corroborate this target. Account equivalence remains unestablished. |
| `post_history` | Optional post history: approve one exact profile URL and stable native ID. The plan requests the posts of this profile. The record bound is `<n>`. The posts can be outside the publication window, and the list is not a complete history. The returned identity must corroborate this target. Account equivalence remains unestablished. |
| A new kind with no record left in the limits | The configured limits leave no record for a detail request. The plan makes no detail request. |
| A kind and a route that do not agree | The configured detail kind and route are not an installed pair. The plan makes no detail request. |

## Free-form KB questions and exact supported findings

The **Knowledge assistant** destination opens `GET /knowledge/questions`, the conversation screen (S15). The marketer creates a conversation, types a question in the composer and sends it. The screen then prepares the answer of the turn without another user action. See [conversations](#conversations-and-the-k1-screen) for the routes and the screen. A read of existing knowledge needs no approval. The trusted constructor supplies the same optional model route, transport and credential that campaign generation uses. The default startup has none. A command body cannot supply the model, rates, actor, tools, approval, scope or acquisition authority.

The old question form is retired: `POST /knowledge/questions` answers 404 and writes no row. The form had an optional literal support filter. The conversation screen has no such filter: the scope of each turn comes from its question (S15 §Scope).

The per-turn sources (CR3) and the standalone answer page `/knowledge/answers/ANSWER_ID` (CR4) label these items:

- The bounded extractive selection.
- The human who asked.
- The generated authorship and basis.
- The actual model, method and bounds.
- The full actual input IDs and the query manifest.
- The usage and cost link.
- The exact source values and dates.
- The explicit limits: missing, stale, ambiguous and unsupported.
- The exact context of the turn: the included, omitted and cancelled prior questions and the bounds at acceptance.

The standalone answer page stays open for every saved answer, also for an answer from before S15 and when conversation storage is off. A link with `?include_synthetic=yes` reads the answer with synthetic visibility.

The default scope uses a budget of 5,000 inspections and selects at most 20 members. It sends at most 100 exact facts and assesses capture age against 30 days. It does not supply semantic search or fluent uncited synthesis. A valid selection is not an independent verification or a complete answer.

These states stay visible: empty support, absent model or configuration, cost refusal, invalid or incomplete output, interrupted calls and unknown usage. An exact retry reopens the answer without another model call. The turn states `preparing` and `interrupted` make that uncertainty explicit. A reopen after a restart needs no transport. The current permission and health of every input, also of unselected inputs, govern the derived selection. A withdrawal withholds the selection but keeps the historical IDs, model, method and accounting.

Later publications need a new question. The screen uses the governed K1 reads, never a raw provider response or a cache of source text. The answer operation does no acquisition and no external search. Its supported gaps offer the separate follow-up below. This follow-up does not give approval and does not change the answer. See [the answer contract](knowledge.md#bounded-free-form-knowledge-answers).


## Assistant gap to approved enrichment

The original human who asked a question can follow **Propose bounded enrichment for this answer** from the sources of a turn in the conversation screen when its answer is empty, missing, ambiguous, stale or currently unsupported. The screen reads AR3 for each turn with an answer and shows the gap and the journey status with the S14 display codes. A failure of the model, the configuration or the accounting alone offers no gap proposal. The installed template asks for the intent (refresh, fill or expansion), exact subject IDs, one keyword query and inclusive and exclusive publication timestamps. It uses the configured bounded keyword capability. It promises only research in that scope, not the return of an absent field.

A save creates an immutable proposal for review, without approval or acquisition. The page shows the exact workspace, the proposer, the query and window, the route and configuration digest, and the limits. The proposal can go beyond the scheduled keywords only under its own exact approval.

| Route | Action |
| --- | --- |
| `GET /knowledge/answers/{id}/enrichment/new` | A1 shell: the current gap and an explicit bounded scope form for the original asker |
| `POST /api/v1/answers/{id}/enrichments` (AC1) | Save one source-free journey claim and an exact proposal revision for review |
| `GET /assistant-enrichments/{id}` | A1 shell: the original answer, the exact review, the actual task status and the durable completion |
| `POST /api/v1/proposals/{id}/approval` (AC2), then `POST /api/v1/proposals/{id}/submission` (AC3) | Record an actual human approval with an explicit confirmation on the saved digest. Then submit one exact approved task in a separate step |

The A1 commands keep the Host, Origin and CSRF checks and closed payloads. The scope payload accepts only the intent, subjects, query, window and explicit synthetic visibility. The journey saves this synthetic choice; the later reads and commands use it and take no synthetic key. The approval payload accepts only the digest and the confirmation. The server owns the actors, origin, route, limits, models and cost controls. A recoverable error keeps the escaped scope. After a restart, the application can reopen the exact original scope and request of an interrupted proposal and recover its saved revision, also when route inputs are absent.

If an interruption occurs when only the approval exists, the original approval request stays available for a retry. Identical approvals acknowledge the same logical task. Materially broader work gets a new proposal and a new approval.

The journey view shows the queued task after the submission, with the queued, running or waiting status and the exact task link. The independent worker owns the execution. GET, save and approval do not collect evidence. Later, the journey view shows the durable completion (usable, partial, no-update or failure), the published and currently available counts and the exact inbox link. The current publication support controls its navigation, separately from the historical counts. The original answer stays pinned.

The later-question link (`/knowledge/questions`) opens the conversation screen, where the human starts an explicit new KB question. Raw fetches and fetches that are pending and unpublished never answer it. A source withdrawal withholds dependent findings and current publication links. It does not invent another event and does not replace historical support. This local journey adds no external notification, no source or model provider and no autonomous tool loop. See [the contract](tasks.md#assistant-knowledge-gap-enrichment).


## Monitoring workspace and the M1 screen

S20 replaces the topic, capture and assessment pages with the monitoring workspace M1. In M1, a marketer configures a topic, starts and pauses its periodic collection, and examines its windows, captures and assessments. M1 needs no campaign and no populated KB. The server serves the shell (`views.monitoring_shell`), and the client module `monitoring.mjs` mounts on `[data-monitoring]`. The form and command state is the pure reducer of `monitoring-form.mjs`, and `monitoring-display.mjs` renders each value in EN and KO. `smi_review.monitoring_reads.MonitoringReads` serves the 17 routes below. It calls only the public monitoring owners and holds no SQL.

### M1 reads

| Route | Data |
| --- | --- |
| `GET /api/v1/monitoring/topics` (MR1) | At most 50 topics with the version, query, polling state and last collection of each topic. At most 50 source policies, the suggested settings, the method versions with their thresholds, `methods.engagement` and `methods.semantic_shift`, `model_ready`, `monitoring_operator`, `offline_route` and `campaign_required` (always `false`) |
| `GET /api/v1/monitoring/topics/{topic_key}` (MR2) | One topic: the current settings, the revisions (at most 100), the current policy, the methods, the polling state, the newest 100 activations, the newest 100 attempts, the attempt that blocks the next interval (`blocking_attempt`, also when it is older than the newest 100, or null), the last collection, the suggested end of the first interval and the activation blockers. `allowed_actions` holds each action that the operator can start now |
| `GET /api/v1/monitoring/topics/{topic_key}/windows` (MR3) | One page of windows, newest end first, with the sample kind, the saturation, the receipt times and the baseline state. Query keys `cursor` and `limit` (1–100, default 25) |
| `GET /api/v1/monitoring/topics/{topic_key}/captures` (MR4) | One page of retained captures. Query keys `cursor` and `limit` (1–100, default 25). Governed |
| `GET /api/v1/monitoring/windows/{window_id}` (MR5) | One window and one page of its members. Query keys `cursor` and `limit` (1–100, default 25). Governed |
| `GET /api/v1/monitoring/captures/{observation_id}` (MR6) | One capture. Governed |
| `GET /api/v1/monitoring/assessments` (MR7) | One page of the history of one method. Query keys `method` (`volume`, `controversy` or `engagement`, required), `topic`, `cursor` and `limit` (1–50, default 25). S24 adds the `method` value `semantic_shift` |
| `GET /api/v1/monitoring/assessments/{method}/{assessment_id}` (MR8) | One assessment with its windows, its numbers or positions, and the ten items of `result_statement`. Governed |
| `GET /api/v1/monitoring/snapshots` (MR9) | The newest 50 snapshot investigations. The question and the market context are cut at 500 characters, and `truncated_fields` names each cut field |

A read makes no source request, no model call and no KB query. MR1, MR2, MR3, MR7 and MR9 are source-free. The four governed reads give `content_state` `governed` with the times and the frontier of the recent owner. MR1 gives `topic_count` and `policy_count`. MR2 gives `revision_count`, `activation_count`, `attempt_count` and `window_count`. The other counts are MR3 `window_count`, MR5 `member_count`, MR7 `assessment_count`, MR8 `judgment_count` and MR9 `investigation_count`. MR4 gives no count. MR3, MR4, MR5 and MR7 give `next_cursor`, so each saved record stays reachable through the pages. Each reply fits 1,048,576 bytes.

A stored value that the reader cannot read is `{state: "unreadable", code: "monitoring_value_unreadable"}`. The other fields keep their values. A policy that cannot be read permits no use. A topic whose settings or enabled activation cannot be read offers no activation and no collection; MC2 and MC4 then answer 409 `monitoring_state_unreadable`. A new revision (MC1) or a pause (MC3) repairs the topic.

MR8 of the controversy method and of the semantic shift method gives two more keys in `configuration` when the row has them. `endpoint` is the base address when it is not the default. `model_contract` is `operator_declared` for a model outside the verified contract. The page shows each key with a label. The other browser reads do not show the two values. A quality packet of an answer can hold the endpoint address.

When the endpoint answers with a status other than 200, the reason of the attempt is `model_http_status_<number>`. MR7, MR8 and the answer of a conversation show it as one text with the number.

A sentence that a producer stored does not go into a reply. The reply has a code, for example `uncertainty_volume_live_page`, and the client shows the catalog text of the code.

MR1 and MR2 give `methods.engagement` with `version`, `definition` (the eleven fields of the definition, or null), `state` (`ready` or `unconfigured`) and `reason` (null or `engagement_definition_unconfigured`). MR2 `allowed_actions` offers `assess_engagement` after `assess_volume` only when `methods.engagement.state` is `ready` and the engagement owner accepts an assessment. MR8 of an engagement assessment gives `method_document`, `comparison` (or null) and the ten items of `result_statement`. The population item is `distinct_x_posts_in_age_band`, and the uncertainty item is `sample_not_population`. The freshness item gives the age basis: `measured`, or `receipt_upper_bound` for a live window. A live window has the label `young_age`.

MR1 and MR2 give `methods.semantic_shift` with `version`, `definition` (the four fields of the definition, or null) and `model_ready`. With no shift owner it is `{version: "coded-negative-share-shift-live-page-v1", definition: null, model_ready: false}`. MR2 `allowed_actions` offers `assess_semantic_shift` only when the shift owner accepts an assessment: a definition, a ready model and both row limits. MR8 of a semantic shift assessment gives the shared keys and `status`, `reason`, `usable`, `support_purged`, `validation`, `judgments`, `judgment_count`, `judgments_truncated`, `coding`, `comparison`, `configuration`, `input_observation_ids`, `input_digest`, `generated_by`, `operation_id`, `usage` and `finished_at`. `method_document` is the method document of the [semantic shift method](monitoring.md#provisional-semantic-shift-with-a-baseline). A judgment has its window, code, language, span and governed excerpt. The population item is `distinct_x_posts_coded`, the time window item is `baseline_and_detection` or `detection_only`, the evidence item is `coded_counts` (or `counts_unavailable`), and the uncertainty item is `provisional_coding_not_public_opinion`. The read computes `coding` and `comparison` again from the stored judgments and the pinned definition. MR8 is governed with the frontier key `recent_x`.

This local check needs a migrated database ([run the application](#run-the-application)) and no operator role:

```bash
uv run --locked smi-review --config pilot.toml
curl -s http://127.0.0.1:8765/api/v1/monitoring/topics
curl -s "http://127.0.0.1:8765/api/v1/monitoring/assessments?method=volume"
curl -s http://127.0.0.1:8765/api/v1/monitoring/snapshots
```

### M1 commands

Each command body has exactly `request_id` (a canonical lowercase UUID), `payload` and, for MC1, MC2 and MC4, `expected_head` (the topic version that the client read). MC1 with `expected_head` null creates a topic. The CSRF token (`X-CSRF-Token`, from `GET /api/v1/bootstrap`) and the Origin check apply. Each command needs the monitoring operator role (`--monitoring-operator`).

| Route | Payload | Receipt status |
| --- | --- | --- |
| `POST /api/v1/monitoring/topics/{topic_key}/revisions` (MC1) | The six settings: `query`, `cadence_minutes`, `window_minutes`, `max_records`, `retention_hours` and `source_policy_id` | `configured` or `duplicate` |
| `POST /api/v1/monitoring/topics/{topic_key}/activation` (MC2) | `first_window_end` and `confirmed` (must be `true`) | `activated` or `duplicate` |
| `POST /api/v1/monitoring/topics/{topic_key}/pause` (MC3) | `activation_id` | `paused` or `duplicate` |
| `POST /api/v1/monitoring/topics/{topic_key}/collections` (MC4) | `window_end` | `collected` or `duplicate` |
| `POST /api/v1/monitoring/assessments/volume` (MC5) | `detection_window_id` and `baseline_window_id` (or null) | `assessed` or `duplicate` |
| `POST /api/v1/monitoring/assessments/controversy` (MC6) | `window_id` | `assessed` or `duplicate` |
| `POST /api/v1/monitoring/assessments/engagement` (MC7) | `detection_window_id` and `baseline_window_id` (or null) | `assessed` or `duplicate` |
| `POST /api/v1/monitoring/assessments/semantic_shift` (MC8) | `detection_window_id` and `baseline_window_id` (or null) | `assessed` or `duplicate` |

A receipt has exactly `status`, `topic_key`, `version`, `activation_id`, `window_id`, `assessment_id`, `alert_id` and `outcome`. It holds no query text and no source value.

- MC1 saves only settings. It changes no activation. A changed topic needs a pause and a new activation before the worker collects its next interval.
- MC2 records an activation by the named operator. The activation gives no permission to spend and does not start a collection. The runtime gates of `routes.x_recent`, the credential, the cost scope and the worker stay separate. MC2 refuses an activation whose first interval the worker cannot run, and an end that already has an attempt in state `dispatched`, `uncertain`, `discarded` or `collected`.
- MC3 stops later dispatches of the named activation. It cannot cancel a sent request or settle its cost. MC3 of an activation that is already paused gives `duplicate` and changes nothing. No command pauses and activates in one step.
- MC4 reads the configured offline sample one time (`--recent-x-fixture`). It makes no live request. The same topic and window end always give the same saved window.
- MC5 compares two saved windows and makes no source or model call. The [volume contract](monitoring.md#configured-quantitative-volume-assessments) gives the rules.
- MC6 makes at most one model call for one window, method and configuration. When the model is not ready, MC6 writes no row.
- MC7 compares the median likes of two saved windows at one post age and makes no source or model call. The owner request ID is `m1:engagement:` followed by the request ID. Without a `[monitoring.engagement]` table, MC7 answers 503 `engagement_definition_unconfigured` and writes no row. The [engagement contract](monitoring.md#matched-age-native-engagement) gives the rules.
- MC8 assesses a provisional semantic shift of two saved windows, or a snapshot of the detection window when `baseline_window_id` is null. It makes at most one paid model call in the name of the operator, and no source call. The owner request ID is `m1:semantic_shift:` followed by the request ID. Without a `[monitoring.semantic_shift]` table, MC8 answers 503 `semantic_shift_definition_unconfigured` and writes no row. When the model is not ready, MC8 answers 503 with the model code and writes no row. A completed claim gives `assessed` with its outcome for each status. A database failure in the finalization gives 503 `unavailable` with no reason, and the claim stays `in_progress`. The [semantic shift contract](monitoring.md#provisional-semantic-shift-with-a-baseline) gives the rules.

A payload never sets a clock, an actor, a source route, a policy, a method version, a threshold or a model. A refused command writes no row. No M1 command creates a task, a proposal, a campaign or a KB record.

MC1, MC2, MC5, MC6, MC7 and MC8 keep their request ID. An exact replay gives `duplicate` with the saved values. MC3 is idempotent by `activation_id`, and MC4 by topic and window end; the server does not store their request ID.

### M1 reasons

The `error.reason` of an M1 route is one code of `M1_REASONS` (55 codes) or null.

- 404 `not_found`: `monitoring_topic_not_found`, `monitoring_window_not_found`, `recent_x_observation_not_found`, `monitoring_assessment_not_found`, `monitoring_semantic_assessment_not_found`, `monitoring_poll_activation_not_found`.
- 409 `conflict`, retry `new-human-request`: `monitoring_topic_version_conflict` (with `expected_head` and `current_head`), `monitoring_topic_request_conflict`, `monitoring_poll_activation_conflict`, `monitoring_poll_already_active`, `monitoring_poll_interval_attempted`, `detection_request_conflict`, `semantic_request_conflict`, `recent_x_capture_conflict`, `recent_x_collection_not_permitted`, `monitoring_topic_limit`, `monitoring_topic_revision_limit`, `monitoring_poll_activation_limit`, `monitoring_poll_occurrence_limit`, `recent_x_window_limit`, `recent_x_observation_limit`, `monitoring_assessment_limit`, `monitoring_detection_request_limit`, `monitoring_semantic_assessment_limit`, `monitoring_semantic_request_limit`.
- 409 `conflict`, retry `operator-reconciliation`: `monitoring_state_unreadable`.
- 400 `invalid_request`: `invalid_monitoring_request`, `invalid_monitoring_head`, `invalid_monitoring_topic_key`, `invalid_monitoring_topic`, `invalid_monitoring_topic_query`, `invalid_monitoring_topic_cadence_minutes`, `invalid_monitoring_topic_window_minutes`, `invalid_monitoring_topic_max_records`, `invalid_monitoring_topic_retention_hours`, `monitoring_source_policy_not_found`, `invalid_recent_x_window`, `invalid_recent_x_time`, `recent_x_timezone_required`, `monitoring_activation_confirmation_required`, `live_x_literal_query_required`, `live_x_recent_time_limit`, `live_x_request_byte_limit`, `invalid_monitoring_window_id`, `invalid_monitoring_cursor`.
- 503 `configuration_required`: `monitoring_operator_required`, `recent_x_fixture_unavailable`, `volume_threshold_unconfigured`, `controversy_threshold_unconfigured`, `model_route_unavailable`, `model_credential_unavailable`, `model_transport_classification_mismatch`, `model_live_disabled`, `engagement_definition_unconfigured`, `semantic_shift_definition_unconfigured`.

The listed codes map first. MC4 maps `recent_x_route_unavailable`, `invalid_recent_x_source_time` and each code that the offline file read raises to 503 `recent_x_fixture_unavailable`. Then another owner code that ends in `not_found` is 404 with reason null, and another code that starts with `invalid_` is 400 with reason null. Every other failure is 503 `unavailable` with reason null.

### M1 screen

| Address | View |
| --- | --- |
| `GET /monitoring/topics` | The topics, the form for a new topic and the snapshot investigations |
| `GET /monitoring/topics/{key}` | One topic: the settings form, the periodic collection, the runtime health, the route facts, the windows, the captures and the forms for collection and assessment |
| `GET /monitoring/observations/{id}` | One capture |
| `GET /monitoring/assessments`, `GET /monitoring/semantic-assessments` | The history of one method. The query key `topic` filters it |
| `GET /monitoring/assessments/{id}`, `GET /monitoring/semantic-assessments/{id}` | One assessment |
| `GET /monitoring/engagement-assessments` | The history of the engagement method (MR7 with `method=engagement`). The query key `topic` filters it |
| `GET /monitoring/engagement-assessments/{id}` | One engagement assessment (MR8): the outcome, the two windows and their samples (value, sample, missing, out of band and median age), the label, the limitations and the result statement. It has no investigation section |
| `GET /monitoring/semantic-shift-assessments` | The history of the semantic shift method (MR7 with `method=semantic_shift`). The query key `topic` filters it |
| `GET /monitoring/semantic-shift-assessments/{id}` | One semantic shift assessment (MR8), in this order: the provisional note, the outcome, the comparison (both shares, both denominators, the change and the direction), both samples with the language mix, the missing baseline text, the validation checks, each judgment with its window, code, language, span and governed excerpt, both windows, the limitations, the method, the usage with the cost link and the result statement. An assessment with an alert links to `/monitoring/semantic-shift-alerts/{alert_id}` |

The eleven addresses serve the shell for each ID. An unknown or malformed ID shows the not-found text, and a malformed ID starts no request. On these addresses, the query keys `window=<window_id>` and `assessment=<method>:<assessment_id>` select a value in the inspector.

- **Sample text.** Each window shows its sample kind (synthetic sample or live page), its saturation, its receipt time as "not later than", its declared coverage and that market coverage is unknown. A count of a saturated window shows as "at least N", also the increase, the ratio and each position count.
- **Semantic shift form.** The topic view offers the shift form only when MR2 offers `assess_semantic_shift`. The form has a detection window and a baseline window (or no baseline). It says that a submit starts one paid model call in the name of the operator, and that no baseline gives a snapshot only. With no definition the panel shows only the configuration text and no form control. With a definition and no ready model it shows the configuration text and no button. Each language count and each judgment language has a note that the language is a provisional model label.
- **Periodic collection.** The panel shows one state: not activated, paused, reactivation required, interval blocked, stalled or active. For each state it shows the steps that the operator can do. It shows at most the newest 100 attempts; the saved identity of an older attempt still stops a second dispatch of its topic and end.
- **Confirmation.** An activation needs a second step that shows the topic version and the end of the first interval. Escape closes it and sends nothing.
- **Unknown result.** When a response is lost, the screen keeps the request and offers to check the result or to send the same request again. It never sends a command again by itself.
- **Conflict.** A save conflict keeps the text of the marketer and offers the current version or a new save of the kept text.
- **Removal.** When a governed read is withdrawn, expires or fails, the screen removes its text, metrics, counts and excerpts at once, also from the inspector.

The screen has no poll of its own. Each open read goes through the shared [freshness controller](#shared-client-foundation), and each accepted command starts one read of its topic. The screen keeps no browser storage.

### Monitoring pages that stay in English

These server pages stay. The snapshot list of M1 links to the first two:

| Route | Behavior |
| --- | --- |
| `/investigations`, `/investigations/{id}`, `/insights/{id}` | The snapshot investigations |

The window, alert, alert investigation and promotion addresses serve the shell since S22; see [the M2 views](#alert-investigation-and-promotion-m2).

### Monitoring routes retired by S20

`POST /monitoring/topics`, `POST /monitoring/topics/{key}`, `POST /monitoring/topics/{key}/poll`, `POST /monitoring/assessments` and `POST /monitoring/semantic-assessments` answer 404 after the shared Host, Origin and CSRF checks. They write no row.


## Monitoring interval history (MR10)

S21 adds one governed read and one panel to the topic view of M1. No route is replaced. `smi_review.history_reads.HistoryReads` serves the read through the shared reply path, and `smi_monitoring.history` owns the [interval rules](monitoring.md#interval-history).

| Route | Data |
| --- | --- |
| `GET /api/v1/monitoring/topics/{topic_key}/history` (MR10) | One page of intervals of one topic, newest first, with one metric. `metrics` lists the metrics, `latest_window_id` names the newest window of the topic, and `loaded_from` and `loaded_to` give the range of the page. Governed |

The query keys are `metric` (default `posts`), `from` and `to` (times with a UTC offset, `from` earlier than `to`), `cursor` and `limit` (1–50, default 12). Each key occurs at most one time. A key or a value that is not valid gives 400 `invalid_request`. A cursor that is no longer valid gives the reason `invalid_monitoring_cursor`. `M1_REASONS` stays at 55 codes. The read needs no operator role, and it writes no row of its own.

This local check needs a migrated database and the topic `cushion`:

```bash
curl -s "http://127.0.0.1:8765/api/v1/monitoring/topics/cushion/history?metric=posts&limit=12"
```

The panel **Stream over time** is below the collection attempts of `GET /monitoring/topics/{key}`.

- **Controls.** The marketer selects the metric and a page of 6, 12 or 24 intervals. **Older intervals** and **Newest intervals** replace the page. The page is that of the server, so the panel never joins two pages.
- **Chart.** The SVG chart shows one marker for each interval, with a different shape for a value, a zero, a lower bound, a missing interval and a gap. A missing interval is in the lane "No value" and never at zero. A line joins two values only when `joins_previous` permits it. The times are in UTC.
- **Selection.** A point or a row of a window sets the query key `window=<window_id>`, and the inspector opens that window. The mark **Latest** stays on the newest window. The arrow keys, Home and End move between the points, and Enter or Space selects.
- **Summary.** The panel shows the ten result items for the selected window, or for the latest window when none is selected. Market coverage is unknown in each case.
- **Table.** The table has the same values, texts and reasons as the chart.
- **Removal.** The chart, the summary and the table depend on one lease of the shared [freshness controller](#shared-client-foundation). When it ends, the panel removes all three at once. A read that fails without a 400 answer removes nothing while the lease is live. With no lease, it shows the failure state with a retry.
- **Refused read.** A 400 answer of the shown page ends it at once, also while the lease is live. With a page position, the panel goes to the newest intervals one time and says so. With another metric, it goes to `posts`. With `posts` and no page position, it shows the failure state with a retry.

The state is the pure reducer of `monitoring-history.mjs`. `tests/client/monitoring-history-check.mjs` checks it in each order of its events to depth 9.

## Alert investigation and promotion (M2)

S22 adds the views M2 to the monitoring shell. In M2, a marketer investigates a retained alert with the existing KB only, and a monitoring operator promotes selected captures of a window into the KB through normal ingestion. The six addresses below serve the shell (`views.monitoring_shell`), and the client module `investigation.mjs` shows the four views in it. The selection and command state is the pure reducer of `investigation-form.mjs`, and `investigation-display.mjs` renders each value in EN and KO. `smi_review.investigation_reads.InvestigationReads` serves the six routes below. It calls only `RecentMonitoring`, `AlertInvestigations`, `MonitoringPromotion` and the validity ports of ingestion and knowledge, and it holds no SQL.

### M2 reads

| Route | Data |
| --- | --- |
| `GET /api/v1/monitoring/alerts/{method}/{alert_id}/investigations` (IR1) | The alert summary and one page of the saved investigations of the alert, newest first. `method` is `volume`, `controversy` or `semantic_shift`. Query keys `cursor` and `limit` (1–50, default 25). Governed |
| `GET /api/v1/monitoring/alert-investigations/{investigation_id}` (IR2) | One investigation: the alert summary, the original window and capture IDs, the explanation state, the explanation, the gaps and the pinned KB result with its members, support, assertions, metrics and claims. Query key `synthetic` (`true` or `false`, default `false`). Governed |
| `GET /api/v1/monitoring/windows/{window_id}/promotions` (IR3) | One page of the saved promotions of one window, newest first. Query keys `cursor` and `limit` (1–50, default 25). Governed |
| `GET /api/v1/monitoring/promotions/{promotion_id}` (IR4) | One promotion: its status and one item for each selected capture, in the selection order. Source-free |

A read makes no source request, no model call and no new KB query. IR1 gives `investigation_count` and IR3 gives `promotion_count`, and both give `next_cursor`, so each saved record stays reachable through the pages. An IR1 row shows `explanation_state` `withheld` when the stored flag is set, else `not_checked`; the list reads no KB value. IR1 gives `allowed_actions` `["investigate_alert"]` when the current support of the alert is `available` and the alert is usable; this action needs no operator role. IR3 gives `["promote_captures"]` when the server has the monitoring operator role and the current policy of the window permits process, display and retain. IR4 holds only IDs, codes and times. Its items are the original result and make no statement about current support.

IR2 gives one of three explanation states, in this order:

- `withheld`: the stored flag is set, or this read finds lost support of an original dependency (the alert windows, each pinned KB member and each pinned interpretation). Lost support is a permission, retention, withdrawal, expiry, derivation or interpretation state that denies the dependency. The read that finds it stores the flag, and the flag stays set after a permission returns.
- `unreadable`: the read finds no lost support, but a damaged stored value of an alert window or of the pinned KB result stops the check. The read stores no flag, and the state is `shown` again after a repair of the value. A readable loss beside the damage still gives `withheld`: for example, one capture of the alert window is withdrawn, or the source policy denies display, while another capture of the same window is damaged.
- `shown`: the explanation is shown.

A withheld or unreadable investigation keeps its ID, recorder, time, method version, alert summary, window and capture IDs, `result_id` and pinned support IDs. A record with `include_synthetic` true needs `synthetic=true`, else the read gives 409 `synthetic_evidence_excluded`. A read never searches again and never adds a newer publication.

IR2 can cut `support`, `assertions`, `metrics` and `claims`; each cut list keeps its full count and a true truncated flag. A text of a value, a native ID or a span is cut at 2,000 code points. Each reply fits 1,048,576 bytes. A stored value that the reader cannot read is the M1 value `{state: "unreadable", code: "monitoring_value_unreadable"}`, and the other fields keep their values. IR1, IR2 and IR3 give one governed envelope with the frontier key `recent_x`; IR2 adds `ingestion` when it shows one or more KB members and `knowledge` when it shows one or more supported claims. All owners of one envelope read in one database transaction.

This local check needs a migrated database and a saved alert and window:

```bash
curl -s "http://127.0.0.1:8765/api/v1/monitoring/alerts/volume/ALERT_ID/investigations"
curl -s "http://127.0.0.1:8765/api/v1/monitoring/windows/WINDOW_ID/promotions?limit=10"
```

### M2 commands

Each command body has exactly `request_id` (a canonical lowercase UUID) and `payload`. The CSRF token and the Origin check apply as for M1. The owner request ID is `m2:investigation:<request_id>` for IC1 and `m2:promotion:<request_id>` for IC2.

| Route | Payload | Receipt status |
| --- | --- | --- |
| `POST /api/v1/monitoring/alerts/{method}/{alert_id}/investigations` (IC1) | Exactly `include_synthetic` (a boolean) | `recorded` or `duplicate` |
| `POST /api/v1/monitoring/windows/{window_id}/promotions` (IC2) | Exactly `observation_ids`: 1–20 different canonical capture IDs, in the selection order | `recorded` or `duplicate` |

The IC1 receipt has exactly `status`, `method`, `alert_id`, `investigation_id` and `include_synthetic`. The IC2 receipt has exactly `status`, `window_id`, `promotion_id` and `outcome` (the stored status `published`, `partial` or `unavailable`). A receipt holds no query text and no source value.

- IC1 needs no operator role. It checks the shared request rules, the path, the payload, the alert, the saved request, the alert windows for damage, the alert support and then the limit of 5,000 investigations for each workspace. A new request saves one investigation, one KB query result of at most 20 members and the exact window and capture IDs in one transaction. The query text is the frozen topic wording of the alert, and only the KB query owner interprets it. An empty KB result saves the investigation with the gap `existing_kb_context_missing`.
- IC2 needs the monitoring operator role (`--monitoring-operator`). It checks the shared request rules, the path, the payload, the operator role, the window, the saved request, the window for damage, the limit of 5,000 promotions for each workspace and then each capture in the given order. IC2 publishes a capture when the current policy permits process and retain; each reader of the copy checks display. A selection whose items all fail saves its row with the outcome `unavailable`, and this row counts toward the limit.
- An exact replay gives `duplicate` with the saved IDs. The saved-request check reads no window, capture, policy or KB value, so a replay gives `duplicate` also when a window is damaged or withdrawn. The same request ID with another value gives 409 `alert_investigation_request_conflict` or `promotion_request_conflict`.
- A window is damaged when its topic configuration, its source policy document or one or more of its captures has a stored value in a form that the recent owner does not write (`window_damaged`). Damage is not lost support. A new IC1 request for an alert with a damaged window gives 409 `monitoring_state_unreadable`. A new IC1 request whose KB search meets a KB row with a damaged stored value gives the same answer. A new IC2 request gives the same answer for a damaged window, also when the damaged capture is not selected, and for a damaged stored publication of a selected capture that an earlier promotion published. The refused command writes no row.
- A command makes zero source, transport and model calls. It writes no campaign, task, topic, activation or window, and IC2 writes no creator account or product association. A refused command writes no row.

### M2 reasons

The `error.reason` of an M2 route is one code of `M2_REASONS` (17 codes) or null.

- 404 `not_found`: `monitoring_alert_not_found`, `monitoring_semantic_alert_not_found`, `alert_investigation_not_found`, `monitoring_window_not_found`, `monitoring_promotion_not_found`.
- 409 `conflict`, retry `new-human-request`: `alert_investigation_request_conflict`, `alert_context_support_unavailable`, `alert_investigation_limit`, `retrieval_support_changed`, `synthetic_evidence_excluded`, `promotion_request_conflict`, `monitoring_promotion_limit`.
- 409 `conflict`, retry `operator-reconciliation`: `monitoring_state_unreadable`.
- 400 `invalid_request`: `invalid_monitoring_request`, `invalid_monitoring_cursor`, `invalid_promotion_selection`.
- 503 `configuration_required`: `monitoring_operator_required`.

A malformed path ID gives 404 with the not-found reason of the record, and a method other than `volume`, `controversy` and `semantic_shift` gives 404 `monitoring_alert_not_found`. An unknown semantic shift alert gives 404 `monitoring_semantic_alert_not_found`. A wrong payload shape or type gives `invalid_monitoring_request`. A selection of 0 or more than 20 IDs, a repeated ID or an ID that is not canonical gives `invalid_promotion_selection`. The listed codes map first. Then another owner code that ends in `not_found` is 404 with reason null, and another code that starts with `invalid_` is 400 with reason null. A database failure of a read is 503 with reason null. A database failure of a command is 503 with the retry kind `unknown-external-response`, because the command can have written.

### M2 screen

| Address | View |
| --- | --- |
| `GET /monitoring/windows/{id}` | Window view: one MR5 page with a checkbox for each promotable capture, the list **Selected captures**, the promote control and one IR3 page |
| `GET /monitoring/alerts/{id}`, `GET /monitoring/semantic-alerts/{id}`, `GET /monitoring/semantic-shift-alerts/{id}` | Alert view of a volume, a controversy or a semantic shift alert: IR1, the MR8 assessment of the alert, the investigate control and one IR1 page of saved investigations |
| `GET /monitoring/alert-investigations/{id}` | Investigation view: IR2 and the MR8 assessment of the alert, in the separate sections **Original alert**, **Recent monitoring evidence**, **Existing knowledge** and **Derived explanation** |
| `GET /monitoring/promotions/{id}` | Promotion view: IR4 |

The six addresses serve the shell for each ID. An unknown or malformed ID shows the not-found text, and a malformed ID starts no read. The S20 query keys `window=<window_id>` and `assessment=<method>:<assessment_id>` select a value in the inspector on these addresses. In the inspector, a window has the link **Select captures for promotion** to the window view, and an alert has the link **Investigate with existing knowledge** to the alert view. Both links open in the shell with no page load.

- **Selection.** Nothing is selected at the start. The operator selects at most 20 captures, also across MR5 pages, and **Selected captures** lists them in the selection order. When an applied page shows a selected capture as not promotable, the capture leaves the selection, and the screen names it.
- **Synthetic input.** The investigation view sends `synthetic=true` only when its address has exactly one `include_synthetic=yes`. The other views ignore the parameter. On `synthetic_evidence_excluded`, the view shows the reason and a link with the parameter.
- **Receipt.** An accepted or duplicate IC1 receipt opens the investigation view, and an accepted or duplicate IC2 receipt opens the promotion view. Each adds one history entry, and the first read of the opened view is the read of the receipt.
- **Unknown result.** When a response is lost, the screen keeps the request ID and the body with their window or alert, also after the marketer leaves and returns, and offers to send the same request again. It never sends a command again by itself.
- **Removal.** When the lease of IR1 or IR3 ends, the saved rows, the count and the IDs stay, and the alert wording, the current support and the controls that need them leave. When IR2 is withheld or its lease ends, all its values leave, and the investigation ID stays.

The screen has no poll of its own. Each open read goes through the shared [freshness controller](#shared-client-foundation). The command and selection state holds IDs, codes, flags and numbers only. The screen also keeps the applied answers of the open view in memory: a withheld read removes all values of its answer, and the end of a lease removes the values that **Removal** names. The screen keeps no browser storage.

### Monitoring routes retired by S22

S22 retires the English window, alert, alert investigation and promotion pages. Their five addresses serve the shell (above). These form routes answer 404 after the shared Host, Origin and CSRF checks. They write no row.

| Route | Earlier behavior |
| --- | --- |
| `POST /monitoring/windows/{id}/promote` | Promoted the checked captures of the window page |
| `POST /monitoring/alerts/{id}/investigations` | Saved an investigation from the volume alert page |
| `POST /monitoring/semantic-alerts/{id}/investigations` | Saved an investigation from the controversy alert page |

## Bounded offline recent X topics

**Market monitoring** opens `/monitoring/topics`, the [M1 screen](#monitoring-workspace-and-the-m1-screen). It is independent of campaigns, scheduled keywords and frozen snapshot investigations. Run the migrations with the existing `smi-ingest migrate`. Its monitoring migration installs the separate recent schema as an addition. Configure the current source policy through the trusted Python `RecentMonitoring.set_policy`, with the exact fields in [the monitoring contract](monitoring.md#topic-and-policy-operations). The default suggestion for the source policy is `offline-x`, and it gives no policy until an operator explicitly creates it. With no stored policy, the screen shows that a policy is necessary and offers no topic form.

To give the named human the topic configuration and the explicit bounded offline poll authority, start `smi-review --monitoring-operator --recent-x-fixture examples/monitoring/recent-x.json`. The default startup permits reads of saved data and gives no monitoring operator role. The route path, actor, clock and permission mutations are server or operator configuration. No command body can select them.

The fixture contains fixed synthetic source dates. Thus, update the deliberate local test input and window settings as necessary. A later import of the fixture never makes it recent source evidence. No provider or model request and no daemon is enabled.

The topic form saves six settings with MC1. The initial suggestions are the query `cushion` (a cosmetic product type), a 60-minute cadence, a 120-minute window, 50 records and a 24-hour retention. They become configuration only when the operator saves them. An offline collection (MC4) needs an exact timezone-aware window end that aligns with the saved UTC cadence. The same topic and end reopen the same historical window after edits, retries or a restart.

The capture list shows one page of 25 captures, and **Next** opens the next page. The screen labels these items separately: the original capture, publication, measurement, import and deadline times, the unknown fields, the metric meanings and the acquisition context. Partial or missing coverage and unknown market coverage stay visible. Empty results do not show an absence or a trend. A current retention loss, expiry or native withdrawal permanently withholds text and metric copies in topic, window and detail views, also after a restart. Source-free lineage stays.

Policy mutation and native withdrawal stay explicit trusted Python operations. See [the owner contract](monitoring.md#reopen-and-lifecycle) for all finite limits and cleanup behavior. Live X readiness, language quality and marketer usefulness are not established. The section below describes the separate configured quantitative alert path.


## Quantitative X assessments and alert inbox

The topic view of M1 links to `/monitoring/assessments`. The alert view of [M2](#alert-investigation-and-promotion-m2) links to the topic view of its alert, `/monitoring/topics/{topic_key}`, which has **Assess volume**. Migrations install the independent alert schema together with recent evidence. The inbox N1 also works before the optional monitoring migration. A read-only startup reopens the assessment and alert history and `/inbox`, without a fixture route or a detection configuration. The inbox N1 lists the task completions and the alerts of each monitoring method in one list, newest first. It reads each event through its owning public reader.

Detection needs the trusted `--monitoring-operator` opt-in and an explicit configuration, for example `--monitoring-volume-threshold '{"minimum_baseline_posts":1,"minimum_increase_posts":3,"minimum_ratio":3}'`. These example values are local sample choices for a signal (a sign that the interest or the behavior of buyers changes). They are not statistically calibrated thresholds or production recommendations. The constructor equivalent is `monitoring_threshold=VolumeThreshold(...)`.

The volume form is in the topic view. It shows that server configuration. The marketer selects the detection window, and the screen selects its available baseline. The marketer can select another baseline or no baseline; no baseline records its absence. MC5 sends only the two window IDs and the request identity. A read never detects or collects.

| Route | Behavior |
| --- | --- |
| `GET /monitoring/assessments` | M1 history of the volume method, in pages of 25, including no-change results and limitations |
| `POST /api/v1/monitoring/assessments/volume` (MC5) | Assess an exact frozen window pair with the configured distinct-post volume method |
| `GET /monitoring/assessments/{id}` | M1 view of one assessment: the exact saved method, configuration and outcome, and the current original support |
| `GET /monitoring/alerts/{id}` | The M2 alert view: the exact retained alert and its local notification identity, also outside the newest-100 lists |
| `GET /inbox` | The volume alerts in the one list of [N1](#inbox-and-email-channel-n1) |

When a supported value crosses the threshold, the system creates one alert and one local notification atomically. An exact retry reopens the saved assessment. A new request for the same pair, method and configuration keeps its first result and notification. Changed inputs, configuration or actor under one request cause a conflict. A refusal, a conflict or a lost response keeps the selected window IDs. A command body cannot carry a threshold, method version, actor, query, scope, policy, search or campaign authority.

No detection action submits tasks, creates campaigns or acquires source or model evidence.

The topic view also has **Assess engagement** when MR2 offers `assess_engagement`. MC7 sends only the two window IDs and the request identity. The inbox N1 (`/inbox`) lists the engagement alerts by time in its one list, with the label "X engagement alert" and a link to `/monitoring/engagement-assessments/{id}`. See [the engagement contract](monitoring.md#matched-age-native-engagement).

The detail page shows the method version, the exact threshold configuration, the original windows, query, revisions, sampling, limits and coverage, the original source capture, publication, measurement and import times, and the governed evidence. Complete synthetic fixture coverage is not complete market coverage or an independent statistical proof. An inadequate, missing, partial or incomparable baseline has no numerical spike claim. Missing engagement fields stay explicit and do not become zero metrics. Engagement is the measured interaction of users with a post, for example likes, comments and shares.

A withdrawal, an expiry or a current process, display or retention denial withholds the whole numerical comparison. The historical alert identity and outcome and the visible support limitations stay. Inbox messages contain no copied captions or source metrics. Source-free lineage and dynamic evidence rendering follow [the monitoring contract](monitoring.md#configured-quantitative-volume-assessments). The email of an alert holds no finding and no count ([N1](#inbox-and-email-channel-n1)).

## Provisional semantic X assessments and alerts

The topic view of M1 links to `/monitoring/semantic-assessments`, independently of volume measurements. Trusted Python construction selects `monitoring_operator=True`, `monitoring_controversy_threshold=ControversyThreshold(...)` and the existing explicit shared `model_route`, `model_transport`, `model_credential` configuration. The default startup has no model route and no semantic thresholds, and it enables no paid call. Migrations install the semantic history with the shared cost prerequisites. Reads after a restart need no model access and no fixture access. The CLI can configure volume thresholds, but semantic model execution uses the trusted constructor.

| Route | Behavior |
| --- | --- |
| `GET /monitoring/semantic-assessments` | M1 history of the claims, in pages of 25 |
| `POST /api/v1/monitoring/assessments/controversy` (MC6) | One bounded provisional quality-controversy assessment, or a saved no-call or failure outcome |
| `GET /monitoring/semantic-assessments/{id}` | M1 view of one assessment: the original method, model and bounds, all prepared input IDs and the digest, exact governed excerpts, source timing and coverage, and attributable cost |
| `GET /monitoring/semantic-alerts/{id}` | The M2 alert view of an exact retained semantic alert. The unavailable history stays preserved |
| `GET /inbox` | The semantic and the volume alerts, with separate labels, in the one list of [N1](#inbox-and-email-channel-n1) |

The payload of MC6 is only `window_id`. The current server actor, topic, threshold, model and rates, policy, tools and research authority cannot come from a command body. When the threshold or the model is not configured, the screen shows a configuration text in place of the form. A read reopens the policy-aware history and makes no model or collection request. Identical retries and new requests for the same configured window never cause a reissue. This is also true after a lost response or a failed final alert commit.

The page labels all positions as **provisional automated interpretations**. It shows exact source spans with the original governed excerpts. The controversy method has no baseline, so it records `change_status=not_assessed`. It separates a possible controversy from a quantitative measurement and from an independently verified sentiment (the positive or negative opinion in a text). Labels and quotations do not show semantic entailment, and they do not show Japanese-original or human usefulness.

The original configuration, collection bounds, source times, incomplete or unknown market coverage, unresolved inputs and all method limitations stay available for inspection. The page never hides a missing comparison behind a change claim.

If any actual input is lost, also unresolved text, the public reader withholds and permanently clears the dependent judgments. The retained outcome and alert identities stay visible, with unavailable derived findings. Retries and later support cannot create them again. Inbox messages are fixed source-free templates (provisional or unavailable), with no copied source wording. A model or accounting failure can keep real usage or uncertain liability, independently of usable results. See [the owner contract](monitoring.md#bounded-provisional-quality-controversy-assessments).

These local operations do not submit research or tasks, create campaigns, expand topics or promote recent evidence into the KB.

The separate semantic shift method (S24) has its own M1 addresses `/monitoring/semantic-shift-assessments` and `/monitoring/semantic-shift-assessments/{id}`, its command MC8, the action `assess_semantic_shift` and its M2 alert view `/monitoring/semantic-shift-alerts/{id}`. The inbox N1 (`/inbox`) lists its alerts by time in its one list, with the label "Semantic shift X alert". See [M1](#monitoring-workspace-and-the-m1-screen) and the [semantic shift contract](monitoring.md#provisional-semantic-shift-with-a-baseline).

## Existing-KB alert investigations

The [M2](#alert-investigation-and-promotion-m2) alert view of a volume alert, of a controversy alert and of a semantic shift alert has the action **Save existing knowledge investigation** (IC1). The server uses the frozen topic wording of the alert for one bounded literal query of committed permitted publications. This local read needs no enrichment approval and no operator role. The payload has only `include_synthetic`. A body cannot set the query, topic, actor, campaign, enrichment or model, and the same-origin, Host and CSRF checks apply.

| Route | Behavior |
| --- | --- |
| `GET /monitoring/alerts/{id}`, `GET /monitoring/semantic-alerts/{id}`, `GET /monitoring/semantic-shift-alerts/{id}` | The alert view with the saved investigations of the alert (IR1) and the investigate control (IC1) |
| `GET /monitoring/alert-investigations/{id}` | Reopen one investigation after a restart (IR2). Explicit synthetic KB visibility needs `?include_synthetic=yes` |

The investigation view separates **Original alert**, **Recent monitoring evidence**, **Existing knowledge** and **Derived explanation**. It shows the original window, capture and source dates, the acquisition, publication and query coverage, the exact memberships, the uncertainty and the gaps. Literal matches do not show causation or entity equivalence. New publications affect only new investigations.

When a read finds lost support of an original dependency, it stores the withheld flag, and the explanation stays withheld after a permission returns. The safe lineage stays visible. A damaged stored value gives the unreadable state and stores no flag. The system does not reconstruct a denied source fact from stored prose.

The action offers no model, external-search, acquisition, collection, topic-expansion or campaign operation. [The monitoring contract](monitoring.md#existing-kb-alert-investigations) defines the limits of selection and lifecycle. Semantic usefulness and marketer usefulness stay unverified.


## Selected monitoring promotion

A configured monitoring operator opens the [M2](#alert-investigation-and-promotion-m2) window view, `/monitoring/windows/WINDOW_ID`. Each promotable capture of the shown MR5 page has a checkbox, and nothing is selected at the start. **Promote selected** sends IC2 with 1–20 selected capture IDs in the selection order. The named human, source policy, mapper and time authority come from trusted composition. The action does local normal ingestion and publication. It does no collection, makes no model call and creates no task or campaign. A refusal keeps the selection, and a lost response keeps the request for an exact resend.

| Route | Behavior |
| --- | --- |
| `GET /monitoring/windows/{id}` | The window view with the selection, the promote control (IC2) and the saved promotions of the window (IR3) |
| `GET /monitoring/promotions/{id}` | Reopen one promotion result after a restart (IR4) |

The command and selection state holds IDs, codes, flags and numbers only. The screen also keeps the applied answers of the open view in memory. A withheld read removes all values of its answer, and the end of a lease removes the named values. The screen keeps no browser storage.

An accepted or duplicate receipt opens the promotion view, `/monitoring/promotions/PROMOTION_ID`. It reopens a source-free original result after a restart. This does not depend on the route configuration or the operator role. The view shows the status `published`, `partial` or `unavailable` and one item state for each selected capture: `published`, `publication_reused`, `publication_unavailable`, `source_unavailable`, `quarantined` or `not_in_window`. It links to the window, to each capture and to each publication, and it shows the source run and observation IDs. New requests can reuse existing logical publications. The view labels denied earlier publications as unavailable, not as newly usable.

Historical outcomes do not show current permission. For current support, open an ordinary publication or query page. The offline fixture evidence needs explicit synthetic visibility on those pages. The parent policy and withdrawal already govern those direct KB reads, and no synchronization with the promotion view occurs. See [the owner contract](monitoring.md#selected-recent-evidence-promotion).

## Periodic recent-X collection status

The topic view of M1 shows **Periodic X polling** from MR2. This panel includes the exact activated topic revision, the operator, the enabled state, the next interval and the newest 100 source-free attempt states and receipts. Successful attempts link to the original governed window. All admitted attempts link to `/costs/OPERATION_ID` for unresolved commitments and final reconciliation. Reads after a restart need no live configuration or credential. If the optional polling tables are missing, the panel shows no activated history, and older local databases stay preserved.

The named monitoring operator activates and pauses a topic in M1 (MC2 and MC3) or with the trusted commands and Python operations that [the collection contract](monitoring.md#gated-periodic-live-recent-x) describes. An activation records only the decision of the operator for one topic revision. It opens no runtime gate, gives no credential and no spending authority, and starts no worker. Only the separately authorized worker (`run-x-due` or `smi-runtime run`) makes a source request, and only when each `routes.x_recent` gate is open. The default runtime startup makes no source request. The original window and observation readers still apply the current display, retention and withdrawal rules to source text. The source-free attempt history stays.


## Knowledge graph

**Graph** opens `GET /knowledge/graph`. S18 replaces the server graph pages with the graph screen: the server serves the translated client shell (`views.graph_shell`), and the client module `graph.mjs` mounts on `[data-graph-screen]`. The screen has the search form, an SVG canvas with a camera, a list view, a live region and the shared inspector. ADR [0025](adr/0025-graph-layout-and-client-state.md) records the layout and state decision. The screen reads and writes only through the routes below; it keeps no browser storage.

| Route | Data |
| --- | --- |
| GC1: `POST /api/v1/graph/searches` | Save one graph search. The body is exactly `{request_id, payload}`; the payload keys are `text`, `platforms`, `namespaces`, `kinds`, `captured_from`, `captured_to`, `member_limit`, `entity_limit`, `neighbor_limit` and `include_synthetic`. It calls `KnowledgeGraph.save` with the server actor. The result is source-free `{status, search_id}` with `status` `saved` or `duplicate` |
| GR1: `GET /api/v1/graph/searches/{search_id}` | The source-free header of a saved search from `KnowledgeGraph.header`: the time, the producer, the methods, the original query result ID, the synthetic choice and the scope. A stored value that cannot be read gives `status` `stored_state_unreadable` (HTTP 200) |
| PR: `GET /api/v1/graph/searches/{search_id}/pages` | The governed seed and branch pages (below) |

GC1 is a command under the shared same-origin, Host, length and CSRF rules. Its checks run in this order: the envelope keys and `request_id` of the shared router (reason null), then inside `payload` the writer rule (reason `invalid_graph_scope`), the payload keys and types (reason null), the 40-character rule, then `GraphScope` (reason `invalid_graph_scope`). Each check runs before the owner call. A saved `request_id` with a changed payload gives 409 `conflict` with reason `graph_request_conflict`. The server owns the actor, purpose, policy, method, model and acquisition authority; a payload never sets them. The form makes a new request ID when the payload changes and keeps it for an exact resend.

The screen URL has the keys `search` (a canonical lower-case UUID) and `select` (`e:<64 hex>` or `r:<ID>`). A selection pushes one history entry, and the browser Back action replaces the retired "Back to previous selection" link. The inspector keys of the other screens (`candidate`, `lineage`, `scope` and `turn`) select nothing on the graph screen and start no read; the graph selection stays in the shared inspector. An old saved-search URL `GET /knowledge/graph/{id}` answers 303 to `/knowledge/graph?search=<canonical UUID>` for each spelling that Python `uuid.UUID` accepts, and drops every old query key; it looks up no search. Any other `{id}`, a longer path and `POST /knowledge/graph` or `POST /knowledge/graph/{id}` answer 404 and write no row; the POST answers 404 after the shared checks, also with a valid CSRF token and a body. The browser Back action to a URL with no `search` closes the open search and shows the empty form; the shared inspector then shows no graph value.

The search form has the inputs of the retired form: literal text, platforms, native namespaces, the four kinds, capture dates, the member, entity and relationship bounds, and explicit synthetic visibility, which starts unchecked. The filter panel selects 1–3 hops, the direction, the node, relationship and work limits, the neighbor kinds, platforms and namespaces, the predicates and bases, and exact observation IDs. A blank filter sends no key, so the saved default applies. The client checks each range before it sends a request.

Client bounds: at most 24 open branches, 8 pages for each target, so at most 200 page reads for one revalidation, 2,000 entities and 2,000 relationships on the screen and 50 list rows a page. The camera scale is 0.1–4, Fit keeps a margin of 24 px and animates for at most 300 ms, a pan step is 40 px, an arrow key moves the focus within 45 degrees, and a wheel line is 16 px. The seed page and each open branch show on the canvas and in the list view. Entity shape shows the kind and line style shows the basis (observed solid, derived dashed, human dotted); each item also has a text label. Load more, Retry and Reload are offered per target. Retry follows an error with the retry kind `same-read`, also a 404 `not_found`; Reload follows each other retry kind. Each pointer action has a labelled button and a keyboard action. The camera, layouts and pins stay in screen memory only.

Entity filters select search matches. Direct neighbors can have other kinds or namespaces, and the system never infers that they are equivalent. Source filters narrow all displayed entity facts and edge support. The screen labels navigation as current exploration, not as an immutable campaign decision. A change to graph filters never writes campaign membership. The work limit bounds the edge inspections after the existing finite support projection. It does not bound all database and projection work.

Every PR page uses the current checks of the owning graph reader for process, display, retention and current derivation. The screen opens one freshness view for each search (`graph:<search_id>`) and replays its pages at each revalidation. Denied or superseded support cannot leave cached labels or incident relationships: when a replayed page of a branch reports `root_unavailable`, every item that no replayed membership holds leaves the screen. An item that a policy response removed does not come back through an answer to a request that the screen sent before that response, also for another branch; only a later request can show it again. When the first seed read fails before the screen showed governed values, the screen shows the error state with Retry or Reload, and Retry starts the replay; the withheld screen is only for a lease that held values. A revalidation with no failed page ends the error state of each seed or branch that it read, and the screen shows its items again; a failed revalidation keeps each error state. A Collapse or a filter change during a revalidation ends the revalidation of that branch, and the revalidation ends when the reads of the other targets end. Positions of new items do not move the existing items; Relayout gives the same coordinates for the same visible items, in each order of expansion. At a client bound (24 open branches, 8 pages of a target, a cut of the held IDs) the screen shows the bound notice and offers no Expand or Load more for that bound. An unavailable selection shows only an unavailable state. The exact original query link stays a separate, policy-aware view of historical evidence, and new publications need a new search. No graph route collects evidence, calls a model, submits a task or creates a campaign. [The graph contract](knowledge.md#governed-entity-graph) defines bounds and lifecycle semantics. The screen stores no navigation state on the server. Only the page route below stores state: a source-free page manifest in `knowledge_graph_pages` for each issued cursor (IDs, hop depths and counts; the cursor lives 900 seconds) and the pinned seed ordinals in `knowledge_graph_seed_pages`. [Branch and seed pages](knowledge.md#branch-and-seed-pages) gives the full rules.

`GET /api/v1/graph/searches/{search_id}/pages` is the only graph page read. It calls `KnowledgeGraph.page` with the server actor (see [Branch and seed pages](knowledge.md#branch-and-seed-pages)). GC1 (`POST /api/v1/graph/searches`) saves a graph search and GR1 (`GET /api/v1/graph/searches/{search_id}`) reads its header. Query keys:

- at most one time each: `root`, `cursor`, `generation`, `synthetic` (`true` or `false`), `direction`, `max_hops`, `node_limit`, `relationship_limit`, `work_limit`, `scan_bound`, `projection_member_limit`, `byte_limit`;
- at most ten times each: `predicate`, `basis`, `kind`, `platform`, `namespace`, `observation`.

Numbers are plain decimal digits without a sign or a leading zero. Any other key, a repeated single key, more than ten list values or a value that does not parse gives 400 `invalid_request` before the owner call. The owner codes `invalid_graph_page`, `invalid_graph_cursor`, `invalid_graph_branch`, `invalid_graph_entity`, `invalid_graph_selection` and `invalid_graph_traversal` give 400 `invalid_request` with retry kind `new-human-request`; `graph_search_not_found` gives 404 `not_found`; other owner codes give 503 `unavailable`.

Every page status, `restart_required` included, is HTTP 200 with the status in `data.status`. A page is a governed read: the `knowledge` owner supplies `checked_at`, the policy frontier and the display expiries. When stored search data cannot be read, `data` is only `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}` with `content_state` `source_free`. With `byte_limit` at most 786,432, a response stays below the 1,048,576-byte limit; an oversize item appears only as its ID in `data.omitted_oversize`. The ID lists of a page (`seed_query_results`, `omitted_oversize`, `repeated_entity_ids` and `unavailable_ids`) have at most 2,000 IDs each and, with `memberships`, at most 2,500 IDs together, with a count in `data.list_truncation` ([ID-list cap](knowledge.md#branch-and-seed-pages)). The API error codes and the client registry do not change.

## Research proposals and the A1 screen

S14 replaces the proposal and journey pages with the A1 screen. A1 shows the exact scope of a proposal, records the human approval and submits one task in a separate step. The client module `research.mjs` mounts on `[data-research]`. The server serves the A1 shell (`views.research_shell`) at `GET /proposals`, `GET /proposals/{id}`, `GET /knowledge/answers/{answer_id}/enrichment/new` and `GET /assistant-enrichments/{journey_id}`, also for an unknown or malformed ID (HTTP 200; A1 shows the not-found text). `GET /proposals/new` and `POST /proposals` stay: the supplied form saves one immutable proposal and redirects to `/proposals/{proposal_id}`. `smi_review.research_reads.ResearchReads` serves the reads and commands. It calls only public owner operations, holds no SQL and registers each route through `decisions.reply` (the S12 reply budget and admission check).

### A1 reads

| Route | Data |
| --- | --- |
| `GET /api/v1/proposals` (AR1) | Proposals of the workspace, newest first. Query keys `limit` (1–100, default 25) and `cursor` (the `next_cursor` of the previous page) |
| `GET /api/v1/proposals/{proposal_id}` (AR2) | The scope review: the exact scope, the route and its version, the limits, the spending basis, the uncertainty codes, the approval, the task status and `allowed_actions` |
| `GET /api/v1/answers/{answer_id}/enrichments` (AR3) | The gap of one answer and its newest 100 journeys, for the requester. Query keys `limit` (1–100, default 100) and `synthetic` (`true` or `false`) |
| `GET /api/v1/assistant-enrichments/{journey_id}` (AR4) | One journey: the answer link, the gap, the proposal, the pending scope of an interrupted save, the task and the completion |
| `GET /api/v1/proposals/{proposal_id}/evidence` (AR5) | The governed answer evidence of a journey proposal. A supplied proposal gives `not_applicable` |

AR1 to AR4 are source-free. AR5 is governed: it composes the checked time and frontier of the support owners (`ingestion` always, `knowledge` only when the answer support has an interpretation, S14-D2), and it withholds the findings (`restricted`) when the answer support is not usable now. A read writes no row. A stored value of a wrong type reads as `{state: "unreadable", code: "a1_value_unreadable"}`, never as an error. An oversized or non-finite stored number and a refused nesting also read as this unreadable value, never as digits and never as an error (AR1 to AR4). The AR1 cursor compares the stored time of its proposal in the database, so a time that the server cannot hold (year 10000, `infinity`) does not stop the paging.

### A1 commands

Each command body has exactly `request_id` (a canonical lowercase UUID) and `payload`. The CSRF token and the Origin check apply.

| Route | Payload | Receipt status |
| --- | --- | --- |
| `POST /api/v1/answers/{answer_id}/enrichments` (AC1) | `intent`, `subject_ids`, `search_query`, `published_from`, `published_before`, optional `include_synthetic` | `saved` or `duplicate` |
| `POST /api/v1/proposals/{proposal_id}/approval` (AC2) | `scope_digest`, `confirmed` (must be `true`) | `approved` or `duplicate` |
| `POST /api/v1/proposals/{proposal_id}/submission` (AC3) | `scope_digest`, `approval_id` | `accepted` or `duplicate` |

The approval and the submission are separate. AC2 records only the approval of a configured human and creates no task. AC3 submits one task from a saved approval; one approval admits at most one task, whoever submits it. An approval without a task stays visible after a restart (`allowed_actions` `["submit"]`). The owner request identity of a command is `a1:enrichment:<request_id>`, `a1:approval:<request_id>` or `a1:submission:<request_id>`. An exact retry returns the same IDs with `duplicate`; a changed body under the same request ID is a conflict and writes nothing. The owner checks the saved request before the current state: after the workspace and actor checks, an exact retry stays `duplicate` and a changed body (AC1: also a changed `include_synthetic`) gives the conflict, also when the stored scope is damaged or the answer is not visible with the new choice. Only new work gets `proposal_input_changed` or `synthetic_evidence_excluded` (S14 AC5). AC2 and AC3 check the proposal first: an unknown proposal or a proposal of another workspace gives 404 `enrichment_proposal_not_found`, also when the approval ID is not known. For new work, the stored proposal comes before the approval: a damaged scope or limits value gives `proposal_input_changed`, also when there is no saved approval. No payload field selects an actor, an origin, a route, a model, a limit or an approval.

### A1 reasons

The `error.reason` of an A1 route is one code of `A1_REASONS` or null.

- 404 `not_found`: `enrichment_proposal_not_found`, `assistant_enrichment_not_found`, `knowledge_answer_not_found`.
- 409 `conflict`: `proposal_scope_conflict`, `proposal_request_conflict`, `approval_request_conflict`, `proposal_already_approved`, `assistant_enrichment_request_conflict`, `task_request_conflict`, `proposal_input_changed`, `proposal_approval_required`, `assistant_knowledge_gap_required`, `assistant_proposal_not_saved`.
- 400 `invalid_request`: `invalid_enrichment_proposal`, `invalid_keyword_discovery_scope`, `synthetic_evidence_excluded`, `approval_confirmation_required`, `invalid_proposal_cursor`.
- 503 `configuration_required`: `proposal_human_approval_required`, `answer_requester_required`, `human_action_required`, `live_discovery_disabled`, `offline_task_route_unconfigured`, `assistant_keyword_discovery_unavailable`, `invalid_offline_route`.

Another owner code that ends in `not_found` is 404 with reason null, another code that starts with `invalid_` is 400 with reason null, and every other failure is 503 `unavailable` with reason null.

### Spending basis and uncertainty

- Spending basis: `no_external_spend`, `metered_unknown_final_charge`, `unknown`.
- Uncertainty codes: `market_coverage_unknown`, `capture_time_unknown`, `final_charge_unknown`, `route_cannot_supply_absent_field`, `supplied_reference_no_query_discovery`.
- Allowed actions: `approve`, `submit`.

The synthetic fixture and offline keyword routes have no external spend. The live keyword route is metered, and its final charge is unknown. `allowed_actions` lists an action only for a reader who may run it (S14-D1): `approve` when there is no approval and the reader is a configured approver, `submit` when there is an approval with no task. For a journey proposal, only the requester of the answer gets either action; another reader gets `[]`. `allowed_actions` is display data; each command checks the authority again.

### A1 screen

The screen shows each value through one display schema (`RESEARCH_DISPLAY`) and one function (`researchDisplay`) in `catalogs.mjs`, with `research.*` EN and KO keys. A null, unreadable, wrong-type or unknown value shows a catalog text, never a raw code. The scope version shows its stored text. A purpose that is exactly the gap template of the journey owner (`Investigate assistant knowledge gap: <gap>`) with a known gap code shows the label "Assistant knowledge gap follow-up" with the gap text of the screen language, in the list, the scope review and the pending scope. Every other purpose shows as stored, and the stored purpose does not change. A governed finding value that is an object, the account key of an assertion or the value of a caption interpretation, shows as labelled parts, and each code in it shows as catalog text; an object of another shape is unreadable. The approval needs an explicit confirmation. The open views, also the open page of the proposal list (one freshness key for each page), revalidate through the shared freshness utility, and the `scope_review` inspector clears its values when the answer support is withheld.

### A1 routes retired by S14

`POST /proposals/{id}/approve`, `POST /knowledge/answers/{id}/enrichments` and `POST /assistant-enrichments/{id}/approve` are retired: each answers 404 and writes no row. The list, detail, scope form and journey views of `proposal_views` and of the enrichment views module are removed; `proposal_views.supplied_form` stays. S15 removed the enrichment follow-up block of the old answer page; AR3 gives its facts. The facts of the retired views are in AR1 to AR4 (`tests/test_research_parity.py`).

### Internal agent tools

`smi_review.tools.AgentTools` is an in-process adapter for agents. `describe()` returns the tool descriptors (name, description, JSON Schema `inputSchema`). `call(context, name, arguments)` returns one result in the MCP shape (`isError`, `structuredContent`) and never raises. Trusted host code builds the `ToolContext`: the agent (an automation), the human requester, the workspace, a correlation ID and the exact scope that the requester entered. No `/api/v1` route serves a tool.

- Tool list: `knowledge.search`, `knowledge.read`, `campaign.recommend`, `enrichment.propose`, `enrichment.submit`, `proposal.read`, `task.status`, `task.events`, `graph.read`, `cost.allowance`.
- Human-only names: `proposal.approve`, `campaign.regenerate`.
- Tool errors: `tool_not_found`, `human_action_required`, `invalid_tool_arguments`, `agent_scope_not_human_supplied`, `not_found`, `conflict`, `refused`, `tool_result_too_large`, `unavailable`.

An agent cannot approve and cannot regenerate: a human-only name gives `human_action_required`. `enrichment.propose` saves a proposal only when each scope value is equal to the value that the human entered, code point for code point. `enrichment.submit` needs a saved human approval. A tool never sends `include_synthetic`, and it refuses a journey saved with synthetic evidence. A name longer than 128 characters, an unknown name or an argument outside the schema is refused before any owner call. A result above 1,048,576 bytes is `tool_result_too_large`. See [the tool owner](../src/smi_review/tools/AGENTS.md).

## Conversations and the K1 screen

S15 replaces the old question form and the old answer page with the conversation screen. A conversation is a saved thread of questions of one human (see the [glossary](../GLOSSARY.md)). The client module `conversations.mjs` mounts on `[data-conversations]`. The server serves the shell (`views.conversation_shell`) at `GET /knowledge/questions`, `GET /knowledge/conversations/{conversation_id}` and `GET /knowledge/answers/{answer_id}`, also for an unknown or malformed ID (HTTP 200; the screen shows the not-found text). `GET /knowledge/answers/{answer_id}/enrichment/new` keeps the A1 shell. `smi_review.conversation_reads.ConversationReads` serves the four reads and six commands. It calls only the public conversation owner (`smi_assistant.conversations.Conversations`) and the validity ports, holds no SQL and registers each route through `decisions.reply` (the S12 reply budget of 1,048,576 bytes and the admission check). See [the owner contract](knowledge.md#saved-conversations).

### K1 reads

| Route | Data |
| --- | --- |
| `GET /api/v1/conversations` (CR1) | The rail: the active, unexpired conversations of the actor, newest first. Each item has the ID, the title, the first input (cut at 200 code points), the synthetic choice, the head, the times and the draft state. Query keys `limit` (1–50, default 20) and `cursor` (the conversation ID of the last item) |
| `GET /api/v1/conversations/{conversation_id}` (CR2) | The log: the state, the title, the head, the times, the draft (`state`, `version`, `text`, `saved_at`, `expires_at`) and one page of turns. Each turn has its input, its state, its answer ID and the counts of included, omitted and cancelled context members. Query keys `limit` (1–20, default 20) and `before` (a decimal ordinal 1–501). `next_cursor` is the smallest ordinal of the page when older turns exist |
| `GET /api/v1/conversation-turns/{turn_id}` (CR3) | The sources of one turn: the input, the state, the times, the exact context (each member with its disposition, reason, item bytes, answer ID and input, the count of older turns, the digest and the bounds at acceptance) and the answer projection, or null when no answer exists |
| `GET /api/v1/answers/{answer_id}` (CR4) | The standalone answer: the answer projection, `question` (null after removal or for an expired conversation), `question_state` (`kept` or `removed`), `include_synthetic` and `turn` (the conversation and turn of the actor, or null). Query key `synthetic` (`true` or `false`, default `false`) |

The answer projection has the status, reason, usability, limitation, limits, findings, `withheld_reason`, missing information, the query result ID, the scope digest and compiler, the input support IDs (at most 100, with a count and a truncated flag), the selected IDs, the method, schema and model versions, the context digest, the cost operation, the times, the basis and the requester. Each finding has the support ID, the `label`, the kind, the value, the observation and publication IDs, the capture time, the source time and the freshness. The `label` names the value: it is the assertion field (for example `display_name`), the interpretation predicate (for example `brand_mention`) or the metric definition (for example `tiktok.web.views.v1`). The two answer views show it as **Finding name** (KO: **발견 사항 이름**), with the text that the source data has. A finding text, the label included, is cut at 2,000 code points.

CR1 and CR2 are source-free. CR3 and CR4 are governed only when the turn state is `complete` or `partial` and the findings are not empty. Then the read composes `compose_governed` over every actual input of the answer, selected or not, with the frontier keys `ingestion` and `knowledge`. Every other answer projection has `findings` `[]`. When one actual input loses process, display, retention or current status, the turn state is `unavailable`, `findings` is `[]` and `withheld_reason` is `answer_source_withdrawn`. A deleted or expired conversation reads with its state and no human text: CR2 gives `title` null, `draft` null and `turns` `[]`, and CR1 omits it. A read writes no row. A stored value of a wrong type, an out-of-range number or a time that the server cannot hold reads as `{state: "unreadable", code: "k1_value_unreadable"}`. An effective expiry with one such stored term is unreadable, also when the other term is readable. In CR3, the member `position` (1–10) and `item_bytes` and the stored bounds `max_turns` (0–10) and `max_bytes` (0–16,384) follow the same rule.

CR4 also works when conversation storage is off. A turn answer of another actor gives 404 `knowledge_answer_not_found`. Every other answer of the workspace stays visible to each human of the workspace. A synthetic answer without `synthetic=true` gives 400 `synthetic_evidence_excluded`.

### K1 commands

Each command body has exactly `request_id` (a canonical lowercase UUID), `payload` (an object) and, where the table says so, `expected_head`. The CSRF token and the Origin check apply. A missing key, an extra key or a value of the wrong type gives 400 `invalid_conversation_request`, unless the table names another reason. A boolean is never an integer.

| Route | Body | Receipt status |
| --- | --- | --- |
| `POST /api/v1/conversations` (CC1) | Optional `title` (1–120 code points, not blank, or null) and optional `include_synthetic` (boolean, default false) | `created` or `duplicate` |
| `POST /api/v1/conversations/{conversation_id}/turns` (CC2) | `expected_head` (the head that the client read); payload `input` (not blank, at most 4,000 UTF-8 bytes) and `draft_version` (integer or null) | `accepted` or `duplicate` |
| `POST /api/v1/conversation-turns/{turn_id}/answer` (CC3) | Payload `{}` | `prepared` or `duplicate` |
| `POST /api/v1/conversation-turns/{turn_id}/cancellation` (CC4) | Payload `{}` | `cancelled` or `duplicate` |
| `POST /api/v1/conversations/{conversation_id}/draft` (CC5) | `expected_head` (the draft version that the client read); payload `text` (at most 4,000 UTF-8 bytes; blank text is allowed) | `saved` or `duplicate` |
| `POST /api/v1/conversations/{conversation_id}/deletion` (CC6) | Payload `confirmed` (must be `true`) | `deleted` or `duplicate` |

A receipt has `status`, `conversation_id`, `turn_id`, `answer_id`, `head`, `draft_version` and `state` (a turn state or null). It holds no human text and no source value. CC2 accepts the turn and calls no model. CC3 prepares the answer of one turn: it calls the model at most one time for each turn. CC3 and CC4 are idempotent for each turn, so their `request_id` is required but not stored. Each command first checks the storage and the authority and removes the expired conversations and drafts of the workspace, before the server parses the body. Thus a refused body also keeps this expiry. CC6 sends `confirmed` `false` to the owner, which checks it after the existence and the saved deletion request. No command creates or changes a proposal, an approval, a task or an acquisition. No body field selects an actor, a workspace, a model, a route, an approval or a scope.

### K1 reasons

The `error.reason` of a K1 route is one code of `K1_REASONS` (22 codes) or null.

- 404 `not_found`: `conversation_not_found`, `conversation_turn_not_found`, `knowledge_answer_not_found`.
- 409 `conflict`, retry `new-human-request`: `conversation_request_conflict`, `conversation_head_conflict`, `conversation_draft_conflict`, `conversation_deleted`, `conversation_expired`, `conversation_turn_limit_reached`, `conversation_turn_cancelled`, `conversation_turn_preparing`. `conversation_head_conflict` and `conversation_draft_conflict` carry `expected_head` and `current_head`.
- 409 `conflict`, retry `operator-reconciliation`: `conversation_state_unreadable`.
- 400 `invalid_request`: `invalid_conversation_request`, `invalid_conversation_input`, `invalid_conversation_title`, `invalid_conversation_draft`, `invalid_conversation_head`, `invalid_conversation_cursor`, `deletion_confirmation_required`, `synthetic_evidence_excluded`.
- 503 `configuration_required`: `conversation_persistence_disabled`, `human_action_required`.

Another owner code that ends in `not_found` is 404 with reason null, and another code that starts with `invalid_` is 400 with reason null. Every other failure is 503 `unavailable` with reason null. With conversation storage off, every K1 route except CR4 answers 503 `configuration_required` with `conversation_persistence_disabled` and writes no row.

### Conversation screen

The screen shows the rail (CR1), the log (CR2), the composer, the sources of each turn (CR3, inline and in the `conversation_turn` inspector with `?turn=<turn_id>`) and the standalone answer (CR4). The marketer can create, open and delete a conversation. Deletion needs an explicit confirmation.

- After an `accepted` receipt, the screen sends CC3 for the turn without a user action.
- While a shown turn is `accepted` or `preparing`, the screen reads CR2 every 3,000 ms through its freshness view. It stops when every shown turn is final. A turn in the state `accepted` shows **Prepare** (CC3) and **Cancel** (CC4) (KO: **준비** and **취소**).
- Enter sends the text. Shift+Enter adds a new line. Enter during an IME composition never sends. Text above 4,000 UTF-8 bytes stays in the box with a message, and the screen sends and saves nothing.
- The screen saves the draft 1,000 ms after the last input, with at most one save in flight. It also saves at once when the page hides or when the marketer follows a link that leaves the screen (`keepalive`). A leave during a draft save or a send keeps its intent: when that request ends, one save of the newest text goes at once. An exact resend after an unknown send result also waits for a draft save in flight; when the resend carried an older draft version, one save empties the draft after the receipt. A page leave applies to each thread that the page holds in memory. After a send, the screen does not save and does not name a draft version until a CR2 read shows the stored draft. When another window stored a different text, the screen shows the draft conflict and keeps that text. Known limit: when the browser destroys the page while a draft save or that CR2 read is in flight, no script runs after the response, so a newer text is not saved. A draft conflict stops the automatic saves and offers two actions: keep my text, or load the saved text. Each action makes its own CR2 read; when this read fails, the two actions show again. A conflict that a lost response of the same send caused ends when the receipt arrives and CR2 shows no text of another window.
- The composer text, the caret and the scroll position stay in memory for each thread, also across an EN/KO switch. A page load keeps only the saved draft. The client keeps no browser storage.
- When a read or a command finds the conversation deleted, expired or not found, the screen clears the thread and shows the catalog text of that state.
- For a turn with an answer, the screen reads AR3 and shows the gap with the S14 display codes. It reads AR3 again when the turn state changes, so the gap shows when the answer ends. The standalone answer page does the same when the status of the answer changes. For each journey it shows only the approval state (S14 display code), a link to the journey review screen and, when the journey has a task ID, a link to the task screen `/tasks/{task_id}`. It shows no task status text and no generated prose. With a synthetic conversation, the links keep `?include_synthetic=yes`.
- With storage off, `/knowledge/questions` shows that asking needs conversation storage. `/knowledge/answers/{answer_id}` still shows CR4.

Every visible text comes from the `conversation.*` keys of `catalogs.mjs` in EN and KO, through the one display schema `CONVERSATION_DISPLAY`. The `assistant` navigation destination keeps `/knowledge/questions` and adds the prefix `/knowledge/conversations`.

### Routes retired by S15

`POST /knowledge/questions` (the old question form) answers 404 and writes no row. `GET /knowledge/questions` and `GET /knowledge/answers/{answer_id}` serve the conversation shell instead of the old form and the old answer page. The old answer views module and the enrichment views module (the follow-up block of the old answer page) are removed. Their facts are in CR1 to CR4 and AR3 (`tests/test_conversation_parity.py`). The old literal support filter `text` is dropped: the scope comes from the question. `smi-ingest ask-knowledge` stays.

## Task reads and the task screen T1

S13 adds four source-free or governed task reads under `/api/v1` and the client task screen T1. The [task contract](tasks.md#task-progress-events-and-task-reads) gives the owner rules: the progress events, the T1 state rule, the bounds and the stored-value rules. `smi_review.task_reads` registers the four routes. No route changes a task, attempt or event row, starts a dispatch or creates a cost operation.

### Task reads

All routes are GET routes under `/api/v1`. They use the S04 and S10 transport rules ([D2](#d2-versioned-adapters-and-transport)). `allowed_actions` is `[]` on each read.

| Read | Route | Owner call | Content state |
| --- | --- | --- | --- |
| TR1 | `GET /api/v1/tasks?status=&outcome=&origin=&campaign_id=&cursor=&limit=` | `AcquisitionTasks.page` | `source_free` |
| TR2 | `GET /api/v1/tasks/{task_id}` | `AcquisitionTasks.status` | `source_free` |
| TR3 | `GET /api/v1/tasks/{task_id}/events?after=&limit=` | `AcquisitionTasks.events` | `source_free` |
| TR4 | `GET /api/v1/tasks/{task_id}/lineage?synthetic=` | `TaskLineage.current` (`TaskLineage.read` and the validity ports) | `governed`, or `source_free` for a task with no support item and no publication member |

The `data` keys are:

- TR1: `tasks` (each `{task_id, origin, campaign_id, state, status, outcome, submitted_at, finished_at}`) and `next_cursor` (a task ID or null).
- TR2: the task facts, `state`, `execution`, `failure`, `waiting`, `historical_coverage`, at most 20 `attempts` and 20 `publication_ids` with their counts and truncated flags, `completion`, `head`, `plan` and the other parity keys of the retired task page. `plan` is null for a supplied-reference task. Otherwise it is the source-free [acquisition plan](tasks.md#acquisition-plans).
- TR3: `events`, `cursor`, `head`, `removed_through` and `reset` (null or `{oldest_sequence}`).
- TR4: `task_id`, `authority`, `limits`, `stages`, at most 20 `attempts` and 20 `publications`, at most 100 `support` items with `support_count`, `support_visible`, `support_truncated` and `support_restricted`, the counts and truncated flags of the other lists, `costs_href` and `include_synthetic`.

The parsers check each value before the owner call:

- Each query key occurs at most one time. An unknown key or a repeated key gives 400 `invalid_request`.
- TR1 `status`, `outcome` and `origin` take only the closed values. `campaign_id` and `cursor` take a canonical lowercase UUID. `limit` is 1–100, and the default is 25.
- TR3 `after` is a decimal integer from 0 to 2,147,483,647, with no sign, no leading zero (except `0`) and at most 10 digits. The default is 0. `limit` is 1–100, and the default is 50.
- TR4 `synthetic` is `true` or `false`, and the default is `false`.
- A path task ID that is not a canonical lowercase UUID string (also upper case, no hyphens or braces) gives 400 `invalid_request`.
- An owner refusal (`invalid_task_list_query`, `invalid_task_event_cursor`, `invalid_task_event_limit`) gives 400 `invalid_request`. A canonical task ID that is unknown or of another workspace gives 404 `not_found` with retry kind `same-read`.
- Each error envelope of a task read has `error.reason` (null).

Each read registers through `reply.read` with its `ReplyShape`, so each reply fits the S12 reply budget ([decision routes](#decision-routes)). Each response is HTTP 200 at each admitted bound and never 500 for size. A value that cannot fit becomes `{"state": "unreadable", "code": <code>}` with the code of the read: `task_list_unreadable`, `task_status_unreadable`, `task_events_unreadable` or `task_lineage_unreadable`. The capped lists are TR2 `attempts` and `publication_ids`, and TR4 `support`, `publications` and `attempts`. Each capped list stays a list and reports its count and its truncated flag after the budget. TR1 is paged by the budget: a page can hold fewer than `limit` tasks, and `next_cursor` then names the last held task. TR3 is not paged by the budget, because a page of 100 events fits.

A withheld TR4 envelope carries `selection: {kind: "task_lineage", task_id}` and the closed `reason` (`restricted` or `unavailable`). TR4 frontiers are keyed by `ingestion` and `knowledge`. Each frontier holds only an owner whose port the read called.

### Task screen T1

`GET /tasks` and `GET /tasks/{task_id}` serve the client shell (`views.tasks_shell`). The client module `tasks.mjs` mounts T1. The `pipeline` navigation destination, the `CompletionInbox` task link `/tasks/{id}` and the 303 `Location` of `POST /campaigns/{id}/tasks` do not change. S14 retired `POST /proposals/{id}/approve`: it answers 404. AC3 on the A1 screen gives the task ID, and the screen links to `/tasks/{id}`.

The list (`/tasks`) reads TR1. The URL query keys `status`, `outcome`, `origin` and `campaign_id` set the filters. A value outside the closed lists shows the invalid-filter text and sends no request. The next-page control reads TR1 from `next_cursor`. Each row shows the task ID link and the T1 state. The row `status`, `outcome` and `origin` and the filter options show the `task.lifecycle.*`, `task.outcome.*` and `task.origin.*` text. The option `value` attributes and the query values stay the codes.

The timeline (`/tasks/{task_id}`) reads TR2 and TR3 through one S04 freshness view (key `task:<task_id>`):

- One revalidation reads TR3 from the last `cursor`. Then it reads the next page from each returned `cursor` until `cursor` is equal to `head`.
- On `reset`, T1 drops its rows, shows `task.timeline.reset` and rebuilds the rows from the returned events.
- When TR2 gives 404 or 400, T1 shows `task.notFound`. This also applies to a malformed task ID.

T1 has this element text contract:

- `[data-task-state]`: the `task.state.*` text of the T1 state.
- `[data-task-accepted]`: the acceptance time. With an `accepted` event, T1 shows its time. With no `accepted` event (removed by retention, or a legacy task), T1 shows the TR2 `submitted_at` with `task.timeline.acceptanceFromSubmit`. Then `[data-task-history-note]` shows `task.timeline.historyRemoved` (`removed_through` above 0) or `task.timeline.historyNotRecorded` (a `snapshot` event at `sequence` 1).
- `[data-task-event]`: one element for each event, with `data-sequence`. Its children are `[data-phase]` (`task.phase.*`), `[data-time]` (`recorded_at`, or `task.timeline.timeUnknown` when it is null), `[data-code]` (`task.code.*`, absent when `code` is null) and `[data-publication]` (the publication ID, absent when null). An unknown phase or code shows `task.phase.unknown` or `task.code.unknown`.
- `[data-task-facts]`: the facts of TR2 and TR4, each in `[data-fact="<key>"]` with a `task.fact.*` label. The values of `status`, `outcome`, `origin`, `execution` and `progress` show the `task.lifecycle.*`, `task.outcome.*`, `task.origin.*`, `task.execution.*` and `task.phase.*` text. `progress` shows the `task.lifecycle.*` text for the status fallback of an empty stored progress. The `data-value` attribute keeps the code. A code that the client does not know shows the `unknown` entry of its first map (`task.phase.unknown` for `progress`), else `task.value.unknown`, never the code.
- The inspector stage lines show the `task.stage.*` text, and the completion stage the `task.outcome.*` text, with the code in `data-value`.

The section "Acquisition plan" (`[data-task-plan]`, S27) comes after the daily allowance. A null plan has no section. Its attributes are:

- `data-plan-state` holds the plan state. The first line of the section gives its text.
- `[data-plan-step="1"]` and `[data-plan-step="2"]` hold the steps in order.
- `[data-plan-field="<name>"]` in a step holds one member of TR2. A nested member has the name `<member>.<key>`, for example `estimate.expected`. The members `field_support` and `earlier_unknown` (S28) come after `source_outcome`. A list of records, for example `field_support.fields`, has one line for each item, and each line has the same attribute value.
- `[data-plan-statement="<item>"]` holds one of the ten items of the result statement of a finished task.

The texts say that the value is an operator estimate and that the final charge is unknown. The section adds no command, timer or read.

Each value of T1 and of the `task_lineage` inspector shows through one display function, `taskDisplay` of `catalogs.mjs`, with its entry in the display schema `TASK_DISPLAY` (R3-C1). The schema has the roots `list` (a TR1 row), `task` (TR2), `event` (a TR3 event) and `lineage` (TR4). It declares each wire key whose value the screen shows as text. A key that the screen uses only as an attribute, a link, a page cursor or a condition is not in the schema; `tests/test_task_parity.py` lists these keys in one literal and checks the real reads against the schema and that list. The schema declares each leaf with one of these kinds:

| Kind | Text | `data-value` |
| --- | --- | --- |
| `data` | A free value (text, an ID, a time or a number) as it is. | Nothing. |
| `count` | A safe integer as a number. | Nothing. |
| `flag` | `task.value.yes` or `task.value.no`. | Nothing. |
| `code` | The text of the first map of the leaf that has the code. A code that no map has shows the `unknown` entry of the first map that has one, else `task.value.unknown`. | The code. |
| `actor` | The actor ID and the `task.actorKind.*` text of its kind. | The kind. |
| `record` | Each declared field that is present, as `task.field.*` label and value, joined by `; `. | The codes of its fields. |
| `list` | The items, joined by `, `. | The codes of its items. |
| `counts` | Each count name as the text of its map, with the number. | The count names. |

Null shows `task.fact.none`. The unreadable value and a value of a wrong JSON type show `task.value.unreadable`. A nested record or list is in parentheses. The function never shows JSON text, a field name or a raw code. The codes of the ingestion run status, the observation status, the run count names, the allowance enforcement, the disposition names, the discovery decision and reason, the supplementation reason, the route, the intent, the failure phase, the coverage statements, the actor kind and the publication availability show through the `task.runStatus.*`, `task.observationStatus.*`, `task.enforcement.*`, `task.disposition.*`, `task.discoveryDecision.*`, `task.discoveryReason.*`, `task.supplementationReason.*`, `task.code.*`, `task.scopeRoute.*`, `task.intent.*`, `task.failurePhase.*`, `task.coverageScope.*`, `task.marketCoverage.*`, `task.actorKind.*` and `task.availability.*` keys. The `data` kind is only for a leaf with an open value set. The option `value` attributes and the query values stay the codes.

T1 has these links:

- **Open lineage** opens the shared inspector with the `task_lineage` kind ([task lineage in the inspector](#task-lineage-in-the-inspector)).
- The costs link goes to `/tasks/{task_id}/costs`, which serves the task view of the S1 shell.
- The completion link goes to `/inbox/{event_id}`.
- The regeneration offer link goes to `/?view=offer&offer=<event_id>`, only when `regeneration_offered` is true. T1 does not accept or change the offer.

T1 builds text nodes only, so stored text never becomes markup. Each text comes from a literal `task.*` key or from `taskDisplay` and the finite task maps of `catalogs.mjs`, with EN and KO values. A locale change runs the label functions again on the same elements and starts no read.

### Task lineage in the inspector

S13 adds the selection kind `task_lineage` to the shared inspector of `workspace.mjs`. The URL query `?lineage=<task_id>` opens it, and `&synthetic=true` includes synthetic support. A value that is not a canonical UUID shows the not-found text. The inspector reads TR4 through the S04 freshness utility (`freshness.open`, key `task-lineage:<task_id>`). It renders the stages, the original authority and resource limits, the attempts (producer, recovery count, resumed by, recorded phases and run), the publications with their current availability and the support counts and items. Each revalidation renders the whole view again, so an item that the newest response leaves out goes away. A withheld response clears the view.

### Task cost page

`GET /tasks/{id}/costs` serves the S1 shell with the task view ([S1](#spending-and-the-s1-screen)). SR4 gives the newest 100 exact task operations from `UsageAccounting.task_operations`, with `truncated`, and the allowance view of each scope. The task view shows the current cost control of each operation and links each operation to its operation view. The retired task and lineage pages showed these items before. A missing cost is unknown, never zero.

### Task routes retired by S13

| Retired route | Result | Replacement |
| --- | --- | --- |
| Legacy HTML of `GET /tasks` | Replaced: the route serves the T1 shell | T1 list with TR1 |
| Legacy HTML of `GET /tasks/{id}` | Replaced: the route serves the T1 shell | T1 timeline with TR2 and TR3 |
| `GET /tasks/{id}/lineage`, also with `?include_synthetic=yes` | 404 `record_not_found`, writes nothing | The `task_lineage` inspector kind (`?lineage=<id>`, `&synthetic=true`) with TR4 |

`GET /campaigns/{id}/tasks/new`, `POST /campaigns/{id}/tasks`, the inbox addresses and the proposal pages stay. S29 serves the inbox addresses with the N1 shell. `GET /tasks/{id}/costs` stays as an address; since S26 it serves the S1 shell.

### T1 browser checklist

The S25/S35 human reviewers do these checks in a real browser. The checklist is not a completion gate of S13. The automated proof uses Node stub tests and HTTP tests only.

1. Open `/tasks`. Make sure that the list shows the newest tasks with their states, and that the next-page control loads older tasks.
2. Set each filter (status, outcome, origin, campaign ID). Make sure that the list changes. Set a bad filter value in the URL. Make sure that the invalid-filter text shows.
3. Open a task. Make sure that the timeline shows each event with its phase, time, code and publication link, in sequence order.
4. Run a worker on a queued task while the timeline is open. Make sure that new events show after a revalidation.
5. Open a task with removed history (more than 1,000 events) and a legacy task. Make sure that the reset text and the history notes show, and that the acceptance line uses the submission time.
6. Select **Open lineage**. Make sure that the inspector shows the stages, attempts, publications and support, and that `&synthetic=true` changes the support list.
7. Switch the locale between EN and KO. Make sure that all T1 and inspector text changes and that the page starts no new read.
8. Open `/tasks/not-a-uuid` and `/tasks/<random UUID>`. Make sure that the not-found text shows.

## Campaign workspace and evidence inspector

`GET /` shows the client campaign index, the campaign detail and the shared evidence inspector of S10. `smi_review.workspace.ReviewWorkspace` composes the public owner reads. It holds no SQL and infers no lease. The URL query holds the selection: `/?campaign=ID` opens a campaign, and `/?campaign=ID&candidate=ID` also opens the inspector for that comparison candidate. A `candidate` without `campaign` opens the index and the inspector. Back and Forward follow the query. A reload, a new tab and a reload after a server restart reopen the same screens. A value that is not a canonical UUID, or a `404`, shows the not-found text. `GET /` returns `503` with `database_unavailable` when the campaign store cannot be read. The workspace of `GET /` is translated: it is not wrapped in the English legacy mark (`legacy-content lang="en"`), and the page does not show the "This workflow is currently in English" notice. The legacy pages keep that wrapper and notice.

The new campaign index replaces the old home page. It does not show the "Loaded evidence" dataset panel or a total campaign count; both were removed on purpose. For each campaign it shows the objective, brand, target market, brief and shortlist versions, owner, creation time and a link to the detail. It also shows the empty text, the create-brief link and the "Load your evidence first" guidance when the dataset count or the catalog count is zero. S12 replaces the old campaign, comparison and shortlist pages with the [decision screens](#campaign-decisions) and retires their form routes.

### Index and detail reads

- `GET /api/v1/campaigns` accepts only `cursor` and `limit`, each at most once. `limit` is plain decimal digits with a value from 1 to 100; the default is 25. A sign, a leading zero, an underscore, a space or an empty value gives `400` `invalid_request` before any owner read. The order is `created_at` descending, then `id`. `next_cursor` is an opaque keyset. Each campaign is returned once over all pages, and a campaign saved between two page requests is on no later page. A well-formed cursor after the end gives an empty list and a null `next_cursor`; the screen then shows the "no more campaigns" text, not the empty-campaign text. `data.inputs` holds `dataset_count` and `catalog_count`. A campaign whose current brief document cannot be read is `{campaign_id, unreadable: "campaign_brief_unreadable"}`, and the other items stay. The index uses the same document rule as the detail, including the criteria; the profile is not part of the index rule.
- `GET /api/v1/campaigns/{campaign_id}` returns `CampaignStore.read_campaign_overview`: the heads, the brief history, each comparison with its `source_mode` and its `candidates` (only `candidate_id` and `position`), and the shortlist metadata. It does no governed read, no purge and no write. `allowed_actions` holds `revise_brief` for a human actor, `open_planning`, and `inspect_comparison` when a comparison has a candidate.

Both reads are source-free. Each source or human text value is cut at 500 characters in the index and at 2,000 characters in the detail and the inspector, counted in Unicode code points. Each object with a cut value has `truncated_fields`, the list of its cut keys. A string entry of a list that holds human text, such as `document.platforms[]`, is cut too, and the object that holds the list lists that key. The judgment `reason` text in `derived.judgments` and `conflicts` is cut. Identities, codes, enum values and dates are never cut: member `reason` codes, `*_id` values, `*_ids` lists, `unknowns`, `product_ids`, `known_accounts`, `truncated_fields`, account-key identity fields and criterion `kind` and `id`. The rule uses the path of the value, so a judgment `reason` and a member `reason` are treated differently. A response that is still over 1 MiB after the cut fails with `response_too_large`. This is a known limit.

### Inspector read

`GET /api/v1/evidence/candidates/{candidate_id}` accepts only `synthetic` (`true` or `false`). The selection is one comparison candidate. This rule applies to both comparison modes, frozen-dataset and current-knowledge. A member is one observation of the candidate's support rows. One read returns at most 100 members, with the exact `total_members`, `returned_members` and `truncated`. Members after the first 100 are counted, and they are never read or listed. Their content-free retention and synthetic states still feed the body purge and the synthetic check. When `truncated` is true, the candidate body is withheld (`body_state` `withheld_truncated`). Thus a candidate with more than 100 observations shows no body. This is a known cost.

The read shows separate bases: `observed` (permitted source values with their stored `state`, one of `observed`, `not_returned`, `unavailable` and `removed`, and each date in its own key; `published_at` is the date of the item's own subject (the entity of the item's assertion) in the member's derivation: the stored text value of that subject's `published_at` field assertions with state `observed`, by `smi_ingestion.support.subject_published_at` through `IngestedEvidence.read(..., published_at=True)` under the display policy check. It is null when that subject has no such assertion (also when another post of the same observation has one), when its values differ, or when a stored value is not text (a number, list or object); it never comes from another date, another subject or the import time), `derived` (supported interpretations, the stored judgments and unknowns when `body_state` is `shown`, and a generated criteria profile), `human` (the exact human brief criteria, also when the comparison ran on generated criteria), `members` and `conflicts`.

- Member rule, in this order: a stored policy that cannot be read gives `unavailable` and `source_policy_unreadable`. A policy that does not permit display and retention, is revoked, or expires at or before the checked time gives `unavailable` and `source_policy_denied`. An interpretation that is no longer supported gives `unavailable` and `superseded_review_required`. A superseded derivation gives `review_required` and `superseded_review_required`.
- `availability` is `unavailable` when every returned member is blocked, `partial` when some are, `review_required` when only superseded members are present, and `available` otherwise.
- `body_state` is one of `purged`, `unreadable` (`candidate_body_unreadable`), `withheld_truncated`, `withheld_member_unavailable`, `withheld_review_required` and `shown`, in this precedence. A display-withdrawn member (`can_display = false`) withholds the whole body, which returns after the policy is restored; a revoked or expired member is a retention loss (`body_state: "purged"`): the stored body is purged and a later restored policy does not bring it back. In both cases the member counts as withdrawn, `availability` is `partial`, and the other members keep their observed values and interpretations.
- A stored account key that cannot be read gives `selection.unreadable` `candidate_identity_unreadable`; a brief that cannot be read gives `human.unreadable` `campaign_brief_unreadable`. A stored brief document, executable profile, candidate body or account key nested deeper than 32 levels cannot be read, and a stored judgment `reason` that is present must be a string. The detail then shows that brief as `{id, version, unreadable}` and the other values stay.

The envelope is governed, with a frontier keyed by `campaigns`, `ingestion`, and `knowledge` when a returned member has an interpretation. The dataset checks run for every frozen-dataset candidate before the member checks, through the content-free `EvidenceSetReader.check_dataset`: a candidate with no support members of a synthetic dataset (without `synthetic=true`) or of a dataset whose member count differs from its manifest is withheld like a candidate with members. Otherwise a candidate with no support members gives a source-free response with the stored judgments (the `empty` view). The envelope is withheld when every returned member is blocked (`reason` `restricted`, with member IDs and reasons), when a member is synthetic and `synthetic` is not `true` (`reason` `restricted`, `exclusion` `synthetic_evidence_excluded`), and for invalid owner metadata or a frozen dataset whose member count differs from its manifest (`reason` `unavailable`). A withheld `selection` has only `kind` and `candidate_id`. Source links are HTTP(S) with a non-empty host name and no user information, in any letter case of the scheme; a port without a host (`http://:80/p`) or an empty user name is refused; they are never fetched or embedded.

The owner validity ports read no source value:

- `IngestedEvidence.validity` (current-knowledge pairs come from `KnowledgeQueries.support_references`) and `EvidenceSetReader.validity` (frozen datasets) give the same result for equal member states: `checked_at` (the owner transaction time), an opaque `frontier`, `expiries` and the member states. A stored policy that cannot be read denies display and purges nothing.
- `KnowledgeQueries.validity` gives the support state of exact interpretation IDs.
- `CampaignStore.read_candidate_evidence` composes them in one transaction and applies the existing campaign purge. It returns the checked time, frontier and expiry list of each owner (`campaigns`, `ingestion`, and `knowledge` when a returned member has an interpretation) as the owner returned them. Only the returned members whose interpretations the knowledge owner still supports are nominated (`display_ids`) for the ingestion expiry list; the knowledge validity is read first for that reason.

Before the composition, `compose_governed` in `src/smi_review/api/contracts.py` checks every owner result: `checked_at` is a timezone-aware time, the frontier is a non-empty string, and each expiry is a timezone-aware time after that owner's `checked_at`. Each of these times must convert to UTC, and `checked_at` plus 300 seconds (the largest display age) must not overflow. A broken value of any owner withholds the read with `reason` `unavailable`. The envelope `checked_at` is the earliest owner checked time, and its expiry list is all owners' expiries together. The deadline is the earliest of `checked_at` plus `display_max_age_seconds` and every expiry. The ingestion expiries are those of the returned members that the read reports as `available` or `review_required`: their policy permits display and retention, and the knowledge owner still supports each of their interpretations. A member that is `unavailable` for any reason adds no expiry. A capture date of any age adds no expiry. The router takes its request time from the owner transaction, so a database clock ahead of the application host does not withhold the read. The frontier changes when, for a member, a process, display or retention flag, the revocation, the expiry, the retention purge, the derivation state or the interpretation state changes, and when the body is purged. It does not change for other events, for a restart or for time alone.

The inspector uses the shared freshness controller with one view per `candidate:ID` key. It shows one view state at a time: `loading`, `stale`, `unavailable`, `restricted`, `empty`, `partial`, `review_required` or `available`. The freshness reasons `invalidated`, `navigation` and `closed` show the unavailable text. An error while the lease is valid keeps the values; an error after the lease expired keeps `stale`. Every view state, body state, member reason and code has one entry in the finite maps of `src/smi_review/static/client/workspace.mjs`, and an unknown code shows the unavailable text. A governed response whose `availability` is not `available`, `partial` or `review_required` (an unknown value, null, missing or `unavailable`) shows the `unavailable` view state: the member IDs stay listed and no governed value is rendered. Screens create text nodes only, so stored text never becomes markup.

### Source capability reads

`GET /api/v1/source-capabilities` and `GET /api/v1/source-capabilities/{route_id}` accept no query key. A query, also an empty `?`, gives 400 `invalid_request` with retry kind `new-human-request`. A `route_id` that does not match `[a-z0-9-]{1,64}` gives 400 `invalid_request`. A well-formed ID that is not installed gives 404 `not_found` with retry kind `same-read`. An empty segment gives the router's 404 `not_found`.

Both reads are source-free, with `frontier: null`, `display_valid_until: null` and no allowed action. The list `data` is `{registry_version, configuration_digest, routes}`, and each route is its registry entry plus `readiness`.

Start a local server with a pilot configuration, then read both routes:

```bash
uv run --locked smi-review --config pilot.toml
curl -s http://127.0.0.1:8765/api/v1/source-capabilities
curl -s http://127.0.0.1:8765/api/v1/source-capabilities/tiktok-oembed
```

The server listens on `[review].port` (default 8765). The first response has `kind`, `content_state`, `allowed_actions` and `data` with `registry_version`, `configuration_digest` and `routes`. The second response has the `tiktok-oembed` entry with its `readiness` object. The registry entries and the readiness facets are described in [the source capability registry](source-integrations.md#source-capability-registry). `ReviewWorkspace` serves them through `SourceCapabilities` from pilot composition. A review app that has no pilot composition returns 503 `configuration_required`. `GET /readiness` is unchanged.

### Locale preference

`POST /api/v1/preferences/locale` takes `{request_id, expected_head, payload: {locale}}` and no other key. `smi_review.preferences.LocalePreferences` saves the locale (`en` or `ko`) of the local actor as an append-only revision in `review_locale_preferences`; `smi-ingest migrate` creates the table. `expected_head` is the current version, or null when there is no row. The receipt is `{status, locale, version}` with the status `saved` or `duplicate`. The same request ID with the same locale returns the original version, also after newer saves and a restart. The same request ID with another locale, or a stale head, gives `409` `conflict`. Another locale value gives `400` `invalid_request`. The command needs the CSRF header and the same Origin, like every API command.

The bootstrap returns `locale_preference`, the stored head of the actor. A row with a damaged locale gives a null `locale` with that row's `version`, and a save with that version as `expected_head` works. Both values are null only when no row exists; `locale_preference` is null when the read fails. An `expected_head` below 1, including 0, gives `400` `invalid_request`. A valid `?locale=` applies to that page only and leaves the saved row unchanged. Without it, the saved locale of the actor applies. A stored value other than `en` or `ko`, no row, or a failed read gives English. The language switch changes the page at once and sends the command; when the save fails, the page shows the unsaved notice and keeps drafts and IDs. A locale change renews no lease and starts no governed read.

## Shared pilot configuration and readiness

`smi-review --config PATH` and `smi-ingest --config PATH` use the same validated composition. See the [TOML schema and exact secret references](development.md#validated-pilot-configuration). `GET /readiness` returns the configuration digest and, for each route, the source-free mode, installed state, missing local prerequisites and unverified live acceptance. It gives four more keys for the model route when the file has a model reference (see the table below). The normal loopback Host, no-store and content protections apply. The route does no provider I/O, migration, catalog or cost setup, task admission or recorded activation. If missing referenced secrets prevent the server start, the read-only CLI also gives pre-start diagnostics.

When the file has `model_env` or `endpoint_env`, the row `model` also has these keys:

| Key | Value |
| --- | --- |
| `model` | The model name, or null when the product cannot resolve it |
| `endpoint` | The base address of the API, or null when the product cannot resolve it |
| `endpoint_default` | True for `https://api.openai.com/v1`, false for another address, or null |
| `model_contract` | `verified`, `operator_declared`, or null when the model name is not resolved |

If a variable is absent or its value is not valid, `missing_prerequisites` holds the code with the variable name, for example `missing_model_setting:LLM_MODEL`. The [codes of the two keys](development.md#model-name-and-endpoint-from-the-environment) are in the development document. The digest is then the digest of the file without the values of the variables.

The configured catalog is the default only for new campaign and investigation forms. Saved briefs keep their own valid pinned catalogs. The defaults for topic cadence and retention fill new forms and do not rewrite revisions. Criteria from the fixture model are visibly simulated, and they stay additive and explicitly selected. The deterministic ranking and the first-support selection of the fixture prove only the composition. Semantic model dispatch is unavailable for that fixture.

Existing constructor injection stays supported.

## Shared client foundation

The installed shell follows the approved layout A. It has destinations on the left, the existing workflows in the center and an evidence region on the right. The evidence region holds the shared governed inspector of S10 ([campaign workspace](#campaign-workspace-and-evidence-inspector)); without a selection it shows its empty text. `src/smi_review/static/client/*.mjs` are bundled ES modules with no build, CDN, downloaded fonts or browser storage. The single `navigation.json` registry defines destinations, groups, keys and English fallback labels. The existing server URLs and form enhancements stay active.

The shell uses Signal `#E6002A`, Petal `#F4ABAF`, Graphite `#3E3A39` and White `#FFFFFF`, system CJK fonts, text states, visible focus and reduced-motion rules. Technical checks do not establish the rendered quality.

### D1. Shell, locale and state

`entry.mjs` starts `shell.mjs`. `startShell(document, options)` consumes the actual bootstrap and marks the active destinations. The EN/KO buttons update the text, the safe attributes and the document language through `i18n.mjs`. They keep the control nodes, the criterion, record and request IDs, the semantic select values and the original human drafts. Legacy bodies stay explicitly `lang="en"`. The original source language does not change.

`?locale=en` or `?locale=ko` supplies the locale of that page only. Without it, the saved [locale preference](#locale-preference) of the actor applies, and English applies when there is no valid saved value. S10 adds this storage and the continuity across navigation. The notice states that existing feature bodies stay in English. This is a bilingual shell. It is not a claim that every legacy workflow is localized.

Client state holds only source-free identities, generations, presentation choices and original human input. Labels, tooltips, results and explanations that depend on source data are governed rendered copies. They do not belong in retained draft or position state, or in an offline snapshot cache. The server owns full page navigation. Future consumer modules own their reducers.

### D2. Versioned adapters and transport

`GET /api/v1/bootstrap` returns source-free navigation, the effective locale, the saved `locale_preference`, the locale choices, configured capability hints, display settings, the trusted workspace and reviewer context, and the process CSRF token. Capability hints give no authority and no claim of live readiness. The existing `/readiness` stays available independently, and the shell does not call a new readiness route. S04 installed no production API command, business receipt or table. S10 adds the campaign workspace reads, the inspector read and the locale preference command with its table ([campaign workspace](#campaign-workspace-and-evidence-inspector)).

`ApiRouter` accepts finite trusted `Route(method, pattern, parse, execute)` entries. Patterns full-match the version-relative path. Each parser validates its DTO and path captures. Handlers receive an immutable `RequestContext` with the configured actor, workspace and capabilities and a new server correlation UUID. Route registration and context do not come from HTTP. Public owners keep all decisions, SQL, concurrency and retry semantics.

Test construction supplies an explicit successful command route. This route is absent from production.

API POSTs need the exact local Host and a matching Origin, one `X-CSRF-Token`, the JSON content type, bounded framing and valid JSON. The server rejects duplicate or unknown command fields and forged identity before the handler. The common command fields are `request_id`, an exact `target`, `expected_head` and a typed `payload` where the route requires them. Requests and responses have a limit of 1 MiB, JSON nesting has a limit of 32, and transport reads have a limit of ten seconds. Client requests refuse foreign origins and redirects.

The form content type, the scalar CSRF and the recovery stay unchanged. All responses keep no-store, the restrictive CSP, escaping and validated external source links. The only CSP addition is `connect-src 'self'` for local API calls. The application does not fetch or embed a source URL.

Version-1 envelopes carry these fields:

- `api_version`.
- `kind` (`read`, `command`, `error`).
- The server `correlation_id`.
- The typed `data`.
- `allowed_actions`.
- The UTC `checked_at`.
- The opaque `frontier`, keyed by owner.
- The UTC `display_valid_until`.
- `content_state` (`source_free`, `governed`, `withheld`).

Source-free envelopes have a null frontier and deadline. Governed envelopes need complete owner metadata. A mixed result is governed, unless it is independently partitioned. Withheld results contain only explicitly permitted metadata. Responses about a command can carry the validated request UUID. Errors before the parse cannot echo an unvalidated identity.

`receipt` is an optional projection from the actual owner, not a new receipt store. The server removes it when its governed content is withheld.

Errors contain the fixed `code`, `phase`, `retry_kind` and `next_action`, and safe record and head metadata where applicable. Raw exceptions, messages, HTML, credentials, paths and provider handles are never UI error text. Unknown codes use a translated fallback. The server changes an unknown error code to the generic fallback `unavailable` and an unknown retry kind to the generic fallback `unknown-external-response`. The error codes are:

<!-- registry: api-error-codes -->
`invalid_request`, `not_found`, `csrf_required`, `unavailable`, `conflict`, `configuration_required`, `response_too_large`.
<!-- /registry -->

Six retry kinds stay distinct:

<!-- registry: api-retry-kinds -->
`same-read`, `exact-local-resume`, `new-human-request`, `operator-reconciliation`, `configuration-required`, `unknown-external-response`.
<!-- /registry -->

`createApi` provides `read(path)`, `command(path, {target, expectedHead, payload})` and `request(handle)`. When the client prepares a command, it takes a snapshot of the inputs, freezes them and generates a UUID. A send or a deliberate retry of the same handle keeps the path, target, heads, payload and UUID. A deliberate new command needs a new handle. The client never retries commands automatically. If an output failure occurs after a possible effect, the client keeps the request identity and reports uncertainty, not a recovery hint for a new operation.

Correlation IDs are only for diagnostics.

### D3. Catalogs and completeness

`catalogs.mjs` contains importable EN/KO objects. `createI18n`, `applyLocale`, `errorText` and `retryText` share the mechanism. Values are plain text with literal `{name}` placeholders. Translations use text and safe attributes, not HTML, and they never contain source captions or original human input. Missing or invalid runtime keys show a fixed translated unavailable text.

`tools/check_client.mjs` validates these items:

- Identical key and placeholder sets.
- Nonempty values.
- Actual literal translator and marker references.
- The complete navigation registry.
- The actual finite error and retry maps.

Unsupported dynamic references fail the check and do not bypass discovery. Consumers add a namespace and use literal keys or a finite map whose actual values the checker discovers. Do not keep a separate partial list of used keys. Before initialization, the source-free English fallback chrome stays usable. It does not claim that the Korean initialization succeeded.

### D4. Governed display validity

`createFreshness({clock, timers, maxAgeMs, intervalMs, events})` opens one controller for each semantic view key. Its read, show and withhold callbacks connect future governed consumers. It keeps only the key, the generation and the metadata, and it limits pending work to two reads. Refreshes for the same key coalesce, and invalidation or key changes fence old completions. Focus, navigation, explicit reads and bounded timers cause a revalidation. Close disposes timers and listeners and ignores late results.

A view also has `shorten(envelope)` for a governed page that the consumer applied outside the view's own read. Its metadata can only make the lease shorter: the lease ends no later than the earlier of `display_valid_until` and `checked_at` plus the maximum age. A read that was pending at that time sets a lease that ends no later than that deadline. Missing or inconsistent metadata clears with `invalid_metadata`, and a withheld envelope clears with `withheld`. The graph screen uses it for each ordinary PR page that applies (S18-R2-C1).

A persisted page suspension clears dependent copies. A restoration causes a revalidation.

The validated configuration uses `[review].display_max_age_seconds = 30` and `revalidation_interval_seconds = 15`. Both are strict integers in 1..300. The interval cannot be greater than the maximum age. These are engineering defaults, not product freshness thresholds or source-retention policy. They are part of the effective configuration digest and the safe bootstrap.

A server deadline is not later than the checked time plus the maximum age. It is also not later than the expiry of each known actual-input dependency. Clients also use the monotonic elapsed time of the request, and they fire at an earlier actual deadline. Delays and backward wall clocks cannot extend validity. Missing, inconsistent or expired metadata, a known invalidation or a newer tombstone clears dependent rendered values. Earlier completions cannot restore them, also while another read is pending.

Locale changes and failed reads never renew the allowance. Selected IDs and original human drafts stay. Use the shared translated unavailable and recovery labels. A status that is genuinely source-free is independent. This is bounded display staleness, not zero-lag withdrawal across disconnected browsers.

S04 shipped source-free endpoints and a tested governed controller, not invented leases for legacy HTML. S10 adds the public owner validity ports for checked time, expiry and frontier (`IngestedEvidence.validity`, `EvidenceSetReader.validity`, `KnowledgeQueries.validity` and `CampaignStore.read_candidate_evidence`) and unconditional integration tests. The S10 evidence inspector (`GET /api/v1/evidence/candidates/{candidate_id}`) is the first installed governed consumer of these ports. S12 adds the comparison read R13 and the shortlist read R14. S10 also installed the locale preference with locale and selection continuity across navigation, and retired the legacy home page of `GET /`. Later governed consumers use or extend these ports. No foreign-owner SQL, capture-age proxy, fabricated policy revision or inferred lease is acceptable.

| Later consumer | Inherited integration obligation |
| --- | --- |
| S12 campaign decisions | Installed in S12. R13 and R14 are governed reads over the owner validity ports, and the comparison and shortlist screens use `createFreshness`. The screens keep the original draft, record and request identity, the exact dependencies on all inputs and the owner heads. The catalog has the `decisions.*` namespace |
| S15 conversations | Installed in S15. CR3 and CR4 are governed reads over the owner validity ports (one `compose_governed` call over every actual input of the answer). The conversation screen opens CR2, CR3, CR4 and the `conversation_turn` inspector through `createFreshness` and keeps no source snapshot. `composer.mjs` owns the composer and draft reducer, and the drafts are durable owner rows (`conversation_drafts`). The catalog has the `conversation.*` namespace |
| S18 graph | Installed in S18. PR is a governed read; GC1 and GR1 are source-free. The graph screen opens one `createFreshness` view for each search (`graph:<search_id>`), replays its pages at each revalidation and clears every governed label, name and inspector value on withhold. `graph-state.mjs` owns the state model, `graph-layout.mjs` the layouts and the camera, and the selection and positions stay in screen memory. The catalog has the `graph.*` namespace |
| S20 monitoring workspace | Use real topic and window authority and complete recent-policy metadata. Do not use capture time as display validity |
| S21 monitoring history | Installed in S21. MR10 is a governed read over the validity of the recent owner. The panel opens one `createFreshness` view (`monitoring-history:<topic>:<metric>:<limit>:<cursor>`), and the chart, the summary and the table depend on its lease. `monitoring-history.mjs` owns the reducer, the rows and the geometry, and `smi_monitoring.history` owns the method registration and the denominators. The catalog has the `monitoring.history*` keys |
| S22 investigation and promotion | Installed in S22. IR1, IR2 and IR3 are governed reads over the validity of the recent owner, and IR2 adds the ingestion and knowledge validity ports for the KB values that it shows; IR4 and the receipts are source-free. The M2 views open one view of the shared `createFreshness` controller for each open read, and the window view and the inspector share one MR5 key. At the end of an IR1 or IR3 lease, the source-free rows stay; a withheld IR2 removes all its values. `investigation-form.mjs` owns the selection and command state. The catalog has the `investigation.*` and `promotion.*` namespaces |
| S26 spending | Adapt the actual owner controls and reconciliation explicitly, and keep the distinct retry, health and liability semantics. Partition source-free accounting from governed support |
| S29 inbox/email | Installed in S29. NR1 and NR2 are governed reads over the owner metadata of their items; NR3 and the receipts are source-free. N1 keeps the read state and the channel state apart from the governed publication links. No lease or failure authorizes a delivery or a repeated task |
| S30 measurement and learning | Installed in S30. LR3 and LR5 are governed reads over the owner validity ports; LR1, LR2, LR4 and the receipts are source-free. The P1 screen opens one view of the shared `createFreshness` controller for each open read. It clears the note texts, original texts and review items on withhold, and it keeps the drafts. `learning-form.mjs` owns the form state. The catalog has the `learning.*` namespace |

Each consumer adds EN/KO keys, replaces only its own legacy routes after parity and supplies its S25/S35 human checklist. See the [client human review checklist](client-review-checklist.md). Node tests, element-contract tests and HTTP tests prove technical behavior. They do not establish the layout, the actual enforcement of browser security, the pointer and focus behavior, the CJK quality at narrow widths or the human acceptance of language. U5 continues to decline browser automation.


### Literal scope adoption

Each conversation turn derives a versioned scope automatically from its question (the old question form with its optional text filter is retired in S15). No extra field or screen is necessary. Current comparison forms derive only from their saved human brief and exact catalog, independently of generated assessment profiles. Graph seeds share the governed query port. Their existing pinned query and coverage renderers show the compiler context, the actual work, member and account limits, and the continuation. They do not add a client cache of source values or provider authority.

The S04 obligations for the API envelope, errors, translation and source expiry stay unchanged. [Retrieval contract](knowledge.md#bounded-current-knowledge-queries).

# S30 contract

Lane: full — public /api/v1 change, retired pages, protected files.

Status: binding. Checked against `cb89eb7a`. Source spec: `implementation-roadmap/specs/30-plans-and-quality.md`, cited as "S30 §<section>" (§Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery"). The acceptance checks are S30-A01 to S30-A06. Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". The quality contract is `docs/evaluation.md#operational-result-review-packets`, cited as "EV §Packets". Every line of `reviews/S30-constraints.md` binds (S30-Q1 to S30-Q8 and the S30-G decisions). A gap number Gn names the row Gn of `reviews/S30-contract-gaps.md`.

## Objective

A marketer records proposed measurement and human learning, while reviewers receive exact bilingual output/evidence packets. Deliver P1 plan/note forms, exact brief/shortlist linkage, proposed outcome/source/matching/attribution assumptions and quality packet preview. No actual conversions, revenue, lift or automated human review (S30 §User outcome, §Scope).

## Definitions used by this contract

- **Planning owner**: `smi_campaigns.planning.CampaignPlanning`. **Quality owner**: `smi_review.quality.OperationalReviews`. **Campaign owner**: `smi_campaigns.CampaignStore` and `smi_campaigns.reads`.
- **P1 adapter**: new module `smi_review/learning_reads.py`, class `LearningReads`. It calls only the owner methods that "Interfaces touched" names. It holds no SQL. It registers each route through `decisions.reply.read` or `decisions.reply.command` (command reason `invalid_learning_payload`) with one `ReplyShape` for each read (`SHAPES`). It alone turns an owner sentinel of an unreadable value into the unreadable marker. It takes the API codes from `smi_review.api.codes` constants.
- **Server actor**: `ReviewApp.actor`, the human actor that the server constructs (kind `human`). No body field selects an actor. Every P1 command passes `include_synthetic=False`.
- **Unreadable marker**: `{"state": "unreadable", "code": "learning_value_unreadable"}`.
- **Tolerant fetch rule**: a P1 owner read selects each stored JSON column as text and decodes it with `smi_ingestion.stored_json.marked_loads`; a decoded value is readable only when `bounded` holds for it. It selects each time column by `smi_ingestion.stored_json.readable_time(col)`: the time when it is finite and its year in the session time zone is 1 to 9999, else null, because the driver raises for each other value; a null result of a not-null column is the marker. A P1 owner read and a P1 command never fetch a whole JSONB or timestamptz column through the driver decoder.
- **Document reader** (plan `document`, G19): a column that does not decode, does not hold `bounded`, or is not an object gives the marker for each of the 12 plan fields. An object: each of the 12 keys is read alone. A text field is a string, or null for an optional field; a missing key or another type is the marker. `product_ids` and `gaps` are lists of strings; a list with one item that is not a string is the marker for the whole list. Other keys are not read.
- **Blank text** (G4, G5): a string that is empty or holds only the 29 code points of Python `str.isspace` (U+0009–U+000D, U+001C–U+001F, U+0020, U+0085, U+00A0, U+1680, U+2000–U+200A, U+2028, U+2029, U+202F, U+205F, U+3000). The P1 parser and `learning-form.mjs` (`BLANK_CODE_POINTS`) use this list.
- **Length**: the count of Unicode code points of the value as it arrives, with no strip, no normalization and no case change. The stored value is the value as it arrives. `learning-form.mjs` counts code points (`[...value].length`), never UTF-16 units.
- **Router-first refusals** (G1, G2; the installed router, before any P1 code): a body key `actor`, `actor_id`, `workspace`, `workspace_id`, `capabilities` or `correlation_id` at any depth; a JSON integer of more than 4,300 digits; a number that is not finite (`1e400`, `-1e400`, `NaN`); nesting deeper than 32; a duplicate key; a body that is not an object; an envelope key other than `request_id`, `target`, `expected_head` and `payload`; a `request_id` that is not a canonical lowercase UUID string (uppercase, braced, 32 hex digits, a number). Each gives 400 `invalid_request`, reason null, and no row. A body above 1,048,576 bytes gives 413, reason null. A missing or wrong CSRF token gives 403 `csrf_required`, reason null. A request target above 8,192 bytes gives 400 `invalid_request`, reason null.
- **Admission check** (G3; `reply.command`, after the router and before the P1 parser): a body string (key or value) with U+0000 or a lone surrogate gives 400 `invalid_request`, reason `invalid_learning_payload`, and no row.
- **P1 reads** (GET, `/api/v1`, `Route.reasons` set):
  - LR1 `GET /learning/campaigns/{campaign_id}` (source-free; one transaction, the planning owner read `context`): `campaign_id`; `brief` `{brief_id, version, objective, product_ids}` of the current brief (when its document is not readable: `objective` and `product_ids` are the marker); `shortlists` (capped list of 50, newest first by version; each `shortlist_id`, `version`, `status`, `brief_id`, `actor_kind`, `method_version`, `source_mode` (`current_knowledge` or `frozen_dataset`), `selected_count` (an integer, or the marker), `export_offered` (boolean), `packet_count`); `shortlist_count` (all shortlists of the campaign); `shortlists_truncated`; `plan_head`; `note_head`; `allowed_actions`.
  - LR2 `GET /learning/campaigns/{campaign_id}/plans` (source-free): a page of plan revisions, newest first by version. Query keys `cursor` (optional) and `limit` (optional, 1–20, default 10).
  - LR3 `GET /learning/campaigns/{campaign_id}/notes` (governed): a page of decision notes, newest first by version. Query keys `cursor` and `limit` (1–20, default 10).
  - LR4 `GET /learning/packets` (source-free): a page of review packets of the workspace that were not exported with `include_synthetic` (G28), newest first by `(exported_at, packet_id)`, both descending. Query keys `campaign` (optional), `cursor` (optional) and `limit` (1–50, default 20).
  - LR5 `GET /learning/packets/{packet_id}` (governed): the packet preview of AC9.
  - A GET accepts only its listed query keys, each at most one time. Another key or a repeated key is 400 `invalid_request`, reason null. The check order of a GET is: query keys, path value, `campaign`, `limit`, `cursor`. Only the first failure is returned.
  - `limit`: ASCII decimal digits with no sign and no leading zero, in its range; else 400 `invalid_request`, reason null.
  - LR4 `campaign`: a canonical lowercase UUID, else 400 `invalid_request`, reason null. It keeps only the packets whose stored `manifest #>> '{result_context,campaign_id}'` equals it (SQL text comparison); a packet whose stored value is damaged is not kept. A UUID of no campaign gives an empty page.
  - Each path ID is a canonical lowercase UUID. A bad path value and an unknown record give the same 404: LR1–LR3 `campaign_not_found`, LR5 `operational_review_not_found`.
- **Version cursor** (LR2, LR3): `reply.decimal_cursor`, the version of the last item of the previous page (1 to 2,147,483,647). Another value is 400 `invalid_learning_cursor`.
- **Packet cursor** (LR4): the canonical lowercase `packet_id` of the last item of the previous page. A cursor that names no packet that the same LR4 query lists (workspace, not synthetic, kept by `campaign`) is 400 `invalid_learning_cursor`. The owner reads the `(exported_at, id)` of the cursor row in SQL and pages with a row comparison; `infinity` and `-infinity` order as PostgreSQL orders them.
- **P1 commands** (POST, CSRF and Origin required; one body key set for each command):
  - LC1 `POST /learning/campaigns/{campaign_id}/plans`: body keys exactly `request_id`, `expected_head` and `payload`. `payload` keys exactly `brief_id`, `shortlist_id` and `plan`. `plan` keys exactly the 12 `MeasurementPlan` fields.
  - LC2 `POST /learning/campaigns/{campaign_id}/notes`: body keys exactly `request_id`, `expected_head` and `payload`. `payload` keys exactly `shortlist_id`, `text` and `support_ids`.
  - LC3 `POST /learning/packets`: body keys exactly `request_id` and `payload`. `payload` keys exactly `result_kind` (`recommendation`, `answer` or `semantic_alert`) and `result_id`.
  - A body key `target` (the router admits it) and every other key outside these sets, at any level, are 400 `invalid_learning_payload`.
  - `expected_head` is a JSON integer from 0 to 2,147,483,647 (not `true`, not `1.0`). `brief_id`, `shortlist_id`, `result_id` and each `support_ids` item are canonical lowercase UUID strings. A value of another type or form is 400 `invalid_learning_payload`.
- **P1 field bounds** (S30-Q3, the P1 parser only): `objective` and `outcome_definition`: a string of 1–2,000 code points that is not blank. Each of the eight optional plan text fields: null, or a string of 1–2,000 code points that is not blank; `""` and blank text are 400 (S30-G4). `product_ids`: a list of 0–50 unique strings, each 1–200 code points and not blank. `gaps`: a list of 1–20 unique strings, each 1–500 code points and not blank. Note `text`: a string of 1–4,000 code points that is not blank. `support_ids`: a list of 0–100 unique canonical lowercase UUIDs. Uniqueness compares the strings as they arrive. A value outside a bound is 400 `invalid_learning_payload`. The owner rules (`MeasurementPlan.document`, `DecisionNote.document`) run after the P1 bounds and keep their own codes.
- **Owner request ID**: `p1:plan:<request_id>`, `p1:note:<request_id>`, `p1:packet:<request_id>`.
- **Request rule** (S30-G6): one request ID names one P1 command on one target. Each P1 command passes the owner a `guard`. The guard calls `CampaignPlanning.request_holder(request_id, connection=...)` and `OperationalReviews.request_holder(request_id, connection=...)` on the owner transaction. `CampaignPlanning.request_holder` first takes `pg_advisory_xact_lock(hashtext('learning-request:<workspace>:<request_id>'))` (the request lock). The two reads return each `(kind, campaign_id)` of this workspace whose owner request ID is `p1:plan:<request_id>` (`plan`), `p1:note:<request_id>` (`note`) or `p1:packet:<request_id>` (`packet`, campaign null). The guard raises 409 `learning_request_conflict` when a holder has another kind than the command, or the same kind on another campaign. The owner runs the guard inside the campaign lock (LC1, LC2) or inside the workspace advisory lock (LC3). LC3 also passes `lock`, which takes only the request lock (`CampaignPlanning.request_lock`) first in the owner transaction; the guard keeps the decision at its place (S30-GF2).
- **Check order of each command** (G7, G8; only the first failure is returned):
  - LC1, LC2: router-first refusals; admission check; P1 body keys, types and bounds; owner: actor kind and workspace (`human_action_required`), version and request ID forms; campaign existence under the campaign lock (`campaign_not_found`); the guard (`learning_request_conflict`); saved request (`duplicate` or `planning_request_conflict`); shortlist reference (`shortlist_not_found`, `planning_reference_mismatch`); head (`*_version_conflict`); LC1: brief (`campaign_brief_not_found`, `brief_version_conflict`), stored brief and catalog (`planning_state_unreadable`), products (`measurement_product_scope_invalid`); LC2: support state (`decision_note_support_unavailable`), citations (`invalid_decision_note_support`).
  - LC3: router-first refusals; admission check; P1 body keys, types and bounds; P1 actor check (a server actor that is not `human` is 503 `human_action_required`, S30-Q4); owner `export_with_disposition`: kind and ID forms; saved request of this owner request ID, read before any result read (`duplicate` or `review_request_conflict`); result existence and state through `_view` (`shortlist_not_found`, `knowledge_answer_not_found`, `monitoring_semantic_alert_not_found`, `review_requires_current_kb_recommendation`); workspace advisory lock; the guard (`learning_request_conflict`); saved request again (a concurrent first request); availability (`review_support_unavailable`); membership (`review_result_support_unavailable_or_empty`); packet limit (`operational_review_packet_limit`).
- **Shell addresses** (view in `data-learning-view`): `/learning` (`index`), `/campaigns/{campaign_id}/planning` (`campaign`, with `data-campaign-id`), `/learning/packets/{packet_id}` (`packet`, with `data-packet-id`). The page application does not percent-decode a path: the segment is read as it arrives.
- **P1 reasons** `P1_REASONS` (closed tuple in `learning_reads.py`, this order). Each reason has one status, error code and retry kind. `next_action` is `api_codes.NEXT_ACTION[retry_kind]`:

  | Reason | HTTP | `code` | `retry_kind` | Reached by |
  |---|---|---|---|---|
  | `campaign_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 | input |
  | `campaign_brief_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 | safety code |
  | `shortlist_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 | input |
  | `operational_review_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 | input |
  | `knowledge_answer_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 | input |
  | `monitoring_semantic_alert_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 | input |
  | `planning_request_conflict` | 409 | `conflict` | `new-human-request` | input |
  | `learning_request_conflict` | 409 | `conflict` | `new-human-request` | input |
  | `review_request_conflict` | 409 | `conflict` | `new-human-request` | input |
  | `measurement_plan_version_conflict` | 409 | `conflict` | `new-human-request` | input |
  | `decision_note_version_conflict` | 409 | `conflict` | `new-human-request` | input |
  | `brief_version_conflict` | 409 | `conflict` | `new-human-request` | input |
  | `planning_reference_mismatch` | 409 | `conflict` | `new-human-request` | input |
  | `decision_note_support_unavailable` | 409 | `conflict` | `new-human-request` | input |
  | `review_support_unavailable` | 409 | `conflict` | `new-human-request` | input |
  | `review_requires_current_kb_recommendation` | 409 | `conflict` | `new-human-request` | input |
  | `review_result_support_unavailable_or_empty` | 409 | `conflict` | `new-human-request` | input |
  | `learning_state_unreadable` | 409 | `conflict` | `operator-reconciliation` | input |
  | `operational_review_packet_limit` | 409 | `conflict` | `operator-reconciliation` | input |
  | `measurement_product_scope_invalid` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 | input |
  | `measurement_plan_requires_gaps` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 | safety code |
  | `invalid_measurement_plan` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 | safety code |
  | `invalid_decision_note` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 | safety code |
  | `invalid_decision_note_support` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 | input |
  | `invalid_learning_payload` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 | input |
  | `invalid_learning_cursor` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 | input |
  | `synthetic_evidence_excluded` | 404 | `not_found` | as the shared `not_found(code)` of M1 | input |
  | `human_action_required` | 503 | `configuration_required` | `configuration-required` | input |

  Owner code to reason: `invalid_measurement_plan.<field>` gives `invalid_measurement_plan`; `planning_state_unreadable` and `operational_review_state_unreadable` give `learning_state_unreadable`; the export disposition `support_unavailable` gives `review_support_unavailable`; each other reason is its owner code. A safety code has no P1 input that reaches it (the P1 bounds or an earlier check come first); one adapter unit test maps its owner code. Each retry kind is a value of `api.codes.RETRY_KINDS`; `codes.py` does not change. A version conflict carries no `expected_head` or `current_head` detail. Another owner failure (a `psycopg.Error`, a missing table, an unlisted owner code) is 503 `unavailable`, retry `unknown-external-response` (POST) or `same-read` (GET), reason null.

## Acceptance criteria

1. **AC1 — Shell addresses.** (S30 §UI; S30-A06; C6.11; G36)
   - Each shell address serves `views.learning_shell` with HTTP 200, the title "Measurement and learning", and `[data-learning]` with `data-learning-view` and `data-revalidation-interval-seconds`.
   - The shell reads the ID segment with `uuid.UUID(segment)`. A segment that it reads (lowercase, uppercase, braced, 32 hex digits, `urn:uuid:`) gives the canonical lowercase UUID in the data attribute. Another segment (also a percent-encoded one and one of 7,000 characters) is put escaped in the attribute; the client shows `learning.notFound` and sends no read.
   - An unknown campaign or packet, or one of another workspace, gets the shell; the read gives 404 and the client shows `learning.notFound` (S30-G44).
   - The shell holds no plan, note or packet value. The links `/campaigns/{id}/planning` of `workspace.mjs` and `decision-briefs.mjs` stay valid without change.
   - Other paths: `/learning/`, `/learning/packets`, `/learning/packets/`, `/learning/<other>` and `/campaigns/{id}/planning/` give the installed 404 page (`record_not_found`), as at the base. `HEAD` on any address gives 501 (no `do_HEAD`), as at the base. A query on a shell address is ignored, except `locale`, which applies to that one page.
2. **AC2 — Navigation.** (S30 §UI "independently reachable and linked from C1"; G35)
   - The `learning` destination of `navigation.json` has `href` `/learning` and `prefixes` `["/learning"]`. Its label key, fallback, group and help key do not change. The help text `shell.learningHelp` ("Open a campaign to review measurement and learning.") and the `views.py` title copy stay: the `/learning` view lists the campaigns, and the user opens one to review it.
   - `/campaigns/{id}/planning` keeps the campaigns destination as the current page (prefix `/campaigns`).
   - The installed prefix rule (`startsWith`) also marks `learning` current on the 404 page of `/learningx`, as each other destination does for its prefix. No other destination changes.
3. **AC3 — LR1 campaign context.** (S30 §Owners; S30-A01; G15–G18)
   - LR1 returns the keys of the LR1 definition from one planning-owner read `context(campaign_id, actor)` in one transaction. It calls the campaign read `learning_context(store, campaign_id, actor, connection=..., limit=50)` (current brief, the 50 newest shortlists with `method_version`, `source_mode` from the comparison, `selected_count` from `selection_summary`, and `shortlist_count` from `count(*)`) and adds `plan_head` and `note_head` (0 when no revision exists). `packet_count` of each shortlist comes from the quality-owner read `packet_counts('recommendation', shortlist_ids)` in a second transaction; it does not count synthetic packets.
   - `shortlists_truncated` is true only when `shortlist_count` is above 50.
   - `allowed_actions` (order `save_plan`, `add_note`, `export_packet`): `save_plan` when any shortlist of the campaign (not only the 50 shown) has the current brief and the brief document is readable; `add_note` when `shortlist_count` is above 0; `export_packet` when one shown shortlist has `export_offered` true. `export_offered` is true only for `status` `generated`, `source_mode` `current_knowledge` and `selected_count` an integer above 0 (S30-G16).
   - LR1 is source-free, writes nothing and calls no validity port.
4. **AC4 — LR2 plan history.** (S30 §Owners; S30-A01, S30-A04)
   - Each item: `plan_id`, `version`, `brief_id`, `shortlist_id`, `status` (always `proposed`), `outcome_access` (always `not_verified`), `outcomes` (always null), `document` (the 12 plan fields by the document reader), `recorded_by`, `recorded_at`. The page has `plans`, `plan_count`, `next_cursor`. No item holds a request ID.
   - A stored value is shown in full; the P1 bounds apply only to new commands (G20). A value that alone cannot fit the reply is the marker of the reply rule.
   - A plan that was saved for an older brief keeps its original `brief_id`, `shortlist_id` and document after a campaign revision. No read changes a stored plan.
   - The item holds no field named `revenue`, `conversion`, `lift`, `observed`, `attributed` or `outcome_value`.
5. **AC5 — LR3 governed notes.** (S30 §Failure; S30-A02; G24)
   - Each item: `note_id`, `version`, `shortlist_id`, `basis` (`human_supplied`), `support_state` (`available`, `review_required` or `unavailable`), `text` (only when `support_state` is `available`, else null), `support_ids`, `recorded_by`, `recorded_at`. The page has `notes`, `note_count`, `next_cursor`. No item holds a request ID.
   - LR3 composes `compose_governed` with one owner entry for each shortlist of the notes of the page (key `shortlist:<shortlist_id>`), from `campaign_reads.shortlist_owners`. A shortlist with no support row gives the entry `{checked_at: transaction time, frontier: {"support": "none"}, expiries: []}`; its notes are `available` (S30-G24). The installed retention purge stays on this read.
   - A note whose support lost display permission keeps `note_id`, `version`, `basis`, `recorded_by`, `recorded_at` and `support_ids`; only `text` becomes null.
6. **AC6 — LC1 save plan.** (S30 §Owners, §Invariants, §Failure; S30-A01)
   - LC1 calls `save_plan` with the server actor, the owner request ID `p1:plan:<request_id>`, `expected_version=expected_head` and the guard. The receipt is `{status, plan_id, version}` with `status` `proposed` or `duplicate`. The order is the LC1 check order.
   - A plan for a brief that is not the current brief is 409 `brief_version_conflict`. A shortlist of another campaign or brief is 409 `planning_reference_mismatch`. A stale head is 409 `measurement_plan_version_conflict`.
   - A stored brief document or catalog document that the owner cannot read, or a catalog that is gone (`knowledge_catalog_not_found`), is 409 `learning_state_unreadable` and writes nothing (PO2).
7. **AC7 — LC2 add note.** (S30 §Invariants, §Failure; S30-A02)
   - LC2 calls `add_note` with the server actor, `p1:note:<request_id>`, `expected_version=expected_head` and the guard. The receipt is `{status, note_id, version}` with `status` `recorded` or `duplicate`. The order is the LC2 check order.
   - A note whose shortlist support cannot be processed, displayed or retained, or is not current, is 409 `decision_note_support_unavailable`, and the error holds no part of the submitted text. Denied processing alone blocks a new note and does not hide an existing note text (G12).
   - A note is always `basis` `human_supplied`. No P1 field marks a note as verified, observed or an outcome.
8. **AC8 — LC3 export packet.** (S30 §Owners, §Invariants; S30-A03, S30-A05; S30-Q4, S30-Q7)
   - LC3 calls `export_with_disposition(kind, result_id, actor, request_id='p1:packet:<request_id>', include_synthetic=False, guard=..., lock=...)` (QO1). The receipt is `{status, packet_id}` with `status` `exported` or `duplicate`. LC3 accepts the three owner kinds; the P1 screen offers it only when `export_offered` is true.
   - When the result support is not available and no packet exists, the owner commits its retention cleanup, no packet row is written, and LC3 answers 409 `review_support_unavailable`.
   - An export writes no review record. After LC3, LR5 shows `records` `[]`, `recording_status` `pending` and every quality dimension at its owner start value.
   - There is no P1 command that records, edits or deletes a review (S30-Q1).
9. **AC9 — LR5 packet preview envelope.** (S30 §Owners "presentation envelope"; S30-A03, S30-A05; G26, G30, G31)
   - LR5 data keys: `packet_id`, `rubric`, `result_kind`, `result_id`, `exported_by`, `exported_at`, `available`, `recording_status`, `membership` (capped list of 200: `membership_count`, `membership_truncated`), `denominators` (`selected`, `submitted`, `countable`, `unavailable`), `quality` (`technical`, `translation_assisted`, `japanese_original`, `marketer_usefulness`), `label_counts` (the four labels), `records` (capped list of 50: `record_count`, `records_truncated`; each `record_id`, `version`, `reviewer`, `reviewed_at`, `method_version`, `reviewed_item_count`, `translators`, `recorded_at`, `purged`), `review_items` (null, or a capped list of 200: `review_item_count`, `review_items_truncated`; each `item_id`, `label`, `translation`, `translator`, `ambiguity`, `material_error`, `error`, `correction`), `sources` (capped list of 100: `source_count`, `sources_truncated`; each `observation_id`, `available`, `texts`; each text `support_id`, `field`, `original_text`, `original_language`, `source_published_at`), `submission` (the fixed value `operator_tool`), `truncated_fields` (the JSON paths of cut values, sorted).
   - `sources` holds every query member of the result (the owner `query_sources`, also members that are not selected). `membership`, `denominators` and `review_items` cover the selected members only.
   - `source_published_at` is null for a `semantic_alert` text and for a text with no owner date. `field` is one of `caption`, `text`, `bio`, `display_name`, `handle`.
   - Each value comes from the quality-owner read `preview` (QO2), which returns the `read` projection of one transaction and the validity metadata. LR5 composes `compose_governed` with owner keys `support` and `knowledge` for `answer` and `recommendation`, `recent_x` for `semantic_alert`.
   - `original_text`, `translation`, `error` and `correction` above 2,000 code points are cut at 2,000 and their paths are in `truncated_fields`. `original_text` is otherwise the owner text with no normalization, translation or case change. `original_language` is `not_recorded` for each text (S30-Q2).
   - `label_counts.unsupported`, `label_counts.ambiguous` and `label_counts.not_assessable` show as their own counts; no P1 value adds them to `supported`.
   - With no record, `quality` is `{technical: pending, translation_assisted: pending, japanese_original: not_validated, marketer_usefulness: pending}`. No P1 value is `passed`. `japanese_original` is `not_validated` in every state.
10. **AC10 — Withdrawal and safe attribution.** (S30 §Failure; S30-A02; S30-G23, S30-G32)
    - Lost display or retention permission gives governed data with null leaves: a note keeps `recorded_by`, `recorded_at`, `support_ids`; a packet keeps `exported_by`, `exported_at`, `records[].reviewer`, `records[].version`, `records[].purged`; `text`, `sources[].texts` and `review_items` are null or empty.
    - A withheld read (`data` holds only the metadata `{selection, reason}`) happens only for broken owner metadata or an expired lease. The client then shows `learning.withheld` and no attribution. The docs state this.
    - A retention loss purges note text and review bodies as the owners do now; LR3 and LR5 show `text` null, `review_items` null and `records[].purged` true.
    - An incomplete review (submitted below `selected`) with no uncorrected material error keeps `translation_assisted` `pending`. An incomplete review with an uncorrected material error gives `failed`, as the owner `assessment` does. A missing or ambiguous review never gives `recorded` for an item that it does not cover.
11. **AC11 — Damaged stored values.** (C3.7; ticket rule 3; G13, G14, G19)
    - Each P1 read follows the tolerant fetch rule and the document reader. A damaged plan field, note time, packet manifest leaf, record attribution or record body gives the marker at that leaf and HTTP 200. The owner reads each manifest key alone, so a damaged or too deep value of one key is the marker at that key only (S30-GF1). No P1 read answers 503 for a damaged value.
    - LC1 over a damaged stored brief document or catalog: 409 `learning_state_unreadable`, no row (PO2). LC3 replay of a packet with damaged columns: 200 `duplicate` (the replay reads only text columns). A damaged shortlist row that a campaign-owner read decodes in a command gives 503 `unavailable`, no row (out of scope).
    - The CLI `read` gives marker leaves for a damaged packet or record. The CLI `record` on a packet whose `manifest.membership` is not readable raises `operational_review_state_unreadable` and writes nothing (QO4).
12. **AC12 — Request replay and idempotency.** (C6.9, C6.10; ticket rule 5; G6–G11)
    - The order of each command is its check order. An exact replay gives the first receipt with `status` `duplicate`, also after the head moved, the support was withdrawn, the brief was revised or the result became unreadable.
    - The same request ID with any changed body field (also `expected_head`) gives 409 `planning_request_conflict` (LC1, LC2) or `review_request_conflict` (LC3). A field counts as changed when the owner digest changes: the note digest holds `sorted(set(support_ids))`, so a reordered `support_ids` replay is `duplicate`; plan lists keep their order, so a reordered `product_ids` or `gaps` is a conflict (G10).
    - A replay by another actor ID gives 409 `planning_request_conflict` (LC1, LC2) or `review_request_conflict` (LC3) (G11).
    - The same request ID on another command or on another campaign gives 409 `learning_request_conflict` (S30-G6).
    - Two concurrent first requests with the same head write exactly one revision; the other gets the version conflict. Two concurrent requests with the same request ID on two commands or two campaigns write one row; the other gets 409 `learning_request_conflict` (the request lock). Two concurrent exports with the same request ID write one packet.
    - A refused command keeps no claim: the same request ID with a corrected body after a 400 runs as a new request.
13. **AC13 — Authority.** (S30 §Invariants; ticket rule 5; G1)
    - Every P1 command uses the server actor. The router-first keys give 400 `invalid_request`, reason null. The keys `recorded_by`, `reviewer`, `basis`, `status`, `outcomes`, `outcome_access`, `include_synthetic`, `quality`, `verified`, `observed` and `target` at any P1 level give 400 `invalid_learning_payload`.
    - A server actor of kind `automation` (a test composition) gets 503 `configuration_required`, reason `human_action_required`, from the owner for LC1 and LC2, and from the P1 adapter before the owner call for LC3. It writes nothing.
    - No browser form writes a review record, a quality status, a translation, a reviewer identity or an outcome value.
14. **AC14 — P1 screen.** (S30 §UI; S30-A04; G27, G33, G37)
    - The `campaign` view shows: the campaign context, the plan form (when `save_plan` is offered), the note form (when `add_note` is offered), the plan history (LR2 pages), the note history (LR3 pages), the packets of the campaign (LR4 with `campaign`), and one export control for each shortlist with `export_offered`.
    - An export control of a shortlist with `packet_count` above 0 shows that count and the loaded LR4 packets of that shortlist, and sends LC3 only after `confirmExport` (S30-G27).
    - The plan form prefills each gap of a new plan from `learning.plan.defaultGap.access` and `learning.plan.defaultGap.baseline` in the UI locale. An untouched default follows a locale change until the first `edit` of the gap field; the stored text is the text shown (S30-G33).
    - The `index` view shows the LR4 packets of the workspace and the campaign list of the installed `GET /api/v1/campaigns` read (`limit=20`, a "more" control that follows `next_cursor`), with a link to each `/campaigns/{id}/planning`.
    - The `packet` view shows the AC9 envelope with the fixed text `learning.packet.submission` that names `tools/operational_quality.py record`.
    - The screen states "proposed" on each plan and has the fixed notice `learning.notice.proposedOnly`. No action contacts a creator, publishes, buys media or changes an external campaign.
    - Number probe: each view, rendered in EN and KO from the recording, holds no number outside the allowed places: versions, counts (`*_count`, denominators, `label_counts`, `packet_count`), times, and the user-supplied plan and note values. No text node outside user-supplied values holds "revenue", "conversion", "lift" or their KO catalog words as a measured value.
    - Each note shows the text `learning.note.humanSupplied`.
15. **AC15 — Display schema and catalog texts.** (C5.6; ticket rule 3; S30-A06; G34)
    - New module `learning-display.mjs` holds `LEARNING_DISPLAY` (roots `campaign`, `plan`, `note`, `packetSummary`, `packet`, `receipt`, `error`, `campaignRow`) and the total function `learningDisplay`/`learningDisplayAt`, built on the shared `createDisplay` engine.
    - Leaf kinds: a code leaf (catalog text by map): `status` (plan), `outcome_access`, `basis`, `support_state`, shortlist `status`, `actor_kind`, `source_mode`, `allowed_actions` items, `result_kind`, `recording_status`, `quality.*`, `label`, `translator.kind`, `field`, `original_language`, `submission`, `reason`; an ID leaf (shown as text, no map): every `*_id`, `support_ids` items, `membership` items; a data leaf (shown as text): `method_version`, `rubric`, every human text, every time, every count and version. `retry_kind` is not shown; the status text of a reason comes from `learning.reason.*`.
    - Null, the marker, a wrong type and an unknown code each have a catalog text. No branch shows a raw code or JSON.
    - Code maps: `LEARNING_MAPS.reason` equals `P1_REASONS`; `supportState` the three planning states; `label` `smi_review.quality.records.LABELS`; `quality` `pending`, `recorded`, `failed`, `not_validated`; `recordingStatus` `recorded`, `pending`, `support_unavailable`; `resultKind` the three kinds; `translatorKind` `human`, `automation`; `shortlistStatus` each shortlist status that the campaign owner writes; `actorKind` `human`, `automation`; `sourceMode` `current_knowledge`, `frozen_dataset`; `action` `save_plan`, `add_note`, `export_packet`; `sourceField` `caption`, `text`, `bio`, `display_name`, `handle`; `originalLanguage` `not_recorded`; `planStatus` `proposed`; `outcomeAccess` `not_verified`; `basis` `human_supplied`; `submission` `operator_tool`; `receipt` `proposed`, `recorded`, `exported`, `duplicate` (S30-GF3). These are 18 maps.
    - Each map has EN and KO texts under `learning.*`. `node tools/check_client.mjs` passes. The `learning.*` keys are one block in each locale; no other key changes.
16. **AC16 — Form state model.** (C6.13; ticket rule 1; S30-G27, G33, G38, G39, G40, G41, G42, G43)
    - New module `learning-form.mjs` holds the pure reducer `reduceLearning(state, event)` that returns `{state, effects}`, the control rule `offers(state, form)`, `learningEvent(answer)` and `BLANK_CODE_POINTS`. The screen enables a control only when `offers` gives it; an event that is not offered changes nothing.
    - Forms: `plan`, `note`, and `export:<shortlist_id>` for each shortlist with `export_offered`. The state is kept for each campaign in the mounted screen across the `campaign`, `packet` and `index` views and Back, until a page load (S30-G43).
    - A read number is the number that the reducer gives a read when it starts it (send order). `learningEvent`:

      | Answer | Event |
      |---|---|
      | 2xx receipt (`proposed`, `recorded`, `exported`, `duplicate`) | `receipt` |
      | 409 (each reason) | `conflict` |
      | 400 (each reason) | `refused` |
      | 403 `csrf_required`, 404, 413, 415, 503 `configuration_required` (`human_action_required`) | `refused` (S30-G39) |
      | a lost response, a network error, 503 `unavailable`, another 5xx | `uncertain` |

    - Facts of the `plan` and `note` forms, with their start and each end:
      - F1 `draft` (the edited fields): start `edit`. Ends: (e1) `receipt` of the form while F5 does not hold; (e2) `discard`; (e3) note form only: `conflict` or `refused` with `decision_note_support_unavailable`, `planning_reference_mismatch` or `shortlist_not_found` (the text leaves the state; the shortlist choice stays).
      - F2 `in_flight` `{request_id, body}`: start `submit`, `resend`. Ends: (e4) `receipt`, (e5) `refused`, (e6) `conflict`, (e7) `uncertain`, each for that request ID.
      - F3 `uncertain` `{request_id, body}`: start `uncertain`. Ends: (e8) the answer of a `resend` other than `uncertain`; (e9) `discard`.
      - F4 `refusal` `{reason}`: start `refused`, `conflict`. Ends: (e10) `edit`; (e11) `submit`; (e12) an applied LR1 read; (e13) `discard`.
      - F5 `edited_since_send`: start `edit` while F2 or F3 holds. Ends: (e14) `receipt` of that request; (e15) the next `submit`; (e16) `discard`.
      - F6 `receipt_floor` `{head, read}`: start `receipt` (plan and note); `read` is the number of the LR1 read that R4 starts. End: (e17) the first applied LR1 read with a read number at or above `read`.
      - F7 `base_head`: start the first applied LR1 read. It moves to the head of each later applied LR1 read while F1 does not hold. It has no end.
    - Facts of an `export:<shortlist_id>` form: F2, F3, F4 as above, and F8 `confirmed`: start `confirmExport`. Ends: (e18) `submit`; (e19) `discard`; (e20) `receipt`. The export form has no F1, F5, F6 or F7.
    - Rules:
      - R1: at most one command of a form is in flight; `submit` while F2 holds does nothing.
      - R2: `submit` makes a new request ID; `resend` sends the request ID and body of F3 unchanged. `submit` is not offered while F3 holds (S30-G38: no `checkSaved`; a resend that the owner saved gives `duplicate`).
      - R3: `refused` and `conflict` keep every draft field (except as e3 says) and drop the request ID.
      - R4: a `receipt` of `plan` or `note` starts exactly one LR1 read and one read of the first page of its list (LR2 or LR3); a `receipt` of an export form starts exactly one LR1 read and one LR4 read with `campaign`. Each list drops its loaded pages behind the first page; "more" loads them again in order (S30-G41).
      - R5: an LR1 read with a read number below the F6 `read` changes no fact except its own end.
      - R6: an answer of form A changes no fact of form B.
      - R7: while F5 holds, a `receipt` keeps the draft.
      - R8: a locale change keeps every draft, request ID, fact and focus place; an untouched default gap follows the new locale (S30-G33).
      - R9: an LR3 or LR5 withhold removes every governed value and keeps every draft and fact.
      - R10: two tabs that send at one head with equal or different texts get one receipt and one version conflict; the tab with the conflict keeps its text.
      - R11: an applied LR1 read with another current `brief.brief_id` than the plan draft keeps the draft `brief_id` and shows `learning.plan.briefChanged`; a selected shortlist that is not in LR1 `shortlists` stays selected and shows `learning.form.shortlistGone`. An export form whose shortlist left LR1 leaves the state when F2 and F3 do not hold (G40).
      - R12: an export form of a shortlist with `packet_count` above 0 offers `submit` only while F8 holds (S30-G27).
17. **AC17 — Model checker.** (C6.13; ticket rule 1)
    - New `tests/client/learning-form-check.mjs` exports `ALPHABET` and `checkLearning(module, {depth, limit, most, firstOnly})`, which returns `{states, transitions, depth, exhausted, seconds, violations, paths, seen, rules}`.
    - `ALPHABET` (fixed, 30 labels): `lr1(newer)`, `lr1(older)`, `lr1Failed`, `edit(plan)`, `edit(note)`, `discard(plan)`, `discard(note)`, `discard(export)`, `submit(plan)`, `submit(note)`, `submit(export)`, `confirmExport`, `resend(plan)`, `resend(note)`, `resend(export)`, `receipt`, `duplicate`, `refused(400)`, `refused(definite)`, `conflict(version)`, `conflict(support)`, `uncertain`, `lateAnswer`, `otherTabSaves`, `briefRevised`, `supportWithdrawn`, `withhold`, `localeChanged`, `navigate`, `back`.
    - The world: two tabs; one campaign with two shortlists (one with a packet); the three form kinds; an owner that applies or loses each command; LR1 reads that arrive in order or late.
    - The oracle computes each fact F1–F8 and each effect from the events and the rule text of AC16, never from the reducer state. It has a positive oracle for each rule R1–R12 and each `learningEvent` row. An exemption cites a rule ID of AC16.
    - `tests/client/learning-form.test.mjs` runs the default profile (depth 8, at most 2,000,000 states; `exhausted` true when each state below depth 8 had each label applied) and 32 mutations: one for each rule R1–R12 (M01–M12) and one for each fact end e1–e20 (M13–M32). Each mutation fails the checker. `--deep` runs depth 12. `seconds` is reported, not asserted. The checker sends a 409 `planning_reference_mismatch` as `conflict(version)` for each note command in flight, so each of the three e3 reasons is checked.
    - `tests/client/learning-screen-check.mjs` runs the real screen and its freshness controller in each order of the LR1, LR2 and LR3 reads and the receipts (default depth 4), and `learning-screen.test.mjs` has 3 mutations of R4 and R5.
18. **AC18 — Offers and focus.** (C6.13)
    - `offers` for `plan` and `note`: no F2, no F3: `edit`, `submit` (only with a valid draft: every bound of the P1 parser holds, counted in code points, blank by `BLANK_CODE_POINTS`), `discard` (only with F1); F2: `edit`; F3: `edit`, `resend`, `discard`. For an export form: no F2, no F3: `submit` (R12), `confirmExport` (only with `packet_count` above 0 and no F8), `discard` (only with F8); F2: none; F3: `resend`, `discard`.
    - Focus: after a rebuild the focus goes to the control with the same `data-learning-control`. When that control is gone, the focus goes to the heading of its form; when the form is gone, to `[data-learning-status]`. One row for each focus place: each of the 12 plan fields, the plan shortlist select, the note shortlist select, the note text, each export control, `confirmExport`, resend, discard, each history "more" control, the index "more" control.
19. **AC19 — Freshness.** (S30 §UI "shared S04 freshness utility"; S30-A06; C6.12; G37)
    - Every read goes through the shared freshness controller with one key for each open read: `learning-campaign:<id>`, `learning-plans:<id>:<cursor>`, `learning-notes:<id>:<cursor>`, `learning-packets:<json [campaign, cursor]>`, `learning-packet:<id>`, `learning-campaigns:<cursor>` (index). The only reads outside a key are the R4 receipt reads.
    - An open note history or packet view, after a support withdrawal, shows the removal (note text, original text and review items gone; safe attribution kept) after the next successful revalidation on focus or on the timer, with no page load.
    - Probe: a fake clock and a fake `fetch` count the requests by key; each `focus` and each timer tick gives exactly one request for each open key and no other request.
    - An older response never replaces a newer one. A withhold of the packet view never clears the note history.
20. **AC20 — Retirement and parity.** (S30 §UI; S30-A06; C6.11; ticket rule 2; S30-G44)
    - Before the removal, one parity test for each item P01–P74 of the parity map runs against the recorded base render and the P1 screen.
    - After the parity tests pass: `POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` answer 404 and write no row; `planning_views.py` and the planning branches of `app.py` (the POST branch, the error-page branch, `_planning_page`) are removed.
    - The recorded base renders are in `tests/fixtures/s30/` with `make_legacy.py` and `MANIFEST.sha256` (no committed render of the base page exists at `cb89eb7a`).
21. **AC21 — KR/JP evaluation cases.** (S30-A03, S30-A05; G26)
    - The fixtures come from the real producers: an evidence import with several posts in one observation, a knowledge publication, a current-KB comparison, `CampaignRecommendations.recommend`, then LC3. One Korean and one Japanese result each hold at least one packaging/product ambiguity text (KR `쿠션 리필만 샀어요` (refill only), JP `ケースだけ買い替えた` (case only)) and one negative text with no product mention, each in the NFC and the NFD form.
    - Packets of both show each original text byte-equal to the stored text, `denominators.selected` equal to the count of selected candidates, and `quality.japanese_original` `not_validated`.
    - After a record through `tools/operational_quality.py` with the test actor, labels `ambiguous` and `unsupported` show as their counts, and `translation_assisted` is `recorded` only when every selected item is reviewed with no uncorrected material error. Build completion marks no human semantic quality as passed.
22. **AC22 — Fixtures and stubs.** (C8; ticket rule 4)
    - `tests/client/learning-values.mjs` is one recording of real LR1–LR5 and LC1–LC3 bodies from PostgreSQL rows, written by `tests/test_s30_client_values.py`. Each client stub copies its keys, list shapes and value types. The checker, the parity world and the screen tests use this one recording.
    - The compare of a fresh recording with the committed one checks keys, list shapes and value types; it ignores the values (UUIDs, times, versions).
23. **AC23 — Documents.** (S30 §Data; C4; S30-G23, S30-G33; G45)
    - `docs/planning.md` (also line 41), `docs/evaluation.md`, `docs/local-review.md` (also lines 229 and 296), `docs/user-guide.md` (also line 1076), `docs/architecture.md`, `docs/client-review-checklist.md` (new section "S30 measurement and learning (P1)", state "not run", each step with its Node proof), new ADR `docs/adr/0027-p1-packet-preview-without-browser-review-records.md`, and the S30 note in `implementation-roadmap/traceability.md` state the installed behaviour, the withheld rule of AC10 and the stored-default rule of S30-G33 (stored text is original input and is not translated later).
    - Kept with their reason: `docs/roadmap.md:23` (it names the capability, which stays); `docs/user-guide.md:1279` (the CLI behaviour does not change).
    - New text matches no pattern of `tests/test_decisions_docs.py` (`RETIRED_PATH`, `RETIRED_LABELS`).
    - The ERD and `docs/data-model.md` do not change (no table change).
    - `tools/check_docs.py` passes. The human browser checklist is not a build gate.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output | AC |
|---|---|---|---|---|
| E01 | C6.11 | `GET /campaigns/<id>/planning` for an existing campaign | 200, `[data-learning][data-learning-view=campaign][data-campaign-id=<id>]`, title "Measurement and learning" | AC1 |
| E02 | C6.11 | `GET /campaigns/<ID UPPERCASE>/planning`, braced, 32 hex, `urn:uuid:` forms | 200, `data-campaign-id` is the canonical lowercase UUID | AC1 |
| E03 | C6.11 | `GET /campaigns/not-a-uuid/planning` | 200 shell, escaped segment, client shows `learning.notFound`, 0 reads | AC1 |
| E04 | C6.11 | `GET /campaigns/<unknown>/planning`; a campaign of another workspace | 200 shell; LR1 404 `campaign_not_found`; client shows `learning.notFound` | AC1 |
| E05 | C6.11 | `GET /learning`, `GET /learning/packets/<id>` | 200, view `index` and `packet`, `data-packet-id` | AC1 |
| E06 | C6.11 | `/campaigns/<id>/planning/`, `/learning/`, `HEAD` on each address, `/campaigns/<id>/planning?x=1`, `/learning?locale=ko` | 404 page, 404 page, 501, 200 shell, 200 shell in KO | AC1 |
| E07 | C6.11 | shell HTML | holds no plan field value, note text, packet ID list or original text | AC1 |
| E08 | C6.11 | client link `/campaigns/<id>/planning` from `workspace.mjs` and `decision-briefs.mjs` | unchanged; opens the P1 campaign view | AC1 |
| E09 | C6.11 | `navigation.json` `learning` | `href` `/learning`, `prefixes` `["/learning"]`; label key, fallback, group, help key unchanged; other 12 destinations byte-equal | AC2 |
| E10 | C6.11 | page `/campaigns/<id>/planning`; page `/learning` | `aria-current` on `campaigns`, not on `learning`; on `/learning` it is on `learning` | AC2 |
| E11 | C2.8 | LR1 for a campaign with 51 shortlists; the 51st (oldest) is the only shortlist of the current brief | 50 newest, `shortlist_count` 51, `shortlists_truncated` true, each item `method_version` as stored; `allowed_actions` holds `save_plan` (count over all shortlists) | AC3 |
| E12 | C6.6 | LR1 for a campaign with no shortlist | `shortlists` `[]`, `shortlist_count` 0, `allowed_actions` `[]`, heads 0 | AC3 |
| E13 | C6.6 | shortlists only for an older brief | `allowed_actions` `["add_note"]` | AC3 |
| E14 | C6.6 | a `generated` current-KB shortlist of the current brief with `selected_count` 2 | `allowed_actions` `["save_plan","add_note","export_packet"]`; `export_offered` true | AC3 |
| E15 | C6.2 | LR1, LR2, LR4 each with a statement log on | 0 INSERT/UPDATE/DELETE, no validity port call | AC3, AC4 |
| E16 | C2.11 | LR2 with 25 plans, `limit=10`, follow each `next_cursor` | pages 25..16, 15..6, 5..1; last `next_cursor` null; `plan_count` 25 each page | AC4 |
| E17 | C2.4 | LR2 `limit` `0`, `21`, `05`, `+5`, `1.0`, `٣`, `５`, `%00` | 400 `invalid_request`, reason null | AC4 |
| E18 | C2.11 | LR2 `cursor` `0`, `2147483648`, `-1`, `abc`, `%00` | 400 `invalid_learning_cursor` | AC4 |
| E19 | C2.10 | LR2, 10 plans with every text field 2,000 × U+0001 and 20 gaps of 500 × U+0001 | 200; the page stops before the item that does not fit; at least 1 item; `next_cursor` names its last item | AC4 |
| E20 | C2.10 | one stored plan (Python caller) with a 600,000-code-point objective | 200; that value is the marker of the reply rule; other fields shown | AC4 |
| E21 | C6.5 | plan v1 saved for brief b1, then brief revised to b2 | LR2 v1 keeps `brief_id` b1, its shortlist and document byte-equal | AC4 |
| E22 | C6.1 | LR2 item keys | exactly the AC4 keys; `status` `proposed`, `outcome_access` `not_verified`, `outcomes` null | AC4 |
| E23 | C3.7 | stored plan `document` set by SQL to: `[]`; `"x"`; nesting depth 10,000; `{"objective": <5,000-digit integer>}`; controls: depth 5,000 in an unknown key with valid fields; `{"period": <4,300-digit integer>, ...valid}`; `{...valid, "x": <4,300-digit integer>}` | 200 each. `[]`, `"x"`, depth 10,000: all 12 fields the marker. 5,000 digits: `objective` the marker, other fields shown. Depth 5,000 in an unknown key: all fields shown. `period` integer: `period` the marker. Unknown key integer: all fields shown | AC11 |
| E24 | C3.7 | `recorded_at` of a plan set to `infinity`, `-infinity`, `10000-01-01 00:00:00+00`, `0001-01-01 00:00:00+00 BC`, `9999-12-31 23:59:59-05`; control `9998-06-01 00:00:00+00` | 200; `recorded_at` the marker | AC11 |
| E25 | C3.7 | `document` damaged on the cursor plan of LR2 page 2 | page 2 returns; never 503 | AC11 |
| E26 | C6.12 | LR3 page with an available note | governed envelope; `frontier` keys `shortlist:<shortlist_id>` | AC5 |
| E27 | C6.12 | revoke display of one observation of the note shortlist | LR3: that note `support_state` `unavailable`, `text` null; `note_id`, `recorded_by`, `recorded_at`, `support_ids` kept; governed, not withheld | AC5, AC10 |
| E28 | C6.12 | revoke retention | LR3 text null; the stored text is NULL after the read (installed purge); restoring permission does not bring it back | AC5, AC10 |
| E29 | C6.12 | supersede a derivation of the support | `support_state` `review_required`, `text` null | AC5 |
| E30 | C6.12 | the validity port gives an expiry at or before its `checked_at` (forced owner value); broken owner metadata (naive time) | LR3 withheld with metadata `{selection: {kind: learning_notes, campaign_id}, reason: unavailable}`; the client shows `learning.withheld` and no attribution | AC5, AC10 |
| E31 | C2.11 | LR3 with 25 notes on 3 shortlists, `limit=10` | three pages newest first, each page governed with the owners of its notes only | AC5 |
| E32 | C2.10 | LR3, 10 notes of 4,000 × U+0001 | page fits 1,048,576 bytes; stops before overflow; at least 1 item | AC5 |
| E33 | C3.7 | note `recorded_at` as the five E24 values; note `support_ids` that name a removed claim | 200; marker at the time; `support_ids` as stored | AC11 |
| E34 | C6.9 | LC1 valid first request | 200 receipt `{status: proposed, plan_id, version: 1}` | AC6 |
| E35 | C6.9 | LC1 exact replay after the head moved to 2 | 200 `{status: duplicate, plan_id (first), version: 1}` | AC6, AC12 |
| E36 | C6.9 | LC1 exact replay after the shortlist support was withdrawn | 200 `duplicate` (also at the base) | AC12 |
| E37 | C6.9 | LC1 exact replay after the brief was revised | 200 `duplicate` (also at the base) | AC12 |
| E38 | C6.9 | LC1 same ID, `plan.objective` changed; `expected_head` changed; `shortlist_id` changed to another shortlist of the campaign; `brief_id` changed | 409 `planning_request_conflict` each | AC12 |
| E39 | C6.9 | LC1 same ID, changed objective, while the head is stale | 409 `planning_request_conflict` | AC12 |
| E40 | C6.9 | LC2 request ID that LC1 holds; LC3 request ID that LC2 holds; LC1 ID `R` on campaign A, then LC1 `R` on campaign B | 409 `learning_request_conflict` each; no row | AC12 |
| E41 | C6.9 | LC1 refused 400 (gaps `[]`), then same ID with valid body | 200 `proposed` (no claim kept) | AC12 |
| E42 | C6.10 | two concurrent LC1 first requests, different IDs, both `expected_head` 0, barrier after the campaign lock wait | exactly one plan v1; other 409 `measurement_plan_version_conflict` | AC12 |
| E43 | C6.10 | two concurrent LC2 first requests, equal text, different IDs, head 0 | one note v1; other 409 `decision_note_version_conflict` | AC12 |
| E44 | C6.10 | two concurrent LC3 with the same request ID | one packet row; both 200, one `exported` and one `duplicate` | AC12 |
| E45 | C6.1 | LC1 `brief_id` of the older brief with a shortlist of that brief | 409 `brief_version_conflict`; no row | AC6 |
| E46 | C6.1 | LC1 shortlist of another campaign | 409 `planning_reference_mismatch` | AC6 |
| E47 | C6.1 | LC1 product ID outside the brief products | 400 `measurement_product_scope_invalid` | AC6 |
| E48 | C6.1 | LC1 `gaps` `[]` | 400 `invalid_learning_payload` (P1 bound before owner) | AC6 |
| E49 | C3.5 | LC1 `plan` missing `objective`; extra key `revenue`; `product_ids` a string; duplicate gap | 400 `invalid_learning_payload` | AC6, AC13 |
| E50 | C1.7 | LC1 objective `""`, `"   "`, `"\u3000"`, `"…"`, `"🙂"` | `""`, `"   "`, `"\u3000"`: 400 `invalid_learning_payload`; `"…"`, `"🙂"`: 200 stored byte-equal | AC6 |
| E51 | C1.3 | LC1 objective `Café` NFD (`Cafe\u0301`) | 200; LR2 returns NFD bytes unchanged | AC6 |
| E52 | C1.4 | LC1 currency `ＵＳＤ` (full width) | 200; stored and shown unchanged (no NFKC) | AC6 |
| E53 | C3.12 | LC1 objective `"a\u0000b"`; LC2 `text` `"\ud800"`; LC2 `support_ids` item with U+0000; a body key with U+0000 | 400 `invalid_request`, reason `invalid_learning_payload` (admission check); no row | AC6 |
| E54 | C3.6 | objective 2,000 and 2,001 code points; 50 and 51 product IDs; 20 and 21 gaps; gap 500 and 501 | first value 200, second 400 `invalid_learning_payload` | AC6 |
| E55 | C3.3 | `expected_head` `2147483648`, `-1`, `1.0`, `true`, `"1"` | 400 `invalid_learning_payload` | AC6 |
| E56 | C3.5 | payload key `include_synthetic`; payload `recorded_by`; `plan.status`; body key `target`; `plan.quality` | 400 `invalid_learning_payload` | AC13 |
| E57 | C6.1 | LC2 valid | 200 `{status: recorded, note_id, version: 1}`; LR3 shows text and `human_supplied` | AC7 |
| E58 | C6.1 | LC2 while one support observation is withdrawn | 409 `decision_note_support_unavailable`; error body holds no part of the text; no row | AC7 |
| E59 | C6.1 | LC2 `support_ids` with a claim outside the selected set | 400 `invalid_decision_note_support` | AC7 |
| E60 | C3.6 | note text of 4,000 code points; of 4,001; 100 support IDs of the selected set; 101 support IDs | 200; 400 `invalid_learning_payload`; 200; 400 `invalid_learning_payload` | AC7 |
| E61 | C1.1 | note text `Aster는 좋음`, `Asterの新作`, `新作Aster` | 200; stored and shown byte-equal | AC7 |
| E62 | C1.8 | note text `not verified sales lift` | 200; `basis` `human_supplied`; no outcome field anywhere; the number probe skips user text | AC7, AC14 |
| E63 | C6.1 | LC3 `recommendation` of a generated current-KB shortlist | 200 `{status: exported, packet_id}`; LR5 `records` `[]`, `recording_status` `pending` | AC8 |
| E64 | C6.1 | LC3 human-saved shortlist; frozen-dataset shortlist | 409 `review_requires_current_kb_recommendation` | AC8 |
| E65 | C6.4 | LC3 when one input lost retention and no packet exists | 409 `review_support_unavailable`; no packet row; existing records of that result purged | AC8 |
| E66 | C6.1 | LC3 `answer` and `semantic_alert` of existing results | 200 `exported`; LR5 owner keys `support`,`knowledge` and `recent_x` | AC8, AC9 |
| E67 | C6.1 | LC3 unknown result ID of each kind | 404 `shortlist_not_found`, `knowledge_answer_not_found`, `monitoring_semantic_alert_not_found` | AC8 |
| E68 | C6.1 | LC3 at 5,000 packets in the workspace | 409 `operational_review_packet_limit`; exact replay of an old request still 200 `duplicate` | AC8 |
| E69 | C3.5 | LC3 `result_kind` `Recommendation`, `""`, `[]`; `result_id` uppercase | 400 `invalid_learning_payload` | AC8 |
| E70 | C6.1 | LR5 after LC3 | `quality` = `{technical: pending, translation_assisted: pending, japanese_original: not_validated, marketer_usefulness: pending}`; `label_counts` all 0 | AC9 |
| E71 | C6.1 | record (CLI, test actor) with 2 of 3 items, labels `ambiguous`, `unsupported`, no material error | `denominators` `{selected: 3, submitted: 2, countable: 2, unavailable: 0}`; counts `ambiguous` 1, `unsupported` 1; `translation_assisted` `pending` | AC9, AC10 |
| E72 | C6.1 | record of 3 of 3 items, one `material_error` true with `correction` null | `translation_assisted` `failed` | AC9 |
| E73 | C6.1 | record of 3 of 3 items, no uncorrected error | `translation_assisted` `recorded`; `japanese_original` `not_validated` | AC9, AC21 |
| E74 | C6.1 | records with a human translator and an automation translator | `records[].translators` hold `kind`, `actor_id`, `method_version`, `model_version` (null for human) | AC9 |
| E75 | C1.3 | source text NFD Korean (`한` as jamo `\u1112\u1161\u11ab`) | `original_text` equals the stored bytes | AC9 |
| E76 | C1.4 | source text with full-width `ＣＵＳＨＩＯＮ` and half-width kana `ｸｯｼｮﾝ` | unchanged | AC9 |
| E77 | C1.6 | source text `쿠` (one Hangul syllable), `肌` | unchanged; no cut | AC9 |
| E78 | C2.10 | source text 2,001 code points | cut at 2,000; its path in `truncated_fields` | AC9 |
| E79 | C2.8 | packet with 201 members; 101 source observations | `membership` 200, `membership_count` 201, `membership_truncated` true; `sources` 100, `source_count` 101, `sources_truncated` true | AC9 |
| E80 | C2.10 | packet with 100 sources, each 2,000 × U+0001 text, 50 records | 200 within 1,048,576 bytes; capped lists shrink by the reply rule | AC9 |
| E81 | C6.1 | each LR5 text | `original_language` `not_recorded` | AC9 |
| E82 | C6.12 | LR5 then revoke display of one input | next LR5 governed with `review_items` null and `sources[].texts` `[]` for that observation; `records[]` attribution kept; `recording_status` `support_unavailable` | AC10 |
| E83 | C6.12 | LR5 then revoke retention | `records[].purged` true; stored bodies NULL; restore permission: bodies stay NULL | AC10 |
| E84 | C6.8 | stored owner `checked_at` is database time (`now()` of the transaction); the database clock set 10 ms and 1 s ahead of the process clock, and 1 s behind it, through stored database-time values, on LR3 and LR5 | governed with data; never withheld for the clock; no exception | AC5, AC9 |
| E85 | C3.7 | packet `manifest` damaged: `membership` a string; nesting 10,000; `result_context.campaign_id` `[]` | LR5 200 with the marker at each damaged leaf; LR4 (no `campaign`) lists the packet with marker leaves | AC11 |
| E86 | C3.7 | record `attribution` damaged (`reviewed_item_ids` `{}`), `body` with `items` a number, `recorded_at` as the five E24 values | LR5 200; markers; `denominators.submitted` the marker, never a count from a damaged list. The same for a body or an attribution key that `records.validate` does not write (a missing key, a wrong type, a member two times, a foreign member): the marker, never 503 and never `translation_assisted` `recorded` | AC11 |
| E87 | C3.7 | `exported_at` as the five E24 values on an LR4 packet and `-infinity` on the LR4 cursor packet | next LR4 page returns; marker at `exported_at` | AC11 |
| E88 | C5.5 | LC3 replay of a packet whose manifest is damaged | 200 `duplicate` (saved request first) | AC11, AC12 |
| E89 | C5.5 | LC3 new request for a result whose old packet manifest is damaged | 200 `exported` (the new packet does not read the old manifest) | AC11 |
| E90 | C6.1 | `OperationalReviews.read` (CLI path) over E85 and E86 damage | returns the marker leaves; no exception (behaviour change, intended) | AC11 |
| E91 | C2.11 | LR4 with 45 packets, `limit=20`, follow `next_cursor` | 20, 20, 5; newest first by `(exported_at, packet_id)`; no repeat, no gap | AC14 |
| E92 | C2.1 | LR4 `campaign=<A>` with packets of campaigns A and B and answer packets | only recommendation packets whose stored `result_context.campaign_id` is A | AC14 |
| E93 | C2.3 | LR4 results with `campaign` ⊆ results without | the subset holds on the E92 data | AC14 |
| E94 | C2.11 | LR4 cursor of a packet of campaign B with `campaign=A` | 400 `invalid_learning_cursor` | AC14 |
| E95 | C2.4 | LR4 `limit` `51`, `0`; `campaign` `abc`, an uppercase UUID; `campaign` a canonical UUID of no campaign | first four: 400 `invalid_request`, reason null; last: 200, `packets` `[]` | AC14 |
| E96 | C6.6 | LR4 with no packet | `packets` `[]`, `packet_count` 0, `next_cursor` null, keys of E183 | AC14 |
| E97 | C6.13 | `edit` then `submit` (plan) then `receipt proposed` | F1 ends (e1), F2 ends (e4), R4: one LR1 and one LR2 first-page read | AC16 |
| E98 | C6.13 | `submit`, `edit`, `receipt` (both orders of edit and receipt) | edit before receipt: F5 holds, draft kept (R7), F5 ends (e14); edit after receipt: new draft | AC16 |
| E99 | C6.13 | `submit`, lost response, `submit` | F3 holds; `submit` not offered; `resend` sends the same request ID and body (R2) | AC16 |
| E100 | C6.13 | `submit`, 409 `measurement_plan_version_conflict`, `submit` | draft kept; second submit has a new request ID (R3) | AC16 |
| E101 | C6.13 | note `submit`, 409 `decision_note_support_unavailable`; again with `planning_reference_mismatch`; with 404 `shortlist_not_found` | note text leaves the state and the DOM; shortlist choice kept (e3) | AC16 |
| E102 | C6.13 | LR1 read A (number 1) sent, receipt (R4 read number 2), read A arrives with head 1 | `base_head` unchanged; F6 holds (R5) | AC16 |
| E103 | C6.13 | open plan draft at head 0, LR1 applied with head 1 | `expected_head` stays 0; submit gets the version conflict (F7) | AC16 |
| E104 | C6.13 | no draft, LR1 applied with head 1 | `base_head` 1 | AC16 |
| E105 | C6.13 | plan answer while a note command is in flight | note facts unchanged (R6) | AC16 |
| E106 | C6.13 | locale switch with drafts, F3 and focus in the note text | all kept (R8) | AC16 |
| E107 | C6.13 | LR3 withheld while a note draft is open | governed note texts removed; draft and facts kept (R9) | AC16 |
| E108 | C6.13 | two tabs, head 0, equal texts, both submit | one receipt; other 409 conflict; its text kept (R10) | AC16 |
| E109 | C6.13 | two tabs, head 0, different texts | same as E108 | AC16 |
| E110 | C6.13 | `discard` while F2 holds | not offered; nothing changes | AC16, AC18 |
| E111 | C6.13 | each event that `offers` does not give, in each reached state | state and effects unchanged | AC18 |
| E112 | C6.13 | export forms of shortlists S1 and S2: S1 uncertain, S2 submit | S2 sends; S1 keeps F3 (R6) | AC16 |
| E113 | C6.13 | plan `submit`, the owner saves, the response is lost, `resend` | the resend gets `duplicate` with the first `plan_id`; F3 ends (e8); R4 reads; no `checkSaved` control exists (S30-G38) | AC16 |
| E114 | C6.13 | `receipt duplicate` with a head below the current F6 head | F6 `read` set from the new R4 read; `base_head` follows R5 | AC16 |
| E115 | C6.13 | the checker, default profile | each rule holds; each mutation M01–M32 fails the check | AC17 |
| E116 | C6.13 | `--deep` depth 12 | exhausted, no violation; states and seconds reported | AC17 |
| E117 | C6.13 | one row per focus place of AC18 after a rebuild; a form that leaves after a receipt | focus on the same control; else on the form heading; else on `[data-learning-status]` | AC18 |
| E118 | C6.12 | LR3 note history open; revoke support; fire `focus` | one LR3 request; text gone; attribution kept; no page load | AC19 |
| E119 | C6.12 | same with the timer (`data-revalidation-interval-seconds`), fake clock and fake `fetch` | one request for each open key per tick; no other request | AC19 |
| E120 | C6.12 | LR5 open; revoke support; focus | `sources[].texts` and `review_items` gone; records kept | AC19 |
| E121 | C6.12 | two LR5 reads, the older answer arrives last | the newer state stays | AC19 |
| E122 | C6.12 | LR5 withheld while LR3 open | LR3 values stay | AC19 |
| E123 | C6.12 | LR3 page 1 lease ends earlier than page 2 | the view lease ends at the earliest page deadline | AC19 |
| E124 | C6.13 (e) | after LC1 receipt | exactly one LR1 and one LR2 request by URL after the screen settles | AC16, AC19 |
| E125 | C6.11 | `POST /campaigns/<id>/plans` and `/notes` with a valid legacy form after retirement | 404; no row | AC20 |
| E126 | C6.11 | P01–P74 | each item found on the P1 screen, or its decision holds, as the parity map says | AC20 |
| E127 | C5.1 | each code of each `LEARNING_MAPS` map, EN and KO | its catalog text; no code token in any element text; no catalog text equal to its code | AC15 |
| E128 | C5.2 | unknown reason `future_reason`; unknown label `excellent`; unknown quality `passed` | `learning.reason.unknown`, `learning.code.unknown` text; the raw code never shows | AC15 |
| E129 | C5.6 | each schema leaf of AC15 with null, the marker, a wrong type | its catalog text; visited leaves equal schema leaves | AC15 |
| E130 | C5.1 | `P1_REASONS` vs `LEARNING_MAPS.reason` | equal sets, same order | AC15 |
| E131 | C5.4 | each `quality` value that `records.assessment` writes, through LR5 | shown by its catalog text | AC15 |
| E132 | C5.1 | each owner code that LC1–LC3 can raise (git grep of `require(`, `EvidenceError(` in the planning owner, the quality owner, `shortlist_support`, `read_shortlist`, `_view` and the knowledge `catalog`), and each safety code | maps to its reason or to 503 reason null; one adapter unit test for each code | AC15 |
| E133 | C8.1 | `learning-values.mjs` vs a fresh recording | equal keys, list shapes and value types; values ignored | AC22 |
| E134 | C8.6 | each stub key of the client tests | is written by a producer line (git grep) | AC22 |
| E135 | C8.3 | every walk over `plans`, `notes`, `packets`, `sources` | asserts a non-empty list and its exact length | AC22 |
| E136 | C6.1 | KR fixture packet | `쿠션 리필만 샀어요` byte-equal (NFC and NFD); negative text present; `japanese_original` `not_validated` | AC21 |
| E137 | C6.1 | JP fixture packet | `ケースだけ買い替えた` byte-equal (NFC and NFD); negative text present | AC21 |
| E138 | C6.1 | KR and JP packets after full CLI record with `ambiguous` and `unsupported` labels | counts shown; `translation_assisted` `recorded`; nothing `passed` | AC21 |
| E139 | C6.1 | each view in EN and KO from the recording | the number probe of AC14 finds no number outside the allowed places; no contact, publish, buy or activate control | AC14 |
| E140 | C6.1 | LR5 `submission` | `operator_tool`; client shows `learning.packet.submission` | AC9, AC14 |
| E141 | C6.1 | server actor of kind `automation` (test composition), LC1, LC2 and LC3 | 503 `configuration_required`, reason `human_action_required`; no row | AC13 |
| E142 | C6.1 | existing Python callers of `save_plan`/`add_note` (the tests of the table "Existing tests that S30 reaches") | same results; only a changed-body replay changes its refusal (PO1) | AC6 |
| E143 | C6.1 | existing callers of `OperationalReviews.export`, `record`, `read` (`tests/test_operational_reviews.py`, `tools/operational_quality.py`) | same results for valid rows; `export` keeps its order and result | AC8 |
| E144 | C4.1 | each doc of AC23 | states P1, LR1–LR5, LC1–LC3, the retired POST routes, no browser review record, the withheld rule, the stored-default rule | AC23 |
| E145 | C4.4 | git grep "Measurement plans and decision notes", "planning page", "/campaigns/CAMPAIGN_ID/planning", "does not manufacture review" | each hit edited or listed with its reason | AC23 |
| E146 | C4.5 | each new checklist step | its expected outcome is proved by a named Node test with the real client module | AC23 |
| E147 | C4.8 | `src/smi_review/AGENTS.md` "the HTTP application does not manufacture review receipts" | stays true (no browser record); sentence names P1 export and preview | AC23 |
| E148 | C4.2 | the bounds of AC9 and of the P1 field bounds in docs | equal to the code values | AC23 |
| E149 | C6.2 | LR3 and LR5 with a statement log | only the installed purge statements; no INSERT | AC5, AC9 |
| E150 | C6.3 | each 400 refusal of LC1–LC3 | no row in any table; planning and packet heads unchanged | AC12 |
| E151 | C2.9 | LC3 payload `include_synthetic`; LR5 of a packet exported by the CLI with `--include-synthetic` | 400 `invalid_learning_payload`; 404 `synthetic_evidence_excluded` | AC8, AC13 |
| E152 | C6.12 (d) | an R4 receipt read answered after a newer LR1 read applied | changes nothing but its own end | AC16 |
| E153 | C7.5 | `node --test tests/client/learning-form.test.mjs` and the checker as the shared check runs them | pass; seconds reported | AC17 |
| E154 | C3.5, C6.9 | LC1 body key `actor`, `actor_id`, `workspace`, `workspace_id`, `capabilities`, `correlation_id` at depth 1, inside `payload` and inside `plan` | 400 `invalid_request`, reason null; the P1 parser is not called (spy); no row | AC13 |
| E155 | C3.3, C3.1 | `expected_head` a 4,301-digit integer, `1e400`, `-1e400`; `plan` nested 33 deep; a duplicate key; `request_id` uppercase, braced, `"x"`, `5`; envelope key `include_synthetic`; body of 1,048,577 bytes | 400 `invalid_request`, reason null (413, reason null, for the size); no row | AC6, AC13 |
| E156 | C3.12 | GET `campaign=%00`, `cursor=%00`, `limit=%00` | 400 `invalid_request` reason null; 400 `invalid_learning_cursor`; 400 `invalid_request` reason null | AC4, AC14 |
| E157 | C1.7 | LC1 each of the eight optional fields `""`, `"   "`, `"\u3000"`, `"\u0085"`; `null`; the client form with a blank optional field | 400 `invalid_learning_payload` for the four strings; 200 for `null`; the form sends `null` | AC6, AC18 |
| E158 | C3.6, C1.7 | `objective` 2,000 non-space code points plus 2 trailing spaces; note `text` with 3 leading spaces and 3,997 letters; a field of 2,000 `🙂`; the client valid-draft rule on the same values | 400 (2,002 code points); 200 stored with the leading spaces; 200 (2,000 code points, 4,000 UTF-16 units); the client offers `submit` exactly when the server accepts | AC6, AC18 |
| E159 | C6.9, C6.10 | LC1 `R` on A; LC2 `R` on A; LC3 `R`; LC1 `R` on B; and two concurrent calls LC1 `R` on A and LC2 `R` on A, LC1 `R` on A and LC1 `R` on B, LC1 `R` and LC3 `R`, each with a barrier after the first lock | the later calls 409 `learning_request_conflict`; each concurrent pair writes one row; no deadlock | AC12 |
| E160 | C6.9 | server actor `automation` and LC3 with an ID that LC2 holds; LC1 with an ID that LC2 holds and a stale head; LC3 with an ID that LC2 holds and an unknown result | 503 `human_action_required`; 409 `learning_request_conflict`; 404 `shortlist_not_found` | AC12, AC13 |
| E161 | C6.9 | LC3 `R` exported result X; replay `R` with an unknown result, a result of another workspace, the other kind; replay `R` after the result rows became unreadable | 409 `review_request_conflict` for the first three; 200 `duplicate` for the last | AC8, AC12 |
| E162 | C6.9, C8.4 | LC1 replay of request `R` (saved) with `shortlist_id` of another campaign; of an unknown shortlist; with `brief_id` of another campaign | 409 `planning_request_conflict` each (base order: `planning_reference_mismatch`, `shortlist_not_found`, `planning_reference_mismatch`) | AC6, AC12 |
| E163 | C6.9, C8.4 | LC2 replay of request `R` (saved) with `shortlist_id` of another campaign | 409 `planning_request_conflict` (base order: `planning_reference_mismatch`) | AC7, AC12 |
| E164 | C6.9 | LC2 replay with `support_ids` reordered; LC1 replay with `product_ids` reordered; with `gaps` reordered | 200 `duplicate`; 409 `planning_request_conflict`; 409 `planning_request_conflict` | AC12 |
| E165 | C6.9 | plan, note and packet saved by server actor `local-marketer`; restart with another human actor ID; exact replay of LC1, LC2, LC3 | 409 `planning_request_conflict`, `planning_request_conflict`, `review_request_conflict` | AC12 |
| E166 | C6.12 | LC1 new request after display of one shortlist observation is revoked; LC2 after `can_process` is false; LR3 after only `can_process` is false | 200 `proposed`; 409 `decision_note_support_unavailable`; LR3 `text` shown, `support_state` `available` | AC6, AC7 |
| E167 | C3.7, C6.3 | LC1 with `campaign_briefs.document` set by SQL to a 5,000-digit integer, nesting depth 10,000, `[]`, `{}` (no `catalog_id`); the brief catalog removed | 409 `learning_state_unreadable` each; no row; LR1 `brief.objective` the marker, `save_plan` not offered | AC6, AC11 |
| E168 | C3.7, C5.5 | LC3 replay with `exported_at` `infinity`; with a record `recorded_at` `-infinity`; with `attribution.reviewed_item_ids` `{}`; CLI `record` on a packet with `manifest.membership` `"x"` | 200 `duplicate` (three cases); CLI `record` raises `operational_review_state_unreadable`, no row | AC11 |
| E169 | C8.6, C2.8 | LR1 item keys | exactly the LR1 item keys; `method_version` equals the stored column; `shortlist_count` equals `count(*)` | AC3 |
| E170 | C5.5 | LR1 with: a generated frozen-dataset shortlist; a generated current-KB shortlist with `selected_count` 0; a human current-KB shortlist; a generated current-KB shortlist with `selected_count` 3; `selection_summary` damaged | `export_offered` false, false, false, true, false | AC3 |
| E171 | C6.7 | LR1 while another transaction revises the brief and saves a shortlist between the campaign read and the head read (barrier inside `context`) | one body of one view: `brief`, `shortlists` and heads all before, or all after | AC3 |
| E172 | C3.7, C6.6 | LR1 with the current brief document damaged | 200; `brief.brief_id`, `version` shown; `objective`, `product_ids` the marker; no `save_plan`; the screen shows `learning.plan.briefUnreadable` | AC3 |
| E173 | C3.7 | stored plan `document` `{"objective": 1e400}` (JSON number), `{}` (missing keys), `product_ids` `[1, "a"]`, `gaps` `"x"` | `objective` the marker; all 12 fields the marker for `{}`; `product_ids` the marker; `gaps` the marker | AC4, AC11 |
| E174 | C2.10, C3.6 | plan saved by Python with a 5,000-code-point objective and 25 gaps; note of 10,000 code points; LR2, LR3; then the plan form opened | shown in full; no cut; the form prefills them, shows `learning.form.tooLong` with the count, and does not offer `submit` | AC4, AC5, AC18 |
| E175 | C1.7, C3.6 | stored product ID `a,b`; gap `line1\nline2`; gap with leading spaces; two gaps equal after the trim; the browser sends `\r\n` line ends | the form joins products with `, ` and gaps with `\n`; on save the client splits products on `,` and gaps on `\n` (after `\r\n` → `\n`), trims each item with `BLANK_CODE_POINTS` and drops blank items: `a,b` becomes `a` and `b`, the gap becomes two gaps, leading spaces leave; two equal items: the field shows `learning.form.duplicate` and `submit` is not offered | AC18 |
| E176 | C3.5, C1.4 | `brief_id`, `shortlist_id` uppercase, braced, 32 hex; `support_ids` `["A…"]`; `product_ids` `[1]`, `[null]`, `[["x"]]`; `gaps` `null`; `plan` a list; `payload` `null`; `text` a number; a `shortlist_id` of another workspace; a `brief_id` of another campaign; foreign `support_ids` | 400 `invalid_learning_payload` for each form and type; 404 `shortlist_not_found` (no hint of the other workspace); 409 `planning_reference_mismatch`; 400 `invalid_decision_note_support`; never a 500 | AC6, AC7 |
| E177 | C6.12 | LR5 with broken owner metadata; the client view | withheld; the client shows `learning.withheld` and no `exported_by`, `reviewer` or text | AC10 |
| E178 | C6.6, C6.12 | note on a shortlist with empty outcomes (no support row); LR3 page that holds only this note | governed; frontier `{"shortlist:<id>": {"support": "none"}}`; `support_state` `available`; text shown | AC5 |
| E179 | C6.10, C6.2 | 20 pairs of LR5 and CLI `record`; LR5 and a retention revoke; LR3 and LC2; LR3 and LR5 on the same support; two LR3, one LC2 and one LR5 at the same time over a result of several publications (20 repetitions); each with a barrier after the first lock | no deadlock, no 503; each body one consistent state; lock order: source locks of the owner readers, then the packet or note row | AC5, AC9 |
| E180 | C2.8, C6.1 | recommendation packet with 3 selected candidates and 5 query members; the KR negative text belongs to a member that is not selected | `membership_count` 3, `denominators.selected` 3, `review_items` cover 3; `source_count` 5; the non-selected text is in `sources` | AC9, AC21 |
| E181 | C6.9 | export control of a shortlist with `packet_count` 1: `submit` with no confirmation; `confirmExport` then `submit`; a second tab with its own confirmation | first: not offered; second: LC3 sent, new packet; third: a second packet (owner allows it) | AC14, AC16 |
| E182 | C2.9, C6.1 | CLI export with `--include-synthetic`; LR4 list; LR4 cursor naming it; LR4 `campaign` filter; LC3 with its owner request ID suffix | not listed; 400 `invalid_learning_cursor`; not listed; `packet_count` ignores it; LC3 409 `review_request_conflict` (digest holds `synthetic`) | AC12, AC14 |
| E183 | C8.6, C2.11 | LR4 item keys; `campaign` filter with 3 of 45 packets; two packets with equal `exported_at`; damaged `result_context.campaign_id` with and without the filter | keys exactly `packet_id`, `result_kind`, `result_id`, `campaign_id` (null for answer and alert; the marker when damaged), `exported_by`, `exported_at`, `membership_count`, `record_count`; `packet_count` 3 (counts the filter); the tie orders by `packet_id` descending; damaged: not kept by the filter, listed with the marker without it | AC14 |
| E184 | C2.8, C2.10 | packet with 101 sources, 50 records, a record body of 262,144 bytes with 23 items whose `error` and `correction` are 16,000 × U+0001 | 200 within 1,048,576 bytes; `review_item_count` 23; `error` and `correction` cut at 2,000 with paths in `truncated_fields`; capped lists shrink by the reply rule | AC9 |
| E185 | C8.6, C1.3 | `semantic_alert` packet; `answer` packet | semantic texts: `field` `text`, `source_published_at` null; answer texts: `field` of the owner, date of the owner; the client shows each `field` by `sourceField` | AC9, AC15 |
| E186 | C6.1 | record of 2 of 3 items with one `material_error` true and `correction` null; record of 3 of 3 with a purged body; semantic alert with `usable` true and retention lost | `translation_assisted` `failed`; `recording_status` `pending`, `review_items` null, `records[].purged` true; `records[].purged` true and `review_items` null | AC10 |
| E187 | C1.1, C5.1 | plan form with no plan in KO; save untouched; another new form in KO, switch to EN before any edit; edit a gap, then switch locale | stored gaps are the KO sentences byte-equal; the untouched default changes to EN; the edited gap stays | AC14, AC16 |
| E188 | C5.1, C5.6 | each leaf kind of AC15 | code leaves through their map; ID and data leaves as text; no raw code | AC15 |
| E189 | C4.2, C4.8 | `navigation.json` `learning` help; page `/learningx` | help key and text unchanged; the 404 page marks `learning` current (installed prefix rule) | AC2 |
| E190 | C6.11, C3.4 | `/learning/packets`, `/learning/packets/`, `/learning/x`; `/campaigns/%22%3E%3Cscript%3E/planning`; a 7,000-character segment; `/campaigns/%61…/planning` (an encoded UUID) | 404 page each; 200 shell with the escaped raw segment, no read; same; 200 shell, the raw segment (not decoded), no read | AC1 |
| E191 | C6.12, C2.11 | `/learning` index with 25 campaigns; a damaged campaign row; focus | `learning-campaigns:` key, 20 rows and "more" for 5; the damaged field shows its catalog text; one request per open key | AC14, AC19 |
| E192 | C6.13 | `learningEvent` of: 403 `csrf_required`, 413, 415, 400 reason null, 404 `shortlist_not_found`, 503 `configuration_required` `human_action_required`, 503 `unavailable`, 409 `learning_state_unreadable`, network error | `refused` × 6 (403, 413, 415, 400, 404, 503 configuration), `uncertain`, `conflict`, `uncertain` | AC16 |
| E193 | C6.13 | plan draft with `brief_id` b1 and shortlist s1; LR1 applies with brief b2 and without s1; export form of s2 while s2 leaves LR1, with and without F2 | draft keeps b1 and s1, shows `learning.plan.briefChanged` and `learning.form.shortlistGone`; submit gives 409 `brief_version_conflict`; export form leaves without F2 and stays with F2 until its answer (R11) | AC16 |
| E194 | C2.11, C6.12 | LR2 pages 1 (25..16) and 2 (15..6) loaded; LC1 receipt v26; then "more" | page 2 is dropped; the new first page is 26..17; "more" loads 16..7 then 6..1; no version lost (R4) | AC16 |
| E195 | C6.13 | export form: receipt `exported`; `edit`; `discard` with no F8 | F2 ends, F8 ends (e20), one LR1 and one LR4 read; `edit` not offered; `discard` not offered | AC16, AC18 |
| E196 | C6.13 | plan draft and F3; open a packet link; return; press Back; reload the page | draft and F3 kept after the packet view and after Back; both gone after the page load | AC16 |
| E197 | C6.11 | the three drop decisions P63, P64, P65 | each parity test asserts the decision of its row | AC20 |
| E198 | C4.4, C4.8 | `docs/roadmap.md:23`, `docs/user-guide.md:1076`, `docs/local-review.md:229` and `:296`, `docs/planning.md:41`, `docs/user-guide.md:1279` | 1076, 229, 296, 41 edited to name P1; 23 and 1279 kept with their reason; `tests/test_decisions_docs.py` passes | AC23 |
| E199 | C6.1 | adapter unit test for each safety code (`campaign_brief_not_found`, `measurement_plan_requires_gaps`, `invalid_measurement_plan.objective`, `invalid_decision_note`) raised by a stub owner | its HTTP status, code, retry kind and reason of `P1_REASONS` | AC15 |

C7.1–C7.4, C7.6 not applicable: no new tool launches external programs or runs under a wrapper.
C3.2, C3.8, C3.9 not applicable: no CLI flag, file path, other-language parser or recognition predicate is added.

### Gap coverage

| Gap | Rows |
|---|---|
| G1 | E154, E56 |
| G2 | E155, E55 |
| G3 | E53, E156 |
| G4 | E157, E50 |
| G5 | E158 |
| G6 | E40, E159 |
| G7 | E160 |
| G8 | E161 |
| G9 | E162, E163 |
| G10 | E164 |
| G11 | E165 |
| G12 | E166 |
| G13 | E167 |
| G14 | E168, E88 |
| G15 | E11, E169 |
| G16 | E170, E14 |
| G17 | E171 |
| G18 | E172 |
| G19 | E23, E173 |
| G20 | E174, E20 |
| G21 | E175 |
| G22 | E176 |
| G23 | E27, E30, E177 |
| G24 | E178 |
| G25 | E179 |
| G26 | E180 |
| G27 | E181 |
| G28 | E182, E151 |
| G29 | E183 |
| G30 | E184, E79 |
| G31 | E185 |
| G32 | E186, E71 |
| G33 | E187 |
| G34 | E188 |
| G35 | E189 |
| G36 | E190, E06 |
| G37 | E191 |
| G38 | E113 |
| G39 | E192 |
| G40 | E193 |
| G41 | E194 |
| G42 | E195 |
| G43 | E196 |
| G44 | E197, P63, P64, P65 |
| G45 | E198 |

### Parity map

The base render is `planning_views.planning_page` and the planning branches of `app.py` at `cb89eb7a`, recorded for: no shortlist; shortlists of an older brief only; one generated shortlist with no plan and no note; two plans and two notes (one note unavailable); a refused plan form (409); a refused note form with support unavailable (409); an unknown campaign; a malformed campaign segment.

| Item | Base fact | P1 place or decision |
|---|---|---|
| P01 | link "← Campaign and shortlist history" to `/?campaign=<id>` | campaign view header link, same href, `learning.back` |
| P02 | eyebrow "Measurement and learning" | header, `learning.eyebrow` |
| P03 | heading "Record intent, prerequisites and feedback." | header, `learning.title` |
| P04 | notice "Proposed measurement only" with "No outcome access is verified. Views and engagement do not produce revenue, conversion or lift." | `learning.notice.proposedOnly` and `learning.notice.proposedOnlyBody`, always shown |
| P05 | error message of a refused form above the forms | status region `[data-learning-status]` with the reason text of `LEARNING_MAPS.reason` |
| P06 | heading "Propose a measurement plan" | plan form heading |
| P07 | hidden `request_id`, `expected_version`, `brief_id` | LC1 `request_id`, `expected_head`, `payload.brief_id` (from LR1) |
| P08 | select "Relevant shortlist", options "Revision N · status" of the current brief shortlists, newest selected | plan form select from LR1 `shortlists` with `brief_id` = current, newest selected, label `learning.plan.shortlistOption` (version, status text of `shortlistStatus`) |
| P09–P18 | ten labelled text areas (the `PLAN_LABELS` texts, rows 2) | ten fields, `learning.plan.field.<name>` |
| P19 | `required` on `objective`, `outcome_definition` and `gaps` | `submit` not offered while one is blank (gaps: no non-blank line) |
| P20 | placeholder "Unknown / not yet agreed" on each of the ten areas | `learning.plan.unknownPlaceholder` on each optional field |
| P21 | defaults: the latest plan of the current brief, else the brief objective for `objective` and "" for the others | the form starts from the newest LR2 plan with the current `brief_id`, else LR1 `brief.objective` and empty fields |
| P22 | "Product references" comma input, default `", "`-joined latest plan or brief products | product field, same defaults, same join; split rule of E175 |
| P23 | "Known gaps · one per line", default latest gaps else the two base gap sentences | gap field, same defaults; `learning.plan.defaultGap.access`, `learning.plan.defaultGap.baseline` in the UI locale (S30-G33) |
| P24 | "These are human proposals. Missing sources, identifiers, unmatched orders and overlapping touches remain gaps." | `learning.plan.humanProposals` |
| P25 | button "Save proposed plan revision" | `learning.plan.submit` |
| P26 | empty state "Select a relevant shortlist first" and "A proposed plan pins the current brief and one of its saved shortlist revisions. An empty/deferred shortlist is valid." | `learning.plan.needShortlist` and `learning.plan.needShortlistBody`, when `save_plan` is not offered |
| P27 | note form shown only when the campaign has a shortlist | when `add_note` is offered |
| P28 | heading "Add a human decision note" | note form heading |
| P29 | note select of all shortlists, newest selected | note select from LR1 `shortlists`, newest selected (see P64) |
| P30 | text area "Feedback, assumptions or learning", required, rows 3 | note text field; `submit` not offered while blank |
| P31 | "Human input, not an independently verified outcome. The shortlist support governs copied note text." | `learning.note.humanInput` |
| P32 | button "Record decision note" | `learning.note.submit` |
| P33 | heading "Plan revision history" | plan history heading |
| P34 | article "Plan N · proposed", newest first | LR2 item heading with version and `learning.plan.proposed` |
| P35 | `recorded_by · recorded_at` | item attribution line (see P59) |
| P36 | "Outcome access: not verified · No measured results" | `learning.plan.noOutcomes` on each item |
| P37 | ten labelled facts, value or "Unknown" for null or `""` | ten facts; null and `""` show `learning.value.unknown`; the marker shows `learning.value.unreadable` |
| P38 | heading "Known gaps" and the gap list | `learning.plan.gaps` and the gap list |
| P39 | link "Pinned shortlist" `/?view=shortlist&campaign=<id>&shortlist=<id>` and "Brief: <id>" | same href, `learning.plan.pinnedShortlist`; `learning.plan.brief` with the brief ID |
| P40 | "No plan recorded yet." | `learning.plan.empty` |
| P41 | heading "Decision note history" | note history heading |
| P42 | article "Note N · human supplied" | LR3 item with version and `learning.note.humanSupplied` |
| P43 | `recorded_by · recorded_at` | item attribution line (see P59) |
| P44 | note text, or "Note text unavailable; source support requires review." | text when `available`; `learning.note.unavailable` or `learning.note.reviewRequired` by `support_state` |
| P45 | link "Pinned shortlist" | same href |
| P46 | "No decision notes recorded yet." | `learning.note.empty` |
| P47 | document title "Measurement and learning" | shell title, same text |
| P48 | legacy notice `shell.legacyNote` and `lang="en"` content wrapper | decision: dropped; the P1 view is translated (EN and KO catalogs) |
| P49 | hidden `csrf` form field | decision: the CSRF header of `api.mjs`; same protection |
| P50 | plan form POST `/campaigns/<id>/plans`, then 303 to the page | decision: LC1, a receipt, the R4 reads; no navigation |
| P51 | note form POST `/campaigns/<id>/notes`, then 303 to the page | decision: LC2, a receipt, the R4 reads; no navigation |
| P52 | a refused render keeps the submitted `request_id` | decision: R3 drops the request ID; the next `submit` makes a new one; only `resend` reuses an ID |
| P53 | the shortlist option label shows the raw status code | decision: the status text of `shortlistStatus` |
| P54 | plan text fields are sent stripped (`.strip()`); a blank field becomes null | the client trims each plan text field with `BLANK_CODE_POINTS` and sends null for a blank optional field; the note text is sent as typed, as the base did |
| P55 | `expected_version` read with `int()` | `expected_head` is the JSON integer F7 |
| P56 | a form key outside the plan or note keys gives 422 "The submitted form is invalid. Check the fields below or reopen the page." | an API body key outside the sets gives 400 `invalid_learning_payload`; the client sends only the sets |
| P57 | error text `measurement_plan_version_conflict` "Another plan revision was saved. Your edits remain below; reopen the current history before saving again." | `learning.reason.measurement_plan_version_conflict`; draft kept (R3) |
| P58 | error text `decision_note_version_conflict` "Another decision note was recorded. Your edits remain below; reopen current history before appending a new note." | `learning.reason.decision_note_version_conflict`; draft kept |
| P59 | attribution time shown as `recorded_at.isoformat()` | decision: `<time datetime="<ISO>">` with the localized date and time as text |
| P60 | error text `decision_note_support_unavailable` "The pinned shortlist support is unavailable or requires review. Source-dependent note text is withheld." | `learning.reason.decision_note_support_unavailable`; text removed (e3) |
| P61 | error text `planning_reference_mismatch` "Choose a shortlist from this campaign and, for plans, the current brief." | `learning.reason.planning_reference_mismatch`; for a note the text is removed (e3), as the base cleared it |
| P62 | error text `brief_version_conflict` "The brief changed while this page was open. Open the current campaign and prepare a comparison for the new brief." | `learning.reason.brief_version_conflict` |
| P63 | `GET /campaigns/<unknown or malformed>/planning`: 404 page "Action needs attention", "This record or reference was not found." | decision (S30-G44): 200 shell; `learning.notFound`; no read for a malformed segment |
| P64 | the note select lists every shortlist | decision (S30-G44): the 50 newest; with `shortlists_truncated` the form shows `learning.form.moreShortlists` with `shortlist_count` |
| P65 | a refused form shows the typed values (also the product text as typed) | decision (S30-G44): the draft keeps the typed text of each field |
| P66 | error text `measurement_plan_requires_gaps` "Record known missing measurement prerequisites; outcome access has not been verified." | `learning.reason.measurement_plan_requires_gaps` (safety code); the client does not offer `submit` with no gap |
| P67 | error text of `invalid_measurement_plan.<field>`: "Check the required field: <field>" | `learning.reason.invalid_measurement_plan` (safety code); the field rule is client-side (AC18) |
| P68 | error text of a `*_not_found` code: "This record or reference was not found." | `learning.reason.<code>` for each not-found reason |
| P69 | a refused note with a shortlist of another campaign, an unreadable shortlist or support that needs review: the text is cleared | e3: the note text leaves for `decision_note_support_unavailable`, `planning_reference_mismatch`, `shortlist_not_found` |
| P70 | a database failure: 503 page "Action needs attention" | 503 `unavailable`: reads show `learning.readFailed`; a command gives `uncertain` |
| P71 | legacy spellings of the campaign path segment (uppercase, braced, 32 hex, `urn:uuid:`) accepted | the shell canonicalizes them (E02) |
| P72 | legacy spellings of the form fields `shortlist_id` and `brief_id` accepted by `identifier()` | decision: the API needs canonical lowercase UUIDs (400 `invalid_learning_payload`, E176); the client sends only IDs from the reads |
| P73 | a POST to `/campaigns/<legacy spelling>/plans` | retired: 404, no row (E125) |
| P74 | the history shows ten plan facts and the gaps, not `product_ids` | P1 also shows `product_ids` (`learning.plan.field.product_ids`); an addition |

Recovery steps: a refused POST showed the form again with the typed values; a refused note with unavailable, foreign or unreadable support cleared the typed text; a version conflict told the user to reopen the history. P1: R3 keeps the draft (P05, P65), e3 removes the note text (P60, P61, P69), and the conflict text names the reload (P57, P58). The parity test asserts each step.

## Interfaces touched

- **`/api/v1`**: 8 new routes LR1–LR5 and LC1–LC3. No existing route changes its request, reply or error. No new API error code; `error.reason` uses `P1_REASONS`.
- **Pages**: `/learning`, `/learning/packets/{id}` (new shell addresses) and `/campaigns/{id}/planning` (shell in place of the page). `POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` are retired (404). `planning_views.py` is removed.
- **`src/smi_campaigns/planning/store.py`** (planning owner):
  - PO1: `save_plan` and `add_note` read the saved request after the campaign lock and the guard, and before `shortlist_support` (called with the caller connection) and the reference check.
  - PO2: `save_plan` reads the brief document as text through `marked_loads`; a document that is not readable or lacks a readable `catalog_id`, `brand_id` or `product_ids`, a `knowledge_catalog_not_found` from the catalog read, or each refusal of `Catalog.from_document` (the `invalid_catalog*` codes, `unsupported_catalog_version`, `duplicate_catalog_reference`, `catalog_brand_not_found`, `invalid_product_specificity`), raises `planning_state_unreadable`. Another `EvidenceError` passes unchanged.
  - New keyword `guard=None` on `save_plan` and `add_note`: a callable of the connection, called after the campaign lock.
  - New reads: `context(campaign_id, actor)` (LR1, one transaction), `plan_page(campaign_id, actor, *, before, limit)`, `note_page(campaign_id, actor, *, before, limit)` (tolerant fetch rule; `note_page` returns the governed owners and keeps the installed purge), `request_holder(request_id, *, connection)` (the request lock and the holder rows).
  - `read`, `contracts.py` and `schema.sql` do not change.
- **`src/smi_campaigns/reads.py`** (campaign owner): new `learning_context(store, campaign_id, actor, *, connection, limit=50)` and `shortlist_owners(store, connection, shortlist_id, actor)` (the validity metadata of every support row of one shortlist, with the ports of `_support_owners`; the synthetic entry for no support row). No other read changes.
- **`src/smi_review/quality/store.py`** (quality owner):
  - QO1: `export_with_disposition(kind, result_id, actor, *, request_id, include_synthetic=False, guard=None, lock=None)` with the LC3 check order; `lock(connection)` runs first in the transaction (S30-GF2); it returns `{disposition, packet_id}` (`exported`, `duplicate` or `support_unavailable`). `export` keeps its order and its result.
  - QO2: `preview(packet_id, actor)`: the `read` projection plus the validity metadata, in one transaction, in the lock order of `read`.
  - QO3: `packet_page(actor, *, campaign_id, before, limit)` (no synthetic packet) and `packet_counts(kind, result_ids)`.
  - QO4: the tolerant fetch rule for every packet and record fetch in `export`, `export_with_disposition`, `record`, `read`, `_read` and the new methods; `record` raises `operational_review_state_unreadable` when `manifest.membership` is not readable.
  - New read `request_holder(request_id, *, connection)`.
  - `records.py`, `sources.py` and `schema.sql` do not change.
- **`src/smi_review`**: new `learning_reads.py`; `app.py` (the route tuple entry `LearningReads(...).routes()`, three shell branches, removal of the planning branches and of the `planning_views` import); `views.py` (`learning_shell`; the nav title copy stays); `http.py` (`BUNDLED_ASSETS`: three modules).
- **`src/smi_review/static/client`**: new `learning.mjs`, `learning-form.mjs`, `learning-display.mjs`; `entry.mjs` (one import and one branch `document.querySelector('[data-learning]') ? mountLearning` before `mountDecisions`; the line `mountWorkspace({...options, urlSelection: mountScreen !== mountGraph})` stays byte-equal); `catalogs.mjs` (the `learning.*` block in each locale; no other key changes); `navigation.json` (the `learning` `href` and `prefixes`). `shell.mjs`, `workspace.mjs`, `decision-briefs.mjs`, `api.mjs`, `registry.mjs`, `freshness.mjs` and `review.css` do not change. No new inspector kind.
- **Tables**: none (installed tables stay 98). **CLI**: none; `tools/operational_quality.py` unchanged (its `record` can now raise `operational_review_state_unreadable`). **Configuration**: none.
- **`tools/registry_literal_exceptions.toml`** (protected): one entry only if `learning-form.mjs` holds the literal `conflict` as a reducer event name (as S26). A second entry (S30-Q10): file `src/smi_review/static/client/learning-display.mjs`, literal `unavailable`, reason "S30 LR5 packet denominator key of the quality owner, not an API error code." The client scan counts the object key `unavailable` of the LR5 `denominators` record; the display schema keeps the owner wire keys.
- **Docs**: AC23 list, new ADR 0027.
- **Instruction files** (protected): `AGENTS.md` in `src/smi_review/`, `src/smi_review/static/client/`, `src/smi_review/api/` (the production command route list gets LC1–LC3), `src/smi_review/quality/`, `src/smi_campaigns/` (`learning_context`, `shortlist_owners`) and `src/smi_campaigns/planning/` (PO1, PO2, the guard, the new reads). Each `CLAUDE.md` link stays.
- **New test files** (no approval needed): `tests/test_s30_*.py` (also the route registration test of the LR/LC routes, the `learning` destination test of AC2 and the owner regression tests below), `tests/s30_support.py`, `tests/client/learning*.test.mjs`, `tests/client/learning-form-check.mjs`, `tests/client/learning-values.mjs`, `tests/client/learning-render.mjs`, `tests/client/learning-screen-check.mjs`, `tests/fixtures/s30/`.

## Out of scope

- A browser form or tool that records, edits or deletes a review, a translation, a label, a correction or a usefulness judgment (S30-Q1).
- Ingestion of actual outcomes, conversion, revenue, attribution results or lift (S44). Automated human review. A language detection of source text (S30-Q2).
- A citation picker for `support_ids` in the note form (the API accepts the field; the form sends `[]`) (S30-Q5).
- A new review kind (quantitative alert), a change of `records.validate`, `assessment`, the packet bounds or `tools/pilot_evaluation.py`.
- A change of `shortlist_support`, `read_shortlist` or other campaign-owner reads for damaged shortlist rows (a command then gives 503 `unavailable`, no row).
- An agent tool for P1. The monitoring screens and files of S20–S22.
- The human browser checklist run (S25 or S35).

## Risk flags

- **Migration/DDL**: no. The plan and review schemas stay (S30 §Data). No stored packet is rewritten.
- **Auth, secrets, credentials, live provider**: authority only. LC1–LC3 write as the server human actor; LC3 adds a browser path to the installed packet export (S30-Q4). No credential, model or provider call.
- **Public `/api/v1` change**: yes. 8 new routes.
- **`tools/check.py`, CI, agent configuration, protected file**: `tools/check.py`, `tools/h1/` and CI no. Protected: the six `AGENTS.md` files above, `tools/registry_literal_exceptions.toml` (the conditional `conflict` entry and the S30-Q10 entry). `navigation.json` is not protected. The existing tests below (S30-Q6).
- **Owner behaviour for other callers** (each with an owner regression test in `tests/test_s30_owners.py`):
  - PO1 changes only the refusal of a changed-body replay (E162, E163) and the refusal of an unknown campaign with a bad shortlist (`campaign_not_found` first). Every other call of the tests of the table below keeps its result.
  - PO2 turns a damaged brief or catalog, and a missing catalog, from an exception into `planning_state_unreadable`; a readable brief keeps every result.
  - The guard keyword is optional; without it `save_plan` and `add_note` keep their results.
  - QO1 adds a method; `export` keeps its order and results (E143). QO4 turns a damaged stored value from an exception into a marker for the CLI `read` (E90) and into `operational_review_state_unreadable` for the CLI `record` (E168). `read` keeps its transaction and lock order.
- **Lock order** (G25): LC1 and LC2 take the campaign lock, then the request lock, then the source locks of `shortlist_support`. LC3 takes the request lock, then the source locks of `_view`, then the workspace advisory lock (S30-GF2). The reads of the knowledge owner (`KnowledgeStore.read_interpretations`, `KnowledgeQueries.read`) lock `knowledge_assertions` rows with a shared lock (`FOR SHARE`): two reads do not wait for each other for these rows, and a purge or another writer waits for a read (S30-D3). A read of a source that lost retention purges its active copies: it locks them for update before it shares them, and another read waits for that first purge. A copy that is already `withdrawn` gets no update lock (S30-F2). Each lock statement takes its rows in ID order. LC2, LR3 and each packet operation (LR5, LC3, `export`, `read`, `record`) ask `KnowledgeQueries.read` for the ordered lock: over several publications it first locks all source rows, then purges the copies of each source that lost retention, and then locks all interpretation rows of the result, each sorted by ID (S30-D2, S30-F2). Without this request, the read locks the interpretation rows of one publication after the other. A search and a purge lock the rows for update, in ID order. LC2 inserts its `decision_note_support` rows sorted by `interpretation_id`, because the key check of each row locks its `knowledge_assertions` row (E179). No P1 read takes the campaign lock or the request lock. In each read and in `record`, the source locks of the owner readers come before the packet or note row lock (the installed rule of `_read`).
- **Shared files with S20, S21 and S22** (first writer; S30-Q8): `src/smi_review/app.py`, `views.py`, `http.py`, `static/client/entry.mjs`, `static/client/catalogs.mjs`, `static/client/navigation.json`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/user-guide.md`, `docs/client-review-checklist.md`, `docs/evaluation.md`, `implementation-roadmap/traceability.md`, and the tests `test_decisions_commands.py` (route union), `test_graph_screen.py` (`STATIC_FILES`). Each S30 edit is additive; the ticket that merges second adds both changes and re-runs the touched tests. S30 touches no file under `src/smi_monitoring/`, no `monitoring*.mjs` and no `investigation*.mjs`.
- **ADR number**: S30 takes 0027 (S30-Q8).
- **Expected product diff size**: about 2,000 added and 140 removed lines in `src/`; about 3,500 lines of tests and fixtures; about 300 lines of docs. These numbers are estimates.

### Existing tests that S30 changes

| Test | Exact change | Fact kept |
|---|---|---|
| `tests/test_monitoring_planning.py::test_independent_investigation_and_campaign_planning_http_paths` (:318-330) | save the plan through LC1 and the note through LC2 in place of the two form POSTs; read LR2 and LR3: `status` `proposed`, `outcome_access` `not_verified`, `outcomes` null, note `text` `HUMAN_HTTP_NOTE`; the client render of the campaign view holds `learning.plan.noOutcomes` text | plans stay proposed with no outcomes; the HTTP note is shown |
| `tests/test_monitoring_planning.py::test_note_error_page_does_not_echo_withdrawn_source_text` (:333-349) | LC2 first note, then revoke, then LC2 with a new request ID: 409 `decision_note_support_unavailable`; the error body and the client status hold no `HTTP_SOURCE_COPY_SENTINEL`; LR3 keeps `recorded_by` `marketer-reviewer` | the withdrawn text is not echoed; attribution stays |
| `tests/test_decisions_retirement.py` (:106-114, the `planning` page lines) | read LR1 and LR2/LR3 in place of the planning HTML; the client render of the campaign view holds the link `/?campaign=<id>` and the pinned shortlist link with `shortlist=<id>`; the shell page holds no `/regenerate"`, no `href="/shortlists/` | the back link and pinned shortlist links stay; no retired link |
| `tests/test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route` (:426-427, new constant after :416) | add `S30_ROUTES` (LR1–LR5, LC1–LC3) to the union and the count | same |
| `tests/test_graph_screen.py`, `STATIC_FILES` (:468-476) | add `learning.mjs`, `learning-form.mjs`, `learning-display.mjs` | same |
| `tests/test_task_reads_http.py::test_r4_c1_every_governed_read_passes_the_owner_request_time` (:485, :489; S30-Q9) | the count of `compose_governed` calls becomes 9 (S21 made it 8 with `smi_review/history_reads.py`), and `smi_review/learning_reads.py` joins the path set; LR3 and LR5 compose `compose_governed` (AC5, AC9) | each `compose_governed` call passes `request_time` (the assertion stays) |

These 6 entries are the S30-Q6 set (the 6th by S30-Q9). No assertion becomes weaker.

### Existing tests that S30 reaches, with no edit

| Test | Reach of S30 and the fact that stays |
|---|---|
| `tests/test_monitoring_planning.py::test_planning_concurrency_conflicts_invalid_refs_and_human_only_writes` (:201-221) | PO1 reaches each call; no edit. The concurrent `plan-1` pair: one `proposed`, one `duplicate`. `plan-2` at head 0: `measurement_plan_version_conflict` (no saved request, head check). `plan-1` with "Different": `planning_request_conflict` (saved request, before and after PO1). `WORKER` note: `human_action_required` (actor check first). `fake-support`: `invalid_decision_note_support` (no saved request; reference, head, support pass; citation fails). `cross-campaign` on the other campaign: `planning_reference_mismatch` (no saved request, so the reference check still decides). `note_version` 0 |
| `tests/client/graph.test.mjs:1137` | asserts the text `mountWorkspace({...options, urlSelection: mountScreen !== mountGraph})` of `entry.mjs`; no edit. S30 adds its branch to the `mountScreen` chain and keeps that line byte-equal; the learning shell gets `urlSelection` true |
| `tests/client/conversations.test.mjs:1116`, `tests/client/research.test.mjs:697` | read `entry.mjs` for `[data-conversations]` and `[data-research]`; the new branch is beside them |
| `tests/client/decisions.test.mjs:570` (ac13) | each module that `entry.mjs` imports is in `BUNDLED_ASSETS`; it proves the three new modules are served |
| `tests/test_decisions_parity.py:159`, `tests/client/workspace.test.mjs:113`, `tests/client/decisions-retirement.test.mjs:55-62` | the link `/campaigns/{cid}/planning` (`data-page`) and its catalog texts stay |
| `tests/test_decisions_docs.py:50`, `:248`, `:285` | the new docs text matches no `RETIRED_PATH` or `RETIRED_LABELS` pattern; `/campaigns/{id}/planning` stays a kept path; the number check (:285) reads only `## Campaign decisions` of `docs/local-review.md` (lines 37–185), and the S30 edits (lines 229, 296 and the new P1 section) are outside it |
| `tests/test_decisions_reply_budget.py` | it reads only `DecisionWorkspace` routes; S30 routes are not in its set. The S30 registration test (new) asserts `reply.Bounded`, `reply.Admitted` and the capped lists LR1 `shortlists`, LR5 `membership`, `records`, `review_items`, `sources` |
| `tests/test_s20_enablement.py:44` | `OperationalReviews(recent.db)` gains methods, no attribute; `owned` reads the same values |
| `tests/test_operational_reviews_isolation.py`, `tests/worker_databases.py:42`, `tests/test_h5_check_speed.py:485` | `read` and `record` keep their transaction and lock order (QO2 is a new method); the isolation module set does not change |
| `tests/test_shortlist_curation.py:244-246` | `save_plan` and `add_note` first requests: same results under PO1 |
| `tests/test_current_comparisons.py:171-180`, `:271-295` | owner results (PO1 changes no result of these calls) |
| `tests/test_operational_reviews.py` | `export`, `record`, `read` results for valid rows (QO1, QO4) |
| `tests/test_conversation_retirement.py:79-81`, `tests/test_discovery_retirement.py:96-97` | they read only the `assistant` and `discovery` destinations; the new `learning` `href` and `prefixes` have their own new test (AC2) |
| `tests/client/http-integration.mjs:41` | reads only the `campaigns` destination text |
| `tests/test_conversation_docs.py:41`, `tests/test_graph_pages.py:1268`, `:1836`, `tests/test_s20_docs.py:140` | installed table count stays 98 |
| `tests/test_h3_registries.py`, `tests/h3_registry_scan.py` | `learning_reads.py` is not in `CONSUMERS`, so the scan does not read it; the client scan reads the object key `unavailable` of `learning-display.mjs`, and the S30-Q10 entry exempts it; no registry code set changes; the marker `code` slot holds `learning_value_unreadable`, which is not a registered code |
| `tests/test_h3_docs_freshness.py:1217` | `tools/operational_quality.py` stays outside the protected set |
| `tests/client/i18n.test.mjs`, `tests/client/decisions-catalog.test.mjs` | the catalog checker passes with the `learning.*` keys |
| S20 and S26 parity tests over recorded fixtures | the fixtures keep the base navigation markup (`href="/"` for `learning`); the tests compare recorded facts, not the current navigation (to confirm by a run before the first commit) |

`git grep planning_views tests` finds nothing. A needed edit of an existing test that is not in these tables is a new owner question.

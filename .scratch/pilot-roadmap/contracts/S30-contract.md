# S30 contract

Lane: full — public /api/v1 change, retired pages, protected files.

Status: plan. Checked against `a23a75a6` (S26 installed and in review; S20 installed; S21 and S22 contracts read, not installed). Source spec: `implementation-roadmap/specs/30-plans-and-quality.md`, cited as "S30 §<section>" (§Scope is "Scope and non-goals", §Owners is "Owners, interfaces and data shapes", §Data is "Data migration and documentation", §UI is "UI reads, commands and agent integration", §Invariants is "Invariants and authorization", §Failure is "Failure and recovery"). The acceptance checks are S30-A01 to S30-A06. Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract". The quality contract is `docs/evaluation.md#operational-result-review-packets`, cited as "EV §Packets". Questions S30-Q1 to S30-Q7 are in `implementor/S30-plan-notes.md`. Until the product owner answers, each row uses the recommended option of its question.

## Objective

A marketer records proposed measurement and human learning, while reviewers receive exact bilingual output/evidence packets. Deliver P1 plan/note forms, exact brief/shortlist linkage, proposed outcome/source/matching/attribution assumptions and quality packet preview. No actual conversions, revenue, lift or automated human review (S30 §User outcome, §Scope).

## Definitions used by this contract

- **Planning owner**: `smi_campaigns.planning.CampaignPlanning`. **Quality owner**: `smi_review.quality.OperationalReviews`. **Campaign owner**: `smi_campaigns.CampaignStore` and `smi_campaigns.reads`.
- **P1 adapter**: new module `smi_review/learning_reads.py`, class `LearningReads`. It calls only the planning owner, the quality owner and the campaign owner reads named in this contract. It holds no SQL. It registers each route through `decisions.reply.read` or `decisions.reply.command` with one `ReplyShape` for each read (`SHAPES`). It alone turns the owner sentinel of an unreadable value into the unreadable marker.
- **Server actor**: `ReviewApp.actor`, the human actor that the server constructs (kind `human`). No body field selects an actor. Every P1 command passes `include_synthetic=False`.
- **Unreadable marker**: `{"state": "unreadable", "code": "learning_value_unreadable"}`. A stored value that its producer does not write reads as this marker.
- **Tolerant fetch rule** (the S26 rule): a P1 owner read selects each stored JSON column as text and decodes it with `smi_ingestion.stored_json.tolerant_loads`, and selects each time column as `CASE WHEN isfinite(col) THEN col END` with the stored text beside it. A read never fetches a whole JSONB column through the driver decoder.
- **P1 reads** (GET, `/api/v1`, `Route.reasons` set):
  - LR1 `GET /learning/campaigns/{campaign_id}` (source-free): `campaign_id`, `brief` (the current brief: `brief_id`, `version`, `objective`, `product_ids`), `shortlists` (newest first: `shortlist_id`, `version`, `status`, `brief_id`, `actor_kind`, `method_version`; capped list of 50 with `shortlist_count` and `shortlists_truncated`), `plan_head`, `note_head`, `allowed_actions`.
  - LR2 `GET /learning/campaigns/{campaign_id}/plans` (source-free): a page of plan revisions, newest first by version. Query keys `cursor` (optional) and `limit` (optional, 1–20, default 10).
  - LR3 `GET /learning/campaigns/{campaign_id}/notes` (governed): a page of decision notes, newest first by version. Query keys `cursor` and `limit` (1–20, default 10).
  - LR4 `GET /learning/packets` (source-free): a page of review packets of the workspace, newest first by `(exported_at, packet_id)`. Query keys `campaign` (optional canonical UUID), `cursor` (optional) and `limit` (1–50, default 20).
  - LR5 `GET /learning/packets/{packet_id}` (governed): the packet preview of AC9.
  - A GET accepts only its listed query keys, each at most one time. Another key or a repeated key is 400 `invalid_request`, reason null. The check order of a GET is: query keys, path value, `campaign`, `limit`, `cursor`. Only the first failure is returned.
  - LR4 `campaign`: a canonical lowercase UUID, else 400 `invalid_request`, reason null. It only filters; a UUID of no campaign gives an empty page.
  - Each path ID is a canonical lowercase UUID. A bad path value and an unknown record give the same 404: LR1–LR3 `campaign_not_found`, LR5 `operational_review_not_found`.
- **Version cursor** (LR2, LR3): `reply.decimal_cursor`, the version of the last item of the previous page (1 to 2,147,483,647). A cursor that is not in this range is 400 `invalid_learning_cursor`.
- **Packet cursor** (LR4): the canonical lowercase `packet_id` of the last item of the previous page. A cursor that names no packet of this workspace that the `campaign` filter keeps is 400 `invalid_learning_cursor`.
- **P1 commands** (POST, CSRF and Origin required; one body key set for each command):
  - LC1 `POST /learning/campaigns/{campaign_id}/plans`: body keys exactly `request_id`, `expected_head` and `payload`. `payload` keys exactly `brief_id`, `shortlist_id` and `plan`. `plan` keys exactly the 12 `MeasurementPlan` fields.
  - LC2 `POST /learning/campaigns/{campaign_id}/notes`: body keys exactly `request_id`, `expected_head` and `payload`. `payload` keys exactly `shortlist_id`, `text` and `support_ids`.
  - LC3 `POST /learning/packets`: body keys exactly `request_id` and `payload`. `payload` keys exactly `result_kind` (`recommendation`, `answer` or `semantic_alert`) and `result_id` (canonical lowercase UUID).
  - `request_id` is a canonical lowercase UUID. `expected_head` is an integer from 0 to 2,147,483,647.
- **P1 field bounds** (S30-Q3, in the P1 parser only): `objective`, `outcome_definition` and each of the eight optional plan text fields: 1–2,000 code points after the owner `text()` rule, or null for an optional field. `product_ids`: 0–50 unique strings, each 1–200 code points. `gaps`: 1–20 unique strings, each 1–500 code points. Note `text`: 1–4,000 code points. `support_ids`: 0–100 unique canonical lowercase UUIDs. A value outside a bound is 400 `invalid_learning_payload`. The owner rules (`MeasurementPlan.document`, `DecisionNote.document`) run after the P1 bounds and keep their own codes.
- **Owner request ID**: `p1:plan:<request_id>`, `p1:note:<request_id>`, `p1:packet:<request_id>`. One request ID names one P1 command: an ID that another P1 command holds is 409 `learning_request_conflict`.
- **Shell addresses** (view in `data-learning-view`): `/learning` (`index`), `/campaigns/{campaign_id}/planning` (`campaign`, with `data-campaign-id`), `/learning/packets/{packet_id}` (`packet`, with `data-packet-id`).
- **P1 reasons** `P1_REASONS` (closed tuple in `learning_reads.py`, this order). Each reason has one status, error code and retry kind. `next_action` is `api_codes.NEXT_ACTION[retry_kind]`:

  | Reason | HTTP | `code` | `retry_kind` |
  |---|---|---|---|
  | `campaign_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 |
  | `campaign_brief_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 |
  | `shortlist_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 |
  | `operational_review_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 |
  | `knowledge_answer_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 |
  | `monitoring_semantic_alert_not_found` | 404 | `not_found` | as the shared `not_found(code)` of M1 |
  | `planning_request_conflict` | 409 | `conflict` | `new-human-request` |
  | `learning_request_conflict` | 409 | `conflict` | `new-human-request` |
  | `review_request_conflict` | 409 | `conflict` | `new-human-request` |
  | `measurement_plan_version_conflict` | 409 | `conflict` | `new-human-request` |
  | `decision_note_version_conflict` | 409 | `conflict` | `new-human-request` |
  | `brief_version_conflict` | 409 | `conflict` | `new-human-request` |
  | `planning_reference_mismatch` | 409 | `conflict` | `new-human-request` |
  | `decision_note_support_unavailable` | 409 | `conflict` | `new-human-request` |
  | `review_support_unavailable` | 409 | `conflict` | `new-human-request` |
  | `review_requires_current_kb_recommendation` | 409 | `conflict` | `new-human-request` |
  | `review_result_support_unavailable_or_empty` | 409 | `conflict` | `new-human-request` |
  | `learning_state_unreadable` | 409 | `conflict` | `operator-reconciliation` |
  | `operational_review_packet_limit` | 409 | `conflict` | `operator-reconciliation` |
  | `measurement_product_scope_invalid` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 |
  | `measurement_plan_requires_gaps` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 |
  | `invalid_measurement_plan` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 |
  | `invalid_decision_note` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 |
  | `invalid_decision_note_support` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 |
  | `invalid_learning_payload` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 |
  | `invalid_learning_cursor` | 400 | `invalid_request` | as the shared `invalid(code)` of M1 |
  | `synthetic_evidence_excluded` | 404 | `not_found` | as the shared `not_found(code)` of M1 |
  | `human_action_required` | 503 | `configuration_required` | `configuration-required` |

  An owner code `invalid_measurement_plan.<field>` gives the reason `invalid_measurement_plan`. Each retry kind is a value of `api.codes.RETRY_KINDS`; `codes.py` does not change. A version conflict carries no `expected_head` or `current_head` detail. Another owner failure (a `psycopg.Error`, a missing table, an unlisted owner code) is 503 `unavailable`, retry `unknown-external-response`, reason null.

## Acceptance criteria

1. **AC1 — Shell addresses.** (S30 §UI; S30-A06; C6.11)
   - Each shell address serves `views.learning_shell` with HTTP 200, the title "Measurement and learning", and `[data-learning]` with `data-learning-view` and `data-revalidation-interval-seconds`.
   - The shell reads the ID segment with `uuid.UUID(segment)`, as the legacy `identifier()` did. A segment that it reads gives the canonical lowercase UUID in the data attribute. A segment that it does not read gives the escaped segment; the client shows `learning.notFound` and sends no read.
   - An unknown campaign or packet, or one of another workspace, gets the shell; the read gives 404 and the client shows `learning.notFound`.
   - The shell holds no plan, note or packet value. The links `/campaigns/{id}/planning` of `workspace.mjs` and `decision-briefs.mjs` stay valid without change.
   - `/campaigns/{id}/planning/`, `/learning/`, `HEAD` on each shell address and each address with a query keep the status that they have at the base. The parity test records each base status.
2. **AC2 — Navigation.** (S30 §UI "independently reachable and linked from C1")
   - The `learning` destination of `navigation.json` has `href` `/learning` and `prefixes` `["/learning"]`. Its label key, fallback, group and help key do not change.
   - `/campaigns/{id}/planning` keeps the campaigns destination as the current page (prefix `/campaigns`).
   - No other destination changes.
3. **AC3 — LR1 campaign context.** (S30 §Owners; S30-A01)
   - LR1 returns the keys of the LR1 definition. `brief` comes from the tolerant source-free read `campaign_reads.read_campaign_overview` (the newest brief), `shortlists` from `campaign_reads.shortlist_page(limit=50)` with its count. A damaged brief value is the unreadable marker (AC11). `plan_head` and `note_head` come from the new planning owner read `heads` (0 when no revision exists).
   - `allowed_actions` holds `save_plan` only when a shortlist of the current brief exists; `add_note` only when any shortlist exists; `export_packet` only when a shortlist has status `generated`. The order is `save_plan`, `add_note`, `export_packet`.
   - LR1 is source-free, writes nothing and calls no validity port.
4. **AC4 — LR2 plan history.** (S30 §Owners; S30-A01, S30-A04)
   - Each item: `plan_id`, `version`, `brief_id`, `shortlist_id`, `status` (always `proposed`), `outcome_access` (always `not_verified`), `outcomes` (always null), `document` (the 12 plan fields), `recorded_by`, `recorded_at`. The page has `plans`, `plan_count`, `next_cursor`.
   - A plan that was saved for an older brief keeps its original `brief_id`, `shortlist_id` and document after a campaign revision. No read changes a stored plan.
   - The item holds no field named `revenue`, `conversion`, `lift`, `observed`, `attributed` or `outcome_value`.
5. **AC5 — LR3 governed notes.** (S30 §Failure; S30-A02)
   - Each item: `note_id`, `version`, `shortlist_id`, `basis` (`human_supplied`), `support_state` (`available`, `review_required` or `unavailable`), `text` (the note text only when `support_state` is `available`, else null), `support_ids`, `recorded_by`, `recorded_at`. The page has `notes`, `note_count`, `next_cursor`.
   - LR3 composes `compose_governed` with the validity metadata of every support row of the shortlist of each note on the page (one owner entry for each shortlist, key `shortlist:<shortlist_id>`). The installed retention purge of the planning owner stays on this read.
   - A note whose support lost display permission keeps `note_id`, `version`, `basis`, `recorded_by`, `recorded_at` and `support_ids`; only `text` becomes null.
6. **AC6 — LC1 save plan.** (S30 §Owners, §Invariants, §Failure; S30-A01)
   - LC1 calls `save_plan` with the server actor, the owner request ID `p1:plan:<request_id>` and `expected_version=expected_head`. The receipt is `{status, plan_id, version}` with `status` `proposed` or `duplicate`.
   - Order: router (envelope keys, CSRF, body length, parse), P1 body keys and bounds, the P1 request-ID check, then the owner. The owner order is: actor kind and workspace, campaign existence under the campaign lock, saved request, then reference, head, brief and product checks (owner change PO1).
   - A plan for a brief that is not the current brief is 409 `brief_version_conflict`. A shortlist of another campaign or brief is 409 `planning_reference_mismatch`. A stale head is 409 `measurement_plan_version_conflict`.
7. **AC7 — LC2 add note.** (S30 §Invariants, §Failure; S30-A02)
   - LC2 calls `add_note` with the server actor, `p1:note:<request_id>` and `expected_version=expected_head`. The receipt is `{status, note_id, version}` with `status` `recorded` or `duplicate`. The same owner order as AC6 applies (PO1).
   - A note whose shortlist support is not available is 409 `decision_note_support_unavailable`, and the error holds no part of the submitted text.
   - A note is always `basis` `human_supplied`. No P1 field marks a note as verified, observed or an outcome.
8. **AC8 — LC3 export packet.** (S30 §Owners, §Invariants; S30-A03, S30-A05)
   - LC3 calls the new owner method `export_with_disposition(kind, result_id, actor, request_id='p1:packet:<request_id>', include_synthetic=False)` (owner change QO1). The receipt is `{status, packet_id}` with `status` `exported` or `duplicate`. LC3 accepts the three owner kinds; the P1 screen offers it only for a `generated` shortlist of the campaign (S30-Q7).
   - When the result support is not available and no packet exists, the owner commits its retention cleanup, no packet row is written, and LC3 answers 409 `review_support_unavailable`.
   - An export writes no review record. After LC3, LR5 shows `records` `[]`, `recording_status` `pending` and every quality dimension at its owner start value.
   - There is no P1 command that records, edits or deletes a review (S30-Q1).
9. **AC9 — LR5 packet preview envelope.** (S30 §Owners "presentation envelope"; S30-A03, S30-A05)
   - LR5 data keys: `packet_id`, `rubric`, `result_kind`, `result_id`, `exported_by`, `exported_at`, `available`, `recording_status`, `membership` (capped list of 200 with `membership_count` and `membership_truncated`), `denominators` (`selected`, `submitted`, `countable`, `unavailable`), `quality` (`technical`, `translation_assisted`, `japanese_original`, `marketer_usefulness`), `label_counts` (the four labels), `records` (each: `record_id`, `version`, `reviewer`, `reviewed_at`, `method_version`, `reviewed_item_count`, `translators`, `recorded_at`, `purged`), `review_items` (null, or one item for each reviewed ID: `item_id`, `label`, `translation`, `translator`, `ambiguity`, `material_error`, `error`, `correction`), `sources` (capped list of 100 observations; each `observation_id`, `available`, `texts`; each text `support_id`, `field`, `original_text`, `original_language`, `source_published_at`), `submission` (the fixed value `operator_tool`).
   - Each value comes from the quality owner `preview` (owner change QO2), which returns the `read` projection of the same transaction and the validity metadata. LR5 composes `compose_governed` with that metadata: owner keys `support` and `knowledge` for `answer` and `recommendation`, `recent_x` for `semantic_alert`.
   - `original_text` is the owner text with no normalization, translation or case change; a text above 2,000 code points is cut and its path is in `truncated_fields`. `original_language` is `not_recorded` for each text (S30-Q2).
   - Negatives and ambiguities: `label_counts.unsupported`, `label_counts.ambiguous` and `label_counts.not_assessable` show as their own counts; no P1 value adds them to `supported`.
   - The pending verdict: with no record, `quality` is `{technical: pending, translation_assisted: pending, japanese_original: not_validated, marketer_usefulness: pending}`. No P1 value is `passed`. `japanese_original` is `not_validated` in every state.
10. **AC10 — Withdrawal and safe attribution.** (S30 §Failure; S30-A02)
    - A note or packet whose support loses display or retention permission keeps its safe attribution: `recorded_by`, `recorded_at`, `exported_by`, `exported_at`, `records[].reviewer`, `records[].version`, `records[].purged`.
    - A retention loss purges note text and review bodies as the owners do now; LR3 and LR5 show `text` null, `review_items` null and `records[].purged` true.
    - An incomplete review (submitted below `selected`) keeps `translation_assisted` `pending`. A missing or ambiguous review never gives `recorded` for an item that it does not cover.
11. **AC11 — Damaged stored values.** (C3.7; ticket rule 3)
    - Each P1 read follows the tolerant fetch rule. A damaged plan document field, note time, packet manifest, record attribution or record body gives the unreadable marker at that leaf and HTTP 200. No P1 read answers 503 for a damaged value.
    - A command over a damaged value that it must read (a damaged packet manifest on an LC3 replay, a damaged plan head row) answers 409 `learning_state_unreadable` and writes nothing, unless the replay rule of AC12 gives `duplicate` first.
12. **AC12 — Request replay and idempotency.** (C6.9, C6.10; ticket rule 5)
    - For each command the order is authority, existence, saved request, then current state. An exact replay gives the first receipt with `status` `duplicate`, also after the head moved, the support was withdrawn or the brief was revised.
    - The same request ID with any changed body field (also `expected_head`) gives 409 `planning_request_conflict` (LC1, LC2) or `review_request_conflict` (LC3).
    - Two concurrent first requests with the same head write exactly one revision; the other gets 409 `measurement_plan_version_conflict` or `decision_note_version_conflict`. The check and the write are under the campaign row lock (`SELECT ... FOR UPDATE`, the installed lock). Two concurrent exports with the same request ID write one packet (the installed workspace advisory lock).
    - A refused command keeps no claim: the same request ID with a corrected body after a 400 runs as a new request.
13. **AC13 — Authority.** (S30 §Invariants; ticket rule 5)
    - Every P1 command uses the server actor. No body key at any level is `actor`, `actor_id`, `recorded_by`, `reviewer`, `basis`, `status`, `outcomes`, `outcome_access`, `include_synthetic`, `quality`, `verified` or `observed`; each such key is 400 `invalid_learning_payload`.
    - A server actor of kind `automation` (a test composition) gets 503 `configuration_required`, reason `human_action_required`, from the owner for LC1 and LC2, and writes nothing. LC3 refuses it in the P1 adapter with the same reason before the owner call (S30-Q4).
    - No browser form writes a review record, a quality status, a translation, a reviewer identity or an outcome value.
14. **AC14 — P1 screen.** (S30 §UI; S30-A04)
    - The `campaign` view shows: the campaign context, the plan form (when `save_plan` is offered), the note form (when `add_note` is offered), the plan history (LR2 pages), the note history (LR3 pages), the packets of the campaign (LR4 with `campaign`) with one export control for each `generated` shortlist.
    - The `index` view shows the LR4 packets of the workspace and the campaign list of the existing `GET /api/v1/campaigns` read with a link to each `/campaigns/{id}/planning`.
    - The `packet` view shows the AC9 envelope with the fixed text `learning.packet.submission` that names `tools/operational_quality.py record`.
    - The screen states "proposed" on each plan and has the fixed notice `learning.notice.proposedOnly`. It shows no observed performance number, no revenue, conversion or lift value, and no action that contacts a creator, publishes, buys media or changes an external campaign.
    - Each note shows the text `learning.note.humanSupplied`.
15. **AC15 — Display schema and catalog texts.** (C5.6; ticket rule 3; S30-A06)
    - New module `learning-display.mjs` holds `LEARNING_DISPLAY` (roots `campaign`, `plan`, `note`, `packetSummary`, `packet`, `receipt`, `error`) and the total function `learningDisplay`/`learningDisplayAt`, built on the shared `createDisplay` engine.
    - Each visible leaf of LR1–LR5 and of the receipts has one schema leaf with one kind. Null, the unreadable marker, a wrong type and an unknown code each have a catalog text. No branch shows a raw code or JSON.
    - Code maps: `LEARNING_MAPS.reason` equals `P1_REASONS`; `supportState` equals the three planning states; `label` equals `smi_review.quality.records.LABELS`; `quality` holds every value that `assessment` writes (`pending`, `recorded`, `failed`, `not_validated`); `recordingStatus` equals `recorded`, `pending`, `support_unavailable`; `resultKind` equals the three kinds; `translatorKind` equals `human`, `automation`; `shortlistStatus` holds each shortlist status that the campaign owner writes; `originalLanguage` holds `not_recorded`.
    - Each map has EN and KO texts under `learning.*`. `node tools/check_client.mjs` passes. The `learning.*` keys are one block in each locale; no other key changes.
16. **AC16 — Form state model.** (C6.13; ticket rule 1)
    - New module `learning-form.mjs` holds the pure reducer `reduceLearning(state, event)` that returns `{state, effects}`, the control rule `offers(state)` and `learningEvent(answer)` (each LC1–LC3 answer to its reducer event). The screen enables a control only when `offers` gives it; an event that is not offered changes nothing.
    - Forms: `plan`, `note`, and one `export:<shortlist_id>` for each offered shortlist. Each form has its own facts. The facts, with their start and every end event:
      - F1 `draft` (the edited fields of a form): start `edit`; end `receipt` (`proposed`, `recorded`, `exported`, `duplicate`) of that form when no edit came after the send, `discard`, and for the note form only the 409 `decision_note_support_unavailable` (the text leaves the state).
      - F2 `in_flight` (one command of the form is sent): start `submit` or `resend`; end its answer (`receipt`, `refused`, `conflict`, `uncertain`).
      - F3 `uncertain` (the result is not known; the request ID and body stay): start a lost response, a 503 or a network error; end `resend` that gets an answer other than uncertain, `checkSaved` that finds the saved revision, `discard`.
      - F4 `conflict` (a 409 with its reason; the draft stays except as F1 says): start a 409; end `edit`, `reload` (a new LR1 read applied), `discard`.
      - F5 `edited_since_send`: start `edit` while F2 or F3 holds; end the first `receipt` after which the draft is kept and the next `submit`.
      - F6 `receipt_floor` (the head of the last receipt and its read sequence): start `receipt`; end the first applied LR1 read with a sequence at or above it.
      - F7 `base_head` (the head that `expected_head` sends): start the first applied LR1 read; it moves to a newer applied LR1 head only while F1 does not hold. A newer head never changes `expected_head` of an open draft, so a stale draft gets the version conflict.
    - Rules R1–R10:
      - R1: at most one command of a form is in flight; `submit` while F2 holds does nothing.
      - R2: a `submit` makes a new request ID only when F3 does not hold; `resend` sends the same request ID and the same body.
      - R3: a 409 keeps every draft field (except the note text in F1) and drops the request ID; the next `submit` makes a new one.
      - R4: a receipt starts exactly one LR1 read and one read of the list of its form (LR2, LR3 or LR4 with `campaign`), each with the receipt sequence.
      - R5: an applied LR1 read with a head below the F6 floor does not change `base_head`; a read that started before a receipt and arrives after it changes nothing but its own end.
      - R6: an answer of form A changes no fact of form B.
      - R7: while F5 holds, a receipt keeps the draft.
      - R8: a locale change keeps every draft, request ID, fact and focus place.
      - R9: an LR3 or LR5 withhold removes every governed value and keeps every draft and fact.
      - R10: two tabs: two tabs that send at one head with equal or different texts get one receipt and one version conflict; the tab with the conflict keeps its text.
17. **AC17 — Model checker.** (C6.13; ticket rule 1)
    - New `tests/client/learning-form-check.mjs` exports `checkLearning(module, {depth, limit})`. Its world has two tabs, the three form kinds, every LC answer (each receipt status, each 409 reason group, 400, uncertain, lost), LR1 reads with older and newer heads, and LR3/LR5 governed, withheld and error envelopes.
    - It checks each rule R1–R10 with a positive oracle written from the rule text, and the `offers` table of AC18 in each reached state. No rule has an exemption without a rule ID of this contract.
    - `tests/client/learning-form.test.mjs` runs the default profile (depth 8) and one mutation for each rule and each fact end that the checker must catch. `--deep` runs depth 12.
18. **AC18 — Offers and focus.** (C6.13)
    - `offers` table: with no command: `edit`, `submit` (only with a valid draft), `discard` (only with F1); with F2: `edit` only; with F3: `edit`, `resend`, `checkSaved`, `discard`; with F4: `edit`, `submit`, `reload`, `discard`.
    - Focus: after a rebuild the focus goes to the control with the same `data-learning-control`, else to `[data-learning-status]`. One row for each focus place: the plan fields, the note text, each export control, resend, check saved, discard, reload, a history "more" control.
19. **AC19 — Freshness.** (S30 §UI "shared S04 freshness utility"; S30-A06; C6.12)
    - Every read goes through the shared freshness controller with one key for each open read: `learning-campaign:<id>`, `learning-plans:<id>:<cursor>`, `learning-notes:<id>:<cursor>`, `learning-packets:<json [campaign, cursor]>`, `learning-packet:<id>`. The only reads outside a key are the R4 receipt reads.
    - An open note history or packet view, after a support withdrawal, shows the removal (note text, original text and review items gone; safe attribution kept) after the next successful revalidation on focus or on the timer, with no page load and one read for each key.
    - An older response never replaces a newer one. A withhold of the packet view never clears the note history.
20. **AC20 — Retirement and parity.** (S30 §UI; S30-A06; C6.11; ticket rule 2)
    - Before the removal, one parity test for each item P01–P46 of the parity map runs against the recorded base render and the P1 screen.
    - After the parity tests pass: `POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` answer 404 and write no row; `planning_views.py` and the planning branches of `app.py` (the POST branch, the error-page branch, `_planning_page`) are removed.
    - The recorded base renders are in `tests/fixtures/s30/` with `make_legacy.py` and `MANIFEST.sha256`.
21. **AC21 — KR/JP evaluation cases.** (S30-A03, S30-A05)
    - Fixtures hold one Korean and one Japanese current-KB recommendation result, each with at least one packaging/product ambiguity text (KR `쿠션 리필만 샀어요` (refill only), JP `ケースだけ買い替えた` (case only)) and one negative text with no product mention.
    - Packets of both show each original text byte-equal to the stored text, `denominators.selected` equal to the membership count, and `quality.japanese_original` `not_validated`.
    - After a record through `tools/operational_quality.py` with the test actor, labels `ambiguous` and `unsupported` show as their counts, and `translation_assisted` is `recorded` only when every selected item is reviewed. Build completion marks no human semantic quality as passed.
22. **AC22 — Fixtures and stubs.** (C8; ticket rule 4)
    - `tests/client/learning-values.mjs` is one recording of real LR1–LR5 and LC1–LC3 bodies from PostgreSQL rows, written by `tests/test_s30_client_values.py`. Each client stub copies its keys, list shapes and value types. The checker, the parity world and the screen tests use this one recording.
23. **AC23 — Documents.** (S30 §Data; C4)
    - `docs/planning.md`, `docs/evaluation.md`, `docs/local-review.md`, `docs/user-guide.md`, `docs/architecture.md`, `docs/client-review-checklist.md` (new section "S30 measurement and learning (P1)", state "not run", each step with its Node proof), new ADR `docs/adr/0027-p1-packet-preview-without-browser-review-records.md`, and the S30 note in `implementation-roadmap/traceability.md` state the installed behaviour.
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
| E06 | C6.11 | `/campaigns/<id>/planning/`, `/learning/`, HEAD on each address, `?x=1` | the base status of each, recorded by the parity test | AC1 |
| E07 | C6.11 | shell HTML | holds no plan field value, note text, packet ID list or original text | AC1 |
| E08 | C6.11 | client link `/campaigns/<id>/planning` from `workspace.mjs` and `decision-briefs.mjs` | unchanged; opens the P1 campaign view | AC1 |
| E09 | C6.11 | `navigation.json` `learning` | `href` `/learning`, `prefixes` `["/learning"]`; label key, fallback, group, help key unchanged; other 12 destinations byte-equal | AC2 |
| E10 | C6.11 | page `/campaigns/<id>/planning` | `aria-current` on `campaigns`, not on `learning`; on `/learning` it is on `learning` | AC2 |
| E11 | C2.8 | LR1 for a campaign with 51 shortlists | 50 newest, `shortlist_count` 51, `shortlists_truncated` true | AC3 |
| E12 | C6.6 | LR1 for a campaign with no shortlist | `shortlists` `[]`, count 0, `allowed_actions` `[]`, heads 0 | AC3 |
| E13 | C6.6 | shortlists only for an older brief | `allowed_actions` `["add_note"]` | AC3 |
| E14 | C6.6 | a `generated` shortlist of the current brief | `allowed_actions` `["save_plan","add_note","export_packet"]` | AC3 |
| E15 | C6.2 | LR1, LR2, LR4 each with a statement log on | 0 INSERT/UPDATE/DELETE, no validity port call | AC3, AC4 |
| E16 | C2.11 | LR2 with 25 plans, `limit=10`, follow each `next_cursor` | pages 25..16, 15..6, 5..1; last `next_cursor` null; `plan_count` 25 each page | AC4 |
| E17 | C2.4 | LR2 `limit` `0`, `21`, `05`, `+5`, `1.0`, `٣`, `５`, `%00` | 400 `invalid_request`, reason null | AC4 |
| E18 | C2.11 | LR2 `cursor` `0`, `2147483648`, `-1`, `abc` | 400 `invalid_learning_cursor` | AC4 |
| E19 | C2.10 | LR2, 10 plans with every text field 2,000 × U+0001 and 20 gaps of 500 × U+0001 | 200; the page stops before the item that does not fit; at least 1 item; `next_cursor` names its last item | AC4 |
| E20 | C2.10 | one stored plan (Python caller) with a 600,000-code-point objective | 200; that value is the unreadable marker of the reply rule; other fields shown | AC4 |
| E21 | C6.5 | plan v1 saved for brief b1, then brief revised to b2 | LR2 v1 keeps `brief_id` b1, its shortlist and document byte-equal | AC4 |
| E22 | C6.1 | LR2 item keys | exactly the AC4 keys; `status` `proposed`, `outcome_access` `not_verified`, `outcomes` null | AC4 |
| E23 | C3.7 | stored plan `document` replaced by `{"objective": 1e400}`, nesting depth 10,000, a 5000-digit integer, `[]`, `"x"` | 200; damaged leaf = unreadable marker; control depth 5,000 and 4,300 digits keep the decoded value as stored text or marker per tolerant rule | AC11 |
| E24 | C3.7 | `recorded_at` of a plan set to `infinity`, `-infinity` | 200; `recorded_at` unreadable marker | AC11 |
| E25 | C3.7 | `version` cursor row damaged (`document` damaged on the cursor plan) | the next page returns; never 503 | AC11 |
| E26 | C6.12 | LR3 page with an available note | governed envelope; `frontier` keys `shortlist:<shortlist_id>:support` (and `:knowledge` when interpretations exist) | AC5 |
| E27 | C6.12 | revoke display of one observation of the note shortlist | LR3: that note `support_state` `unavailable`, `text` null; `note_id`, `recorded_by`, `recorded_at`, `support_ids` kept | AC5, AC10 |
| E28 | C6.12 | revoke retention | LR3 text null; the stored text is NULL after the read (installed purge); restoring permission does not bring it back | AC5, AC10 |
| E29 | C6.12 | supersede a derivation of the support | `support_state` `review_required`, `text` null | AC5 |
| E30 | C6.12 | the validity port gives an expiry before `checked_at` (forced owner value) | LR3 withheld with metadata `{selection, reason: unavailable}` | AC5 |
| E31 | C2.11 | LR3 with 25 notes on 3 shortlists, `limit=10` | three pages newest first, each page governed with the owners of its notes only | AC5 |
| E32 | C2.10 | LR3, 10 notes of 4,000 × U+0001 | page fits 1,048,576 bytes; stops before overflow; at least 1 item | AC5 |
| E33 | C3.7 | note `recorded_at` `infinity`; note `support_ids` that name a removed claim | 200; marker at the time; `support_ids` as stored | AC11 |
| E34 | C6.9 | LC1 valid first request | 200 receipt `{status: proposed, plan_id, version: 1}` | AC6 |
| E35 | C6.9 | LC1 exact replay after the head moved to 2 | 200 `{status: duplicate, plan_id (first), version: 1}` | AC6, AC12 |
| E36 | C6.9 | LC1 exact replay after the shortlist support was withdrawn | 200 `duplicate` (saved request before the reference check, PO1) | AC12 |
| E37 | C6.9 | LC1 exact replay after the brief was revised | 200 `duplicate` | AC12 |
| E38 | C6.9 | LC1 same ID, `plan.objective` changed; `expected_head` changed; `shortlist_id` changed; `brief_id` changed | 409 `planning_request_conflict` each | AC12 |
| E39 | C6.9 | LC1 same ID, changed objective, while the head is stale | 409 `planning_request_conflict` (saved request first) | AC12 |
| E40 | C6.9 | LC2 request ID that LC1 holds; LC3 request ID that LC2 holds | 409 `learning_request_conflict`; no row | AC12 |
| E41 | C6.9 | LC1 refused 400 (gaps `[]`), then same ID with valid body | 200 `proposed` (no claim kept) | AC12 |
| E42 | C6.10 | two concurrent LC1 first requests, different IDs, both `expected_head` 0, barrier after the campaign lock wait | exactly one plan v1; other 409 `measurement_plan_version_conflict` | AC12 |
| E43 | C6.10 | two concurrent LC2 first requests, equal text, different IDs, head 0 | one note v1; other 409 `decision_note_version_conflict` | AC12 |
| E44 | C6.10 | two concurrent LC3 with the same request ID | one packet row; both 200, one `exported` and one `duplicate` | AC12 |
| E45 | C6.1 | LC1 `brief_id` of the older brief | 409 `brief_version_conflict`; no row | AC6 |
| E46 | C6.1 | LC1 shortlist of another campaign | 409 `planning_reference_mismatch` | AC6 |
| E47 | C6.1 | LC1 product ID outside the brief products | 400 `measurement_product_scope_invalid` | AC6 |
| E48 | C6.1 | LC1 `gaps` `[]` | 400 `invalid_learning_payload` (P1 bound before owner) | AC6 |
| E49 | C3.5 | LC1 `plan` missing `objective`; extra key `revenue`; `product_ids` a string; duplicate gap | 400 `invalid_learning_payload` | AC6, AC13 |
| E50 | C1.7 | LC1 objective `""`, `"   "`, `"\u3000"` (ideographic space), `"…"`, `"🙂"` | `""`, `"   "`, `"\u3000"`: 400 `invalid_learning_payload`; `"…"`, `"🙂"`: 200 stored byte-equal | AC6 |
| E51 | C1.3 | LC1 objective `Café` NFD (`Cafe\u0301`) | 200; LR2 returns NFD bytes unchanged | AC6 |
| E52 | C1.4 | LC1 currency `ＵＳＤ` (full width) | 200; stored and shown unchanged (no NFKC) | AC6 |
| E53 | C3.12 | LC1 objective with U+0000; with a lone surrogate `\ud800` | 400 from the shared admission check before any write | AC6 |
| E54 | C3.6 | objective 2,000 and 2,001 code points; 50 and 51 product IDs; 20 and 21 gaps; gap 500 and 501 | first value 200, second 400 `invalid_learning_payload` | AC6 |
| E55 | C3.3 | `expected_head` `2147483648`, `-1`, `1.0`, `true`, a 4,301-digit integer | 400 `invalid_learning_payload` | AC6 |
| E56 | C3.5 | body key `include_synthetic`; `actor`; payload `recorded_by`; `plan.status` | 400 `invalid_learning_payload` | AC13 |
| E57 | C6.1 | LC2 valid | 200 `{status: recorded, note_id, version: 1}`; LR3 shows text and `human_supplied` | AC7 |
| E58 | C6.1 | LC2 while one support observation is withdrawn | 409 `decision_note_support_unavailable`; error body holds no part of the text; no row | AC7 |
| E59 | C6.1 | LC2 `support_ids` with a claim outside the selected set | 400 `invalid_decision_note_support` | AC7 |
| E60 | C3.6 | note text 4,000 and 4,001 code points; 100 and 101 support IDs | 200; 400 `invalid_learning_payload` | AC7 |
| E61 | C1.1 | note text `Aster는 좋음`, `Asterの新作`, `新作Aster` | 200; stored and shown byte-equal | AC7 |
| E62 | C1.8 | note text `not verified sales lift` | 200; `basis` `human_supplied`; no outcome field anywhere | AC7, AC14 |
| E63 | C6.1 | LC3 `recommendation` of a generated current-KB shortlist | 200 `{status: exported, packet_id}`; LR5 `records` `[]`, `recording_status` `pending` | AC8 |
| E64 | C6.1 | LC3 human-saved shortlist; frozen-dataset shortlist | 409 `review_requires_current_kb_recommendation` | AC8 |
| E65 | C6.4 | LC3 when one input lost retention and no packet exists | 409 `review_support_unavailable`; no packet row; existing records of that result purged | AC8 |
| E66 | C6.1 | LC3 `answer` and `semantic_alert` of existing results | 200 `exported`; LR5 owner keys `support`,`knowledge` and `recent_x` | AC8, AC9 |
| E67 | C6.1 | LC3 unknown result ID of each kind | 404 `shortlist_not_found`, `knowledge_answer_not_found`, `monitoring_semantic_alert_not_found` | AC8 |
| E68 | C6.1 | LC3 at 5,000 packets in the workspace | 409 `operational_review_packet_limit`; exact replay of an old request still 200 `duplicate` | AC8 |
| E69 | C3.5 | LC3 `result_kind` `Recommendation`, `""`, `[]`; `result_id` uppercase | 400 `invalid_learning_payload` | AC8 |
| E70 | C6.1 | LR5 after LC3 | `quality` = `{technical: pending, translation_assisted: pending, japanese_original: not_validated, marketer_usefulness: pending}`; `label_counts` all 0 | AC9 |
| E71 | C6.1 | record (CLI, test actor) with 2 of 3 items, labels `ambiguous`, `unsupported` | `denominators` `{selected: 3, submitted: 2, countable: 2, unavailable: 0}`; counts `ambiguous` 1, `unsupported` 1; `translation_assisted` `pending` | AC9, AC10 |
| E72 | C6.1 | record of 3 of 3 items, one `material_error` true with `correction` null | `translation_assisted` `failed` | AC9 |
| E73 | C6.1 | record of 3 of 3 items, no uncorrected error | `translation_assisted` `recorded`; `japanese_original` `not_validated` | AC9, AC21 |
| E74 | C6.1 | records with a human translator and an automation translator | `records[].translators` hold `kind`, `actor_id`, `method_version`, `model_version` (null for human) | AC9 |
| E75 | C1.3 | source text NFD Korean (`한` as jamo `\u1112\u1161\u11ab`) | `original_text` equals the stored bytes | AC9 |
| E76 | C1.4 | source text with full-width `ＣＵＳＨＩＯＮ` and half-width kana `ｸｯｼｮﾝ` | unchanged | AC9 |
| E77 | C1.6 | source text `쿠` (one Hangul syllable), `肌` | unchanged; no cut | AC9 |
| E78 | C2.10 | source text 2,001 code points | cut at 2,000; path in `truncated_fields` | AC9 |
| E79 | C2.8 | packet with 201 members; 101 source observations | `membership` 200 + count 201 + truncated true; `sources` 100 + `source_count` 101 + truncated true | AC9 |
| E80 | C2.10 | packet with 100 sources, each 2,000 × U+0001 text, 50 records | 200 within 1,048,576 bytes; capped lists truncate by the reply rule | AC9 |
| E81 | C6.1 | each LR5 text | `original_language` `not_recorded` | AC9 |
| E82 | C6.12 | LR5 then revoke display of one input | next LR5 withholds `review_items`, `sources[].texts`; `records[]` attribution kept; `recording_status` `support_unavailable` | AC10 |
| E83 | C6.12 | LR5 then revoke retention | `records[].purged` true; stored bodies NULL; restore permission: bodies stay NULL | AC10 |
| E84 | C6.8 | process clock 10 ms and 1 s behind the database clock, and 1 s ahead, on LR3 and LR5 | governed with data; never withheld for the clock; no exception | AC5, AC9 |
| E85 | C3.7 | packet `manifest` damaged: `membership` a string; nesting 10,000; `result_context.campaign_id` `[]` | LR5 200 with the marker at each damaged leaf; LR4 lists the packet with marker leaves | AC11 |
| E86 | C3.7 | record `attribution` damaged (`reviewed_item_ids` `{}`), `body` with `items` a number, `recorded_at` `infinity` | LR5 200; markers; `denominators.submitted` marker, never a count from a damaged list | AC11 |
| E87 | C3.7 | `exported_at` `-infinity` on the LR4 cursor packet | next LR4 page returns; marker at `exported_at` | AC11 |
| E88 | C5.5 | LC3 replay of a packet whose manifest is damaged | 200 `duplicate` (saved request first) | AC11, AC12 |
| E89 | C5.5 | LC3 new request for a result whose old packet manifest is damaged | 200 `exported` (the new packet does not read the old manifest) | AC11 |
| E90 | C6.1 | `OperationalReviews.read` (CLI path) over E85 damage | returns the marker leaves; no exception (behaviour change, intended) | AC11 |
| E91 | C2.11 | LR4 with 45 packets, `limit=20`, follow `next_cursor` | 20, 20, 5; newest first by `(exported_at, packet_id)`; no repeat, no gap | AC14 |
| E92 | C2.1 | LR4 `campaign=<A>` with packets of campaigns A and B and answer packets | only recommendation packets whose `result_context.campaign_id` is A | AC14 |
| E93 | C2.3 | LR4 results with `campaign` ⊆ results without | metamorphic subset holds on the E92 data | AC14 |
| E94 | C2.11 | LR4 cursor of a packet of campaign B with `campaign=A` | 400 `invalid_learning_cursor` | AC14 |
| E95 | C2.4 | LR4 `limit` `51`, `0`; `campaign` `abc`, an uppercase UUID; `campaign` a canonical UUID of no campaign | first four: 400 `invalid_request`, reason null; last: 200, `packets` `[]` | AC14 |
| E96 | C6.6 | LR4 with no packet | `packets` `[]`, `packet_count` 0, `next_cursor` null, same keys | AC14 |
| E97 | C6.13 | `edit` then `submit` (plan) then `receipt proposed` | F1 ends, F2 ends, R4: one LR1 and one LR2 read with the receipt sequence | AC16 |
| E98 | C6.13 | `submit`, `edit`, `receipt` (both orders of edit and receipt) | edit before receipt: F5 holds, draft kept (R7); edit after receipt: new draft | AC16 |
| E99 | C6.13 | `submit`, lost response, `submit` | F3 holds; `submit` not offered; `resend` sends the same request ID and body (R2) | AC16 |
| E100 | C6.13 | `submit`, 409 `measurement_plan_version_conflict`, `submit` | draft kept; second submit has a new request ID (R3) | AC16 |
| E101 | C6.13 | note `submit`, 409 `decision_note_support_unavailable` | note text leaves the state and the DOM; shortlist choice kept | AC16 |
| E102 | C6.13 | LR1 read A (head 1) sent, receipt (head 2), read A arrives | `base_head` stays 2 (R5) | AC16 |
| E103 | C6.13 | open plan draft at head 0, LR1 applied with head 1 | `expected_head` stays 0; submit gets the version conflict (F7) | AC16 |
| E104 | C6.13 | no draft, LR1 applied with head 1 | `base_head` 1 | AC16 |
| E105 | C6.13 | plan answer while a note command is in flight | note facts unchanged (R6) | AC16 |
| E106 | C6.13 | locale switch with drafts, F3 and focus in the note text | all kept (R8) | AC16 |
| E107 | C6.13 | LR3 withheld while a note draft is open | governed note texts removed; draft and facts kept (R9) | AC16 |
| E108 | C6.13 | two tabs, head 0, equal texts, both submit | one receipt; other 409 conflict; its text kept (R10) | AC16 |
| E109 | C6.13 | two tabs, head 0, different texts | same as E108 | AC16 |
| E110 | C6.13 | `discard` while F2 holds | not offered; nothing changes | AC16, AC18 |
| E111 | C6.13 | each event that `offers` does not give, in each reached state | state and effects unchanged | AC18 |
| E112 | C6.13 | export form of shortlist S1 and S2: S1 uncertain, S2 submit | S2 sends; S1 keeps F3 (R6) | AC16 |
| E113 | C6.13 | `checkSaved` finds the saved revision (LR2 or LR4 holds the request's plan or packet) | F3 ends as a receipt `duplicate`; R4 reads | AC16 |
| E114 | C6.13 | `receipt duplicate` with a head below the current floor | floor unchanged | AC16 |
| E115 | C6.13 | each pair of events of the alphabet in both orders (checker, depth 8) | each rule holds; one mutation per rule fails the check | AC17 |
| E116 | C6.13 | `--deep` depth 12 | exhausted, no violation; states and seconds reported | AC17 |
| E117 | C6.13 | one row per focus place of AC18 after a rebuild | focus on the same control, else `[data-learning-status]` | AC18 |
| E118 | C6.12 | LR3 note history open; revoke support; fire `focus` | one LR3 read; text gone; attribution kept; no page load | AC19 |
| E119 | C6.12 | same with the timer (`data-revalidation-interval-seconds`) | same, one read per key, no other poll | AC19 |
| E120 | C6.12 | LR5 open; revoke support; focus | `sources[].texts` and `review_items` gone; records kept | AC19 |
| E121 | C6.12 | two LR5 reads, the older answer arrives last | the newer state stays | AC19 |
| E122 | C6.12 | LR5 withheld while LR3 open | LR3 values stay | AC19 |
| E123 | C6.12 | LR3 page 1 lease ends earlier than page 2 | the view lease ends at the earliest page deadline | AC19 |
| E124 | C6.13 (e) | after LC1 receipt | exactly one LR1 and one LR2 request by URL after the screen settles | AC16, AC19 |
| E125 | C6.11 | `POST /campaigns/<id>/plans` and `/notes` with a valid legacy form after retirement | 404; no row | AC20 |
| E126 | C6.11 | P01–P46 | each item found on the P1 screen as the parity map says | AC20 |
| E127 | C5.1 | each code of each `LEARNING_MAPS` map, EN and KO | its catalog text; no code token in any element text; no catalog text equal to its code | AC15 |
| E128 | C5.2 | unknown reason `future_reason`; unknown label `excellent`; unknown quality `passed` | `learning.reason.unknown`, `learning.code.unknown` text; the raw code never shows | AC15 |
| E129 | C5.6 | each schema leaf with null, the marker, a wrong type | its catalog text; visited leaves equal schema leaves | AC15 |
| E130 | C5.1 | `P1_REASONS` vs `LEARNING_MAPS.reason` | equal sets, same order | AC15 |
| E131 | C5.4 | each `quality` value that `records.assessment` writes, through LR5 | shown by its catalog text | AC15 |
| E132 | C5.1 | each owner code that LC1–LC3 can raise (git grep of `require(... , "<code>")` in the planning and quality owners and their reads) | maps to its reason or to 503 reason null; the test lists each code | AC15 |
| E133 | C8.1 | `learning-values.mjs` vs a fresh recording | equal keys, list shapes and types | AC22 |
| E134 | C8.6 | each stub key of the client tests | is written by a producer line (git grep) | AC22 |
| E135 | C8.3 | every walk over `plans`, `notes`, `packets`, `sources` | asserts a non-empty list and its exact length | AC22 |
| E136 | C6.1 | KR fixture packet | `쿠션 리필만 샀어요` byte-equal; negative text present; `japanese_original` `not_validated` | AC21 |
| E137 | C6.1 | JP fixture packet | `ケースだけ買い替えた` byte-equal; negative text present | AC21 |
| E138 | C6.1 | KR and JP packets after full CLI record with `ambiguous` and `unsupported` labels | counts shown; `translation_assisted` `recorded`; nothing `passed` | AC21 |
| E139 | C6.1 | P1 screen text of every view, EN and KO | no number labelled as revenue, conversion, lift or observed performance; no contact, publish, buy or activate control | AC14 |
| E140 | C6.1 | LR5 `submission` | `operator_tool`; client shows `learning.packet.submission` | AC9, AC14 |
| E141 | C6.1 | server actor of kind `automation` (test composition), LC1, LC2 and LC3 | 503 `configuration_required`, reason `human_action_required`; no row | AC13 |
| E142 | C6.1 | existing Python callers of `save_plan`/`add_note` (`tests/test_monitoring_planning.py`, `tests/test_current_comparisons.py`) | same results; only the replay order changes (PO1) | AC6 |
| E143 | C6.1 | existing callers of `OperationalReviews.export`, `record`, `read` (`tests/test_operational_reviews.py`, `tools/operational_quality.py`) | same results for valid rows | AC8 |
| E144 | C4.1 | each doc of AC23 | states P1, LR1–LR5, LC1–LC3, the retired POST routes, no browser review record | AC23 |
| E145 | C4.4 | git grep "Measurement plans and decision notes", "planning page", "/campaigns/CAMPAIGN_ID/planning", "does not manufacture review" | each hit edited or listed with its reason | AC23 |
| E146 | C4.5 | each new checklist step | its expected outcome is proved by a named Node test with the real client module | AC23 |
| E147 | C4.8 | `src/smi_review/AGENTS.md` "the HTTP application does not manufacture review receipts" | stays true (no browser record); sentence names P1 export and preview | AC23 |
| E148 | C4.2 | the bounds of AC9 and of the P1 field bounds in docs | equal to the code values | AC23 |
| E149 | C6.2 | LR3 and LR5 with a statement log | only the installed purge statements; no INSERT | AC5, AC9 |
| E150 | C6.3 | each 400 refusal of LC1–LC3 | no row in any table; planning and packet heads unchanged | AC12 |
| E151 | C2.9 | LC3 `include_synthetic` and a synthetic packet exported by the CLI with `--include-synthetic` | LC3 400 for the key; LR5 of the synthetic packet 404 `synthetic_evidence_excluded` | AC8, AC13 |
| E152 | C6.12 (d) | a receipt read (R4) answered after a newer LR1 read applied | changes nothing but the end of its own check | AC16 |
| E153 | C7.5 | `node --test tests/client/learning-form.test.mjs` and the checker as the shared check runs them | pass; seconds reported | AC17 |

C7.1–C7.4, C7.6 not applicable: no new tool launches external programs or runs under a wrapper.
C3.1, C3.2, C3.4, C3.8, C3.9 not applicable: no CLI flag, file path, other-language parser or recognition predicate is added; JSON depth is covered by E23 and E85.

### Parity map

The base render is `planning_views.planning_page` at `a23a75a6`, recorded for: no shortlist; shortlists of an older brief only; one generated shortlist with no plan and no note; two plans and two notes (one note unavailable); a refused plan form (422); a refused note form with support unavailable (422).

| Item | Base fact | P1 place |
|---|---|---|
| P01 | link "← Campaign and shortlist history" to `/?campaign=<id>` | campaign view header link, same href, `learning.back` |
| P02 | eyebrow "Measurement and learning" | header, `learning.eyebrow` |
| P03 | heading "Record intent, prerequisites and feedback." | header, `learning.title` |
| P04 | notice "Proposed measurement only" with "No outcome access is verified. Views and engagement do not produce revenue, conversion or lift." | `learning.notice.proposedOnly` and `learning.notice.proposedOnlyBody`, always shown |
| P05 | error message of a refused form | status region with the reason text of `LEARNING_MAPS.reason` |
| P06 | heading "Propose a measurement plan" | plan form heading |
| P07 | hidden `request_id`, `expected_version`, `brief_id` | LC1 `request_id`, `expected_head`, `payload.brief_id` (from LR1) |
| P08 | select "Relevant shortlist", options "Revision N · status" of the current brief shortlists, newest selected | plan form select from LR1 `shortlists` with `brief_id` = current, label `learning.plan.shortlistOption` (version, status text) |
| P09–P18 | ten labelled text areas (the `PLAN_LABELS` texts) | ten fields, `learning.plan.field.<name>` |
| P19 | `objective` and `outcome_definition` required | `submit` not offered while either is blank |
| P20 | placeholder "Unknown / not yet agreed" | `learning.plan.unknownPlaceholder` |
| P21 | defaults: the latest plan of the current brief, else brief objective | the form starts from the newest LR2 plan with the current `brief_id`, else LR1 `brief.objective` |
| P22 | "Product references" comma input, default latest plan or brief products | product list field, same defaults |
| P23 | "Known gaps · one per line", default latest gaps else the two base gap sentences | gap field, same defaults; `learning.plan.defaultGap.access`, `learning.plan.defaultGap.baseline` |
| P24 | "These are human proposals. Missing sources, identifiers, unmatched orders and overlapping touches remain gaps." | `learning.plan.humanProposals` |
| P25 | button "Save proposed plan revision" | `learning.plan.submit` |
| P26 | empty state "Select a relevant shortlist first" and its sentence | `learning.plan.needShortlist` and body, when `save_plan` is not offered |
| P27 | note form shown only when the campaign has a shortlist | when `add_note` is offered |
| P28 | heading "Add a human decision note" | note form heading |
| P29 | note select of all shortlists, newest selected | note select from LR1 `shortlists` |
| P30 | text area "Feedback, assumptions or learning", required | note text field; `submit` not offered while blank |
| P31 | "Human input, not an independently verified outcome. The shortlist support governs copied note text." | `learning.note.humanInput` |
| P32 | button "Record decision note" | `learning.note.submit` |
| P33 | heading "Plan revision history" | plan history heading |
| P34 | article "Plan N · proposed", newest first | LR2 item heading with version and `learning.plan.proposed` |
| P35 | `recorded_by · recorded_at` | item attribution line |
| P36 | "Outcome access: not verified · No measured results" | `learning.plan.noOutcomes` on each item |
| P37 | ten labelled facts, value or "Unknown" | ten facts; null shows `learning.value.unknown` |
| P38 | "Known gaps" list | gap list |
| P39 | link "Pinned shortlist" `/?view=shortlist&campaign=<id>&shortlist=<id>` and "Brief: <id>" | same href and the brief ID |
| P40 | "No plan recorded yet." | `learning.plan.empty` |
| P41 | heading "Decision note history" | note history heading |
| P42 | article "Note N · human supplied" | LR3 item with `learning.note.humanSupplied` |
| P43 | `recorded_by · recorded_at` | item attribution line |
| P44 | note text, or "Note text unavailable; source support requires review." | text when `available`; `learning.note.unavailable` or `learning.note.reviewRequired` by `support_state` |
| P45 | link "Pinned shortlist" | same href |
| P46 | "No decision notes recorded yet." | `learning.note.empty` |

Recovery steps of the base: a refused POST showed the form again with the submitted values (422), and a refused note with unavailable support cleared the submitted text. P1: R3 keeps the draft (P05 with P07–P32), and F1 removes the note text for `decision_note_support_unavailable` (E101). The parity test asserts both.

## Interfaces touched

- **`/api/v1`**: 8 new routes LR1–LR5 and LC1–LC3. No existing route changes its request, reply or error. No new API error code; `error.reason` uses `P1_REASONS`.
- **Pages**: `/learning`, `/learning/packets/{id}` (new shell addresses) and `/campaigns/{id}/planning` (shell in place of the page). `POST /campaigns/{id}/plans` and `POST /campaigns/{id}/notes` are retired (404). `planning_views.py` is removed.
- **`src/smi_campaigns/planning/store.py`**: PO1 (saved request before the reference and support checks in `save_plan` and `add_note`); new `plan_page(campaign_id, actor, *, before, limit)` and `note_page(campaign_id, actor, *, before, limit)` (tolerant fetch rule; `note_page` returns the governed owners and keeps the installed purge); new `heads(campaign_id, actor)`. `read`, `contracts.py` and `schema.sql` do not change.
- **`src/smi_campaigns/reads.py`**: new `shortlist_owners(store, connection, shortlist_id, actor)`, the validity metadata of every support row of one shortlist (the ports of `_support_owners`). No other read changes.
- **`src/smi_review/quality/store.py`**: QO1 `export_with_disposition` (`export` calls it and returns the same value as now); QO2 `preview(packet_id, actor)` (the `read` projection plus the validity metadata, in one transaction); QO3 `packet_page(actor, *, campaign_id, before, limit)`; QO4 tolerant decode of `manifest`, `attribution`, `body` and the time columns in `_read` and the new methods. `records.py`, `sources.py` and `schema.sql` do not change.
- **`src/smi_review`**: new `learning_reads.py`; `app.py` (the route tuple entry `LearningReads(...).routes()`, three shell branches, removal of the planning branches and of the `planning_views` import); `views.py` (`learning_shell`); `http.py` (`BUNDLED_ASSETS`: three modules).
- **`src/smi_review/static/client`**: new `learning.mjs`, `learning-form.mjs`, `learning-display.mjs`; `entry.mjs` (one import, one mount branch); `catalogs.mjs` (the `learning.*` block in each locale; no other key changes); `navigation.json` (the `learning` `href` and `prefixes`). `shell.mjs`, `workspace.mjs`, `decision-briefs.mjs`, `api.mjs`, `registry.mjs`, `freshness.mjs` and `review.css` do not change. No new inspector kind.
- **Tables**: none (installed tables stay 98). **CLI**: none; `tools/operational_quality.py` unchanged. **Configuration**: none.
- **`tools/registry_literal_exceptions.toml`** (protected): one entry only if `learning-form.mjs` holds the literal `conflict` as a reducer event name (as S26).
- **Docs**: AC23 list, new ADR 0027.
- **Instruction files** (protected): `AGENTS.md` in `src/smi_review/`, `src/smi_review/static/client/`, `src/smi_review/api/` (the production command route list gets LC1–LC3), `src/smi_review/quality/`, `src/smi_campaigns/` (the `shortlist_owners` port) and `src/smi_campaigns/planning/`. Each `CLAUDE.md` link stays.
- **New test files** (no approval needed): `tests/test_s30_*.py`, `tests/s30_support.py`, `tests/client/learning*.test.mjs`, `tests/client/learning-form-check.mjs`, `tests/client/learning-values.mjs`, `tests/client/learning-render.mjs`, `tests/fixtures/s30/`.

## Out of scope

- A browser form or tool that records, edits or deletes a review, a translation, a label, a correction or a usefulness judgment (S30-Q1).
- Ingestion of actual outcomes, conversion, revenue, attribution results or lift (S44). Automated human review. A language detection of source text (S30-Q2).
- A citation picker for `support_ids` in the note form (the API accepts the field; the form sends `[]`) (S30-Q5).
- A new review kind (quantitative alert), a change of `records.validate`, `assessment`, the packet bounds or `tools/pilot_evaluation.py`.
- An agent tool for P1. The monitoring screens and files of S20–S22.
- The human browser checklist run (S25 or S35).

## Risk flags

- **Migration/DDL**: no. The plan and review schemas stay (S30 §Data). No stored packet is rewritten.
- **Auth, secrets, credentials, live provider**: authority only. LC1–LC3 write as the server human actor; LC3 adds a browser path to the installed packet export (S30-Q4). No credential, model or provider call.
- **Public `/api/v1` change**: yes. 8 new routes.
- **`tools/check.py`, CI, agent configuration, protected file**: `tools/check.py`, `tools/h1/` and CI no. Protected: the six `AGENTS.md` files above, `tools/registry_literal_exceptions.toml` (one entry, conditional), `src/smi_review/static/client/navigation.json` is not protected. The existing tests below.
- **Owner behaviour for other callers**: PO1 changes only the order of refusals for a replay (E36, E39, E142). QO1 keeps `export` results (E143). QO4 turns a damaged stored value from an exception into a marker for the CLI `read` too (E90).
- **Shared files with S20, S21 and S22** (first writer): `src/smi_review/app.py`, `views.py`, `http.py`, `static/client/entry.mjs`, `static/client/catalogs.mjs`, `src/smi_review/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `docs/local-review.md`, `docs/architecture.md`, `docs/user-guide.md`, `docs/client-review-checklist.md`, `docs/evaluation.md`, `implementation-roadmap/traceability.md`, and the tests `test_decisions_commands.py` (route union), `test_graph_screen.py` (`STATIC_FILES`). Each S30 edit is additive (a new block, a new tuple entry, a new branch); the ticket that merges second adds both changes. S30 touches no file under `src/smi_monitoring/`, no `monitoring*.mjs` and no `investigation*.mjs`.
- **ADR number**: S30 takes 0027. No S21 or S22 contract names a new ADR.
- **Expected product diff size**: about 1,700 added and 140 removed lines in `src/`; about 3,000 lines of tests and fixtures; about 300 lines of docs. These numbers are estimates.

### Existing tests that S30 changes

| Test | Exact change | Fact kept |
|---|---|---|
| `tests/test_monitoring_planning.py::test_independent_investigation_and_campaign_planning_http_paths` (:318-330) | save the plan through LC1 and the note through LC2 in place of the two form POSTs; read LR2 and LR3: `status` `proposed`, `outcome_access` `not_verified`, `outcomes` null, note `text` `HUMAN_HTTP_NOTE`; the client render of the campaign view holds `learning.plan.noOutcomes` text | plans stay proposed with no outcomes; the HTTP note is shown |
| `tests/test_monitoring_planning.py::test_note_error_page_does_not_echo_withdrawn_source_text` (:333-349) | LC2 first note, then revoke, then LC2 with a new request ID: 409 `decision_note_support_unavailable`; the error body and the client status hold no `HTTP_SOURCE_COPY_SENTINEL`; LR3 keeps `recorded_by` `marketer-reviewer` | the withdrawn text is not echoed; attribution stays |
| `tests/test_decisions_retirement.py` (:106-114, the `planning` page lines) | read LR1 and LR2/LR3 in place of the planning HTML; the client render of the campaign view holds the link `/?campaign=<id>` and the pinned shortlist link with `shortlist=<id>`; the shell page holds no `/regenerate"`, no `href="/shortlists/` | the back link and pinned shortlist links stay; no retired link |
| `tests/test_decisions_commands.py::test_e64_s12_routes_are_r1_to_r19_and_no_tool_route` (:426-427, new constant after :416) | add `S30_ROUTES` (LR1–LR5, LC1–LC3) to the union and the count | same |
| `tests/test_graph_screen.py`, `STATIC_FILES` (:468-476) | add `learning.mjs`, `learning-form.mjs`, `learning-display.mjs` | same |

These 5 entries need the product owner's approval (S30-Q6). No assertion becomes weaker.

Expected without change (read at `a23a75a6`, not run for this plan):

| Test | Reach of S30 |
|---|---|
| `tests/client/decisions-retirement.test.mjs:55-62`, `tests/client/workspace.test.mjs:113` | the link `/campaigns/<id>/planning` and its catalog texts stay |
| `tests/test_conversation_retirement.py:79-81`, `tests/test_discovery_retirement.py:96-97` | they read only the `assistant` and `discovery` destinations |
| `tests/client/http-integration.mjs:41` | reads only the `campaigns` destination text |
| `tests/test_monitoring_planning.py` other tests, `tests/test_current_comparisons.py:171-180`, `:271-295` | owner results (PO1 changes no result of these calls) |
| `tests/test_operational_reviews.py` | `export`, `record`, `read` results for valid rows (QO1, QO4) |
| `tests/test_conversation_docs.py:41`, `tests/test_graph_pages.py:1268`, `:1836`, `tests/test_s20_docs.py:140` | installed table count stays 98 |
| `tests/test_h3_registries.py`, `tests/h3_registry_scan.py` | no registry code set changes; `learning_reads.py` holds no literal of a registered code |
| `tests/test_h3_docs_freshness.py:1217` | `tools/operational_quality.py` stays outside the protected set |
| `tests/client/i18n.test.mjs`, `tests/client/decisions-catalog.test.mjs` | the catalog checker passes with the `learning.*` keys |
| S20 and S26 parity tests over recorded fixtures | the fixtures keep the base navigation markup; the tests compare recorded facts, not the current navigation (to confirm by a run before the first commit) |

`git grep planning_views tests` finds nothing. A needed edit of an existing test that is not in these tables is a new owner question.

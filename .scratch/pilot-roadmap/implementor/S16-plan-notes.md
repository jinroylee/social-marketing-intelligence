# S16 plan notes (Implementor)

Ticket: S16-plan. Contract: `.scratch/pilot-roadmap/contracts/S16-contract.md`. Checked against `3b008d57`.

## 1. Inputs read

- Spec `implementation-roadmap/specs/16-discovery-operations-screen.md` (in the worktree; byte-identical to the control checkout copy). The r2 design spec sections "Pipeline, operations and delivery", "State behavior" and the D1 row of "Read models, commands and adapter contract".
- Code: `src/smi_tasks/schedules/__init__.py`, `allowance.py`, `schema.sql`, `AGENTS.md`; `src/smi_review/schedule_views.py` and the `/schedules` branches of `app.py` (lines 196–199, 273–274, 403–418); `src/smi_review/workspace.py` (source capability reads); `src/smi_review/configuration/readiness.py`, `sources.py`, `composition.py`; `src/smi_ingestion/adapters/capabilities.py`, `selection.py`; `src/smi_tasks/contracts.py` (`discovery_authority`, `require_schedule_*`), `store.py` (`submit_scheduled`); `src/smi_runtime/store.py` (`health`), `runtime.py`, `codes.py`, `cli.py`; `src/smi_review/static/client/freshness.mjs`, `workspace.mjs` (inspector kinds), `navigation.json`, `catalogs.mjs` (namespaces); `src/smi_review/api/codes.py`, `contracts.py`.
- S15 contract, `reviews/S15-known-issues.md`, `harness/retro/S15-retro-notes.md`; the edge-case catalog and the implementor lessons from the control checkout (unchanged since 2026-12-17 00:16).
- Docs: `docs/local-review.md` 390–404, 880–896, 982–1007; `docs/tasks.md` 321, 396, 557, 603; `docs/user-guide.md` 82, 707–732; `docs/data-model.md` 1056–1100, 1922.

## 2. Lessons applied

- IMPLEM-011: the settings form has four event sources (edits, commands with lost responses, the freshness timer, a second tab). AC11 states the state model and the all-orders checker before the first code, and records the sent body as a fact (rule R7), not a text comparison after the fact.
- IMPLEM-014 and catalog C4.7: git grep of `tests/` and `docs/` for `/schedules`, `schedule_views`, the page texts, the route sets and `schedule_operator`. Every test hit is one Risk flags line, so one owner question (Q10) covers them.
- IMPLEM-015 and C3.7: one tamper row for each stored value that the three reads decode (E24–E28), not one representative.
- IMPLEM-017: each AC clause maps to rows; the checker enables every action and uses equal and different documents (E79).
- IMPLEM-019: the replay order (authority, saved request, current state) for each command (E50, E51); the conflict action reaches each command kind.
- IMPLEM-020 and C2.8: the owner caps (100 occurrences, 20 instances) have rows with more items (E13, E14); the response budget has a worst-input row (E12).
- IMPLEM-021: the keyword limit is one owner constant (`KEYWORD_LIMIT`), read by the parser and the client through DR1.
- IMPLEM-022 and C8: fixtures come from the real owners; client stubs come from real owner output (E66, E67); the refusal reasons of E40 come from an AST read of the raises.
- IMPLEM-023: DR1 `mode` and the owner `live_activation` use one predicate (E42).
- S15 retro and the ticket: the parity rows E61–E63 list every heading, label, text, field, control, empty state and recovery step of the base render.

## 3. Design

### 3.1 Shape

One adapter module `smi_review/schedule_reads.py` (like `research_reads.py` and `conversation_reads.py`), registered through `decisions.reply`. One client module `discovery.mjs` for the screen and one pure reducer `schedule-form.mjs` for the settings form. The capability panel reuses `GET /api/v1/source-capabilities`; no new capability read.

### 3.2 Reads

- DR1 is one read for the settings, the allowance of the current accounting day, the occurrence list, the configuration summaries and the route basis. The owner `read` returns every configuration version with its document and every occurrence with its full `context`. At the owner bounds one document can be about 930,000 bytes when every character is U+0001 (10 keywords × (500 + 30 × 500) code points × 6 bytes), and each occurrence context holds its keyword again. So DR1 sends summaries only (no document of an old version, no occurrence context) and DR2 sends one version.
- The owner gets two counts and `read_configuration(version)`. These are reads, not scheduling logic.
- DR3 reads `RuntimeStore.health(now)`, which `smi_runtime` exports and the `smi-runtime health` CLI already uses. The review server needs no `[runtime]` section for it. `now` is the review server clock; the runtime writes its heartbeat with its own clock. Row E49 covers the clock difference (C6.8).
- The selection basis comes from the composed offline route (`route.selection`, `route.version`, `route.limits`), not from `discovery_authority()`, because that call reads the manifest file.

### 3.3 Commands

- DC1 saves settings and is always offline. DC2 changes the mode of the current document. DC3 is the tick. See Q1 and Q2.
- The owner has no request identity today; the expected version is its only guard. The contract adds two nullable columns (Q3).
- The schedule operator refusal maps to 503 `configuration_required`, as `human_action_required` does in K1: the role is server configuration, and `codes.py` has no 403 code.

### 3.4 Screen

- `GET /schedules` keeps its address and serves the D1 shell, as S15 kept `GET /knowledge/questions`. The navigation entry `discovery` does not change (Q13).
- The settings form uses keyword rows (key, query, subject IDs one per line), not the JSON text area of the legacy form (Q8).
- Freshness: DR1, DR3 and the capability read open through `freshness.open`. The only source-dependent view is the task lineage inspector (Q5).

### 3.5 Form state model (AC11)

State: `{base_version, shown_version, document, dirty, sent: {kind, request_id, body} | null, uncertain: {request_id, body} | null, conflict: null | {current_version, read: 'idle' | 'pending' | 'failed'}, last_read_seq, locale}`.

Events and rules are in AC11 (R1–R8). The checker models two tabs over one stub owner (version, saved request IDs, current mode), the freshness timer and focus, each response outcome (accepted, duplicate, conflict, refused, uncertain, lost) and each user action. Bounds for the default budget: 2 edits per tab with equal and different documents, 2 saves per tab, 1 activation, 1 tick, 2 timer reads, 1 locale change, each conflict action. Every action is enabled. A mutation test removes each rule and expects a checker failure. This follows the S15 checker (`tests/client/composer-check.mjs`), but the S16 reducer is smaller: no autosave and no server draft.

### 3.6 Damaged stored values (AC14)

The owner reads decode JSONB in the driver (`document`, `route_authority`, `context`) and convert times and zones (`ZoneInfo(accounting_timezone)`). A damaged value raises today, and the API maps that to 503. The fix belongs to the owners: each owner read projects a damaged field as the unreadable marker. The schedule lock commands answer `schedule_state_unreadable` before any write. This is the class of S15-R2-C4 and S15-R3-C10; the ticket asks for it in the plan.

### 3.7 Risks and estimates

- The spec says size S. With three reads, three commands, an owner DDL, a form checker, three owner read changes for damaged values, a display schema and the parity work, my estimate is M (about 2,000–2,800 lines).
- The occurrence refusal reasons are an open set today (any `EvidenceError` of `submit_scheduled`, the route snapshot and the proposal validation). E40 makes the set closed by an AST read; a code outside it shows the fallback text.
- Readiness `missing_prerequisites` items can be `code:name` (`ConfigurationError` string). The display splits the code from the name (E31).

## 4. Questions for the product owner

1. **Q1 — Settings save and activation.** The legacy form saves the settings and the mode in one POST; an offline save of a live schedule ends the live activation without a separate word.
   - (a) DC1 saves settings and is always offline; while the current mode is live, DC1 is refused with `schedule_live_activation_active`. DC2 changes only the mode (live or offline) of the current document, with `confirmed: true`. To edit a live schedule, the operator deactivates, saves, and activates again.
   - (b) One command with a `mode` field, as the legacy form.
   - (c) DC1 keeps the current mode and pins the current route authority again. This gives a save new live authority when the route changed, which S16 §Invariants forbids.
   - Recommendation: (a).
2. **Q2 — Manual tick.** The legacy page has "Acknowledge due tasks". The S09 runtime ticks the schedule under its automation.
   - (a) Keep DC3 (human operator tick) on the D1 screen.
   - (b) Drop it; the operator uses the runtime (`smi-runtime tick` needs `[runtime]`).
   - Recommendation: (a), for parity and for servers without `[runtime]`.
3. **Q3 — Request identity storage.** S16 §Owners asks for commands "with an expected version and request ID".
   - (a) Two nullable columns `request_id`, `request_digest` and a partial unique index on `keyword_schedule_configurations`; owner `configure(..., request_id=None)`.
   - (b) No storage: the adapter accepts a request ID but a replay after success gets a version conflict (no `duplicate`; breaks catalog C6.9).
   - (c) A new request table (S16 §Data migration says "No business tables").
   - Recommendation: (a).
4. **Q4 — Document bound.** The owner allows a document of about 930,000 response bytes (U+0001 text), which does not fit one read with the other DR1 fields.
   - (a) DC1 refuses a document above 262,144 encoded bytes (`schedule_document_too_large`). A larger stored document reads as the unreadable value in DR1 and is shown by DR2 when it fits.
   - (b) An exact fit check of the DR1 read at its longest, like S12 `brief_fits`.
   - (c) No new bound; DR1 cuts the document to the unreadable value.
   - Recommendation: (a). ASCII documents at the owner maximum (about 160,000 bytes) still fit.
5. **Q5 — Source-dependent view (S16-A06).** D1 reads are source-free: keyword text is operator configuration and task status has no source value.
   - (a) The task lineage inspector (`?lineage=<task_id>`, TR4), opened from an occurrence, is the source-dependent view; A06 is tested on it.
   - (b) Record A06 as not applicable to D1.
   - (c) Add governed task capture values to DR1.
   - Recommendation: (a).
6. **Q6 — Unsaved edits on leave.** No draft table (no business tables) and no browser storage.
   - (a) `beforeunload` asks for confirmation when the form is dirty.
   - (b) No prompt; unsaved edits are lost on a page load.
   - Recommendation: (a).
7. **Q7 — Damaged stored values (AC14).** The fix changes three owner reads (`ScheduledDiscovery.read`, `ScheduledPostAllowance.read`, `RuntimeStore.health`).
   - (a) Field-level unreadable values in the owners, as in AC14.
   - (b) The adapter catches an owner failure and answers one unreadable read (coarser; the whole panel goes).
   - Recommendation: (a).
8. **Q8 — Keyword editor.** (a) Keyword rows (key, query, subject IDs one per line), with no add control at 10. (b) The legacy JSON text area. Recommendation: (a).
9. **Q9 — Counts beyond the owner caps.** (a) The owner `read` adds `occurrence_count` and `configuration_count`, and DR1 reports the truncated flags. (b) DR1 shows the newest 100 occurrences with a fixed note and no count. Recommendation: (a), for catalog C2.10.
10. **Q10 — Existing test edits.** The Risk flags list the existing tests that pin the retired form and the route set (`tests/test_decisions_commands.py`, `tests/test_schedules.py`, `tests/test_live_schedules.py`, `tests/test_schedule_allowance.py`). Rule proposed as in S15-Q10: only the route calls and the text source change; owner assertions stay; no assertion becomes weaker; one parity test for each retired page. Recommendation: approve this rule for the listed lines.
11. **Q11 — Unstorable text reason.** A body string with U+0000 or a lone surrogate is refused by the shared writer rule before the parser, so `error.reason` is null (E30). (a) Keep reason null. (b) Map it to `invalid_keyword_schedule`. Recommendation: (a), as the S12 and S14 routes do.
12. **Q12 — Stale health label.** (a) For a `stale` or `stopped` instance, show each component value as "last recorded" and no next due time. (b) Hide the components of a non-running instance. Recommendation: (a); it keeps the history and does not show it as current.
13. **Q13 — Address.** (a) `GET /schedules` serves the D1 shell; the POST routes are retired (404). (b) A new address `/discovery`, and `/schedules` gives 404. Recommendation: (a); the navigation and the docs keep the address, as S15 kept `/knowledge/questions`.

## 5. Not a spec conflict

The spec, the contract and testability can all hold. A04 "the legacy /schedules routes are removed" holds with Q13 (a) in the same way as S15 AC15: the legacy POST routes and the legacy view go, and the address serves the new screen.

## 6. Gap merge

Inputs: `reviews/S16-contract-gaps.md` (21 gaps, 7 untestable criteria, 8 questions), `reviews/S16-constraints.md` (already in this tree at `5967f3cb`, byte-identical to the control copy), the DECISION and RULE lines of `answers/S16-ans-gate-decisions.md` and `answers/S16-g1-ans-decisions.md`. Code checked at `5967f3cb` with `git grep`. Lessons applied: IMPLEM-011, IMPLEM-014, IMPLEM-019, IMPLEM-021, IMPLEM-022.

Counts after the merge: 16 ACs, 114 rows (E01–E114). Rows E85–E114 are new.

### 6.1 Constraint lines

| Card | Contract change |
|---|---|
| S16-Q1 | AC4: DC1 `save_settings` saves with `live = False` and is refused while live; DC2 `change_activation` changes the mode with `confirmed: true`. |
| S16-Q2 | P19 keeps "Acknowledge due tasks" as `discovery.tick.action`. |
| S16-Q3 | AC5 and the request identity definition (two columns, one partial unique index). |
| S16-Q4 | Document bound definition; E11; stored documents above the bound read as unreadable (AC14). |
| S16-Q5 | AC12 and E113: the lineage inspector is the source-dependent view, with the unsafe-text check. |
| S16-Q6 | AC11 "Leave" and E78. |
| S16-Q7 | AC14: field-level unreadable in DR1, DR2 and DR3. |
| S16-Q8 | AC11 "Field round trip"; P16, P17; E09. |
| S16-Q9 | AC1 and AC2 counts and truncated flags; E13, E14. |
| S16-Q10 | Rule text kept in Risk flags; the open marker is removed. |
| S16-Q10b | Risk flags: each other existing-test line is listed as "no change" with the reason. No line outside the S16-Q10 list needs a change, so no QUESTION. |
| S16-Q11 | Request errors step 1; AC10; E30, E114. |
| S16-Q12 | AC8, AC9 "last recorded" labels with `heartbeat_at`; no next due. |
| S16-Q13 | AC13 and E60. |
| S16-L | Lane full (header). |
| S16-G1 | Mode predicate `configuration_mode`; receipt `mode` can be the D1 unreadable value; E105. |
| S16-G2 | Request errors order 1–9 in Definitions; E94 and E106. Gap 11 expected the keyword limit to win; the constraint puts the document bound first, so E94 expects `schedule_document_too_large`. |
| S16-G3 | AC11 "Dirty" by canonical comparison; E107. |
| S16-G4 | AC11 R2 and R3; E108. |
| S16-G5 | `ACCOUNTING_TIMEZONES` (597 names: `zoneinfo.available_timezones()` of IANA 2026f that Node 25 `Intl` accepts with the same spelling, without `Factory`, `localtime`, `posixrules`, `posix/*`, `right/*`; measured on this machine); time display rule; E103, E109. `configure` keeps its `ZoneInfo` rule, so `tests/test_schedules.py` lines 210–224 stay. |
| S16-G6 | `NO_OCCURRENCE_REASONS` and the receipt key `no_occurrence_reason`; E110. |
| S16-G7 | `scheduled_live_authority` and DR1 `live_authority`; AC8; E111. No combined command (Out of scope). |
| S16-G8 | AC1: newest 20 versions, `configuration_count`, `configurations_truncated`; P23 drop; E12, E112. |

### 6.2 Gaps 1–21

| Gap | Contract change | Row |
|---|---|---|
| 1 | Request digest is the body that the command received; DC2 digest holds `mode` and `expected_head`, not the current document. | E85 |
| 2 | AC4 order: the saved request check runs inside the lock before the live gates. | E86 |
| 3 | One mode predicate for DR1, `allowed_actions`, receipts and commands; the owner `tick` keeps its rule at `5967f3cb` (`tests/test_source_selection_live.py` 263–273 unchanged). | E87 |
| 4 | DR3 `instance_count` (new `RuntimeStore.instance_count()`) and `instances_truncated`. | E14 |
| 5 | AC9: a failed DR3 read or the screen stale bound shows `discovery.health.notCurrent`. | E88 |
| 6 | Events `withheld` and `navigated`; R8. | E89 |
| 7 | R9 and the checker tab B mode events. | E90 |
| 8 | R2–R4 for `activate`, `deactivate` and `tick`. | E91 |
| 9 | Request errors step 1 (more than 4,300 digits). | E92 |
| 10 | Request errors steps 1 and 2: one rule for identity keys, `target` and `request_id`; E22 and E80 changed. | E93 |
| 11 | Order of S16-G2. | E94 |
| 12 | Accepted edges. | E95 |
| 13 | `parseInteger`. | E96 |
| 14 | Field round trip: an unedited field keeps its stored value; an edited subject field splits at U+000A; `discovery.form.subjectLineBreak`. This meets the gap's expected output, so no product question. | E97 |
| 15 | Unreadable definition names a stored document that `_validate` refuses; the owner `tick` refuses with `schedule_state_unreadable`; `OWNER_REFUSAL_CODES` gets the code. | E98 |
| 16 | Exact bound rows. | E99 |
| 17 | AC8: `enabled` with the instance state and "last recorded". | E100 |
| 18 | AC3 slot texts `facetUnavailable` and `facetRouteAbsent`. | E101 |
| 19 | E40: `EvidenceError` calls of the reached functions with a resolution table for non-literal arguments. | E40 |
| 20 | Day-edge rows; DST bounds measured with `zoneinfo` (2026-03-08 23 h, 2026-11-01 25 h, 02:30 gives 07:30Z). | E102, E103 |
| 21 | AC16 phrase table with ADR 0015 lines 5 and 7, `docs/tasks.md:603` and the AGENTS sentences; Interfaces "Docs" line. Each removed phrase occurs once in its file at `5967f3cb`. | E37, E104 |

### 6.3 Untestable criteria

| Criterion | Change |
|---|---|
| AC11 / E79 | Checker budget: sequence length 8, the alphabet with counts, two tabs, coverage assertion, rule mutations. |
| AC1 / E12 | Cut is 20 (S16-G8); E12 asserts 20 items, count 200, truncated true. |
| AC12 / E56 | One read for each open key on each revalidation, the inspector key included. |
| AC10 | Two controls: link `openTask` to `/tasks/{task_id}` and button `inspectLineage` with `?lineage=`. |
| AC9 / E70 | Server side real time and real process; client side fake clock and stub server. |
| AC16 / E32 | Phrase table with required and removed substrings; `tests/test_discovery_docs.py`. |
| AC13 / E61–E63 | Committed fixtures `tests/fixtures/s16/legacy-schedules-<state>.html` of five states; parity map P01–P31 from `schedule_views.py` at `5967f3cb`. |

### 6.4 Re-check against the code at `5967f3cb`

- `ScheduledDiscovery.read` has no counts and uses `bool(route_authority)`; `tick` uses `is not None`; `tick` raises `ValueError` on a `daily_at` that `time.fromisoformat` refuses. The contract changes the read and the commands and adds the `tick` refusal.
- `submit_scheduled` refuses a non-object authority with `live_schedule_route_configuration_changed`; an object without `capability` takes the legacy path. E87 expects the refusal.
- `RuntimeStore.health` keys `instances`, `maintenance`, `next_due` are pinned by `tests/test_runtime_health.py` lines 35, 94, 105; the count is a separate owner read.
- `OWNER_REFUSAL_CODES` is not pinned by a test; `tests/test_runtime_health.py:266` checks a subset.
- `parse_json` refuses identity keys at any depth; `request_identity` accepts `target`. The request error steps follow this order.
- Python `json` reads nesting 5,000 (E24 control).
- The `tzdata` wheel is installed only on Windows (`uv.lock`); the closed list is a committed literal, so the server and the client use the same names on each platform.
- New Risk flags lines: `tests/test_source_selection_live.py` 263–273, `tests/test_runtime_health.py` 35/94/105/266, `tests/test_runtime_tick.py:26`, `tests/test_schedules.py` 198, 210–224 and 268, `tests/test_runtime_acceptance.py:185`, `tests/client/decisions.test.mjs` 570–585, `tests/client/conversations.test.mjs:1116`, `tests/client/research.test.mjs:697`. Each is "no change".

### 6.5 Questions

None. Each gap has a constraint line or an expected output that the contract can state.

## 7. Gate fix (S16-gatefix)

### 7.1 Decisions

- 4a. E29: `"09:00"` with 300,000 trailing spaces is above the document bound, so DC1 gives 400 `schedule_document_too_large` (the fixed error order of S16-G2). A second case inside the bound (250,000 trailing spaces) gives 400 `invalid_keyword_schedule`. The contract row and `test_e29_…` follow.
- 4b. E69: the combination `blocked`/`denied`/`unknown`/`not_activated` cannot occur, because an enabled route reads `activated` and a route that is not enabled reads `disabled` (S11 composition, unchanged). The row now states the reachable combinations. The four facets still show as four separate labelled values.
- 4c. `tests/test_schedule_allowance.py` line 337 (import only) is in the Risk flags.
- 4d. The planning-snapshot record of the old `implementation-sequence.md` statement is a note in `implementation-roadmap/gap-analysis.md` (and its template), not a plan note. The generator sentence in `source/write_sequence.py` now gives the committed `implementation-sequence.md` text.

### 7.2 Step-back note: damaged stored values (IMPLEM-011, second correction of the AC14 class)

Two defect classes: (1) a measure or a size check that runs on a stored value before the damage check; (2) a load of a stored jsonb value of the schedule tables without `marked_loads`.

Stored jsonb fields: `keyword_schedule_configurations.document` (`timezone`, `daily_at`, `lookback_days`, `daily_allowance`, `keywords`) and `route_authority`; `keyword_schedule_occurrences.context`. Damaged forms (catalog C3.7): integers of 5,000 digits (both signs; control 4,300), `10**400` and `-10**400`, `1e400`, wrong type (text for a number, a number for a text, `[]`, `{}`), nesting 10,000 (control 5,000), and nesting one above `stored.MAX_DEPTH` (32).

Exception kinds: `TypeError` (`json.dumps` of the `DAMAGED` marker), `RecursionError` and `ValueError` (the plain psycopg jsonb decoder: nesting, integers above 4,300 digits).

| Site | Layer | Load | Measure before damage check | Result |
| --- | --- | --- | --- | --- |
| `ScheduledDiscovery.read` → `_version` → `document_view` | DR1, owner read | `marked_loads` cursor | yes: `document_bytes` ran first (defect 1) | fixed: per-field view first, then the bound on the view |
| `read_configuration` → `_version` | DR2 | `marked_loads` cursor | same | fixed by the same change |
| `configuration_mode` | DR1, DR2, DC1, DC2, DC3, runtime tick, `_live_authority` | value from the caller | no | changed: an object that is not `bounded` (damaged or deeper than 32) is `unreadable`, as `authority_view` already reads it (one predicate, IMPLEM-023) |
| `_command` (DC1, DC2) | command | `marked_loads` cursor | no (`document_readable` before `json.dumps`) | no change; tests added for every form |
| `tick` (DC3 and runtime) | command | document `marked_loads`; `route_authority` plain (defect 2) | no | fixed: `route_authority` read as text and `marked_loads`; a damaged authority is `schedule_state_unreadable` for DC3 and the runtime tick before any write |
| `_occurrence` | DR1, owner read | `marked_loads` cursor | no (`bounded` first) | no change |
| `ScheduledPostAllowance.read` | DR1 allowance | `marked_loads` cursor | no | no change |
| `require_occurrence` | `submit_scheduled` | plain `SELECT *` | no | no change: its only caller is `tick`, which reads the row that it wrote in the same transaction |
| `ScheduledPostAllowance.admit` | worker canonical admission | plain `SELECT *` | no | not changed: a worker path outside the S16 contract (AC14 names DR1–DR3, DC1–DC3 and the runtime tick). A fix needs a new task failure code. Recorded as a known limit |
| `configure` (trusted Python) | command | no jsonb read | no | no change |
| DC1 parser `document_bytes(payload)` | HTTP request | the received body | the body is not stored | no change |
| DR3 `RuntimeStore.health` | DR3 | no schedule value | no | no change (E28 tests) |

Structural test: `test_discovery_damage.py` reads the schedule package with `ast`. Each SQL text that selects `document`, `route_authority`, `context` or `*` from a schedule table must run on a cursor with `set_json_loads(marked_loads, …)` or select the column as text, except the two sites above that are named with their reason. The test runs on the code before this fix and finds `tick`.

### 7.3 Step-back note: a reducer branch that clears a fact before the fact it protects is released (IMPLEM-011, IMPLEM-017)

Premise: the save conflict protects one user choice, "keep my edits or load the current version". A branch may clear the conflict only when that choice is completed or replaced. The checker now models the keep-mine choice as a fact (`keep`). The keep-mine choice starts when the user chooses keep mine. The choice ends at load current, at a new conflict, or at the next command. Before the fix, the checker found 978 states that break this rule at depth 10.

| Branch | Clears | Fact that it protects | Released there? | Change |
|---|---|---|---|---|
| `resolveRead` keepMine, save allowed | `conflict` | keep mine | yes: the save is sent | no change |
| `resolveRead` keepMine, save blocked or field errors | `conflict` | keep mine | no | keep the conflict with `keep: true`; the notice shows why |
| `loaded` (no waiting read) | none before | keep mine | yes, when the applied read allows the save | new `release`: end the conflict, base to the read version |
| `resolveRead` loadCurrent | `conflict`, edits | the choice is completed: the read document replaces the edits | yes | no change |
| `resolveRead` reload (conflict of another command) | `conflict` | nothing that is not in the read | yes | no change |
| `command` | `conflict` (before: every command) | a save conflict protects the edits | only by a save | keep a save conflict for activate, deactivate and tick |
| `command` | `recent`, `uncertain` (exact resend) | the unknown result | yes: the same request is sent | no change |
| `apply` | edits, base (clean form only) | dirty edits | a clean form has no edits to protect | no change |
| `dirty` | no stored flag; derived (`isDirty`) | — | — | the checker refuses a `dirty` field |

A stale keep-mine read (an older version than a read that the form already applied) does not release the conflict. The next applied read releases it. The first depth-10 run found this order: a timer read at v3 was applied before the keep-mine read at v2 (live).

## 8. Correction round 1 (S16-r1fix)

### 8.1 Step-back note: a recovery read that `apply` rejects (IMPLEM-011, second correction of the reducer class)

Premise: a DR1 read that is older than the newest applied read (a lower sequence number or a lower version) carries no value that the form may use. This applies to every read purpose. The E90 fix kept the conflict, but it still took the version and the actions from the read that resolved keep mine. The checker exempted recovery reads from the older-read rule, so it could not find this.

| Read purpose | Values of the read before the fix | After the fix |
|---|---|---|
| timer read (no purpose) | `apply` only | no change |
| `loadCurrent` | document and version of the event read | document and version of `next.stored` (the newest applied read) |
| `keepMine` | version and `allowed_actions` of the event read; `current_version` of the kept conflict | `next.stored.version` and `next.allowed` |
| `reload` | none (it clears the conflict of another command) | no change: the newest applied read is at least as new |
| `check` | none (it ends the unknown result) | no change |

Checker: the exemption is removed. For each rejected read, the checker sends the same event again with a different older read (another document, version and action list). It requires the same state and the same effects. R5 and R9 compare with the newest applied read, and load current must take the newest applied read. A table test covers each of the four purposes against a newer read that allows or blocks the save, in both arrival orders (16 rows).

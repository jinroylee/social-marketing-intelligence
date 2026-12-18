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

# S10 plan notes (implementor reasoning; not for the review side)

Contract: `.scratch/pilot-roadmap/contracts/S10-contract.md` (14 ACs, 50 rows). Spec: `implementation-roadmap/specs/10-workspace-and-evidence.md`.

## What I read

- The S10 spec, the S04 spec and `implementation-roadmap/architecture-target.md` §Shared contract.
- The traceability rows PROP-01, PROP-15, UD-01 and UD-03.
- `docs/local-review.md`: Run, Workflow, Routes, and D1–D4 with the inherited-obligation table.
- These AGENTS.md files: `src/smi_review`, `src/smi_review/api`, `src/smi_review/static/client`, `src/smi_campaigns`, `src/smi_ingestion`, `src/smi_ingestion/support`.
- The `/api/v1` code (`codes.py`, `contracts.py`, `router.py`) and the client modules (`api.mjs`, `freshness.mjs`).
- In `CampaignStore`: `list_campaigns`, `read_campaign`, `read_comparison`, `_statuses`, `_purge` and the schema for `comparison_support`.
- In `IngestedEvidence`: `read`, `policy_from_json`/`policy_allows`, `EvidenceSetReader.statuses`, `KnowledgeQueries.statuses` and canonical conflict states.
- The H1 `protected()` list, and the tests that open `GET /` (`tests/test_review.py:169-170`, `:388-394`).
- The control-checkout catalog C1–C7 and lessons IMPLEM-001..020.

No SPEC CONFLICT was found. The spec, the contract and testability can all hold. The open points below are scope and design choices, not contradictions.

## Key findings

1. **No owner ports yet.** S04 left the obligation explicit (LR D4, `api/AGENTS.md`, `static/client/AGENTS.md`): before the first source-bearing response, S10 adds public owner read, expiry and frontier ports, and makes the integration checks unconditional.
   - Today no owner exposes `checked_at`, a frontier or an expiry.
   - `IngestedEvidence.read` returns permission booleans only.
   - `SourcePolicy.expires_at` exists in the stored policy JSON, and `policy_allows` already treats it as a deadline. It is the real dependency expiry S10 can expose.
2. **Two comparison modes.** `frozen_dataset` gets its statuses from `EvidenceSetReader.statuses`. `current_knowledge` gets them from `KnowledgeQueries.statuses`, which calls `IngestedEvidence.read` for each member. Both need the validity port (IMPLEM-016: a second mode means each docs rule names its mode, so row R28).
3. **No paging on the index.** `list_campaigns(actor)` is unbounded and has no cursor. The spec's `campaigns(context, cursor, limit)` needs an owner keyset page. I propose optional keyword-only arguments with unchanged defaults, the same pattern S09 used for `EvidenceStore.expire(limit=None)`. Existing callers (1 app call and 8 test call sites) stay unchanged (row R33).
4. **The detail read is mixed.** `read_campaign` returns `ranking_assessments` and `interpretations` through their owner reads. Those can contain generated or governed copies. A source-free detail must therefore drop them, or partition them out (S10-Q4).
5. **Unreadable stored policy.** `policy_from_json` raises `KeyError` on a missing key, and `_instant` may raise on tampered values. C3.7 requires the public read to return when stored policy JSON is tampered. The validity/inspector path must turn an unreadable policy into an unavailable member (`source_policy_unreadable`). This changes the behaviour only on the S10 path; existing callers stay as they are (rows R18–R20, R34).
6. **Mixed bases.** The candidate body mixes generated judgment text (`reason`) with criterion state. The contract treats the whole body as derived, gated by all of the candidate's support (the existing `read_comparison` rule). Human basis is the exact brief criteria, which is human input and never a source fact.
7. **Protected files.** Updating the AGENTS.md files (spec §Data migration: "Update ... the review owner instructions") is PROTECTED_CHANGE. Retiring the legacy index changes existing tests (TEST_CHANGE/ASSERTION_CHANGE). Both need the owner's exact approval (S10-Q9).

## Design options considered

- **Selection identity:**
  - comparison candidate (chosen, S10-Q1);
  - a namespaced token over candidates, shortlist selections and query members;
  - a raw support reference.

  The candidate is the only unit that today carries observed, derived and human bases together with exact dependencies and existing purge rules. A namespaced token adds kinds that no S10 screen uses.
- **Frontier:**
  - an owner-computed opaque digest of the content-free current state of the exact inputs (chosen, S10-Q5);
  - new persistent policy-revision columns.

  A digest is computed by the owner from the actual state it already locks, so it is not a "fabricated policy revision". Revision columns would add DDL on `source_observations` for every writer.
- **Locale continuity:**
  - a persisted actor-scoped preference (recommended, S10-Q3);
  - a URL-carried `?locale=`.

  The server owns full-page navigation, and legacy HTML links do not carry a query. Patching every link and form action client-side is fragile and touches legacy POST targets.
- **Truncation:**
  - a fixed 100-member bound with exact counts (chosen, S10-Q7);
  - member paging.

  The 100 bound already exists in `IngestedEvidence.read`, and current candidates are far below it.

## Questions for the product owner

**S10-Q1 — What does `evidence(selection_id)` select?**
- (a) A comparison candidate (`comparison_candidates.id`), for both frozen and current-KB comparisons. **Recommended.**
- (b) A namespaced token (`candidate:`, `shortlist-selection:`, `query-member:`), with all three installed.
- (c) A raw support reference (observation + derivation + assertion IDs).

Recommendation (a): it is the only unit with all three bases and existing purge rules, and later specs can add kinds through the same route family.

**S10-Q2 — Which legacy routes does S10 retire after parity?**
- (a) Only the legacy campaign index (`GET /` body `views.home`). It is replaced by the client index, detail and inspector in the shell. `GET /campaigns/{id}`, `/comparisons/{id}` and `/shortlists/{id}` keep their legacy HTML, because their forms belong to S12. **Recommended.**
- (b) Option (a) plus the read-only history panel of `GET /campaigns/{id}`. That page keeps its forms.
- (c) No retirement; only new routes are added. This does not meet the spec's "retire the legacy ... routes this screen replaces", so it would need a decision record.

Recommendation (a): it removes exactly what the new screens replace and leaves the S12-owned forms untouched.

**S10-Q3 — How does the chosen locale survive navigation, and which command does S10 have?**
- (a) A persisted preference. It needs one table `review_locale_preferences(workspace_id, actor_id, locale, version, updated_at)` and the command `POST /api/v1/preferences/locale` with `{request_id, expected_head, payload: {locale}}`. Bootstrap returns the saved locale, and `?locale=` still overrides it for one page. This is the only S10 command, which gives AC11's command clause a real target. **Recommended.**
- (b) A URL-carried `?locale=`. The shell rewrites same-origin links. There is no table and no command, so AC11's command clause would have no S10 command (only the S04 test command).
- (c) No continuity (S04 behaviour). This contradicts the D4 obligation "Keep the locale across navigation".

Recommendation (a): the spec allows "Persist only a locale preference if needed", and it is needed for server-owned navigation. It adds the migration risk flag.

**S10-Q4 — What does the campaign detail read contain?**
- (a) Only the source-free partition: brief history, heads, and comparison and shortlist metadata. Interpretation and ranking outputs are left out, and governed content is reached only through the inspector. **Recommended.**
- (b) The full `read_campaign`, including interpretations and ranking assessments, as one governed envelope with metadata from those owners as well.

Recommendation (a): it keeps the detail source-free and the inspector the single governed surface, as the spec says ("one shared inspector").

**S10-Q5 — How are frontier and checked time built?**
- (a) Each contributing owner returns an opaque digest of the content-free current state of the exact nominated inputs. `checked_at` is the owner transaction's database time, and the envelope frontier is `{owner: digest}`. **Recommended.**
- (b) Add persistent monotonic policy-revision columns (DDL on `source_observations` and the knowledge tables), and use revisions as the frontier.

Recommendation (a): it needs no DDL and uses only state the owners already read under their locks. The client never orders frontiers (LR D4).

**S10-Q6 — What are the index page bounds?**
- (a) `limit` 1–100, default 25, and an opaque base64url cursor over `(created_at, id)`. **Recommended.**
- (b) Offset paging.

Recommendation (a): keyset paging cannot skip or repeat rows under inserts (rows R3–R5).

**S10-Q7 — What is the inspector membership bound?**
- (a) At most 100 members per read, with exact `total_members` and `truncated`. **Recommended.**
- (b) Member paging with a cursor.

Recommendation (a): it reuses the existing `IngestedEvidence.read` bound.

**S10-Q8 — Index parity with the legacy home.** The legacy home also shows "Load your evidence first" from dataset and catalog lists.
- (a) The index includes the source-free `inputs: {dataset_count, catalog_count}`, computed by the existing `list_sets`/`list_catalogs` owners. **Recommended.**
- (b) Drop the guidance.

Recommendation (a): it keeps parity for the legacy-retirement test.

**S10-Q9 — Approval in principle for protected and existing-test edits.** Exact lines and bytes will come at sign-off.
- **Protected (PROTECTED_CHANGE):**
  - `src/smi_review/AGENTS.md`;
  - `src/smi_review/api/AGENTS.md`;
  - `src/smi_review/static/client/AGENTS.md`;
  - `src/smi_campaigns/AGENTS.md`;
  - `src/smi_ingestion/support/AGENTS.md`;
  - `src/smi_ingestion/evidence_sets/AGENTS.md`;
  - `src/smi_knowledge/AGENTS.md`;
  - possibly `tools/check_client.mjs`, if the finite-map discovery of the new view-state and reason maps needs a new shape.
- **Existing tests (TEST_CHANGE/ASSERTION_CHANGE):**
  - `tests/test_review.py:169-170` and `:388-394`, the home-page markers that move to the new index;
  - `tests/client/http-integration.mjs`, if the shell's evidence region changes.
- Options:
  - (a) Approve these files in principle. **Recommended.**
  - (b) Approve only the AGENTS.md updates, and keep the legacy home (this conflicts with S10-Q2 (a)).
  - (c) Ask for a smaller list.

## Lessons applied

- IMPLEM-015: one row per untrusted boundary (HTTP query, path, stored policy JSONB, stored body JSONB, cursor) with the catalog's literal values (R11–R23).
- IMPLEM-020 and C2.8: owner reads with internal caps get rows with more items than the cap (R3, R6, R7).
- IMPLEM-016: the second comparison mode is scoped in docs (R28).
- IMPLEM-017: each AC that states a count or state per call kind maps to rows (AC1→R1–R5, AC6→R6–R7, AC7→R39–R40, R47–R48).
- IMPLEM-014: docs and AGENTS.md sentences change in the same commit set (AC14, R24–R27).
- IMPLEM-010: validation before any owner read (R2, R13).
- IMPLEM-003: new tests run through `tools/check.py`.

## Lane and size

- Lane: full. It needs a public `/api/v1` change, protected AGENTS.md files and conditional DDL.
- Size: the spec says M. I estimate the diff at 1,500–2,200 lines including tests.

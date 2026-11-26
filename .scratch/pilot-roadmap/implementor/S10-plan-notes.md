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

## Round-0 merge (dispatch S10-r0-merge, 2026-11-26)

Inputs: the gap table `reviews/S10-contract-gaps.md` (G1–G27), the DECISION/RULE lines of the gate answers (S10-L, S10-Q1–Q8, S10-Q8b) and of r0a/r0b/r0c (G1–G27 except G19), and `reviews/S10-constraints.md` (copied unchanged into the tree). Result: 14 ACs (numbering kept), 100 rows (R1–R50 revised, R51–R100 new). Q9 (protected and test-edit approval) became the two lists in the Risk-flags section.

### How each decision was applied

- **S10-L** → header "Lane: full"; risk flags now state DDL "Yes".
- **S10-Q1** → Definitions "Selection" (both modes, opaque ID); R93–R95 cover the frozen mode.
- **S10-Q2** → AC13 "Removed/Unchanged"; Out of scope.
- **S10-Q3** → AC10/AC11 locale command, table in Interfaces; R78–R84.
- **S10-Q4** → AC3 "no candidate body, account key, origin …".
- **S10-Q5** → Definitions "Owner metadata" (digest, database time, no frontier table).
- **S10-Q6** → AC1 limit/cursor.
- **S10-Q7** → AC6, counting observations (G3).
- **S10-Q8/Q8b** → AC1 `inputs`; AC9 `campaigns.inputsRequired` on dataset OR catalog zero; R86.
- **G1** → AC4 "Zero members" source-free + view `empty`; `availability` null so the G6 order is not applied vacuously; R51.
- **G2** → AC4 `body_state: withheld_truncated`, AC6 known cost, `inspector.body.truncated`; R6, R7, R53 (with G3), R57.
- **G3** → Definitions "Member"; member entries carry `assertion_ids`/`interpretation_ids` lists, because one observation can have several support rows; R52, R53.
- **G4** → `assertion_ids: []`, no observed item; R54.
- **G5** → member rule (expiry ≤ `checked_at` → `source_policy_denied`); expiries only from policy-permitted members (`available` or `review_required`; "permitted" read as "policy permits display"); R55, R56, R59 (with G6).
- **G6** → AC4 "Availability order"; "blocked" = member `availability: unavailable`; with truncation the order uses returned members only, because members after 100 are never read (AC6); R57, R58.
- **G7** → member rule third step; R60.
- **G8** → whole selection withheld; the per-member synthetic reason is removed (member reasons are now 3), the code moves to `exclusion`; R61, R94.
- **G9** → withheld `data.reason` ∈ {`restricted`, `unavailable`}. G8 asks for the synthetic code as "the reason"; to keep G9's field closed, the synthetic code is the separate `exclusion` key and the view reason is `restricted` (my plan-gate AC9 already mapped synthetic exclusion to `restricted`). R62, R64 (with G10).
- **G10** → AC9 view state 1 `loading`; `invalidated`/`navigation`/`closed` use the unavailable text; error with valid lease keeps values; R63, R64.
- **G11** → withheld `selection` = `{kind, candidate_id}` in every withheld case; R65.
- **G12** → `human.criteria` = human brief criteria; `derived.criteria_profile`; R66.
- **G13** → Definitions "Excerpt bound"; R67. The excerpt length, the flag shape and the value set are open (S10-M1 below).
- **G14** → AC2 `read_campaign_overview`; AC3 uses it; R68.
- **G15** → `unreadable` items with codes `campaign_brief_unreadable`, `candidate_body_unreadable`, `candidate_identity_unreadable`; R21 rewritten (was `review_required`, flagged by the gap table AC9 note), R69, R70, R96. The unpaged `list_campaigns(actor)` keeps its installed behaviour (C6.1, R33).
- **G16** → AC5 port contents and AC7 retention; R71; R18 adds "not purged".
- **G17** → AC1 limit grammar `[1-9][0-9]{0,2}`; R72.
- **G18** → AC4 "Source links"; R73, R74 (R50 kept).
- **G19** (spec, no decision) → R75–R77: index, detail, inspector; text literal, no element or attribute.
- **G20** → AC10 precedence, R78–R80. A preference read failure is treated like an unreadable stored value (English), so bootstrap does not fail on it.
- **G21** → AC10 save/unsaved, AC11 receipt/duplicate/conflict; append-only table with a unique request ID per actor so a replay after newer saves is still a duplicate; R81–R84.
- **G22** → AC13 "Dropped on purpose", AC14 local-review statement; R85.
- **G23** → AC3 `comparisons[].candidates` as `{candidate_id, position}` only (account key and origin are source labels per G11); R87.
- **G24** → AC8 URL scheme; R88, R89.
- **G25** → AC1 past-end cursor, AC9 `campaigns.noMore`; R90, R91.
- **G26** → Definitions "Request time", AC5; R92.
- **G27** → AC7 withheld `unavailable`; R93–R95.

### The 12 ACs the gap table found not testable

- AC3: one rule per action (`revise_brief` ⇔ human actor, from `CampaignStore._human`; `open_planning` always, as the legacy page links it unconditionally; `inspect_comparison` ⇔ a comparison with a candidate); R100.
- AC4: availability order (G6); member = observation (G3); "No authority" now observable (`allowed_actions: []`, no `receipt`).
- AC5: finite must-change and must-not-change lists (R97, R98); "no inferred lease" replaced by the input/output pair R99.
- AC7: partial with the exact present/absent list; the body is withheld whole (installed `read_comparison` rule), so R39 now says all C1 judgments are lost, not only the one that cites M1.
- AC8: URL scheme (G24) and candidate entry point (G23).
- AC9: one view state at a time with precedence by latest outcome; `loading` added; truncation is a body notice, not a view state; R21 no longer uses `review_required`.
- AC10/AC11: command path, payload, values, precedence, receipt, duplicate/conflict.
- AC13: observable parity list; "after the parity test passes" removed.
- AC14: one statement per file.

### Contract choices made while merging (for review)

- Every S10 route (not only governed reads) takes request time from the owner transaction.
- `candidate` without `campaign` in the URL opens the index and the inspector.
- The locale switch replaces an existing `?locale=` value with `replaceState`.
- Body-state precedence `purged` > `unreadable` > `withheld_truncated` > `withheld_member_unavailable` > `withheld_review_required` > `shown`.
- Member precedence: unreadable policy > denied policy > unsupported interpretation > superseded derivation.

### Open points returned as QUESTION

- **S10-M1 (G13)**: the excerpt length E, the shape of the per-value truncated flag, and the values it applies to. Options:
  - (a) E = 2,000 characters; it applies to every source and human text value; each object with a cut value gets `truncated_fields: [<key>, …]`; a response still over 1 MiB keeps the installed 500 `response_too_large`. **Recommended.**
  - (b) the same with E = 500 characters, which also keeps the worst case of `limit=100` index pages under 1 MiB.
  - (c) only source values (`observed[].value`, `locator`) are cut; human brief text stays exact (G12 "exact brief criteria").
- **S10-M2 (G22/AC13)**: the legacy home shows the total campaign count ("Your campaigns N"); with paging, the index has no total. Options:
  - (a) drop it and state it in docs beside the dataset panel. **Recommended.**
  - (b) add a source-free `campaign_count` to the index `data`.
- **S10-M3 (G2/G8)**: for a truncated candidate, do the content-free retention and synthetic states of members after 100 feed the existing purge and the synthetic exclusion? Options:
  - (a) yes: the existing purge and synthetic check use every support row (no value read). **Recommended.** A retention loss on member 101 then purges the body, and a synthetic member 101 withholds the selection.
  - (b) no: only the 100 returned members; the purge for member 101 happens only through other reads.

### Lessons applied

IMPLEM-015 (one row per untrusted boundary: query, path, cursor, stored policy, body, brief document, account key, stored locale, command body — R13–R21, R69–R72, R78–R80); IMPLEM-020 and C2.8 (100-observation cap with the wanted member behind it, R6, R7, R53, R58); IMPLEM-016 and C4.3 (two comparison modes, R28, R93–R95); IMPLEM-017 (each count/state per call kind has a row: R51–R66, R97–R100); IMPLEM-014 (AC14 statements per file); IMPLEM-010 (validation before any owner read, R2, R38); IMPLEM-002 (link check keeps the installed accepted/rejected sets, R50, R73, R74).

## Round-0 follow-up (S10-M1 to S10-M3 answered, 2026-11-26)

Inputs: DECISION/RULE lines of `answers/S10-r0d-ans-decisions.md`; `reviews/S10-constraints.md` copied again (3 more lines). Result: 14 ACs, 106 rows (R101–R106 new; R7, R26, R67 revised). No open point remains.

- **S10-M1** (decision: (a) for detail and inspector, the 500-character cut of (b) for the index) → Definitions "Excerpt bound": 500 code points in the index, 2,000 in the detail and inspector, a `truncated_fields` list of cut keys on each object with a cut value, IDs/codes/enums/dates never cut, the over-1-MiB case keeps `response_too_large` and is documented as a known limit. AC1 item keys allow `truncated_fields`; AC14 local-review statement adds the bounds and the known limit; R26, R67 revised; R101 (boundary 499/500/501 and 1,999/2,000/2,001, CJK and emoji, no split code point), R102 (nested brief objects), R103 (known limit).
  - Choice for review: the length counts Unicode code points (the unit Python `str` slicing uses).
- **S10-M2** (a) → AC1 "`data` has no campaign total"; AC13 parity list no longer has the count and "Dropped on purpose" names both the dataset panel and the count; AC14 statement; R104.
- **S10-M3** (a) → AC6 bullet: the body purge and the synthetic check use every support row, with no value read; AC7 synthetic and retention bullets say "also after the first 100"; R7 second case now `purged`; R105 (synthetic member 101), R106 (retention loss of member 101, then restore).

Lessons applied: IMPLEM-020/C2.8 (the wanted member behind the 100 cap, R105, R106); C2.7 (bound below, at and above, R101); IMPLEM-015 (one row per boundary: index, detail, inspector).

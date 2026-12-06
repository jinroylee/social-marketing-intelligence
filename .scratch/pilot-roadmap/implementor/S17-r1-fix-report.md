# S17 correction round 1 report

## Context

- Ticket: `S17-r1-fix` (harness v2.1 section 4.2, full lane, round 1). Generation `1a05a042635841a6b68b635b5f453d4c`. Branch `integration/pilot-roadmap`.
- Start: the tree was clean. `git merge --ff-only coord/pilot-roadmap` moved it to `162e799`. The code head before this round was `50e5062`. The code head after this round is `29c0fa3`.
- Inputs:
  - `reviews/S17-r1/accepted.md`, with findings C1 to C6;
  - `reviews/S17-r1/candidates.md`;
  - `answers/S17-r1-ans-decisions.md`;
  - `reviews/S17-constraints.md`, with every line applied, including S17-R1-C1, C2, C5 and C6.
- Superseded instructions were not applied: Validator reading B of C1, and the non-zero restart counts of C2.
- Lessons applied (all read from the control checkout):
  - IMPLEM-001: the full suite reruns the earlier rounds' rows (E01 to E59 and GF1 to GF4) at the new head.
  - IMPLEM-003: every test run used the managed wrapper.
  - IMPLEM-014: each docs and AGENTS.md sentence about a corrected behaviour is in the fix commit of that finding.
  - IMPLEM-015: C4 covers each stored column with several wrong shapes (null, array, object, boolean, string, mixed list), not one example.
  - IMPLEM-017: each changed AC clause and contract row has an assertion (see "Contract edits").
  - IMPLEM-020: row E62 uses more IDs than the cap (16,000, 3,000 and 10,001).
  - IMPLEM-022: the expected IDs come from the identity rule (`sha256` of the identity key) or from literal fake IDs, never from the code under test.
  - IMPLEM-023: a normal page and a restart page take their limits from one function, `_Page._limits`.

## Commits

| Finding | Contract commit | Test commit | Fix commit |
|---|---|---|---|
| C1 | `d6bb220` | `89738e5` test(S17): failing regression for S17-R1-C1 | `7e2ba4d` docs(S17): the ordinal-0 read comes before the scan-bound, cursor and branch-ID checks |
| C2 | `cae7fa0` | `967d2d1` test(S17): failing regression for S17-R1-C2 | `f2aa7f9` fix(S17): restart pages report the limits of a normal page of their kind |
| C3 | `5b3e814` | `2065589` test(S17): failing regression for S17-R1-C3 | `5991643` fix(S17): projection_members.actual counts the members after the exact observation filter |
| C4 | `b47773b` | `7fda79e` test(S17): failing regression for S17-R1-C4 | `6a8afa3` fix(S17): stored query JSON with the wrong shape fails the page closed |
| C5 | `cdce15a` | `a9babcd` test(S17): failing regression for S17-R1-C5 | `856ad03` fix(S17): cap the repeated and unavailable ID lists at 2,000 with list_truncation counts |
| C6 | `fd8b2c4` | `ca7d420` test(S17): failing regression for S17-R1-C6 | `29c0fa3` docs(S17): data model states 92 installed tables with one dictionary row each |

Existing-test edits:
- None at the ticket base `d952b3d`. `tests/test_graph_pages.py` does not exist at that base.
- Two edits are to tests of this ticket:
  1. `test_e21_absence_phrases_are_replaced`: the literal `all 88 installed tables` became `all 92 installed tables` in `29c0fa3`. Instruction C6 and the binding rule S17-R1-C6 ("amend the contract row and the test to match") name this edit.
  2. `test_c5_seed_repeated_ids_fit_the_api_response_cap`, from this round, was corrected in `856ad03`. Its worst-case first page now uses `GraphPageBounds(byte_limit=786_432)`, because the cursor binds the bounds. Without this, the next request gave 400 `invalid_request`, which comes from `invalid_graph_cursor`. The assertions did not change.

Failing and passing output is in `implementor/S17-r1-fix-evidence/` (managed runs; each log names its run ID):

| Finding | Before (log, result) | After (log, result) |
|---|---|---|
| C1 | `c1-before.log`: 1 failed (`ValueError: substring not found` on the docs order; the six behaviour assertions before it passed) | `c1-after.log`: 19 passed (C1, E10, E19, E44, E53–E57) |
| C2 | `c2-before.log`: 4 failed (e.g. `scan {'limit': 0}` != `{'limit': 5000}`) | `c2-after.log`: 159 passed (all of `tests/test_graph_pages.py` at that point) |
| C3 | `c3-before.log`: 1 failed (`{'actual': 3} != {'actual': 1}`) | `c3-after.log`: 9 passed (C3, C2, E01, E05, E49/E50, AC8) |
| C4 | `c4-before.log`: 14 failed (TypeError, KeyError, AttributeError leave `page`; the string `unknowns` gave `ok`; HTTP 503; `QueryScope.__init__() got an unexpected keyword argument 'sentinel'`) | `c4-after.log`: 37 passed (C4, C1, E06, E10, E28, E30, E53–E57, G08, AC6) |
| C5 | `c5-before.log`: 2 failed (`assert (500 == 200)`: the API refused the response as too large) | `c5-after.log`: 15 passed (C5, C2, E33, E34, E38, E45, E51, AC2, AC6, GF4). The first run after the fix failed in the test at the worst-case GET (400, see above); the log is the rerun. |
| C6 | `c6-before.log`: 1 failed, 1 passed (`'all 92 installed tables' in ...` is false) | `c6-after.log`: 353 passed (C6, E19–E21, GF2, GF3 and `tests/test_h3_docs_freshness.py`) |

## C1: order of the checks

- Response: the code stays as it is (Answerer S17-R1-C1, reading A). The contract AC1 order and `docs/knowledge.md` ("Validation order") now put the read of seed ordinal 0 after the search lookup and before the scan-bound rule. That read is its synthetic check and the decode of its query-result and member JSON. The text says that a refusal of this read (`synthetic_evidence_excluded` or `stored_state_unreadable`) comes before the scan-bound, cursor and branch-ID checks. `smi_knowledge.queries` did not change.
- Test `test_c1_ordinal_zero_read_precedes_the_scan_bound_rule`:
  - a synthetic search with `scan_bound=1`, an unknown cursor or a wrong `branch_id` gives `synthetic_evidence_excluded` for each;
  - F1 with `coverage` set to a 5,000-digit integer gives the exact 4-key `stored_state_unreadable` result for each of the three requests;
  - `page_rows` does not change;
  - the docs sentence has the new order.
- Class instances: the ordinal-0 read decodes `query_scope`, `coverage`, `unknowns` and the member `versions`. The C1 test uses `coverage`. E53 to E57 cover the other columns on the same read, with no cursor. No other read comes before the scan-bound rule. The search lookup and the decode of `knowledge_graph_searches.scope` were already step 3.

## C2: restart pages report their limits

- Response:
  - New `_Page._limits(seed_pages=None)` returns the seven limits of a seed page or of a branch page. The normal seed page, the normal branch page, the `root_unavailable` page and `_restarted` all use it.
  - `_restarted` takes the limits from its callers (`_seed` and `_branch`) and reports each with `actual` 0 and `reached` false (Answerer S17-R1-C2).
  - Items, `cursor: null`, no new row, `unavailable_ids`, `current_coverage`, statuses and codes do not change.
- Test `test_c2_restart_pages_report_their_limits`, parametrized over `branch_withdrawal`, `branch_expired`, `seed_withdrawal` and `seed_expired`:
  - branch: `scan` 5000, `members` 100, `projection_members` 321, `nodes` 51, `relationships` 1, `work` 5000, `bytes` 8192;
  - seed (F2Lite, `member_limit=1`): `scan` 5000, `members` 1, `projection_members` 1, `nodes` 50, `relationships` 0, `work` 0, `bytes` 262144;
  - each is `{limit, actual: 0, reached: false}`, and the limits equal those of the first page.
- Class instances: the restart has two causes (frontier change and expiry) and two kinds (seed and branch), so there are four instances, all tested. All seven `bounds` keys are checked. The `root_unavailable` branch page now takes its limits from the same function.

## C3: projection count after the exact observation filter

- Response: on a branch page, `bounds.projection_members.actual` is `len(members)`, the list after the cut and after the `observation_ids` filter. That is the list that `_project` and `_frontier` get. `limit` and `reached` did not change. Seed pages, `members.actual` and the frontier did not change.
- Test `test_c3_exact_observation_filter_counts_only_projected_members`:
  - `observation_ids=(O1,)` gives `{500, 1, false}` and `permitted_members == 1`;
  - no filter gives `{500, 3, false}` and `permitted_members == 3`;
  - a filter that removes every member gives `root_unavailable` with `actual` 0.
- Class instances (other counts on a branch page):
  - `current_coverage.permitted_members` and `result_statement.observed_population.permitted_members` already count the filtered list;
  - `members.actual` counts pinned members, as AC7 says, and is unchanged per the instruction;
  - the `root_unavailable` page used the same count and is now tested.

## C4: wrong-shaped stored query JSON

- Response (`pages.py` only):
  - New `_Page._stored` wraps the two owner reads of stored query JSON, `queries.read` in `_display` and `_usable_support` in `_ordinal`. It maps `TypeError`, `KeyError` and `AttributeError` to the unreadable result. The other owner calls keep `_owner`, which maps only decode errors.
  - `_display` also requires that `coverage` is an object and `unknowns` is a list of strings.
  - The `isinstance` filter in `uncertainty` was removed, because `_display` now guarantees strings.
  - Class instance found: the seed continuation rebuilds the S07 scope from the saved ordinal-0 `query_scope` (`_continuation_scope`). A saved key that `QueryScope` does not accept raised `TypeError`. New `_Page._continuation` maps it to the unreadable result.
- `smi_knowledge.queries`, `KnowledgeGraph.read`, `search` and the API code did not change.
- Docs: the `stored_state_unreadable` bullet of `docs/knowledge.md`, the invariant in `src/smi_knowledge/graph/AGENTS.md` (protected path) and the module docstring.
- Tests:
  - `test_c4_wrong_shaped_stored_query_json_fails_closed` has 12 cases:
    - `coverage`: null, `[]`;
    - `unknowns`: null, `true`, `"TAMPER-SENTINEL"`, `[1, "TAMPER-SENTINEL"]`;
    - `query_scope`: null, `[]`, `{}`;
    - O1 member `versions`: null, `[]`, `{}`.

    Each case has a seed page and a branch page, the exact 4 keys, no sentinel and no `alpha-handle`, and unchanged `page_rows`.
  - `..._through_the_route`: `coverage` null gives 200, `source_free`, no frontier and the 4 keys, for seed and branch.
  - `test_c4_unknown_saved_scope_key_fails_the_seed_continuation_closed`: F2Lite, the `query_scope` of ordinal 0 gets a `"sentinel"` key, and the seed cursor gives the 4-key result with no row.
- Class instances checked:
  - `knowledge_graph_searches.scope` already failed closed for null, list and `{}` (the reviewer's control).
  - The manifest `state` has the GF1 shape and bounds.
  - A `query_scope` value that `QueryScope` refuses with `invalid_knowledge_query_scope` keeps the installed mapping to `invalid_graph_cursor`. That mapping is unchanged and is not a wrong-type exception.

## C5: ID-list cap

- Response:
  - `ID_LIST_CAP = 2_000`. `_result` cuts `repeated_entity_ids`, `unavailable_ids.entity_ids` and `unavailable_ids.relationship_ids` to the first 2,000 sorted IDs.
  - Every page has the new key `list_truncation`, with `repeated_entity_ids`, `unavailable_entity_ids` and `unavailable_relationship_ids`, each `{count, truncated}`.
  - The `unavailable_ids` object keeps its two keys, so the existing exact-equality assertions (E34, GF4) still hold.
  - The number comes from the arithmetic: one ID takes at most 67 bytes of JSON (64 characters, 2 quotes, 1 comma), so 2,000 IDs take 134,000 bytes. Items take at most 786,432 bytes, and a seed page has one capped list. That leaves about 128,000 bytes for the envelope and the fixed fields, which take a few kilobytes. A restart page has no item.
  - Docs: the "ID-list cap" paragraph in `docs/knowledge.md` and the route paragraph in `docs/local-review.md`.
  - `api/codes.py`, the client registry, the API `MAX_BYTES`, the item byte rule (KL3) and the oversize rule (G07) did not change.
- Tests:
  - `test_c5_seed_repeated_ids_fit_the_api_response_cap` uses the real `ReviewApp` route and 33 real observations:
    - the reviewer's input gives 200, at most 1,048,576 bytes, `ok`, `nodes == []` and `repeated_entity_ids` equal to the first 2,000 of the 16,000 subject IDs (identity rule), with count {16000, true};
    - worst case (`member_limit=17`, `byte_limit=786432`): the new `big-content` (780,000-character caption) and `big-author` nodes with `bytes.actual > 780,000`, plus 2,000 repeated IDs, in one response of at most 1,048,576 bytes;
    - seed restart after three observations of ordinal 0 are revoked gives 200, at most 1,048,576 bytes, `restart_required`, and `unavailable_ids.entity_ids` equal to the first 2,000 of their 3,000 subject IDs, with counts {3000, true} and {0, false}.
  - `test_c5_branch_restart_caps_both_unavailable_lists`: F1 route; 10,000 fake IDs are added to `seen` and to `seen_edges` (the restart path has only the static bounds, a GF1 known limit), then the issued observation is revoked. The result is 200, at most 1,048,576 bytes, each list equal to the first 2,000 of 10,001 IDs, and counts {10001, true}.
- Class instances: these are the lists on a page that hold a variable number of IDs.

  | List | Bound | Action |
  |---|---|---|
  | `repeated_entity_ids` (seed) | none before | capped, tested |
  | `unavailable_ids.entity_ids` (seed restart) | none before | capped, tested |
  | `unavailable_ids.entity_ids` (branch restart) | none before | capped, tested |
  | `unavailable_ids.relationship_ids` (branch restart) | none before | capped, tested (same object and answer as the entity list) |
  | `unavailable_ids.entity_ids` (`root_unavailable`) | one ID | none |
  | `memberships` (branch) | at most `node_limit` (100) + `relationship_limit` (50) IDs; oversize items count toward these limits in `_walk` | none |
  | `omitted_oversize` (branch) | at most 150, as above | none |
  | `omitted_oversize` (seed) | one ID for each matching entity whose item is more than 786,432 bytes. It does not count toward `entity_limit`. | Not capped: the rule keeps G07 unchanged. Known limit: to pass the response limit, about 3,000 such entities, about 2.4 GB of captions, must be in one ordinal. |
  | `seed_query_results` (branch) | one pair, about 50 bytes, for each pinned ordinal | Not capped (AC8 key, outside the rule). Known limit: about 5,000 pinned ordinals are necessary to add 250 KB. |
  | `nodes`, `relationships` | the byte rule | none |
- The S17-R1-C5 rule names only the repeated and unavailable lists. The two uncapped instances are recorded here for the next round to decide.

## C6: installed table count

- Response:
  - `docs/data-model.md` says "all 92 installed tables".
  - New dictionary rows for `knowledge_query_pages` (in the shared knowledge section) and for `runtime_instances`, `runtime_component_states` and `runtime_maintenance_runs` (new section "Continuous runtime — 3 tables").
  - Class instance: the shared knowledge section heading said 11 tables but had 13 rows. It now says 14, which matches its rows.
  - The ERD already has all 92 tables (checked: 92 of 92 `CREATE TABLE` names have an ERD entity).
  - No schema change.
- Test `test_c6_data_model_count_and_dictionary_match_installed_tables`:
  - the distinct `CREATE TABLE` names of the tracked `src/**/*.sql` (92) equal the dictionary rows, with no repeat;
  - the document states `all 92 installed tables`;
  - each section count in a dictionary heading equals its rows.
- Contract row E21 now says 92 (`fd8b2c4`). `test_e21_absence_phrases_are_replaced` was updated to match (see "Existing-test edits").

## Contract edits (`contracts/S17-contract.md`; one `chore(scratch)` commit for each finding)

| Commit | Change | Assertion |
|---|---|---|
| `d6bb220` (C1) | AC1 order: step 3 now includes the read of seed ordinal 0; step 7 is "the other used seed ordinals"; new sentence that the ordinal-0 refusal comes before steps 4–6 | `test_c1_*` |
| `cae7fa0` (C2) | AC7: a restart page reports the limits of a normal page of its kind, counts 0; new row E60 | `test_c2_*` |
| `5b3e814` (C3) | AC7 `projection_members.actual`: after the cut and the exact filter; row E01 gets the bound and `permitted_members` (its behaviour changed) | `test_c3_*` (the E01 union test is unchanged) |
| `b47773b` (C4) | AC6: wrong shape also fails closed; new row E61 | `test_c4_*` |
| `cdce15a` (C5) | AC2 (`repeated_entity_ids` cap, `list_truncation`), AC6 (`unavailable_ids` cap), AC8 (`list_truncation` key), AC9 (the cap keeps responses under the limit); new row E62; the C8 sentence names E01–E62 | `test_c5_*` |
| `fd8b2c4` (C6) | Row E21: 92 installed tables and one dictionary row each | `test_c6_*`, `test_e21_*` |

Rows whose behaviour a correction changes:
- E01 (C3) is amended.
- E33, E34, E35, E38 and E50 (C2: restart `bounds` now carry limits) have no limit oracle, so their text is unchanged; E60 holds the new oracle.
- E53 to E57 (C4) are unchanged; E61 extends them to wrong shapes.
- E21 (C6) is amended.
- New rows: E60, E61, E62.

## Checks

- `uv run --locked python tools/check.py --static`:
  - default base `HEAD~1` at code head `29c0fa3`: exit 1. The guard stops on `tests/test_graph_pages.py:1257` TEST_CHANGE and `:1261` ASSERTION_CHANGE. That is the E21 literal edit that the C6 instruction names.
  - `--base d952b3d…`: only the two PROTECTED_CHANGE lines. The file is new since the ticket base, so no test diagnostic appears.
  - `--base HEAD` (clean tree, guard empty): exit 0. ruff passed; import-linter kept 11 contracts and broke 0; the documentation links, physical ERD coverage and instruction symlinks passed. Node: 68 tests, 68 pass, 0 fail, 0 cancelled.
  - mypy ran on no changed file at that base, so I also ran `mypy src/smi_knowledge/graph/pages.py tests/test_graph_pages.py`: no issues. `ruff check src tests tools`: passed.
- Recorder (`--base d952b3da4ddb3351559a86db174db381552596ea --label S17-r1-fix`) at `29c0fa3`, managed run `implementor-20261203140342-26707`:
  - exit 1, CHECK_FAILED;
  - record `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/29c0fa3b9fbf-1796274225410106000-9d1b863115b64734adf13d5b9c0e9ef7.json`;
  - diagnostics: only `src/smi_knowledge/graph/AGENTS.md` and `src/smi_review/api/AGENTS.md` PROTECTED_CHANGE.
- Full suite: run `implementor-20261206203949-86313` at `29c0fa3`: 5679 passed, 0 failed, 0 errors, 0 skipped, in 3558.45 s; wrapper exit 0.

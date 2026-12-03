# S17 round 1 — Validator vote (blind third voter)

role: validator · generation: 327859e6c6ce4e39910e0f9a55b6fc01 · dispatch_id: S17-r1-validate · model: claude-opus-5-5

Activation: `pwd` = /Users/makinarocks/smi-h2/sources/validator/327859e6c6ce4e39910e0f9a55b6fc01/tree; `git rev-parse HEAD` = 39e2f5d92e856da2e6296dc18b9eeb144c15f91a (= pinned SHA); `git branch --show-current` = (empty, detached HEAD). Product files equal 50e5062.

Own probes (outside the tree, scratchpad):
- `probe/test_validator_probe.py` (C1, C2, C3, C4), managed run `validator-20261203132941-87357`, `4 passed` (probes print outcomes and assert nothing about compliance). Log: /Users/makinarocks/smi-h2/outputs/validator/327859e6c6ce4e39910e0f9a55b6fc01/runs/validator-20261203132941-87357/stdout.log
- `probe/test_validator_c5.py` (C5), managed run `validator-20261203133009-87974`, `1 passed in 39.84s`. Log: /Users/makinarocks/smi-h2/outputs/validator/327859e6c6ce4e39910e0f9a55b6fc01/runs/validator-20261203133009-87974/stdout.log
- Command form: `PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed validator -- uv run --locked python -B -m pytest -p no:cacheprovider -c pyproject.toml --rootdir . -q -s <probe>`; probes use only public owners and the tracked test helpers (`Builder`, `F1`, `tamper_field`, `page_rows`, `ReviewApp`/`running`/`exchange`).
- C6: `git grep` of `CREATE TABLE` in tracked `src/**/*.sql` at HEAD and at d952b3d; `grep` of `docs/data-model.md`.

Line numbers below are of `src/smi_knowledge/graph/pages.py` at HEAD (= 50e5062).

---

## C1 — ordinal-0 query read precedes the scan-bound, cursor and branch checks

**Vote: PRODUCT DECISION** (if ruled REAL: MINOR). own_repro: true.

Evidence (run validator-20261203132941-87357):
```
C1_SYNTH include_synthetic=False {"scan-mismatch": "error:synthetic_evidence_excluded", "unknown-cursor": "error:synthetic_evidence_excluded", "wrong-branch": "error:synthetic_evidence_excluded"}
C1_SYNTH include_synthetic=True {"scan-mismatch": "error:invalid_graph_page", "unknown-cursor": "error:invalid_graph_cursor", "wrong-branch": "error:invalid_graph_branch"}
C1_SYNTH rows_unchanged True
C1_JSON coverage {"scan-mismatch": "status:stored_state_unreadable", "unknown-cursor": "status:stored_state_unreadable", "wrong-branch": "status:stored_state_unreadable"}
C1_JSON unknowns {... same three: stored_state_unreadable}
C1_JSON query_scope {... same three: stored_state_unreadable}
```
The behaviour is as claimed: `run()` calls `self._display(ordinal 0)` at pages.py:286 (`KnowledgeQueries.read`, which checks the synthetic flag and decodes every column of the result and member rows). This happens before the scan-bound check (:292), the cursor lookup (:301) and the branch check (:309). `docs/knowledge.md:466` gives the order "the scan-bound rule, the cursor, the branch ID, the stored query JSON", and the code does not have that order.

Why this is a product decision: the contract cannot be met as written.
- Step 4 (scan-bound rule) needs the **saved scan bound**. The contract defines it as "the `scan_bound` of the `QueryScope` that `search` pinned for seed ordinal 0", so it is stored only in ordinal-0 `knowledge_query_results.query_scope`. `GraphScope` and `knowledge_graph_searches.scope` do not have it (store.py:24-35, :310).
- Step 5 needs it as well: the cursor binding compares the traversal digest, and that digest includes the effective bounds with `scan_bound` = the saved scan bound. Step 6 (branch ID) also uses that digest.
- "Interfaces touched" says `smi_knowledge.queries` is "called through public `search` (with `QueryScope.continuation`), `read`, `support_references` and `validity` only. No change." Of these, only `read` returns the pinned scope. `read` enforces `synthetic_evidence_excluded` and decodes `coverage`, `unknowns` and member `versions` with `SELECT *` (queries/store.py:139-160).
- So the ordinal-0 `query_scope` variant cannot follow steps 4-6 under any implementation. The coverage/unknowns/versions variants and the synthetic variant can follow them only with a new queries reader, which the contract excludes. AC1's order does not include the synthetic exclusion (E10), so its precedence over AC5 and AC1 refusals is not stated.

Two readings:
- (A) The public ordinal-0 read is part of step 3/4, because step 4 needs the saved scan bound and the queries owner must not change. The code is correct, and AC1's order text and `docs/knowledge.md:466` must say this (doc drift only).
- (B) Steps 4-6 must come before any decode of ordinal-0 JSON and before the synthetic check. This needs a new narrow public reader in `smi_knowledge.queries` (the scope and the synthetic flag only), which the contract's "No change" excludes.

Severity if ruled REAL: MINOR. For real input (synthetic-evidence flag, `include_synthetic=False`), the order of `synthetic_evidence_excluded` is not set by AC1. The only result that contradicts AC1 step 7 literally is unreadable JSON, which needs an SQL tamper, so the input is synthetic (MINOR at most).

**Correction instruction (if accepted).**
- Behaviour, reading A (the only one that agrees with the binding "Interfaces touched"): keep pages.py. Amend AC1's order (owner/contract) and change the sentence at `docs/knowledge.md:466` to: "workspace, the structural rules (no database statement), search lookup (`graph_search_not_found`) and decode of the saved graph scope, the public read of seed ordinal 0 (its synthetic-visibility check and the decode of its query-result and member JSON, which holds the saved scan bound), the scan-bound rule, the cursor, the branch ID, the stored query JSON of the other used ordinals, then expiry and frontier."
- Regression test to commit first: `test_c1_ordinal_zero_read_precedes_the_scan_bound_rule` in `tests/test_graph_pages.py`. Input: (i) `Builder(stack).post([('syn-1','syn-author','Aster')], synthetic=True)`, `search(GraphScope(), HUMAN, include_synthetic=True)`, then `page(..., include_synthetic=False)` with each of `bounds=GraphPageBounds(scan_bound=1)`, `cursor=str(uuid4())`, and `root_id=<seed node>, branch_id='f'*64`; (ii) F1 with `tamper_field(f1,'knowledge_query_results','coverage','9'*5000)` and the same three requests. Expected: (i) `synthetic_evidence_excluded` for each; (ii) the exact 4-key `stored_state_unreadable` result for each; `page_rows` unchanged. Also add a doc assertion that `docs/knowledge.md` names the ordinal-0 read before the scan-bound rule.
- Behaviour, reading B (non-binding; needs a contract change to "Interfaces touched"): add a public queries reader that returns only the pinned `query_scope.scan_bound` and the synthetic flag of one result, call it at step 4, and move `_display(ordinal 0)` after the branch check (:309). The test for (ii) would then expect `invalid_graph_page` / `invalid_graph_cursor` / `invalid_graph_branch` for `coverage`, `unknowns` and `versions`, and keep `stored_state_unreadable` for `query_scope`.
- Scope: reading A changes only docs, the contract and one test; reading B changes `smi_knowledge.queries`, the graph AGENTS.md and the docs. Neither reading changes `KnowledgeGraph.read`/`search` (AC10) or `api/codes.py`.

---

## C2 — restart pages report zero limits

**Vote: REAL, MAJOR.** own_repro: true.

Evidence (run validator-20261203132941-87357; F1, `GraphTraversal(max_hops=3, relationship_limit=1)`, `GraphPageBounds(projection_member_limit=321, byte_limit=8192)`, `evidence.revoke(<observation of the first returned relationship>)`, page with the cursor; then `search(GraphScope(member_limit=1))`, revoke the displayed observation, page with the seed cursor):
```
C2 first bounds   {... "projection_members": {"actual": 3, "limit": 321, ...}, "relationships": {"actual": 1, "limit": 1, "reached": true}, "scan": {"actual": 0, "limit": 5000, ...}, "work": {"actual": 1, "limit": 5000, ...}}
C2 restart restart_required {"bytes": {"actual": 0, "limit": 8192, "reached": false}, "members": {"actual": 0, "limit": 0, ...}, "nodes": {"actual": 0, "limit": 0, ...}, "projection_members": {"actual": 0, "limit": 0, ...}, "relationships": {"actual": 0, "limit": 0, ...}, "scan": {"actual": 0, "limit": 0, ...}, "work": {"actual": 0, "limit": 0, ...}}
C2 seed restart restart_required {"bytes": {"actual": 0, "limit": 262144, ...}, "members": {"actual": 0, "limit": 0, ...}, ... "scan": {"actual": 0, "limit": 0, "reached": false}, ...}
```
Cause: `_restarted` (pages.py:494-501) builds `_bound(0, 0, False)` for six keys, and both callers (`_seed` :375-378, `_branch` :443-446) use it.

Severity: MAJOR. AC7 says "**Every page** returns `bounds` ... `scan`: `limit` = saved scan bound", "`projection_members`: branch page: `limit` = `projection_member_limit`", "`nodes`, `relationships`, `work`: branch page: the `GraphTraversal` limits". AC6 makes `restart_required` a normal page result and gives no exception to this. The restart page reports 0 for each of these limits. The input is real (public producers and `EvidenceStore.revoke`, no tamper) and reachable on every withdrawal or expiry between pages, so this is a wrong result on a reachable covered input.

**Correction instruction.**
- Behaviour (AC7, binding): a `restart_required` page reports the same limits as a normal page of the same kind, with page counts of 0.
  - Branch restart: `scan` = {saved scan bound, 0, false}; `members` and `projection_members` = the values that `_branch` already computes before the manifest check (:437-440); `nodes` = {`traversal.node_limit`, 0, false}; `relationships` = {`traversal.relationship_limit`, 0, false}; `work` = {`traversal.work_limit`, 0, false}; `bytes` = {`byte_limit`, 0, false}.
  - Seed restart (issuing ordinal n, whose projection `_seed` already computes at :373): `scan` = {saved scan bound, inspections of ordinal n from its coverage, actual == limit}; `members` = {saved `member_limit`, pinned members of ordinal n, its `result_limit_reached`}; `projection_members` = {saved `member_limit`, usable members of ordinal n, false}; `nodes` = {saved `entity_limit`, 0, false}; `relationships` and `work` = {0, 0, false}; `bytes` = {`byte_limit`, 0, false}.
  - Implement this by passing the caller's bounds dict into `_restarted` (symbols that exist: `_restarted`, `_seed`, `_branch`, `_bound`, `self.saved_scan`, `self.scope.member_limit`, `self.scope.entity_limit`, `self.bounds.byte_limit`).
- Regression test to commit first: `test_c2_restart_pages_report_their_limits` in `tests/test_graph_pages.py`.
  - Branch input: F1, `t = GraphTraversal(max_hops=3, relationship_limit=1)`, `b = GraphPageBounds(projection_member_limit=321, byte_limit=8192)`, first page with root A1; `f1.evidence.revoke(first['relationships'][0]['support']['observation_id'])`; page with the cursor. Expected: `status == 'restart_required'`; `bounds.scan == {limit:5000, actual:0, reached:false}`; `bounds.members == {limit:100, actual:3, reached:false}`; `bounds.projection_members == {limit:321, actual:2, reached:false}`; `bounds.nodes == {limit:51, actual:0, reached:false}`; `bounds.relationships == {limit:1, actual:0, reached:false}`; `bounds.work == {limit:5000, actual:0, reached:false}`; `bounds.bytes == {limit:8192, actual:0, reached:false}`.
  - Seed input: F1, `search(GraphScope(member_limit=1), HUMAN, request_id='seed-ml1')`, first seed page, revoke its displayed observation, page with the cursor. Expected: `bounds.scan.limit == 5000`, `bounds.members.limit == 1`, `bounds.projection_members.limit == 1`, `bounds.nodes == {limit:50, actual:0, reached:false}`.
  - Near-miss control: the expired-cursor path (E35 setup) gives the same limits.
- Scope: `_restarted` and its two call sites only. Keep no items, `cursor: null`, no new row and `unavailable_ids`. Do not change `current_coverage`, statuses or codes.

---

## C3 — exact observation filter: `projection_members.actual` counts the unfiltered cut

**Vote: REAL, MAJOR.** own_repro: true.

Evidence (run validator-20261203132941-87357; F1, `root_id=A1`, `GraphTraversal(max_hops=3, observation_ids=(O1,))`):
```
C3 projection_members {"limit": 500, "actual": 3, "reached": false} current_coverage {"permitted_members": 1, "unavailable_or_review_interpretations": 0, "unavailable_or_superseded_members": 0}
C3 nodes ['B', 'C1', 'P']
```
pages.py:440 reports `len(kept)` (the usable members cut to `projection_member_limit`), but :433-435 projects and computes the frontier over `members` (after the exact-observation filter).

Reading: the Definitions section defines "Branch projection" as the usable members of the bound ordinals cut to `projection_member_limit`. AC3 then says "Exact `observation_ids` **narrow the branch projection**", and AC7 says "`projection_members` ... `actual` = members in the branch projection". I read the two together: the branch projection is the cut, then the narrowing. The code itself uses this narrowed set as "the members of the branch projection" for the dependency set and frontier (AC6/Definitions "Branch page: the pairs of the members of the branch projection") and for `current_coverage`. Only the bound uses the other set. I considered the reading "Definition only, no filter" and rejected it, because it would also make the code's frontier wrong.

Severity: MAJOR. AC7 "`actual` = members in the branch projection" gives 3 where 1 member is projected. The input is real (unmodified F1 and the public E01 filter path) and reachable on every branch page with an exact observation filter that removes a member.

**Correction instruction.**
- Behaviour (AC3 + AC7): on a branch page, `bounds.projection_members.actual` = the number of members after the cut and after the exact `observation_ids` filter (the `members` list that `_project` and `_frontier` receive). `limit` stays `projection_member_limit`. `reached` stays "the bound ordinals have more usable members than the limit" (`len(usable) > len(kept)`), unchanged.
- Regression test to commit first: `test_c3_exact_observation_filter_counts_only_projected_members`. Input: F1, `page(root_id=A1, traversal=GraphTraversal(max_hops=3, observation_ids=(O1,)))`. Expected: `bounds.projection_members == {limit:500, actual:1, reached:false}` and `current_coverage.permitted_members == 1`. Near-miss control: the same page without `observation_ids` gives `actual == 3`.
- Scope: pages.py:440 only. Seed pages are unchanged (they have no traversal filter). Do not change `members.actual` (pinned members) or the frontier. If C2 is corrected at the same time, a restart page with an observation filter uses the same filtered count.

---

## C4 — wrong-shaped (decodable) stored query JSON escapes the fail-closed boundary

**Vote: REAL, MINOR.** own_repro: true.

Evidence (run validator-20261203132941-87357; F1; each value set with `UPDATE ... SET <column>=%s::jsonb` on ordinal 0):
```
C4 knowledge_query_results coverage null seed => AttributeError 'NoneType' object has no attribute 'get'
C4 knowledge_query_results coverage null branch => AttributeError 'NoneType' object has no attribute 'get'
C4 knowledge_query_results unknowns "TAMPER-SENTINEL" seed => ok ['-', 'A', 'E', 'I', 'L', 'M', 'N', 'P', 'R', 'S', 'T']
C4 knowledge_query_results unknowns null seed => TypeError 'NoneType' object is not iterable
C4 knowledge_query_results query_scope {} seed => KeyError 'max_age_seconds'
C4 knowledge_query_members versions [] seed => TypeError 'list' object is not a mapping
(each also for branch, same outcome)
```
`_owner` (pages.py:221-226) catches only `ValueError`/`RecursionError`. `coverage.get` (:302), `d['unknowns']` iteration (:531) and the loaders in `KnowledgeQueries.read` (`row['query_scope']['max_age_seconds']`, `**selected['versions']`, queries/store.py:155-160) raise. The string case turns stored text into the `uncertainty` list, one character per entry. The `knowledge_graph_searches.scope` control is already fail-closed (pages.py:281-284).

Severity: MINOR. The failing text is AC6 "No driver, loader or projection exception leaves `page`" and S17-G08 "When stored search data cannot be read, the whole page request fails closed with ... `stored_state_unreadable` and shows no stored value". In addition, part of the stored value (the sentinel characters) appears in the result. The input is synthetic: only an SQL tamper can produce these shapes, and no producer writes them. Part of this is PRE-EXISTING: the loader crashes for `query_scope` and `versions` are in `KnowledgeQueries.read` at d952b3d. The page's fail-closed promise and the `coverage`/`unknowns` consumers are new. KL6 (catalog association values) and GF1/KL7 (manifest state) do not cover these columns.

**Correction instruction.**
- Behaviour (AC6/G08/G08b): for any value of `knowledge_query_results.query_scope`, `.coverage` or `.unknowns`, or `knowledge_query_members.versions` of a used ordinal that decodes but does not have the shape the page or its owner loader uses, `page` returns exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`, writes no row and shows no stored value. The route returns HTTP 200 with that `data` and `content_state: "source_free"`.
- Implementation, in pages.py only:
  - (1) In `_owner`, also map the `TypeError`, `KeyError` and `AttributeError` that the stored JSON loaders raise during `queries.read` and `_usable_support` to `_Unreadable`.
  - (2) After each `_display`, check `isinstance(coverage, dict)` and that `unknowns` is a list of `str`; otherwise raise `_Unreadable`.
  - Non-binding: limit (1) to the read calls, so that programming errors in other owner calls still surface.
- Regression test to commit first: `test_c4_wrong_shaped_stored_query_json_fails_closed`, parametrized over `coverage` ∈ {`null`, `[]`}, `unknowns` ∈ {`null`, `true`, `"TAMPER-SENTINEL"`}, `query_scope` ∈ {`null`, `[]`, `{}`} and member `versions` ∈ {`null`, `[]`, `{}`} (ordinal 0 of F1), each for a seed page and a branch page (root A1). Expected: result keys == {search_id, workspace_id, status, checked_at}; status `stored_state_unreadable`; `'TAMPER-SENTINEL'` and `'alpha-handle'` not in the canonical result; `page_rows` unchanged. Add one HTTP case (`served`, `coverage=null`): 200, `data` with exactly the 4 keys, `content_state == 'source_free'`.
- Scope: do not change `smi_knowledge.queries` ("Interfaces touched: No change") or `KnowledgeGraph.read`/`search` (AC10, pre-existing behaviour). Do not add an API code.

---

## C5 — seed `repeated_entity_ids` is outside the byte budget and breaks the API response cap

**Vote: REAL, MAJOR.** own_repro: true.

Evidence (run validator-20261203133009-87974). Input: `Builder(stack, catalog=None)` with 32 observations, each `post` with 500 (content, author, caption) subjects (1,000 selected fields). Observations 16-31 repeat the subjects of 0-15. `search(GraphScope(member_limit=16), SERVER)`, then the seed cursor through the real `ReviewApp` route:
```
C5 ordinal0 nodes 50 cut {'omitted_matching_entities': 15950, 'truncated': True} cursor True
C5 ordinal1 status ok nodes 0 repeated 16000 owner_bytes 1074850 bytes_bound {"limit": 262144, "actual": 0, "reached": false}
C5 http 500 360 {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure'}
```
`repeated` (pages.py:390) and the result (:422) are not charged against any budget. The byte rule covers only items. Another instance with the same root cause, which I checked in the code but did not reproduce: a seed restart lists `unavailable_ids.entity_ids = page_issued − nodes` (:377). `page_issued` includes all cut IDs of the ordinal (here 15,950), so it is also unbudgeted.

Severity: MAJOR. AC9 "every page response, oversize items included, stays at or below the installed 1,048,576-byte response limit" and "Every status ... is HTTP 200" fail: the route answers 500 `response_too_large` and the client cannot read the page. The input is real: public producers, within the documented 1,000-field selection limit, no tamper. It is uncommon, because one ordinal needs about 15,700 repeated entities, which only multi-subject observations reach. So I rate it MAJOR, not BLOCKER: the normal AC9 path passes.

**Correction instruction.**
- Behaviour (binding: AC9 cap and HTTP 200): every seed page response, including a seed restart, fits in 1,048,576 bytes at any `byte_limit` ≤ 786,432.
- AC2 conflict: AC2 asks for the full `repeated_entity_ids` list, and this input cannot satisfy both AC2 and AC9. The list representation needs an owner/contract decision before the fix.
  - Non-binding proposal: cap `repeated_entity_ids` and the seed-restart `unavailable_ids.entity_ids` to a fixed number of IDs, chosen with the item `byte_limit` and the envelope so that the response stays under 1,048,576 bytes (for example 2,500 IDs ≈ 170 KB). Add `repeated_entity_count` and `repeated_truncated` (and the same for unavailable IDs). Document them in `docs/knowledge.md`.
- Regression test to commit first: `test_c5_seed_repeated_ids_fit_the_api_response_cap`. Input: as in the evidence above (32 × 500 subjects, `member_limit=16`, `SERVER`, HTTP GET of the seed cursor page). Expected: HTTP 200, `len(raw) <= 1_048_576`, `data.status == 'ok'`, `data.nodes == []`.
  - Plus a seed-restart variant: the same chain, revoke one observation of ordinal 0 after the first page, then GET the cursor. Expected: HTTP 200, `len(raw) <= 1_048_576`, `data.status == 'restart_required'`.
- Scope: pages.py seed result construction, plus docs for the new fields. Keep `api/codes.py`, `registry.mjs` and the API `MAX_BYTES` unchanged. Do not change the item byte rule (KL3) or the G07 oversize rule.

---

## C6 — `docs/data-model.md:26` states 88 installed tables; the tracked schemas define 92

**Vote: REAL, MINOR (PRE-EXISTING).** own_repro: true.

Evidence:
- `git grep` of `CREATE TABLE` in tracked `src/**/*.sql`, distinct names: HEAD = **92**, d952b3d = **90**.
- `docs/data-model.md:26`: "The diagrams cover all 88 installed tables ... the dictionary explains every table". d952b3d: "all 86 installed tables".
- Dictionary rows (`^| \`name\``) are 0 for each of `knowledge_query_pages`, `runtime_instances`, `runtime_component_states` and `runtime_maintenance_runs` (`knowledge_graph_pages`: 1).
- These tables are installed: `src/smi_knowledge/schema.sql:164` and `src/smi_runtime/schema.sql`; runtime migration at `src/smi_ingestion/cli.py:218-219`.

Severity: MINOR. This is doc drift that misstates installed storage (AC11 "`docs/data-model.md` (ERD, table count, dictionary ...) state the installed ... tables"). The input is real (tracked files). It is PRE-EXISTING: the baseline already had the same four-table gap (86 vs 90). S17 adds two tables and two rows and keeps the gap. E21 sets the literal "88 installed tables" (and `tests/test_graph_pages.py:1261` asserts it), so S17 followed its binding row. A correction needs an E21 amendment.

**Correction instruction.**
- Behaviour: `docs/data-model.md:26` states the count of distinct tables created by the tracked `src/**/schema.sql` files (92 at HEAD), and the dictionary has one row for each, adding the four missing rows. This goes beyond E21's literal and needs the owner to amend E21 first; S17 may defer it as pre-existing.
- Regression test to commit first: `test_c6_data_model_count_and_dictionary_match_installed_tables`. Input: the distinct `CREATE TABLE [IF NOT EXISTS] <name>` names of tracked `src/**/*.sql`. Expected: `docs/data-model.md` contains `all {n} installed tables` with n = that count (92), and a `| \`<name>\`` dictionary row for each name. Update the S17 assertion at `tests/test_graph_pages.py:1261` (a new S17 test, not a baseline test) after E21 is amended.
- Scope: docs/data-model.md and that one doc test only. No schema change.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"PRODUCT DECISION","severity":"n/a (MINOR if ruled REAL)","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```

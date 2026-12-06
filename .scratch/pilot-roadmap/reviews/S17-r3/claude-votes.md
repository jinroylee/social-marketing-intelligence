# S17 round 3 — blind votes (Claude review lead)
Two fresh, independent general-purpose voters per candidate (claude-1, claude-2). Each voter saw only its candidate text from voter-input/<C>.md, with the proposed severities and the severity discussion removed, plus the inputs, REVIEW.md and harness/templates/voter.md. No voter saw another vote, the hunt files, candidates.md or verify-r2.md. Each vote file is copied below verbatim; the originals are in votes/<C>-<voter>.md, and each voter's probes are in votes/probes-<C>-<voter>/.

---

## C1 / claude-1

### Vote C1 — voter claude-1

Vote: REAL
Severity: MINOR

Reasoning: AC9 says every page "answers HTTP 200 at every `byte_limit` from 4,096 to 786,432". S17-R2-C1 says the page response is "always at most 1,048,576 bytes". `pages.py:591` copies `scope.captured_from`/`captured_to` into `result_statement.time_window`. No byte or ID budget counts these fields, and `queries/scope.py:22-26` (`datetime.fromisoformat`) puts no limit on their length. The documented user path, the HTML form POST `/knowledge/graph` (server body limit 1 MiB), accepts a 300,026-byte timestamp and saves the search. With a near-cap item, every page then fails with 500 `response_too_large`. The docs/knowledge.md arithmetic ("every page response ... stays below ... 1,048,576") does not count this field. The input is real because a documented user path produces it, but a 300 KB timestamp is a rare, hostile input. So: MINOR ("wrong result on a rare reachable input"). The partial-correction MAJOR rule does not apply: R2-C1 had tally severity MINOR, and this is a separate echo path, not the ID-list class.

Own probe (full HTTP path: CSRF form POST, then the GET route; my own file):
`PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=$P/tmp $P/test_c1_probe.py -q -s`
(P = votes/probes-C1-claude-1; content caption of 780,000 chars; form kinds=content, entity_limit=1, captured_to = '2099-01-01T00:00:00.' + '0'*N + '+00:00')

Run review-20261207011946-7288 (N=250,000; raw grows by exactly 250,001 bytes, so the field is outside the budget):
```
{"case": "control", "mode": "seed", "byte_limit": 4096, "http": 200, "raw_bytes": 785253, ...}
{"case": "long_to", "mode": "seed", "byte_limit": 4096, "http": 200, "raw_bytes": 1035254, ...}
```
Run review-20261207012005-8224 (N=300,000):
```
FORM long_to stamp_bytes 300026 status 303 location_ok True
{"case": "control", "mode": "branch", "byte_limit": 786432, "http": 200, "raw_bytes": 787015, "error": null, "nodes": 1, "status": "ok"}
{"case": "long_to", "mode": "seed", "byte_limit": 4096, "http": 500, "raw_bytes": 360, "error": "response_too_large", "nodes": 0, "status": null}
{"case": "long_to", "mode": "seed", "byte_limit": 786432, "http": 500, "raw_bytes": 360, "error": "response_too_large", "nodes": 0, "status": null}
{"case": "long_to", "mode": "branch", "byte_limit": 4096, "http": 500, "raw_bytes": 360, "error": "response_too_large", "nodes": 0, "status": null}
{"case": "long_to", "mode": "branch", "byte_limit": 786432, "http": 500, "raw_bytes": 360, "error": "response_too_large", "nodes": 0, "status": null}
```

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C1 / claude-2

### C1 — voter claude-2

Vote: REAL
Severity: MINOR

Reasoning: AC9 says every page answers HTTP 200 at every `byte_limit` from 4,096 to 786,432, and S17-R2-C1 says the page response is always at most 1,048,576 bytes. `pages.py:591` copies `scope.captured_from` and `captured_to` into `result_statement.time_window` with no byte accounting. `GraphScope` → `QueryScope.__post_init__` → `timestamp()` (`datetime.fromisoformat`) puts no length bound on the value. The HTML form POST admits a body of up to 1,048,576 bytes (`server.py:88`). So the input is REAL: it comes through the documented user path (POST /knowledge/graph), with no SQL. I sent it through that real form, not only through `scope_from_form`. With two 400,026-byte timestamps, an ordinary 250,000-character item is enough; no near-cap item is necessary. The route fails closed with 500 `response_too_large`, and no data leaks. The value is a multi-hundred-KB timestamp that only a hostile or fuzzing user would type, so the input is rare: MINOR ("wrong result on a rare reachable input"). The partial-correction rule does not apply because S17-R2-C1 has tally severity MINOR, not an accepted MAJOR.

Evidence (own probe: OUT/votes/probes-C1-claude-2/test_c1_claude2.py). The probe publishes one content item with a 250,000-character caption. Then it does a real HTTP form POST to /knowledge/graph (kinds=content, entity_limit=1, captured_from/captured_to) and a GET of /api/v1/graph/searches/{id}/pages for seed and branch pages at 3 byte limits.
Command (from SOURCE):
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=<probe>/tmp <probe>/test_c1_claude2.py -q -s
Managed run review-20261207012032-9169, literal output:
```
control form_post 303 date_bytes 25 25
control seed 4096 http 200 bytes 255276 error None status ok nodes 1
control seed 786432 http 200 bytes 255279 error None status ok nodes 1
control branch 262144 http 200 bytes 257038 error None status ok nodes 1
long form_post 303 date_bytes 400026 400026
long seed 4096 http 500 bytes 360 error response_too_large status None nodes 0
long seed 262144 http 500 bytes 360 error response_too_large status None nodes 0
long seed 786432 http 500 bytes 360 error response_too_large status None nodes 0
long branch 4096 http 500 bytes 360 error response_too_large status None nodes 0
long branch 262144 http 500 bytes 360 error response_too_large status None nodes 0
long branch 786432 http 500 bytes 360 error response_too_large status None nodes 0
1 passed, 1 warning in 2.29s
```
(The control rows that are not shown are also HTTP 200.)

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C2 / claude-1

### C2 — vote by claude-1

Vote: NOT REAL
Severity (if it were real): MINOR

Evidence (own probe, behaviour reproduces; the cited requirements do not say byte stops set `truncated`):
- Probe: votes/probes-C2-claude-1/test_c2_claude1_probe.py (F1 via public producers, owner `page`, root A1, max_hops=3, byte_limit=4096, follow cursors).
  `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=<probe>/tmp <probe>/test_c2_claude1_probe.py -q -s` (run review-20261207011939-6803):
  PAGE 0 nodes ['C2'] rels 1 bytes {'limit': 4096, 'actual': 2813, 'reached': True} ... cursor True truncated False
  PAGE 1 nodes ['C1'] rels 0 bytes {'limit': 4096, 'actual': 6691, 'reached': True} ... cursor True truncated False
  PAGE 7 nodes [] rels 1 bytes {'limit': 4096, 'actual': 1854, 'reached': False} ... cursor False truncated True
  1 passed
- So the mechanics are as claimed (pages.py:705 computes `truncated` from the `*_limit_reached` traversal keys only), but the last page shows
  `truncated: true` with `cursor: null` (hop limit). `traversal_coverage.truncated` is the installed traversal-bound flag, not a
  "more pages follow" flag; the cursor is that signal. Folding bytes into it would not make it a completeness signal.
- Spec S17 §Owners: "Per-call scan/member/projection/edge/byte bounds are explicit and independently reported." Contract AC7: `bytes.reached`
  = an item was not added because of the byte rule. The byte stop IS reported, independently, in `bounds.bytes.reached: true` (seen above).
- docs/knowledge.md:396 ("each reached bound and the combined `truncated` flag") describes the installed `read` traversal_coverage, right
  after the list of the four GraphTraversal bounds (max_hops, node_limit, relationship_limit, work_limit). The byte bound is a
  GraphPageBounds field, not a traversal bound.
- Contract AC9 (line 139) names truncated (`traversal_coverage.truncated: true` and a cursor) as one observable state, exercised by E36 with
  `relationship_limit=1`; it does not say every cursor page, or a byte stop, must set it. AC3's oracle likewise lists "node, relationship or
  work limit" only, separate from bytes.
- No contract row (E12, E46, E63) requires `traversal_coverage.truncated` on a byte stop.
If the owner wanted `truncated` to mean "page incomplete", that would be a new rule; as written the spec/contract are met.

{"candidate":"C2","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C2 / claude-2

### Vote C2 — claude-2

Vote: NOT REAL
Severity (if it were real): MINOR

#### Reasoning

The behavior reproduces (a byte-only stop gives a cursor, `bounds.bytes.reached: true` and `traversal_coverage.truncated: false`), but the cited requirements do not say that a byte stop sets `traversal_coverage.truncated`.
- AC7 is titled "Per-call bounds reported independently" and defines the byte stop in its own field: `bytes.reached` = "an item was not added because of the byte rule, or actual > limit". `byte_limit` belongs to `GraphPageBounds`, not to `GraphTraversal`.
- `traversal_coverage` is the installed `read` object. Its keys are the four `GraphTraversal` `*_limit_reached` flags. docs/knowledge.md:396 is baseline text (unchanged since d952b3d): "each reached bound and the combined `truncated` flag". The flag combines the bounds that the object reports, and `bytes` is not one of them.
- AC9 lists "truncated (`traversal_coverage.truncated: true` and a cursor)" as one of four states that must be observable. E36 pins it to `relationship_limit=1`, and the implementation satisfies it. AC9 does not say that every cursor page reports `truncated: true`.
- `truncated` is not a completeness signal. The final page of a full walk has `truncated: true` with `cursor: null` (hop bound), as the probe below shows. The AC3 oracle uses `cursor: null` together with the node, relationship and work flags as its completeness test. A client that reads `cursor` and `bounds.bytes.reached` gets correct information. So the claimed "false completeness signal" misreads the flag.

#### Evidence (own probe: OUT/votes/probes-C2-claude-2/test_c2_claude2_probe.py, run review-20261207012306-15201)

PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=$P/tmp $P/test_c2_claude2_probe.py -q -s
Default F1, root A1, max_hops=3, byte_limit=4096:
PAGE 0 n 1 r 1 bytes {'limit': 4096, 'actual': 2823, 'reached': True} cursor True tc {... 'hop_limit_reached': False, 'truncated': False}
PAGE 5 n 1 r 1 bytes {'limit': 4096, 'actual': 3550, 'reached': True} cursor True tc {... 'hop_limit_reached': False, 'truncated': False}
PAGE 6 n 0 r 2 bytes {'limit': 4096, 'actual': 2552, 'reached': False} cursor False tc {... 'hop_limit_reached': True, 'truncated': True}
F1 with a 5,000-char C1 caption (the hunter's input):
BIG 0 ['C2'] r 1 bytes_reached True cursor True truncated False
BIG 7 [] r 1 bytes_reached False cursor False truncated True
2 passed, 1 warning in 2.39s

The stop is reachable on real input, and with ordinary item sizes too. The cursor and `bounds.bytes` report it. `truncated` follows only the `GraphTraversal` limits, as the installed formula and the contract define it. Someone could read the flag as "this page was cut short". That reading would need a contract change (product intent), and the current contract does not require it. A clarifying doc sentence would be at most a MINOR improvement.

{"candidate":"C2","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}

---

## C3 / claude-1

### C3 — voter claude-1

Vote: REAL
Severity: MINOR (synthetic input only: the producer at queries/store.py:111 never writes `interpretation_ids` into `versions`; REVIEW.md caps synthetic-only reproductions at MINOR)

Requirement: contract AC6 says member `versions` that cannot be used must give the 4-key `stored_state_unreadable` result, and "No driver, loader or projection exception leaves `page`" [S17-G08, G08b]. AC9 / S17-G08b requires HTTP 200 with `content_state` `source_free`.
Mechanism: `KnowledgeQueries.read` (queries/store.py:160) applies `**selected['versions']` after `interpretation_ids`, so a stored nested key replaces the column value. `_Page._project` (pages.py:284) calls `_projection` outside `_stored`/`_owner`, and store.py:230-231 iterates and hashes the value. The resulting TypeError leaves `page`.

Own probe: OUT/votes/probes-C3-claude-1/test_c3_vote.py (F1 producers; SQL `versions = versions || jsonb_build_object('interpretation_ids', v)` on the O1 member)
Command: PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=<probe>/tmp <probe>/test_c3_vote.py -q -s   (run review-20261207012225-13787)
Output (literal):
PROBE null seed RAISED TypeError 'NoneType' object is not iterable rows_same True
PROBE null branch RAISED TypeError 'NoneType' object is not iterable rows_same True
PROBE 7 seed RAISED TypeError 'int' object is not iterable rows_same True
PROBE 7 branch RAISED TypeError 'int' object is not iterable rows_same True
PROBE [{"a": 1}] seed RAISED TypeError cannot use 'dict' as a dict key (unhashable type: 'dict') rows_same True
PROBE [{"a": 1}] branch RAISED TypeError cannot use 'dict' as a dict key (unhashable type: 'dict') rows_same True
PROBE "TAMPER-SENTINEL" seed RETURNED ok [...] rows_same True
PROBE "TAMPER-SENTINEL" branch RETURNED ok [...] rows_same True
PROBE_HTTP '' 503 source_free None {'code': 'unavailable', ...}
PROBE_HTTP 'root' 503 source_free None {'code': 'unavailable', ...}
5 passed, 1 warning in 4.82s

Result: confirmed. A projection exception leaves `page` (seed and branch), and the route answers 503 `unavailable` instead of 200 with the unreadable result. No rows are written and no stored value leaks. Silent `ok` for a string value is a weaker variant of the same gap.

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C3 / claude-2

### C3 — voter claude-2

Vote: REAL
Severity: MINOR (synthetic input: SQL tamper of a stored JSON value; REVIEW.md caps it at MINOR. The partial-correction rule needs real input, so it does not apply.)

#### Evidence

Requirement: contract AC6 says member `versions` "that the owner read cannot use" gives the 4-key `stored_state_unreadable` result, and "No driver, loader or projection exception leaves `page`" [S17-G08, S17-R1-C4]. AC9 needs HTTP 200.
Code: `src/smi_knowledge/queries/store.py:160` merges `**selected['versions']` after `interpretation_ids`, so a stored `versions.interpretation_ids` overrides it. `pages.py:_project` (line 284) calls `_projection` outside the `_stored` wrapper. `store.py:230-231` iterates `selected['interpretation_ids']` and does `claims.get(claim_id)`, so a TypeError leaves `page`.
Own probe: votes/probes-C3-claude-2/test_c3_voter.py (F1, real producers; SQL `versions = versions || '{"interpretation_ids": <v>}'` on the O1 member; seed and branch root A1 pages).
Command: PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=$P/tmp $P/test_c3_voter.py -q -s
Managed run review-20261207012149-13010. Literal output:
```
PROBE null seed RAISED TypeError 'NoneType' object is not iterable
PROBE null branch RAISED TypeError 'NoneType' object is not iterable
PROBE null rows_unchanged True
PROBE 42 seed RAISED TypeError 'int' object is not iterable
PROBE 42 branch RAISED TypeError 'int' object is not iterable
PROBE [{}] seed RAISED TypeError cannot use 'dict' as a dict key (unhashable type: 'dict')
PROBE [{}] branch RAISED TypeError cannot use 'dict' as a dict key (unhashable type: 'dict')
PROBE {} seed returned status ok ...
PROBE {} branch returned status ok ...
4 passed, 1 warning in 3.39s
```
I did not reproduce the HTTP 503 myself. An exception that leaves `page` cannot give the required 200 answer, so the AC9 part follows from the above. Rows stay unchanged, so no data is corrupted.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 / claude-1

### C4 vote: claude-1

Vote: REAL
Severity: MINOR

Reason. `pages.py:514` sets `empty` from "no item and no manifest" alone and ignores `cursor` and `work_limit_reached`. Contract AC9 / E36 define `empty` as "root available, no eligible edge" and give truncation as `ok` plus `truncated: true` plus a cursor. `docs/knowledge.md:443` says the same: "a first branch page with no eligible edge". My probe shows a first branch page with status `empty`, a non-null cursor and `truncated: true`, and the next pages of the same branch return eligible neighbours (A1, P). The input is public: F1 built by real producers, `GraphTraversal(max_hops=1, work_limit=1, kinds=...)`. Severity MINOR, not MAJOR. The page still reports `truncated: true` and a cursor, so a client that follows the cursor loses no data. The wrong label needs `work_limit` to run out on filtered or hop-limited edges before the first eligible edge. That is rare at the default 5,000. So this is a wrong result on a rare reachable input, plus doc/contract drift on what the status means.

Own probe: OUT/votes/probes-C4-claude-1/test_c4_claude1.py (owner API; the probe excludes the kind of the first neighbour that the unfiltered order returns)
Command: PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider -c $SRC/pyproject.toml --rootdir $SRC --basetemp=$P/tmp $P/test_c4_claude1.py -q -s
Run review-20261207012254-14709, source_sha 7f6eba911ffa78dcf6b999001e16687ab8367856. Literal output (page: status, cursor, nodes, rels, truncated):
```
control ok ['A1', 'B', 'P'] 3
first neighbour B -> kinds ('account', 'product')
0 empty cursor [] 0 True
1 ok cursor ['A1'] 1 True
2 ok cursor ['P'] 1 True
3 ok cursor [] 0 True
4 ok cursor [] 0 True
5 ok cursor [] 0 True
6 ok None [] 0 False
same filter default work_limit ok ['A1', 'P'] None
1 passed, 1 warning in 2.00s
```
Near-miss control: with the same kind filter and the default work_limit, the first page is `ok` with A1 and P. So eligible edges exist, and the `empty` label on page 0 contradicts "no eligible edge".

{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C4 / claude-2

### Vote — C4 (S17 round 3), voter claude-2

Vote: REAL
Severity: MINOR

#### Reasoning
- Requirement: contract AC9 "`empty` (root available, no eligible edge), truncated (`traversal_coverage.truncated: true` and a cursor)"; docs/knowledge.md:441 "`empty`: ... a first branch page with no eligible edge."
- Emitter: src/smi_knowledge/graph/pages.py:514 `empty = not manifest and not returned_nodes and not returned_edges and not omitted`, used at :517 regardless of `cursor` (:513). `_walk` counts a kind-filtered edge as work (pages.py:663-666), so `work_limit` can be used up before the first eligible edge.
- Result: the first branch page reports `empty` while it has a cursor and `truncated: true`, and later pages return eligible neighbours. Behaviour differs from the documented meaning on real input (F1, public producers, documented traversal keys). No SQL tamper.
- Severity MINOR, not MAJOR: it needs a `work_limit` below the count of filtered/hop-limited edges that come before the first eligible edge (rare at the default 5,000); the cursor and `truncated: true` are still returned, so no item is lost to a client that follows the cursor. It is a misstated status (doc/contract drift) on a rare reachable input.

#### Own reproduction (owner API, F1, root C1, max_hops=1)
Probe: votes/probes-C4-claude-2/test_c4_claude2.py (own code; loops over kinds so the filtered-first case is found each run).
Command: `PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -c $SRC/pyproject.toml --rootdir $SRC --basetemp=$P/tmp $P/test_c4_claude2.py -q -s`
Run review-20261207012332-16200, source_sha 7f6eba911ffa78dcf6b999001e16687ab8367856. Literal output:
```
control ok ['A1', 'B', 'P'] 3
kind=account default_work: status=ok nodes=['A1'] | work_limit=1 page0: status=ok cursor=True nodes=1 truncated=True work={'limit': 1, 'actual': 1, 'reached': True} | later pages nodes=[]
kind=brand default_work: status=ok nodes=['B'] | work_limit=1 page0: status=empty cursor=True nodes=0 truncated=True work={'limit': 1, 'actual': 1, 'reached': True} | later pages nodes=['B']
kind=product default_work: status=ok nodes=['P'] | work_limit=1 page0: status=empty cursor=True nodes=0 truncated=True work={'limit': 1, 'actual': 1, 'reached': True} | later pages nodes=['P']
1 passed, 1 warning in 2.43s
```
Control: with the default work_limit the same kind filter gives `ok` with the eligible neighbour (B or P), so the root has an eligible edge; with work_limit=1 page 0 says `empty` + cursor + truncated and a later page returns that neighbour.

{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C5 / claude-1

### Vote — C5 (S17 round 3), voter claude-1

Vote: REAL
Severity: MINOR (doc drift that misstates behaviour; REVIEW.md scale)

Reasoning: KN §Graph is a touched section (S17 edits :413 and adds "Branch and seed pages"). Catalog C4.3 says that when a
second mode is added, each sentence in a touched section that states an old-mode rule names its mode or carries the
exception; contract AC11 requires KN §Graph to state the installed page bounds. `docs/knowledge.md:368` and `:411` say,
without naming `read`, that the projection has "the existing bounds of 100 members". That holds for `read` (ordinal 0
only), but a branch page projects up to `projection_member_limit` (1–1,000, default 500) over all bound seed ordinals,
and the page carries the `work_limit_excludes_projection_build` limitation that :411 explains. The new subsection states
the real limit, so the harm is a contradiction inside the section, not a wrong code path: MINOR, not MAJOR. Both
sentences are identical at d952b3d (`git show d952b3d:docs/knowledge.md` | grep: lines 368 and 411), so S17 made them stale.

Evidence (own probe, public producers only, fixture F2 of tests/test_graph_pages.py, default GraphPageBounds):
  probe: votes/probes-C5-claude-1/test_c5_probe.py
  cmd: PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../tools/dbtest_lock.sh --managed review -- \
       uv run --locked pytest -p no:cacheprovider --rootdir=. -c pyproject.toml --basetemp=<probe>/tmp <probe>/test_c5_probe.py -q -s
  output:
    PROBE branch seed_pages 3 projection_members {'limit': 500, 'actual': 230, 'reached': False} work {'limit': 10, 'actual': 1, 'reached': False} status ok
    PROBE limitations ['work_limit_excludes_projection_build', 'bounded_published_support', ...]
    PROBE read permitted_members 100
    1 passed
  grep -n "existing bounds of 100 members" docs/knowledge.md -> 368:, 411: (neither names `read` or the page exception)

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C5 / claude-2

### Vote C5 — claude-2

Vote: REAL
Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour"; no wrong result, the page subsection states 1–1,000 correctly)

Evidence:
- `docs/knowledge.md:368` and `:411` at HEAD 7f6eba9 (= a3f8623 for docs) say "existing bounds of 100 members"; neither sentence names `read` or the page exception. Both lines are identical at d952b3d. KN §Graph was touched by S17 (`git diff --stat d952b3d..a3f8623 -- docs/knowledge.md`: 54+/2-; :413 now names `page`). The new subsection says `projection_member_limit` is 1–1,000 (:430). Catalog C4.3 requires that old-mode sentences in a touched section name their mode. AC11 requires KN §Graph to state the installed page bounds.
- :411 is the work-budget paragraph. `GraphTraversal` limits also apply to branch pages (:433), and branch pages carry `work_limit_excludes_projection_build`. So "The projection still has the existing bounds of 100 members" reads as a rule for pages too, and that rule is false.
- Mitigation: both sentences stay true for `read`, which uses ordinal 0 only (the probe shows 100). So the drift is a missing mode qualifier, not a wrong behaviour.

Own probe (public producers only: 130 single-post observations, `member_limit=100`, branch page with default bounds):
`PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=votes/probes-C5-claude-2/tmp votes/probes-C5-claude-2/test_c5_probe.py -q -s`
```
SEEDS [0, 1] BRANCH seed_pages 2
PROJECTION {'limit': 500, 'actual': 130, 'reached': False} STATUS ok
LIMITATION True
READ permitted_members 100
1 passed, 1 warning in 10.28s
```
A reachable branch page projects 130 members (more than 100) with status ok and the work-limit limitation. `read` stays at 100.

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## C6 / claude-1

### C6 — voter claude-1

Vote: PRODUCT DECISION
Severity (if real): MINOR

#### Reasoning

- The behaviour the candidate describes reproduces. A branch page with no `traversal` uses `GraphTraversal()` defaults (50/51), not the saved `neighbor_limit` (pages.py:334). `read` derives its limits from `neighbor_limit` (store.py:390).
- The cited requirement does not cover `page`. docs/knowledge.md:387 says "If a caller omits `traversal`, **the read** keeps … the original `neighbor_limit`". That line was already in the baseline (d952b3da) and describes `read`. The contract (AC1) defines `traversal` for `page` only as "`None` or `GraphTraversal`". Neither the spec nor the constraints say that the saved `neighbor_limit` limits a page.
- Paging does not widen what is reachable. With a derived limit of 1, a caller who follows the cursors still gets the same union. Only the size of each page and the reported limits change.
- Reading 1: `neighbor_limit` is the human's bound for the saved search, so every view, pages included, must use it when `traversal` is omitted. Under this reading the page default overrides human input (REVIEW.md failure class) and the code is wrong.
- Reading 2: `neighbor_limit` is the immediate-neighbourhood bound of `read`. `page` is a separate continuation API with its own per-page `GraphTraversal` limits ("`GraphTraversal` limits apply to each branch page"). Under this reading only the docs need a fix: E19 wants the page subsection to give "defaults", and it does not say what an omitted `traversal` means for a page. That is MINOR doc drift.
- The spec and contract do not settle which reading is meant. If it were real, severity would be MINOR. No AC fails, the union is the same, and the effect is the per-page size and the reported limits.

#### Evidence (own probe)

Probe: `votes/probes-C6-claude-1/test_c6_claude1.py`. It builds F1 through the public producers and runs `search(GraphScope(neighbor_limit=1))`. Roots are A1 (2 incident edges) and B (4 incident edges).
```
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=$P/tmp -c pyproject.toml --rootdir . $P/test_c6_claude1.py -q -s
```
Run review-20261207012612-22150, source_sha 7f6eba9 (traversal dicts shortened to their limits):
```
A1 read {'max_hops': 1, 'node_limit': 2, 'relationship_limit': 1, ...} rels 1 truncated True
A1 page1 rels 2 bounds.rel {'limit': 50, 'actual': 2, 'reached': False} bounds.nodes {'limit': 51, 'actual': 2, 'reached': False} cursor False
A1 walk union rels 2
B read {'max_hops': 1, 'node_limit': 2, 'relationship_limit': 1, ...} rels 1 truncated True
B page1 rels 4 bounds.rel {'limit': 50, 'actual': 4, 'reached': False} bounds.nodes {'limit': 51, 'actual': 3, 'reached': False} cursor False
B walk union rels 4
.  (1 passed)
```

{"candidate":"C6","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

---

## C6 / claude-2

### C6 — voter claude-2

Vote: REAL
Severity: MINOR

Reasoning: reproduced at 7f6eba9. A branch page with no traversal uses `GraphTraversal()` defaults (pages.py:334), while `read` derives limits from the saved `neighbor_limit` (store.py:390). The contract (AC1: `traversal` is "None or GraphTraversal") does not settle which default a branch page uses, so the behaviour itself is a product choice. But E19/AC11 require the page subsection to state its "defaults", and knowledge.md:420-470 never says what an omitted `traversal` means on a branch page, right after :387 says an omitted traversal "keeps ... the original `neighbor_limit`" (for `read`). That is a doc gap a reader can misread. Impact is small: per-page size and reported limits differ; the paged union is unchanged (a page `relationship_limit` is a page size, not a total cap). REVIEW.md: doc drift that misstates behaviour = MINOR.

Evidence (own probe; F1 from tests/test_graph_pages.py, `search(GraphScope(neighbor_limit=2))`, root P with 4 incident edges):
Command:
  PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 .../tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider \
    --basetemp=votes/probes-C6-claude-2/tmp -c pyproject.toml --rootdir . votes/probes-C6-claude-2/test_c6_claude2.py -q -s
Literal output (run review-20261207012528-21437, source_sha 7f6eba9):
  READ traversal {'max_hops': 1, 'node_limit': 3, 'relationship_limit': 2, ...} rels 2 truncated True
  PAGE(no traversal) traversal_limits {'limit': 50, 'actual': 4, 'reached': False} {'limit': 51, 'actual': 3, 'reached': False}
  PAGE pages 1 rels per page [4]
  PAGE(explicit 2/3) pages 2 rels per page [2, 2] limit {'limit': 2, 'actual': 2, 'reached': False}
  1 passed, 1 warning in 1.84s

Fix direction (non-binding): state the branch-page default (GraphTraversal() defaults; saved neighbor_limit not used) in knowledge.md "Branch and seed pages" and local-review.md, or derive it from neighbor_limit if the owner prefers.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

---

## Final votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

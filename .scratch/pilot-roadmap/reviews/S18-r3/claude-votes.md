# S18 round 3 blind votes

Each vote was produced by a separate fresh agent with no inherited context. Voter names are the required harness labels. The lead coordinated and collected votes and did not vote. Agents saw their assigned candidate and neutral inputs, not other votes or hunter debates.

## C1 / claude-1

Vote: REAL. Severity: MAJOR. own_repro=true.
At pinned HEAD 560e3546009ce1631f95d864cb803bcaa43f0309, graph-state.mjs:470–476 ends a policy target without adding its metadata; :459 adds metadata only for outcome.page.
Binding S18-G14 says “a frontier map of all page frontiers”; AC5 R10 requires earliest checked_at, earliest display_valid_until, and one frontier entry for each applied page. S18-G15 lets policy responses end their target successfully, with no metadata exemption.
Independent probe uses the existing serve() world through reducer events: open/header/seed, expand A, expand m, withdraw m, revalidate; separately, apply two A pages, revalidate A page 1, then withdraw before its cursor continuation. PR composition at graph_routes.py:108 and contracts.py:110 supplies governed metadata for these actual policy statuses. This is a documented caller path (E61/E110), not synthetic-only input.
Command: node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C1-1/probe.mjs
Literal output:
```text
{"status":"root_unavailable","replay_ok":true,"expected_checked":"2026-10-01T00:00:00Z","actual_checked":"2026-10-01T00:00:05Z","expected_until":"2026-10-01T00:00:30Z","actual_until":"2026-10-01T00:00:35Z","expected_frontiers":3,"actual_frontiers":2}
{"at_required_deadline":"2026-10-01T00:00:30Z","freshness_available":true}
{"status":"restart_required","replay_ok":true,"expected_frontiers":3,"actual_frontiers":2}
```
The probe connects the root-unavailable aggregate to the real createFreshness implementation with deterministic clocks/timers; it remains available at the required aggregate deadline. The continuation restart probe independently confirms its missing frontier entry. No database/provider/full suite used.

## C1 / claude-2

REAL — MAJOR — own_repro=true
Voter: claude-2; candidate: C1; pinned HEAD verified: 560e3546009ce1631f95d864cb803bcaa43f0309.
Evidence:
- Binding S18-G14 requires the earliest times and “all page frontiers”; AC5 R10 requires one frontier entry for each applied page. E109 permits differing metadata; G15/E110 explicitly apply policy pages during replay. There is no policy-metadata exception.
- At graph-state.mjs:457–480, only outcome.page appends replay.metas; the policy outcome ends its target without metadata. replayEnvelope at :428 therefore computes its minimum and frontier from an incomplete set. The oracle at graph-state-check.mjs:533 explicitly excludes the two policy statuses.
- Real documented path: expand an existing root, then focus revalidation; the owner emits root_unavailable at pages.py:499 and compose_governed wraps it at graph_routes.py:108. The surviving seed remains governed until 00:00:35 instead of the required policy deadline 00:00:30.
- Independent cursor-path restart_required probe first applies two branch pages, replays page 1, then returns restart_required for its cursor: only 2 frontier entries instead of 3. This avoids depending on a first-page restart response.
- Probe uses existing reducer/session and mounted graph harness with real transport/freshness, simulated server/clock; no DB or provider calls. Both tested statuses are real owner outputs. Wrong reachable behavior is MAJOR.
Reproduction: node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C1-2/probe.mjs
Literal output:
```text
{"kind":"reducer","status":"root_unavailable","checked_at":"2026-10-01T00:00:05Z","display_valid_until":"2026-10-01T00:00:35Z","frontier":{"seed:0":{"knowledge":"seed"}}}
{"kind":"mounted","status":"root_unavailable","at":"policy deadline","withheld":null,"nodes":1,"aggregateDeadline":"2026-10-01T00:00:35Z"}
{"kind":"mounted","status":"root_unavailable","at":"seed deadline","withheld":"unavailable","nodes":0}
{"kind":"continuation","status":"restart_required","ok":true,"expectedFrontierEntries":3,"actualFrontierEntries":2,"frontierValues":[{"knowledge":"seed"},{"knowledge":"branch-first"}]}
```

## C2 / claude-1

REAL — MINOR — own_repro=true
Pinned head verified: 560e3546009ce1631f95d864cb803bcaa43f0309.
AC5 R12 explicitly requires entities, then relationships, to apply in page order up to their bounds.
`src/smi_review/static/client/graph-state.mjs:328` and `:335` instead iterate membership ID lists.
Own probe uses public reducer events via Session: open/header/revalidate, expand, then loadMore; no state injection.
With 1,999 held entities and 1,999 relationships, a final page reverses item order relative to sorted membership IDs.
All relationship endpoints were already held before the final page; this does not depend on known issue S18-R2-C6.
Command: `node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C2-1/probe.mjs`
Literal output:
```text
before entities=1999 relationships=1999
{"nodePageOrder":[90002,90001],"keptNodes":[90001],"relationshipPageOrder":[900004,900003],"keptRelationships":[900003]}
{"entities":2000,"relationships":2000,"bound":true,"entityLimit":2000,"relationshipLimit":2000}
```
R12 requires keeping 90002 and 900004; the reducer keeps the later page items instead.
The shared admission function also runs on replay commits (`replaceWithReplay`, line 442).
The population/page boundaries are synthetic, so MINOR under REVIEW.md; no public-owner construction was established.
The module is absent at the baseline (`git cat-file -e <base>:src/smi_review/static/client/graph-state.mjs` failed), so not pre-existing.

## C2 / claude-2

Vote: REAL — MINOR. own_repro=true.
Head: 560e3546009ce1631f95d864cb803bcaa43f0309 (detached branch).
AC5 R12 requires “entities in page order” and then “relationships in page order”.
At graph-state.mjs:328 and :335, admission instead iterates membership ID lists.
The owner separately sorts memberships (pages.py:515–522), while _walk preserves traversal item order (pages.py:629–634).
My synthetic probe uses ordinary open/header/revalidate/expand/loadMore/response events, with 1,999 IDs held in each set and both relationship endpoints held.
Command: node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C2-2/probe.mjs
Literal output:
```text
before entities=1999 relationships=1999
{"pageEntities":[90002,90001],"expectedEntity":90002,"actualEntities":[90001]}
{"pageRelationships":[80002,80001],"expectedRelationship":80002,"actualRelationships":[80001]}
after entities=2000 relationships=2000 bound=true
```
This independently reproduces the claimed ordering defect in both loops; the populations were not produced through an owner/public route, so severity is MINOR.
Both ordinary application (:413) and replay replacement (:442) call this shared admission function.
This is distinct from known S18-R2-C6: all probed relationships have two held endpoints.
Baseline graph-state.mjs is absent (git cat-file -e at 6ae04fc7 fails), so PRE-EXISTING=no.

## C3 / claude-1

Vote: REAL
Severity: MINOR
Own reproduction: true (synthetic reducer events and PR-shaped envelopes; no database or producer reachability claim).
Activation: cwd `/Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree`; HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; branch output empty (detached).
Evidence:
- Contract AC5 R14 replaces the whole target membership on Reload; E108 explicitly says “Load more offered when page 1 has a cursor.” R7 permits continuation with a cursor, no pending read and capacity.
- Independently exercised `open`, header, initial replay, 20 two-page branch expansions, collapse, failed victim replay, and offered Reload. No state injection or mutation.
- The replacement page is uncut: 50 neighbors fit with only 1,874 entity IDs held, one applied page, and no pending read or failure.
- `graph-state.mjs:414` preserves the former `item.bound` during replacement; `pageBound` at :159 then removes Load more and retains the client-bound notice.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C3-1/probe.mjs`
- Literal output (exit 0):
```text
capped held=2000 bound=true
after_failed_replay held=1900 reload=true
after_reload held=1874 pages=1 cursor=second-page bound=true loadMore=false notice=true
```
- Baseline `git show 6ae04fc7:src/smi_review/static/client/graph-state.mjs` fails because the path is absent; this reducer is added in the reviewed range.
- This differs from known S18-R2-C6: the entity cap is reached normally; the fault is retention of an obsolete bound after replacement.

## C3 / claude-2

REAL — MINOR — own_repro=true

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree`; HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; branch output empty (detached).

AC5 R14 requires Reload to replace whole target membership and let users load later pages manually. E108 explicitly requires “Load more offered when page 1 has a cursor”; R7 permits it below client bounds.
At `src/smi_review/static/client/graph-state.mjs:414`, ordinary replacement preserves `item.bound` using `item.bound || admitted.cut`; `pageBound` then blocks Load more and keeps the cap notice.
My independent probe uses only reducer events and test envelope constructors: 24 seed roots, 20 branches of two 50-neighbor pages, one collapse, failed replay, and offered Reload. The new first page holds all 50 entities and 50 relationships, with only 1,874 entities held globally, yet retains the old flag.
Command: `node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C3-2/probe.mjs`
Literal output:
```text
cap held=2000 victim_bound=true
after_collapse held=1900 reload=true
after_reload held=1874 pages=1 cursor=page-2 bound=true loadMore=false notice=true
same_page_via_replay bound=false loadMore=true
```
The last line is a control: replaying the identical uncut page recomputes the flag and restores Load more.
Severity is MINOR because this reproduction constructs synthetic PR envelopes rather than demonstrating production database reachability. The shared ordinary replacement assignment affects seed/branch Reload and null-cursor Retry; the reducer file is absent at the range baseline.

## C4 / claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Activation: cwd `/Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree`; HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; detached HEAD (branch output empty).
- Independently ran the installed `RecentXMapper.normalize` over the documented promotion payload shape and rendered its emitted `author_account.reason` with `graphDisplayAt(GRAPH_DISPLAY.entity.fields.attributes.item, attribute, ['reason'])` in both locales.
- Commands, from the pinned cwd: `/Users/makinarocks/smi-h2/environments/review/1989800833cc4a98ab2d28b78a8e5e5e/bin/python -B /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C4-1/producer.py > /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C4-1/attribute.json`; then `node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C4-1/probe.mjs`.
- Literal successful output:
```text
mapper_field=author_account
mapper_state=not_returned
mapper_reason=source_did_not_return_author
registered=false
en=Unknown value
ko=알 수 없는 값
```
- `graph-display.mjs:9` documents each map as one owner code set; C5.6 requires rendering every code of every owner set in each locale. The reason is a normal installed code, so the unknown-code fallback does not discharge completeness. AC12 supplies the shared display/catalog obligation.
- Reachable through the selected-recent promotion documented at `docs/user-guide.md:964` onward and `docs/monitoring.md:398`. `promotion/store.py:98` installs this mapper; `canonical.py:120–124` stores its reason unchanged; `graph/store.py:246–248` forwards the attribute unchanged. This is a real producer path, not a synthetic-only code.
- `graph-display.mjs:73–77` omits that reason; shared ATTRIBUTE at `:382` affects entity and page node rendering in EN and KO. The main `not_returned` state remains meaningful, limiting the impact to a missing explanation; MINOR is appropriate.
- Baseline has the mapper and lacks `graph-display.mjs`; this consumer mismatch is introduced in the reviewed range. No database/provider/full-suite command was run.

## C4 / claude-2

REAL — MINOR — own_repro=true

Pinned head: 560e3546009ce1631f95d864cb803bcaa43f0309; branch: detached.
Cwd: /Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree.
The graph-display.mjs:9 public contract says each GRAPH_*_TEXT map covers one owner code set.
The installed RecentXMapper emits source_did_not_return_author (mapper.py:26), but GRAPH_ATTRIBUTE_REASON_TEXT (graph-display.mjs:73) omits it.
CanonicalWriter stores field.reason unchanged (canonical.py:120–124), and graph _projection appends the assertion unchanged (store.py:246–248).
This is reachable through the documented selected recent evidence promotion (docs/user-guide.md §18.2); it loses the specific reason while preserving the unknown author state, so MINOR.
The graph display module is absent at baseline 6ae04fc7, confirming the new consumer mismatch is introduced in range.
Independent producer fixture follows tests/test_source_capability_receipts.py:275–277; no database/provider calls.
Probe artifacts: vote-C4-2/produce.py, display.mjs, attribute.json.
Commands (OUT is the assigned S18-r3-review output directory):
`/Users/makinarocks/smi-h2/environments/review/1989800833cc4a98ab2d28b78a8e5e5e/bin/python -B "$OUT/vote-C4-2/produce.py" "$PWD" > "$OUT/vote-C4-2/attribute.json"`
`node "$OUT/vote-C4-2/display.mjs" "$PWD" "$OUT/vote-C4-2/attribute.json"`
Literal output:
```text
producer_reason=source_did_not_return_author
registered=false
en=Unknown value
ko=알 수 없는 값
```

## C5 / claude-1

REAL — MINOR — own_repro=true

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree`; HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; branch output empty.
`docs/local-review.md:636` says “A blank filter sends no key, so the saved default applies.” AC6 instead explicitly injects saved neighbor limits only when both node and relationship limits are blank; AC18/E40 requires the graph documentation to show the new behavior.
Independent probe: `node OUT/vote-C5-1/probe.mjs` uses the real form parser and reducer through open, header, replay, filters and Expand, with saved `neighbor_limit=5`. Literal output:
```text
both_blank_parsed={}
both_blank_request={"root":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","relationship_limit":"5","node_limit":"6","generation":"0"}
node_only_parsed={"node_limit":"8"}
node_only_request={"root":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","node_limit":"8","generation":"0"}
relationship_only_parsed={"relationship_limit":"9"}
relationship_only_request={"root":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","relationship_limit":"9","generation":"0"}
```
Independent Python probe calls public `parse_page_query` with root plus only one limit, without a database. Literal output:
```text
node_only_server_relationship_limit=50
relationship_only_server_node_limit=51
```
The ordinary filter inputs are reachable through the documented UI; fixtures supply only the saved header and seed. The implementation follows AC6, but the new documentation overstates the saved fallback and omits the both-blank injection. Doc drift is MINOR under REVIEW.md. Probe and logs are in `OUT/vote-C5-1/`.

## C5 / claude-2

REAL — MINOR — own_repro=true.

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree`; HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; detached branch (empty branch output).
AC6 explicitly injects saved `neighbor_limit` only when both bounds are blank. AC18/E40 requires the graph documentation to show the new behavior.
`docs/local-review.md:636` instead says “A blank filter sends no key, so the saved default applies.” The added sentence is absent from the baseline in the scoped diff.
Independent commands: `node OUT/vote-C5-2/probe.mjs`; the supplied review virtualenv's `python -B OUT/vote-C5-2/probe.py` (no database access).
Literal output:
```text
both_blank={"relationship_limit":"5","node_limit":"6"}
node_only={"node_limit":"8"}
relationship_only={"relationship_limit":"8"}
node_only_server_limits=node:8,relationship:50
relationship_only_server_limits=node:51,relationship:8
```
Reachable through normal blank filter fields: `parseFilterForm` omits their keys; `expand` and `filters` call `traversalQuery`; the page reader uses the resulting traversal unchanged (`pages.py:334`).
Thus the implementation follows AC6, but the documentation promises the saved default for partial-bound inputs that use server defaults. Both-blank inputs also contradict its no-key claim. This is doc drift, MINOR under REVIEW.md.

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```


## Votes of the extra task S18-r3-vparity (C6 and C7)

See vote-C6-*.md and vote-C7-*.md in this directory.

```jsonl
{"candidate": "C1", "voter": "claude-1", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C1", "voter": "claude-2", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C2", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C2", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C3", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C3", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C4", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C4", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C5", "voter": "claude-1", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C5", "voter": "claude-2", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C6", "voter": "claude-1", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C6", "voter": "claude-2", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C7", "voter": "claude-1", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C7", "voter": "claude-2", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
```

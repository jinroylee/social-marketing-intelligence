# S18 round 3 merged candidates

Five distinct candidates; no duplicate claims across lenses. Verification C1–C4 from round 2 is FIXED and generated no correction candidate. Current IDs below are round-3 IDs. No votes are included in this file.

Decided/known-issue screening: no candidate dropped. C1 brings replay-policy metadata evidence distinct from the ordinary-page correction; C2 and C3 bring ordering/replacement evidence distinct from S18-R2-C6. C4 and C5 have no decided-list overlap. Retired-page parity remains separately assigned.

## Candidate C1

Lens(es): L1. Primary class tag: `spec-intent`. Proposed severity: **MAJOR**.

PRE-EXISTING: **no**. Baseline checked with `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:<path>`; evidence in baseline-checks.md. The affected reducer (and, for C1, its checker) is absent at baseline.

# S18-R3-L1-1

Class: `spec-intent`, `test-gap`. Severity: **MAJOR**.

Location: `src/smi_review/static/client/graph-state.mjs:470` (`replayStep` policy branch); aggregate at `:428`; checker instance `tests/client/graph-state-check.mjs:533`.

Expected: binding S18-G14 requires the replay envelope to contain the earliest `checked_at`, earliest `display_valid_until`, and a frontier map of **all page frontiers**. Contract AC5 R10 repeats one entry for each applied page. E109 explicitly covers different page metadata; E110/S18-G15 say a policy page ends only its own target while the replay continues. None exempts policy metadata.

Actual: only `outcome.page` adds metadata. Applied `restart_required` and `root_unavailable` instead complete their target without adding their metadata. The successful aggregate omits their frontier and can choose a later deadline. The mounted screen continues displaying other targets after the required aggregate deadline. The checker explicitly excludes these statuses from its frontier-count oracle, asserting the implementation's narrower reading.

Input classification: **real documented caller/user path**. Open a search, expand a branch, trigger freshness with focus, and receive a normal PR policy response while the seed succeeds. E109 permits differing metadata and E110 covers policy inside replay. PR wraps both statuses with `compose_governed` (`src/smi_review/graph_routes.py:108`); the owner emits them at `pages.py:499` and `:555`. These bounded probes pass those envelopes through the existing reducer and mounted real transport/freshness harness. No DB/provider was run.

Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l1/policy-meta.mjs
```

Literal output:

```text
{"status":"restart_required","ok":true,"checked_at":"2026-10-01T00:00:05Z","display_valid_until":"2026-10-01T00:00:35Z","frontier":{"seed:0":{"knowledge":"seed-frontier"}}}
{"status":"root_unavailable","ok":true,"checked_at":"2026-10-01T00:00:05Z","display_valid_until":"2026-10-01T00:00:35Z","frontier":{"seed:0":{"knowledge":"seed-frontier"}}}
```

Each policy envelope has `checked_at=00:00:00Z`, `display_valid_until=00:00:30Z`, and frontier `policy-frontier`. Expected: those earlier times and two frontier entries.

Mounted reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l1/policy-screen.mjs
```

Literal output:

```text
{"status":"restart_required","atPolicyDeadlineMs":25000,"withheld":null,"nodes":2,"aggregateDeadline":null}
{"status":"restart_required","atSeedDeadlineMs":30000,"withheld":"unavailable","nodes":0}
{"status":"root_unavailable","atPolicyDeadlineMs":25000,"withheld":null,"nodes":1,"aggregateDeadline":null}
{"status":"root_unavailable","atSeedDeadlineMs":30000,"withheld":"unavailable","nodes":0}
```

The probe loses subsequent network reads after the successful replay. Nodes remain at the policy deadline and disappear five seconds later. `aggregateDeadline:null` reflects the intervening lost poll; the successful aggregate is printed by the first probe.

All instances: replay `restart_required` on seed/branch, including continuation pages; replay `root_unavailable` on branches; their common aggregate minimum/frontier; the checker's exclusion of both. Ordinary policy pages now emit `lease` and are not this failure.

Decided-list relation: **new evidence**. R2 C1 addressed ordinary pages. This is applied replay policy metadata and the binding G14/R10 aggregation rule; it is not the already-corrected ordinary-page reproduction.

## Candidate C2

Lens(es): L1. Primary class tag: `spec-intent`. Proposed severity: **MINOR**.

PRE-EXISTING: **no**. Baseline checked with `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:<path>`; evidence in baseline-checks.md. The affected reducer (and, for C1, its checker) is absent at baseline.

# S18-R3-L1-2

Class: `spec-intent`, `composition-order`, `test-gap`. Severity: **MINOR**, synthetic-only evidence.

Location: `src/smi_review/static/client/graph-state.mjs:328` and `:335` (`admit`).

Expected: contract AC5 R12 requires entities to be admitted **in page order**, then relationships **in page order** with held endpoints. E21/E115 cover bounded admission. The real owner's `nodes`/`relationships` arrays have traversal order (`src/smi_knowledge/graph/pages.py:629`); membership ID lists are separately sorted at `:515` and `:521`.

Actual: `admit` iterates membership ID lists, rather than page-item order. When only one slot remains, it can retain the second page item and discard the first. The existing E21/E115 tests use identical item/membership orders and cannot distinguish the rules.

Input: **synthetic** large fixture using ordinary reducer open/expand/Load more events, then a final page with item order different from sorted membership order. Its whole population/page-boundary setup was not produced through an owner/public route; severity is capped at MINOR. The relationship probe has two held endpoints for every relationship, so this is distinct from known issue S18-R2-C6.

Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l1/page-order.mjs
```

Literal output:

```text
held before entities=1999 relationships=1999
{"pageNodeOrder":[90002,90001],"membershipOrder":[90001,90002],"expectedKept":90002,"actualKept":[90001],"heldAfter":2000,"bound":true}
{"pageRelationshipOrder":[1050000,1049999],"expectedKept":1050000,"actualKept":[1049999],"heldAfter":2000,"bound":true}
```

All instances found: both admission loops; ordinary page application calls this shared function at `applyPage:413`, and replay commits call it at `replaceWithReplay:442`. Thus first/more/retry/reload/filter application and replay commits share the ordering error. This is new ordering evidence, not the decided dangling-endpoint count issue.

## Candidate C3

Lens(es): L3. Primary class tag: `composition-order`. Proposed severity: **MINOR**.

PRE-EXISTING: **no**. Baseline checked with `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:<path>`; evidence in baseline-checks.md. The affected reducer (and, for C1, its checker) is absent at baseline.

## S18-R3-L3-1 — A prior held-ID cut survives an uncut Reload and continues to suppress its next-page control

- Class: `composition-order`.
- Severity: **MINOR (synthetic reproduction)**.
- Location: `src/smi_review/static/client/graph-state.mjs:414`; consumers at `:159` (`pageBound`), `:153` (`offers`) and `:164–166` (`clientBoundNotices`).
- Expected: contract AC5 R14 replaces the whole target membership with Reload page 1, after which the user loads later pages by hand. E108 explicitly requires “Load more offered when page 1 has a cursor.” R7 requires the control when the target has a cursor, no pending read and the client bounds allow one more page. A cut of the previous membership must not continue to suppress continuation after an uncut replacement with available capacity.
- Actual: the replacement page inherits `bound: item.bound || admitted.cut`. After capacity is freed and an offered Reload successfully replaces a previously cut target with an uncut first page, its old `bound` remains true. `pageBound` therefore suppresses Load more despite the new cursor, one applied page and only 1,874 held entity IDs. The client-bound notice also continues to claim a cap at this state. A later successful full replay can repair it; the requested Reload itself does not.
- Reproduction type: **synthetic**. The probe drives the real reducer through its documented events and uses admitted PR-shaped envelopes with 24 seed roots, 20 open branches, 2 pages per branch, 50 neighbors/relationships per page. It does not install those stress rows through the real PostgreSQL producer, so this report makes no producer-reachability claim and caps severity at MINOR. No state is injected or mutated directly.
- Reproduction command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l3/probe-bound.mjs
```

Literal output:

```text
at_cap 2000 victim_bound true
after_collapse_and_failed_replay 1900 reload_offered true
after_reload held 1874 pages 1 cursor next-page bound true load_more_offered false
```

The probe first cuts the second page of its last expanded branch at the entity cap (2,000). Collapsing a different branch frees 100 IDs (1,900). A replay fails the cut branch with the installed `new-human-request` retry kind, so Reload is offered. Its successful uncut page 1 replaces 76 held members with 50, giving 1,874 held IDs, but the old cap flag still wins.

- All instances of this class: the shared ordinary-page replacement path in `applyPage` covers both **seed and branch** targets, for **Reload** and **Retry whose failed cursor is null**. First ordinary reads start with `bound: false`; appended pages appropriately retain a prior cut. `replaceWithReplay` instead recomputes `bound` from the replacement pages (`:438–448`), and `filters` constructs a fresh target (`:634`), so those replacement paths do not have this history-dependent suppression.
- Decided-list comparison: not S18-R2-C6, which concerns relationship IDs with unheld endpoints consuming the relationship cap. Here the held entity cap is reached normally and the defect is its obsolete flag after an uncut replacement. No decided finding asserts this behavior is intended.
- Baseline: the graph reducer did not exist at `6ae04fc7d86b72dc17950848e80fb9cbfa996219` (`git show <base>:src/smi_review/static/client/graph-state.mjs` reports the absent path). The faulty shared assignment is introduced in S18.

## Candidate C4

Lens(es): L4. Primary class tag: `registry-drift`. Proposed severity: **MINOR**.

PRE-EXISTING: **no**. Baseline checked with `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:<path>`; evidence in baseline-checks.md. The graph display module/map is absent at baseline; the installed producer is pre-existing, while this new consumer mismatch is introduced in S18.

# S18-R3-L4-1 — Installed promotion attribute reason is absent from the graph registry

- Class: `registry-drift` (C5.1).
- Severity: **MINOR**.
- Location: `src/smi_review/static/client/graph-display.mjs:73` (consumer map); emitter `src/smi_monitoring/promotion/mapper.py:26`.
- Expected: S18 AC12 requires the visible PR leaves to use their EN/KO catalog texts; the public display-module contract at `graph-display.mjs:9` says each `GRAPH_*_TEXT` map covers one owner code set. Catalog C5.1 requires tracing every emitter and consumer. The installed reason `source_did_not_return_author` should retain its meaning (“the source did not return an author”), like the other installed attribute reasons.
- Actual: `RecentXMapper.normalize` always emits this reason for `author_account`. `CanonicalWriter` stores it unchanged (`src/smi_ingestion/canonical.py:120`–124), and graph projection appends the assertion unchanged (`src/smi_knowledge/graph/store.py:246`–248). The new graph reason map has only `absent_from_snapshot`, `invalid_source_value`, and `missing_stable_id`, so this normal reason shows the generic “Unknown value” in EN and KO. The reason itself is no longer explained.
- Real input: selected recent X promotion is a documented path (`docs/user-guide.md:964`–980; `docs/monitoring.md:398` explicitly says normal publication/query readers consume its support). The probe runs the actual installed mapper and passes its emitted reason to the actual graph display leaf. It requires no database or provider call.
- Reproduction (run from the pinned source tree):

  ```sh
  /Users/makinarocks/smi-h2/environments/review/1989800833cc4a98ab2d28b78a8e5e5e/bin/python -B /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l4/producer.py "$PWD" > /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l4/attribute.json
  node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l4/probe.mjs
  ```

  Relevant literal output:

  ```text
  producer_reason=source_did_not_return_author
  registered=false
  en=Unknown value
  ko=알 수 없는 값
  ```

- Every instance found: one missing code, consumed through the shared `ATTRIBUTE.reason` schema at `graph-display.mjs:382`; this affects both `GRAPH_DISPLAY.entity` and the `page.nodes[]` entity schema, and both locales. Catalog entries are absent from both the EN block near `catalogs.mjs:2141` and KO block near `catalogs.mjs:4530`. `git grep` across the tracked emitters found no other reachable missing attribute reason; `parent_support_purged` is emitted only by the purge path and is not claimed here.
- Decided-list overlap: none.

## Candidate C5

Lens(es): L4. Primary class tag: `doc-drift`. Proposed severity: **MINOR**.

PRE-EXISTING: **no**. Baseline checked with `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:<path>`; evidence in baseline-checks.md. The inaccurate blank-filter sentence is added in the scoped diff and absent from the baseline graph section.

# S18-R3-L4-2 — Blank-filter documentation promises the saved default in a case that uses 50

- Class: `doc-drift` (C4.1, C4.8).
- Severity: **MINOR**.
- Location: `docs/local-review.md:636`; corresponding code `src/smi_review/static/client/graph-state.mjs:66`–68 and `src/smi_knowledge/graph/store.py:64`.
- Expected: S18 AC18/E40 says the graph docs describe the new behavior. The binding AC6 qualifies saved neighbor defaults: they are injected only when **both** `node_limit` and `relationship_limit` are blank.
- Actual: the changed documentation states, “A blank filter sends no key, so the saved default applies.” With a saved `neighbor_limit=5`, entering `node_limit=8` and leaving `relationship_limit` blank sends no relationship key and uses the server `GraphTraversal.relationship_limit=50`, not the saved 5. With both blank, the client actually sends explicit keys 5 and 6. Thus the sentence misstates both the request and the fallback users can expect.
- Real input: this is an ordinary filter-panel input on a valid saved search, not a synthetic malformed state. The reducer probe follows open/header/replay, filters, and Expand. The server probe uses the real public page parser.
- Reproduction: run `node .../l4/probe.mjs` as above, then:

  ```sh
  /Users/makinarocks/smi-h2/environments/review/1989800833cc4a98ab2d28b78a8e5e5e/bin/python -B -c 'import sys; sys.path.insert(0,"src"); from smi_review.graph_routes import parse_page_query; p=parse_page_query({"root":["0"*64],"node_limit":["8"]},{"search_id":"11111111-2222-4333-8444-555555555555"}); print("server_relationship_limit="+str(p["traversal"].relationship_limit))'
  ```

  Relevant literal output:

  ```text
  both_blank={"relationship_limit":"5","node_limit":"6"}
  node_only={"node_limit":"8"}
  user_path_branch_query={"root":"a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","node_limit":"8","generation":"0"}
  server_relationship_limit=50
  ```

- Every instance found: the saved-default claim is at `docs/local-review.md:636`. The sibling partial-input case also applies to a blank node limit when only relationship limit is filled (server default 51 instead of saved neighbor limit plus one). `graph.mjs:106` describes only the form parser, which correctly returns no key, and is not another instance of the saved-default claim.
- Decided-list overlap: none; implementation follows AC6, and the finding asks only that the documentation state that rule.

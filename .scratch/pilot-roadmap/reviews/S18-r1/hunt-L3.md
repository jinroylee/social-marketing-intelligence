## S18-R1-L3-1

- Class: composition-order
- Severity: MAJOR
- Locations: `src/smi_review/static/client/graph-state.mjs:522`, `:570`, `:443`, `:587`.
- Expected: AC5 F10 ends when "every replay read of every target applied, ignored as a policy end (R10) or failed"; R10 says "The replay continues and ends when every target has ended." R15 permits filters to supersede branch reads and replace their memberships. AC7 requires the shared freshness triggers to revalidate the remaining open graph.
- Actual: Collapse and Filters remain offered during replay. Both abort a branch's replay read and delete/replace its target, but neither removes or ends its entry in `replay.targets`. After all remaining reads answer successfully, that old entry still has `done:false`. `finishReplay` cannot settle; the shared freshness read remains pending and further focus/timer triggers do not read. This stalls revalidation until an unrelated ending event, such as the preceding lease expiring and withholding the graph. This can unnecessarily remove the screen even though all its remaining reads succeeded.
- All instances found: (1) collapse a branch whose replay read is pending; (2) apply filters while any branch replay read is pending, including an unchanged filter digest. Both target mutations omit replay reconciliation.
- Reproduction is a real offered user path, driven through the tracked mounted-screen harness: real `graph.mjs`, API transport, shared inspector and `createFreshness`; the harness delays the existing model fixture's ordinary branch response. No invented reducer state or unproducible value is used. No actual browser or database is claimed.
- Probe: `node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L3.mjs`

Literal relevant output:

```text
screen collapse {"offered":true,"replayPending":true,"unfinishedTargets":1,"extraPagesOnNextFocus":0}
screen filters {"offered":true,"replayPending":true,"unfinishedTargets":1,"extraPagesOnNextFocus":0}
```

## S18-R1-L3-2

- Class: composition-order
- Severity: BLOCKER
- Locations: `src/smi_review/static/client/graph-state.mjs:257`, `:375`, `:422`, `:430`, `:547`.
- Expected: S18-A02 requires that a governed withdrawal removes affected nodes immediately and that stale pages do not merge. AC5 R9: "No later response of an older generation adds a removed ID back." E69 explicitly requires: restart removes n, then a late older page containing n is ignored. R9 applies removals to "every membership and every governed value at once"; it also removes an unavailable root from all memberships.
- Actual: `removeIds` edits only applied target pages, not buffered `replay.targets[*].pages`, and it records no cross-target removal barrier. A sibling target's already computed response remains admissible because its pending token and own generation still match. It can restore just-removed governed nodes. Likewise a buffered replay page can restore an unavailable branch root after another replay target's `root_unavailable` response removed it. This also restores governed labels/support and makes the selected inspector available again.
- All instances found: (1) pending ordinary sibling branch response delivered after a cursor `restart_required` removal; (2) earlier buffered replay pages committed after a sibling replay's `root_unavailable` removal. Both are shown independently below. The ordinary path restores n and m; the replay path restores m.
- New evidence relative to decided GF1/GF11: these are cross-target response/buffer interleavings after the policy removal has already succeeded, not the decided behavior of replacing the policy target's own membership or allowing superseded ordinary reads to finish.
- Reproduction uses the tracked `Session` and `serve` fixtures without altering an envelope or injecting state. Real reachable input: overlapping branches and delayed successful PR responses computed before withdrawal, followed by ordinary policy responses computed after withdrawal. For (1), expand A, start its Load more, start B, compute B's response, withdraw support, deliver A's cursor restart, then deliver B's older response. For (2), apply both pages of A and expand its hop-2 root m; replay, buffer A's first page and compute its second response before withdrawal, withdraw support, deliver m's root-unavailable page, then deliver A's delayed page. No DB/browser execution is claimed.
- Probe: the same `node .../probe-L3.mjs` command above.

Literal relevant output:

```text
sibling after policy {"nVisible":false,"mVisible":false}
sibling after older response {"nVisible":true,"mVisible":true}
replay after root policy {"nVisible":true,"mVisible":false,"bufferedM":true}
replay after buffer commit {"nVisible":true,"mVisible":true,"replayPending":false}
```

## S18-R1-L3-3

- Class: behaviour-change
- Severity: MINOR
- Location: `src/smi_review/static/client/graph-state.mjs:325`.
- Expected: AC5 R8: "The control is `retry` when the retry kind is `same-read`, and `reload` for each other retry kind (S18-G16)." The installed PR mapping (`graph_routes.py:100`) and new GR1 mapping (`:203`) both emit `not_found` with `same-read` for an unknown/foreign search.
- Actual: `errorRetry` adds an undocumented exception for `not_found` and offers Reload. The real reachable unknown-search deep link therefore lacks the specified Retry control. Both operations happen to reread the header, so this is a minor recovery-contract mismatch rather than a data-loss claim.
- All instances found: GR1 missing-search failure and PR missing-search failure, both through `errorRetry`. `tests/client/graph-state.test.mjs:120` explicitly expects the undocumented exception and therefore cannot detect it.
- Reproduction: the same probe sends the exact real GR1 `not_found`/`same-read` envelope to a pending header token; no fabricated state or synthetic-only producer value.

Literal relevant output:

```text
not_found same-read {"retry":false,"reload":true}
```

## Scope and probes

- Read the spec, approved contract, binding constraints, neutral handoff, decided list, check record, contract gaps, harness rules/catalog and applicable tracked AGENTS files. Reviewed the complete named range's changed-file list and owner/route, old-route retirement, shared entry/inspector, state/layout/screen lifecycle and existing-test diffs against the base. Read the old `search` implementation and enumerated its existing tests/callers plus `graph.read`'s tool caller; the unchanged owner `read`/`page` bodies and PR parser/handler remain outside the product diff.
- Inspected combinations of filters, replay, collapse, pending normal reads, reference membership, root values, generations, selection/geometry, client page/entity/relationship bounds, default traversal limits, transport failures and freshness settlement. Examined the checked model's event/offer/oracle composition and the existing E66/E67/E69/GF11 tests; those tests do not cover the cross-target interleavings above.
- Ran focused existing checks: `node --test --test-name-pattern='E69|E67|E66|GF11|E119|AC2' tests/client/graph-state.test.mjs tests/client/graph.test.mjs` → literal summary `tests 8`, `pass 8`, `fail 0`.
- Ran tracked-path `git grep` for S18, retired `graph_views`/POST routes, absence/future wording and stated old/new numbers across docs and implementation-roadmap; inspected docs-test kept-snapshot reasons. No additional stale-prose candidate is claimed. Compared edited existing graph journey tests and route counts with the base; no additional unapproved regression is claimed.
- `probe-L3.mjs` exits 0 on pinned HEAD and emits the literal outputs above. No source write, full suite, DB command, live provider call, credential read or forbidden role file was used.

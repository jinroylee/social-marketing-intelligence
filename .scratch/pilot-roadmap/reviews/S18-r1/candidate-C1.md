# C1 — Replay strands removed or replaced targets

Baseline check: The graph reducer/screen do not exist at the baseline (git show exit 128). These replay interleavings have no baseline path.

Decided-list check: No decided item permits orphan replay targets. GF11 addresses abort rules; GF15 addresses successful replay errors. The new evidence is offered Collapse/Filters leaving F10 pending with zero reads.

### Evidence S18-R1-L1-1

- Class: spec-intent, test-gap (C6.13).
- Locations: `src/smi_review/static/client/graph-state.mjs:522` (collapse), `:570` (filters), `:448` (finishReplay), `:587` (subsequent trigger ignored).
- Input: **real**. Collapse and Apply traversal filters remain offered during a focus/timer replay (AC15 explicitly preserves these controls). A slow branch answer is a normal network ordering.
- Expected: AC5 F10/R10 and S18-G15 require the replay to finish after its targets have finished; AC7 requires subsequent focus/timer revalidation through shared freshness. R13/AC15 allow Collapse and Filters while revalidating.
- Actual: both handlers abort an in-flight replay request and delete/replace its target, but leave its `replay.targets[oldKey].done` false. After every remaining request answers there are zero pending reads, yet F10 remains. Future freshness triggers start no read, and Expand/Load more/Retry/Reload remain suppressed. The screen can recover only through an unrelated lifecycle change such as eventual lease expiry; it does not finish this successful read cycle.
- Every confirmed instance: (1) collapse the branch whose replay answer is pending; (2) change filters while an open branch replay is pending, replacing its key. The same filter values also abort and replace that pending target without completing its replay entry.
- Test gap: the R10 oracle in `tests/client/graph-state-check.mjs` checks completion effects only if `before.replay !== null && after.replay === null`; it has no oracle for a replay with no pending/in-flight read and an unfinished orphan entry. Thus the all-green checker does not establish this F10 end rule.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs replay
```

Literal output:

```text
collapse offered= true
{"action":"collapse","inflight":0,"pending":0,"replay":true,"unfinished":1,"result":null}
next trigger read count= 0
filters offered= true
{"action":"filters","inflight":0,"pending":0,"replay":true,"unfinished":1,"result":null}
next trigger read count= 0
screen collapse offered= true branch replay pending= true
{"pending":0,"replay":true,"nextFocusReads":0,"expandAvailable":false}
```

The last two lines exercise `mountGraph`, real API transport, shared freshness, and the offered list-row Collapse button. The earlier lines exercise both reducer handlers independently.

### Evidence S18-R1-L3-1

- Class: composition-order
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

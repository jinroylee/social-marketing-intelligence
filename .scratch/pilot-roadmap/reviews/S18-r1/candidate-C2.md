# C2 — Older sibling or buffered replay pages restore policy-removed IDs

Baseline check: graph-state.mjs is absent at the baseline (git show exit 128).

Decided-list check: New cross-target and buffered replay evidence, beyond GF1 own-target replacement and GF11 superseded-read abortion. No decided item permits removed IDs returning.

### Evidence S18-R1-L1-2

- Class: spec-intent, test-gap (C6.12/C6.13).
- Locations: `src/smi_review/static/client/graph-state.mjs:542` (per-target response match), `:375`–`:381` (page admission), `:257` (removal has no protection against outstanding sibling values).
- Input: **real**. Open A, start B, hold B's response that was computed before revocation, withdraw shared support, then Load more A. This is the documented overlapping-branch and out-of-order-response user path; the probe uses `serve`'s own withdrawal and cursor `restart_required` behavior, with no invented policy response.
- Expected: spec §Failure and recovery: “Policy response removes forbidden values immediately. Out-of-order, cancelled and expired-cursor results cannot repopulate them.” AC5 R9 requires immediate global removal; E69 requires a later older page containing n to be ignored. G9's separate generation counters must also hold.
- Actual: A's cursor response removes n and m, but the pre-withdrawal B response still matches B's pending token/generation, so it merges n/m and their relationships back into `visible(state)`. Policy increments only A's generation; B has no record that its values have since been forbidden. The canvas, list and inspector all read this restored visible map.
- Every confirmed instance: shared node n and shared branch-root candidate m both return from the older sibling first page. The admission path is shared by normal first/Load more/retry/reload responses; the demonstrated failure requires only a sibling first page, not a fabricated replay or malformed state.
- New evidence relative to the decided stale-page cases: existing E69/E107 tests supersede the *same* target (or explicitly change filters), so token/generation matching rejects its old page. This probe leaves the sibling read current while a real cursor policy response removes its shared entities. None of GF1–GF15 decides that this restoration is allowed.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs withdrawal
```

Literal output:

```text
n after real-world restart= false
n after old B first page= true
m after old B first page= true
```

### Evidence S18-R1-L3-2

- Class: composition-order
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

# C2 — Successful recovery loses the root of a still-open detached branch

Lens: L1. Tag: spec-intent. Proposed severity: MAJOR. PRE-EXISTING: no.
Baseline check: both graph client modules are absent at 6ae04fc7; entry.mjs mounts no graph screen.
- Class: `spec-intent`, `composition-order`; severity: **MAJOR**.
- Location: `src/smi_review/static/client/graph-state.mjs:662`, `:497`, `:501`; supporting owner behavior: `src/smi_knowledge/graph/pages.py:629` (`_walk` returns newly reached neighbors rather than the root).
- Expected: AC5 R1 / S18-G10 and E105 keep an open branch's root visible after its ancestor branch collapses. AC5 R9 correctly clears values during withholding; R10 and AC7 then recover the governed view after a successful revalidation. Keeping the branch open must not strand its still-permitted root after the lease recovers.
- Actual: expand A, expand its hop-2 entity m, collapse A, withhold, then successfully revalidate. `withhold` clears m's sole governed value (`rootValue`). Recovery restores a null root value only if some replayed page contains m's entity value. The remaining m branch returns q and the m–q relationship, not m's value. Seed has no m. F9 ends with `replayResult.ok === true`, but m remains absent, its relationship cannot draw, and its still-open branch has an unavailable root. Further replay of the same remaining targets cannot restore m.
- Real input: precisely the documented E105 exploration followed by the documented AC7 withheld/recovery sequence. The committed model world is used; its branch-root omission matches `_walk` in the real owner. No state injection or damaged stored data is needed.
- Reproduction command:

```sh
node /Users/makinarocks/smi-h2/outputs/review/a0ad4755c73242d4896e64165c8148be/dispatches/S18-r2-review/probe-L1-recovery.mjs
```

Literal output:

```text
before {"m":true,"q":true,"branches":1}
withheld withheld
recovered {"withheld":null,"m":false,"q":true,"branches":1,"rootValue":null,"replay":true}
```

- All instances: every open branch whose root is retained solely by its `rootValue`, after the membership that originally supplied that value has gone (ancestor collapse or replacement), goes through the same unconditional root clearing and conditional recovery. The same code handles all F9 reasons (`withheld`, `expired`, `invalid_metadata`, `unavailable`). Roots still present in a replayed seed or sibling page recover and are the near-miss class.
- Decided-list relationship: new event-pair evidence, distinct from accepted C1 (replay entries never finish) and C2 (removed IDs return). Here replay completes successfully and a permitted root fails to return.

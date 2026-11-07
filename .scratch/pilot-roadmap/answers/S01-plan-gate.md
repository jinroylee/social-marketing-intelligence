# S01 plan-gate decisions

Reviewed the [questions](S01-plan-gate-question.md), [S01 spec](../../../implementation-roadmap/specs/01-stable-verification-clock.md), briefing, development contract, and relevant source/test clock boundaries.
The Implementor reports an unbounded real-PostgreSQL inventory of 903 tests, with 902 passed and one clock-aging failure. This review does not independently rerun that inventory or approve implementation results.

## 1. Shared UTC clock and autouse datetime binding

DECISION: approve with constraints.
Test-only binding is compatible with S01 and avoids introducing a production clock API solely for fixtures.
Autouse binding can hide clock disagreements or prevent elapsed-time behavior from being exercised unless the binding and advancement are explicit.

Implementation constraints:

- Capture one real aware UTC session base before patching; apply the configured day offset once, then create an independent mutable clock per test. Do not freeze the suite permanently on an old calendar date.
- Use existing public `clock=` injection where available. A reviewed, explicit allowlist may bind remaining module-local `datetime` inputs, including query freshness, source policy/dependencies, and accounting admission. No automatic scan-and-patch of loaded modules or global standard-library replacement.
- Preserve datetime construction, parsing, timezone semantics, and existing type checks. Restore bindings after each test, including exceptional exits, and preserve deliberate test-local overrides and explicit owner clocks.
- Patch only time inputs. Never replace freshness calculations, policy predicates, admission decisions, source availability, query results, or other business outcomes.
- Keep a narrow unbound/default-clock contract check and public-operation checks that advance time across eligibility boundaries. Binding a clock must not make time-dependent negative tests inert.
- Preserve intentional disagreements between clocks. In particular, `SourceDependencies.reconcile` uses the later of supplied time and ingestion wall time; aligning defaults must not remove coverage of that conservative rule.
- Threads and reconstructed owners must see the intended test clock. Subprocess/CLI tests do not inherit pytest monkeypatches; retain their actual clock boundary and do not describe them as controlled-shift evidence unless that boundary is explicitly controlled.

## 2. Fixed calendar scenarios and the +90-day subset

DECISION: approve with constraints.
Schedule accounting days, DST transitions, and historical windows can require exact calendar instants rather than relative dates.
The shifted run proves resilience only when its behavioral inputs and the clocks deciding their eligibility actually move.

Implementation constraints:

- Preserve explicit calendar/DST assertions and their controlled instants. Bind all relevant owners for those scenarios without silently changing the scenario to the session date.
- Convert all identified wall-clock-sensitive fixture categories, including currently passing ones. Fixing only the single failing test does not satisfy S01's conversion scope.
- Register `clock_sensitive` and record collected node IDs, base/shift, commands, counts, and coverage mapping. Both normal and +90-day runs must collect a nonempty meaningful subset.
- That subset must exercise public fresh/stale/unknown capture behavior, retention/expiry, rolling seven-day acceptance/rejection, and active/inactive accounting admission with counted external calls.
- Shift relative captures, deadlines, window anchors, accounting bounds, and relevant attestations consistently by exactly 90 days. Preserve offsets and negative outcomes. Do not count unchanged historical cases or merely renamed markers as shift proof.
- Include observable before/after boundary behavior, not just successful setup under a frozen clock. Keep real wall-clock execution deadlines and concurrency coordination independent.

## 3. Controlled expiry advancement and PostgreSQL now()

DECISION: approve with constraints.
Advancing Python time makes source/KB lifecycle tests deterministic while retaining their independent public reads.
PostgreSQL expiry must still execute against its own real clock.

Implementation constraints:

- Replace expiry-wait sleeps with deliberate advancement beyond the deadline, followed by the same independent source/publication/query reads and permanent-withholding assertions after permission or clock recovery.
- Do not replace synchronization sleeps, process-liveness waits, transport deadlines, backoff, or monotonic timers with wall-clock advancement.
- For database-clock expiry fixtures, use SQL-relative past/future intervals and leave production SQL untouched. Ensure both Python and database eligibility conditions have the intended relationship even when the Python base is shifted.
- Do not change PostgreSQL server time, schema defaults, retention policy, or expected expiry outcomes. `EvidenceStore.expire` must still exercise its real SQL `now()` predicate.

## Acceptance-criteria coverage and required refinements

The five proposed criteria cover S01-A01 through A05 without weakening them, provided the constraints above are incorporated.

| Criterion | Required clarification or evidence |
| --- | --- |
| A01 | Retain the complete original no-`--maxfail` inventory, failing node ID/classification, exact command, exit code, and counts. Newly exposed non-clock failures remain owner issues, never masked or silently excluded. |
| A02 | Entirely unchanged `src/` is compatible and stricter than the spec's ban on policy-constant changes. Keep it as the intended scope, not a reason to fake a clock boundary; if a genuine production defect prevents correctness, report it and revise the gate before source changes. |
| A03 | Add the explicit category mapping, shifted-input evidence, and nonempty normal/+90-day commands above. Widening accounting periods or retaining only fixed historical clocks is insufficient. |
| A04 | Preserve original negative assertions and add explicit fresh/stale/unknown capture results through public query and assistant journeys. Neither ingestion/publication time nor the helper may make old or unknown captures fresh. |
| A05 | Require an actual exit-0 shared check against real PostgreSQL with no new skips/xfails, deselection, or removed assertions used to hide failures. Remove the documented limitation only afterward; document the helper, shift/selection command, exact unbounded inventory command, and actual result. |

Changing expected timestamp literals to equivalent helper-derived values is permitted. Weakening semantic assertions, thresholds, source-policy guards, or negative cases is not.
Keep unrelated non-clock fixes outside S01. Coordinate any inclusion of coordinator-owned orchestration state with its owner; this gate authorizes no edits to that file.

ESCALATE: none. These are test-boundary decisions within the accepted S01 scope; no paid calls, browser permission, product-policy amendment, or human usefulness verdict is required.

PLAN APPROVED WITH CONSTRAINTS

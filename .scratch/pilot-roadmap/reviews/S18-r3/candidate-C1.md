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

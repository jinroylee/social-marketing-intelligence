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

## Other probes and verification

- Read the scoped product changes in the owner/client responsibilities, including the existing caller contracts affected by `search` → `save` + `read`, the shared inspector additions, `createDisplay`, `entry.mjs`, and the new `freshness.shorten` path; compared changed shared implementations against `git show 6ae04fc7...:<path>` / the range diff.
- Inspected filter/default composition, target page caps, replay replacement, collapse and filter changes during replay, root-value precedence and policy-removal barriers.
- Searched tracked docs/planning/client instructions for S18, graph future/target/absent language and repeated client limits. The traceability/spec planning-snapshot exceptions are explicit; no additional stale-prose candidate.
- Focused command (exit 0): `TMPDIR=<OUT>/l3 node --test --test-skip-pattern='default profile|mutation' tests/client/freshness.test.mjs tests/client/workspace.test.mjs tests/client/graph.test.mjs tests/client/graph-state.test.mjs`; log `l3/focused-node-filtered.log`: **164 passed, 0 failed**. The first unfiltered invocation accidentally included the default checker; it was terminated before its mutation stage and no checker result is claimed. It was not rerun.
- No database tests, live providers, source writes or retired-page parity hunting.

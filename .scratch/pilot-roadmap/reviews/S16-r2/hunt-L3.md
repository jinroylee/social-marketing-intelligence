## S16-R2-L3-1 — The unchanged Python configure interface changes which refusal wins

- Class: `behaviour-change` (validation ordering); severity: **MINOR**.
- Location: `src/smi_tasks/schedules/__init__.py:212`, reached by `configure` at line 228.
- Expected: contract AC1 says “The owner `configure` does not change”; E43 requires existing `configure` callers' behavior and rows to stay as at the base. With otherwise valid top-level fields, an unknown timezone and an invalid keyword, the baseline public Python `configure` raises `invalid_keyword_schedule_timezone`. The new fixed keyword-before-timezone order is specified for **DC1**, rather than for this retained Python interface.
- Actual: `_validate` now calls `field_valid('keywords', ...)` before checking the timezone, so the same `configure` call raises `invalid_keyword_schedule`. This is a refusal-result regression; neither version writes anything.
- Input: **real**, through the public Python `configure(document, actor, expected_version=...)` documented in `docs/tasks.md:323`. The probe executes the actual baseline and head `configure` and `_validate` functions, with the actor/authority boundary stubbed; refusal occurs before any database access.
- Relationship to decisions: not C1–C7 and not a repeated decided point. S16-G2's DC1 error order is accepted and is not challenged here.
- Baseline: **not pre-existing**. `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:src/smi_tasks/schedules/__init__.py` checks the timezone before iterating the keyword entries. The head moves keyword validation into its preceding `all(field_valid(...))`.
- All instances: the one shared `_validate` ordering at line 212 affects `configure(..., live=False)` and `configure(..., live=True)`. It applies to an unknown timezone combined with any per-keyword failure: item shape, key, query, subject IDs, duplicate key or duplicate normalized query. The top-level keyword type/count and numeric/time failures already precede timezone at the base and are unaffected. DC1 has its own intended parser order; the read predicates consume only validity and are not additional refusal-result instances.
- Reproduction:

```sh
python3 -B /Users/makinarocks/smi-h2/outputs/review/d61a7a7daef64a1d9e0e619f2f67a450/dispatches/S16-r2-review/l3-probes/composition.py
```

Literal relevant output (`l3-probes/composition.log`):

```text
configure invalid timezone + invalid key: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure invalid timezone + invalid query: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
configure invalid timezone + invalid subject_ids: base=invalid_keyword_schedule_timezone head=invalid_keyword_schedule
```

## S16-R2-L3-2 — The new DR3 documentation promises a different instance selection and cap

- Class: `doc-drift` (stale limit/order prose); severity: **MINOR**.
- Locations: `docs/local-review.md:402`; `src/smi_runtime/AGENTS.md:15`.
- Expected: contract AC2 says DR3 uses the existing `RuntimeStore.health(now)` projection and preserves that owner's keys/behavior. E14 expressly preserves running-first selection. Documents should describe that rule: every running instance first, then the newest other instances to fill the 20-instance target; more than 20 running instances all remain selected (subject to the separately registered response byte budget).
- Actual: both new statements say DR3 shows “the newest 20 instances.” The owner does not select strictly by newest time and does not impose a hard cap of 20: `src/smi_runtime/store.py:148` uses `(running + others)[:max(INSTANCE_LIMIT, len(running))]`. The API delegates to this projection at `src/smi_review/schedule_reads.py:283`.
- Input: **real**, obtainable through repeated/parallel `LocalRuntime.start` calls. `src/smi_runtime/runtime.py:144` holds a lock per generated instance ID, not a global 20-instance limit. A single older running instance plus 20 later stopped instances already contradicts “newest”; 21 concurrently running instances contradict the hard number. The probe executes the actual owner `health` method with stored-row I/O stubbed, without a database connection.
- Relationship to decisions: this is **new evidence beyond C7**. C7's correction correctly moved `instance_count()` to its own read; this finding concerns the separate, retained “newest 20 instances” claim in the corrected sentence. The count ownership finding is not repeated. No change to the established owner selection rule is requested.
- Baseline: the selection rule already existed and is intentionally preserved. The two inaccurate DR3 statements are newly introduced in this range: baseline `docs/local-review.md` has no DR3 row, and baseline `src/smi_runtime/AGENTS.md` has no S16 sentence.
- All instances: the two introduced “newest 20 instances” claims above. `docs/user-guide.md:131` also contains the older “up to 20” wording, although it correctly names running-first ordering; that cap wording is **pre-existing**, not a separate introduced candidate. `git grep -n -E 'newest 20 instances|20 instances|running instances|instance.*limit' -- docs implementation-roadmap src/smi_runtime tests/test_runtime_health.py tests/test_discovery_docs.py` found no other equivalent introduced selection claims.
- Reproduction: the same no-database command above, with literal output:

```text
DR3 owner projection with 21 running instances: instances=21 running=21
DR3 owner projection with 20 newer stopped + 1 older running: instances=20 first=old-running last=new-stopped-18
```

## Focused checks and probe record

- Read all specified neutral inputs, the harness/catalog and L3 brief. Compared changed schedule, allowance, task, runtime and composition interfaces with their baseline callers/consumers using `git diff`, `git show` and scoped `git grep`.
- `node --test --test-name-pattern='older recovery|R1 and R6|R3:|R9:|E97|E96' tests/client/schedule-form.test.mjs`: **4 passed, 0 failed**, literal transcript in `l3-probes/form-focused.log`.
- `node --test tests/client/discovery.test.mjs`: **26 passed, 0 failed**, literal transcript in `l3-probes/discovery.log`.
- `python3 -B .../l3-probes/composition.py`: completed with the five literal lines quoted above; source and full output retained under `l3-probes/`.
- Searched ticket/future/legacy-route prose and changed bounds/defaults in `docs/`, `implementation-roadmap/` and owner AGENTS files. The explicitly decided planning-snapshot statements were not reported.
- Used the staged full-suite/check evidence; no suite, shared check, database or provider call ran. `git status --short` remained empty.

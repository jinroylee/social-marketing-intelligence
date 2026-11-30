# L2 hostile-input findings

Pinned source: `d35567f99e07a1f7f70777a8ec5543f133148f74`. One candidate, additional evidence for the already PARTIAL round-1 C2; no independently new defect class. No source writes, provider calls, full-suite run, skipped tests or unwrapped database commands.

## S11-R2-L2-1 — malformed source timestamps escape the first-emission frontier wrapper

- Class: `hostile-input` (C3.5), class F.
- Severity: **MAJOR**, retaining accepted C2's original severity for this additional first-emission instance.
- Current locations: `src/smi_ingestion/adapters/keyword_fixture.py:147` and `:158`; propagation boundaries `src/smi_ingestion/runner.py:232` and `src/smi_tasks/worker.py:481`; underlying parser `src/smi_ingestion/adapters/local.py:16`.
- Expected: contract **AC8, Run checkpoint**, as amended by S11-R1-C2/C3, requires the collector's ranked selection to reach the run on failures at the first emission or first save, with all remaining candidates omitted `not_collected_run_failed`, no extra request or record, and a recorded task selection. AC7's failure omissions and binding S11-HG1/G17 require the same durable closure. R96 is the new class-F row; this is another first-emission input in that class.
- Actual: the rank-1 source record can have `captured_at: []` or `source_as_of: []` (also object, integer or boolean). Ranking succeeds; then `parse_time` calls `.replace` on that value. The new wrapper excludes `AttributeError`, as do the runner's collector exception boundary and the worker's failure boundary. `run_one` raises; the task remains `collecting`, its run remains `running`, no checkpoint selection was saved, and task selection is `not_started`.
- Input classification: **real** by REVIEW.md's definition. `offline-keyword-json` is a documented local file acquisition path. `discovery_setup` writes an ordinary corpus/manifest in the exact shape the installed collector reads; this test changes one JSON field in that source corpus before admission, pins its actual digest, and submits through the ordinary approved-task path. No stored row is hand-installed, no collector or parser is patched, and all workers/collectors/runner/evidence stores are real. The route's evidence is intentionally marked synthetic by product policy; that does not make a malformed operator corpus unproducible by a documented caller.
- Decided-list/new-evidence status: verification C2 is PARTIAL, not FIXED. This report adds a **first-emission `AttributeError`** instance to its already established first-save filesystem error. It does not re-report a FIXED item or assert that the underlying parser exception was introduced by S11.
- PRE-EXISTING attribution: **yes for the parser exception**. Executing the collector loaded from `git show 8ca1200f9ac2098316669ce05de2df552e58cfb8:src/smi_ingestion/adapters/keyword_fixture.py` reproduces the identical exception. The new S11 obligation is the durable ranked-selection frontier for failures at first emission; the correction added the wrapper but leaves this exception outside it. The lead should merge this evidence into C2 rather than count an unrelated new regression.

### Independent reproduction

OUT = `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review`.

Probe: `OUT/test_l2_hostile.py`. It changes source position 2 (rank 1) in the standard corpus, then uses `setup`, `admit` and the real `work` helper. It catches the escaped exception only to read and print the resulting durable state, then asserts that no exception escaped and selection was recorded.

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -s -p no:cacheprovider -c pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/l2-db-tmp /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/test_l2_hostile.py
```

Lease was explicitly granted by the lead before this command and explicitly released after it. Managed log: `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/runs/review-20261130162611-66046/stdout.log`.

Literal emitted output (pytest's leading `F` progress markers omitted):

```text
MALFORMED_TIMESTAMP captured_at list escaped= AttributeError: 'list' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP source_as_of list escaped= AttributeError: 'list' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP captured_at dict escaped= AttributeError: 'dict' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP source_as_of dict escaped= AttributeError: 'dict' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP captured_at int escaped= AttributeError: 'int' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP source_as_of int escaped= AttributeError: 'int' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP captured_at bool escaped= AttributeError: 'bool' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
MALFORMED_TIMESTAMP source_as_of bool escaped= AttributeError: 'bool' object has no attribute 'replace' task= collecting selection= not_started run= {'status': 'running', 'checkpoint': {'index': 0}, 'records_used': 0, 'requests_used': 0}
E       assert "AttributeError: 'bool' object has no attribute 'replace'" is None
8 failed, 1 warning in 4.86s
```

The sole warning was `PytestConfigWarning: Unknown config option: cache_dir`, because the wrapper provides a redirected cache option while this invocation disables the cache provider. Exit 1; all eight parametrizations ran.

Independent baseline control, using the real baseline source without a worktree or source edit:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/c413dd54f87a44a9878b181ae1e17dbd/bin/python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/l2_baseline_probe.py
```

```text
BASELINE captured_at AttributeError 'list' object has no attribute 'replace' frontier= None
HEAD captured_at AttributeError 'list' object has no attribute 'replace' frontier= None
BASELINE source_as_of AttributeError 'list' object has no attribute 'replace' frontier= None
HEAD source_as_of AttributeError 'list' object has no attribute 'replace' frontier= None
```

All demonstrated instances: both source-record timestamp fields (`captured_at`, `source_as_of`), each with list, object, integer and boolean values. Both are parsed at the same statement and bypass the same three exception boundaries. The primary live collector does not parse these source fields, so it is not included in this instance list. A separate restart was not run; no claim of a tested restart is made.

## Other probes

`OUT/l2_pure_probe.py` runs real policy/rank/projection helpers and a real API router/workspace/source-capabilities composition with a source-free readiness callable. It covers Unicode version labels and hostile route IDs (mixed CJK/Latin, NFC/NFD accents, full width, case-fold differences, emoji, whitespace, exclusion/negation strings), ID prefix/suffix near-misses, 65/10,000-character paths, forbidden queries, all policy keys with wrong types/empty/large inputs, UTC overflow times, exact bucket floors at years 1/1969/1970/2026/9999 for widths 1/7/30/366, engagement 0/10**18/10**18+1/10**19 round-trip, and individual rank-member tamper values (both signs of 5,000-/4,300-digit integers, 10**400, 1e400, nesting 5,000/10,000, lists, objects, booleans and invalid UTC strings). No database or provider is touched.

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/c413dd54f87a44a9878b181ae1e17dbd/bin/python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/l2_pure_probe.py
```

```text
PASS 268 pure hostile-input checks: policy, Unicode labels/IDs, dates/buckets, huge/deep rank members, API bounds and near-misses
```

The first version of this pure probe exited 1 at `assert got[member] is None` (line 49): the probe incorrectly classified `unknowns: []` as malformed, although it is a valid writer value. The probe oracle was corrected to expect `[]` for that control; product code was unchanged. Initial literal output:

```text
Traceback (most recent call last):
  File "/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/l2_pure_probe.py", line 49, in <module>
    assert got[member] is None
           ^^^^^^^^^^^^^^^^^^^
AssertionError
```

C1 human-caption matching is explicitly out of scope in the S11 contract; existing fragment and negation semantics were not treated as new S11 failures. CLI abbreviation/language nesting stay with the existing configuration loader per the contract. Exploratory reads of nonexistent `src/smi_tasks/schedules/store.py` and source `.venv` paths failed; subsequent reads used the tracked schedule `__init__.py` and the managed generation interpreter. These were discovery reads, not product checks.

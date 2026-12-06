## S17-R3-L2-1 — nested member-version JSON escapes the sanitized page boundary

- Class: `hostile-input` (C3.5, C3.7).
- Proposed severity: **MINOR**. Synthetic-only SQL tamper; the public producer does not write this member-version shape.
- Location: `src/smi_knowledge/graph/pages.py:284`; projection failure at `src/smi_knowledge/graph/store.py:230` and `:231`.
- Expected: contract AC6 / S17-G08 / S17-G08b says an unusable stored member `versions` value makes the whole page return exactly `{search_id, workspace_id, status: "stored_state_unreadable", checked_at}`, with no driver, loader **or projection exception** leaving `page`; AC9 requires HTTP 200 and `content_state: source_free`. The graph `AGENTS.md` likewise requires the fixed unreadable result for wrong-shaped stored query-result or member values.
- Actual: the existing query owner merges the untrusted `versions` object over the manifest's `interpretation_ids`. `_stored` protects the owner reads, but `_project` subsequently invokes `_projection` outside that boundary. `interpretation_ids: null`, `true` or `42` raises `TypeError` when iterated; `[{}]` raises `TypeError` at the claim lookup. Both seed and branch pages expose the exception. The real HTTP route returns **503 unavailable**, rather than the required 200 unreadable-state answer. Page rows remain unchanged.
- New evidence relative to decided S17-R2-C2: this is the **member versions / projection** path, not any of its three decided instances (nested coverage inspection count, wrong-typed known query-scope key, unknown query-scope key). It is also additional residual evidence of R1-C4, whose earlier tests replaced the entire versions object but did not tamper the nested manifest ID field. Because the evidence is synthetic, no MAJOR severity is claimed.

Reproduction uses real PostgreSQL, real producers for F1, SQL only for the hostile stored value, and the real public page and loopback HTTP read paths. Probe file: `OUT/probes-L2/test_hostile.py`. Managed run: `review-20261207010309-89990`; stdout is under this generation's `runs/review-20261207010309-89990/stdout.log`.

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 python -m pytest -p no:cacheprovider -q -s --basetemp=/Users/makinarocks/smi-h2/outputs/review/6172b07b4e394bb3813176090b038a8c/dispatches/S17-r3-review/probes-L2/temp /Users/makinarocks/smi-h2/outputs/review/6172b07b4e394bb3813176090b038a8c/dispatches/S17-r3-review/probes-L2/test_hostile.py
```

The essential tamper is:

```sql
UPDATE knowledge_query_members
SET versions = versions || '{"interpretation_ids":null}'::jsonb
WHERE observation_id = %s;
```

Literal relevant output:

```text
VERSIONS null seed RAISED TypeError 'NoneType' object is not iterable rows_unchanged True
VERSIONS null branch RAISED TypeError 'NoneType' object is not iterable rows_unchanged True
VERSIONS true seed RAISED TypeError 'bool' object is not iterable rows_unchanged True
VERSIONS true branch RAISED TypeError 'bool' object is not iterable rows_unchanged True
VERSIONS 42 seed RAISED TypeError 'int' object is not iterable rows_unchanged True
VERSIONS 42 branch RAISED TypeError 'int' object is not iterable rows_unchanged True
VERSIONS [{}] seed RAISED TypeError cannot use 'dict' as a dict key (unhashable type: 'dict') rows_unchanged True
VERSIONS [{}] branch RAISED TypeError cannot use 'dict' as a dict key (unhashable type: 'dict') rows_unchanged True
.HTTP_VERSIONS seed 503 source_free unavailable
HTTP_VERSIONS root 503 source_free unavailable
```

All found instances: seed `_seed_projection` and branch `_branch` both call this `_project`; each fails for all four hostile values above. Other wrong-shaped nested values `{}`, `"TAMPER-SENTINEL"` and `[null]` return `ok` and silently suppress the tampered member's derived relationships instead of the fixed unreadable result.

Probe coverage: `test_nested_versions`, `test_nested_versions_http`, and `test_other_stored_metadata` completed (3 observational probes passed, 1 pytest configuration warning). The third probe also exercised coverage `publication_frontier=1e400`, wrong-typed `coverage.scope=true`, and 1,050,000-character stored coverage/unknown strings; no additional finding is claimed here. The correction diff's ID budgeting was inspected. C1 does not introduce new matching behavior (contract's C1 exemption; extracted `_matches` is identical to the baseline predicate). There is no file-save operation in the changed page path, so a first-file-save filesystem-error probe is not applicable. No source files were written. Database execution slot released to the lead after this bounded probe run.

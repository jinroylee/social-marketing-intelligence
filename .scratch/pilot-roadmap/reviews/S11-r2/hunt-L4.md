# S11-R2-L4-1 — The documented known-input rule omits the installed engagement bound

- **Class:** `doc-drift` (catalog C4.1/C4.2).
- **Severity:** **MINOR**. The prose is real tracked product documentation; the numerical demonstration uses synthetic candidate values. Synthetic-only numerical evidence is capped at MINOR.
- **Current locations / all instances:** `docs/tasks.md:225` calls a matched record with a valid publication time and any “non-negative integer value” a known candidate; `docs/tasks.md:230` says “an input that is present is recorded.” Both omit the now-installed rejection of engagement above `10**18`. No other affected product-doc or changed instruction-file statement of this bound was found.
- **Expected:** AC13 requires `docs/tasks.md` to state the installed AC7–AC8 behavior. The amended contract R99 explicitly requires engagement above `10**18` to be unknown, with `unknowns` naming engagement. The accepted C17 correction allows bounding the writer; the code chose that option. The two sentences therefore need to describe the bounded accepted integer range and distinguish present but out-of-range inputs from recorded inputs.
- **Actual:** `src/smi_ingestion/adapters/selection.py:60-65` accepts only integers in `0..10**18`. `:92` sends every other engagement to the unknown-candidate group, and `:108-113` records it as null with `unknowns=['engagement']`. Thus the documented newer known candidate can actually rank behind an older candidate, and its present metric is omitted from rank inputs.
- **New evidence relative to the decided/FIXED list:** C17's writer/reader round-trip correction remains FIXED. This finding concerns the two unchanged documentation promises after that correction introduced the upper bound. It does not request reversing the approved bound or re-report the repaired round-trip defect.
- **PRE-EXISTING:** no. The bounded-selection section is introduced in the full S11 range; the engagement bound was added in the correction range.

Independent reproduction (prepared probe retained at `OUT/probe_l4.py`; `OUT` is this report's directory):

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/probe_l4.py
```

The probe imports the installed selection module. Candidate 1 is matched, published `2026-10-30T00:00:00Z`, engagement `1000000000000000001`; candidate 2 is matched, published `2026-10-29T00:00:00Z`, engagement `1`. Under the documented rule both are known and newest-first gives `[1,2]`. Literal output, exit 0:

```text
L4 engagement 1000000000000000001 rank order: [2, 1]
L4 engagement 1000000000000000001 recorded inputs: {"engagement": null, "published_at": "2026-10-30T00:00:00+00:00", "recency_bucket": 20756, "trend": "unknown_no_supported_baseline", "unknowns": ["engagement"]}
L4 engagement 1000000000000000000 accepted: 1000000000000000000
L4 baseline digests / failure registry / retry exclusion: agree
L4 unknown route: unknown_source_route readiness calls: 0
L4 changed AGENTS/CLAUDE pairs: 8 relative symlinks agree
```

Managed stdout: `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/runs/review-20261130163259-71540/stdout.log`.

## Other completed probes

- Read the supplied spec, contract, constraints, neutral summaries, accepted/decided findings, check record, final suite-log result and `verify-r1.md`; did not re-report its FIXED items.
- Inspected the correction diff first and the full tracked product diff second; confirmed product paths at pinned HEAD equal `9aef968`.
- Used `git grep` for every new failure/refusal/configuration code and all omission literals; traced emitters to task-read, API, lineage and runtime consumers. The new terminal failure is registered and excluded from retryable waits; no additional registry mismatch found.
- Compared the capability table, readiness facets, public API route/query/error rules, source-order conditions, legacy schedule statements, scope/checkpoint/rank-input persistence and changed AGENTS files with their implementing code. Searched the required absence/source-order phrases and version/status literals.
- Checked all eight protected instruction siblings as actual relative symlinks to `AGENTS.md`; checked installed entry digests against every literal baseline.
- No full-suite rerun, live-provider call or source write. One managed probe, exit 0; no failed or skipped executed commands. Tracked source status remained clean. The database lease was acquired from the lead before the managed command and released immediately after completion.

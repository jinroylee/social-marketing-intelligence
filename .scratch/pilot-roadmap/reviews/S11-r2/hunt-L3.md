# S11 round 2 — L3 composition and regression

Pinned HEAD: `d35567f99e07a1f7f70777a8ec5543f133148f74`.
Two candidates, both **MINOR** and `doc-drift`. No new runtime candidate. The FIXED round-1 findings are not re-reported.

## S11-R2-L3-1 — Selection documentation retains the pre-correction unbounded engagement rule

- Class: `doc-drift`; severity: **MINOR**.
- Locations/all instances: `docs/tasks.md:225` defines a known candidate using a non-negative integer with no upper bound; `docs/tasks.md:230` says an input that is present is recorded, including on an unassessable record. Both statements need the installed readable bound/unknown-input qualification.
- Expected: AC13 requires the task documentation to state the installed AC7–AC8 behavior. Amended contract R99 explicitly allows the C17 correction's chosen bound: engagement above `10**18` becomes unknown and `unknowns` lists `engagement`. C17's binding correction allows bounding the writer. The documentation must therefore describe 0 through `10**18`, with a larger value treated as unknown rather than known/recorded.
- Actual: `selection.count` now rejects a present non-negative integer above `10**18`; `rank` moves its candidate behind known candidates and `rank_inputs` records null engagement. The two task-document sentences still state the previous behavior. Code fix C17 is FIXED; this is **new evidence of stale prose caused by its chosen correction**, not a repeat of the corrected writer/read mismatch.
- Input: the documentation is real tracked product text. The independent boundary probe uses synthetic `Candidate` values; synthetic-only behavior evidence is MINOR at most. The defect asserted here is documentation drift, not a request to remove the approved bound.
- PRE-EXISTING: no. The bounded selection section did not exist at ticket base `8ca1200`; at correction base `5781c1e`, `count` accepted any non-negative integer, so these sentences agreed with the code.

Independent reproduction:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python /Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/l3_rank_bound_probe.py
```

Literal output (exit 0; run `review-20261130163228-70789`):

```text
value=1000000000000000000 order=[1, 2] engagement={'metric': 'synthetic.views.v1', 'value': 1000000000000000000} unknowns=[]
value=1000000000000000001 order=[2, 1] engagement=None unknowns=['engagement']
```

The probe gives both candidates the same valid publication time, matched status and bucket; candidate 2 has engagement 1. The old documented non-negative-integer rule predicts candidate 1 first for both inputs. Literal current prose from `nl -ba docs/tasks.md | sed -n '225,230p'` includes:

```text
225  1. Known candidates: a `matched` record with a valid publication time and a non-negative integer value of the route's main engagement metric ...
230  ... an input that is present is recorded, also for an unassessable record. ...
```

## S11-R2-L3-2 — Current FR-P03 foundation still calls installed selection source-order only

- Class: `doc-drift`; severity: **MINOR**.
- Locations/all instances: `implementation-roadmap/traceability.md:40` (both the foundation and contract cells); `implementation-roadmap/traceability.json:601` (foundation), `implementation-roadmap/traceability.json:605` (contract). No matching source/template copy of these exact strings was found under `implementation-roadmap/source`.
- Expected: repository guidance requires docs to align with the current implementation and distinguish installed behavior from future design. The L3 stale-prose obligation and catalog C4.4 apply when a feature installs behavior active text calls future/absent. S11 AC7 installs versioned recency/engagement prioritization inside a bounded sample; AC8 persists exact inputs and unknown trend evidence. The current foundation must state that bounded capability, while broader progressive selection, a supported trend baseline, and live/human acceptance may remain future/unverified.
- Actual: FR-P03's current-foundation cell says `Future beyond installed fixture/source-order selection`, and its contract cell says `future versioned prioritization with exact inputs and gaps; installed source-order narrower`. The row links S11. These specific descriptions of the **installed foundation** remain false after S11. This does not treat intentionally proposed spec headers or unimplemented S27 behavior as shipped.
- Input: real tracked documentation, no synthetic tamper.
- PRE-EXISTING: no as a defect. The strings are unchanged from `8ca1200`, where the keyword collector emitted source order and no selection-policy implementation existed. S11 makes those formerly accurate foundation descriptions stale. This is outside the four C8 sentences and the C9 roadmap sentence already marked FIXED.

Independent reproduction (read-only):

```sh
git grep -n -E 'Future beyond installed fixture/source-order selection|future versioned prioritization' -- implementation-roadmap/traceability.md implementation-roadmap/traceability.json
```

Literal output:

```text
implementation-roadmap/traceability.json:601:    "foundation": "Future beyond installed fixture/source-order selection",
implementation-roadmap/traceability.json:605:    "contract": "D1/T1: future versioned prioritization with exact inputs and gaps; installed source-order narrower",
implementation-roadmap/traceability.md:40:| FR-P03 | Prioritize recency, engagement, and trend evidence | Future beyond installed fixture/source-order selection | Operators and planners can distinguish a route's installed capability, actual access/use permission and field/time coverage before work is admitted. | Pipeline progressive plan shows recency then evidence-dependent engagement/trend priority | Actual live/provider or named human acceptance remains independent of build. | [src/smi_ingestion/adapters/](../src/smi_ingestion/adapters/), [src/smi_tasks/discovery/](../src/smi_tasks/discovery/), [src/smi_tasks/supplementation/policy.py](../src/smi_tasks/supplementation/policy.py) | D1/T1: future versioned prioritization with exact inputs and gaps; installed source-order narrower | smi_ingestion.adapters owns route capabilities/provenance; smi_tasks owns approved route scope; smi_review exposes D1 | [S11: Describe usable source routes and bounded selection policy](specs/11-source-capabilities.md), [S27: Plan finite field-capability acquisition steps and stop honestly](specs/27-progressive-acquisition.md) | [S11-A01](specs/11-source-capabilities.md#s11-a01), [S27-A01](specs/27-progressive-acquisition.md#s27-a01). Required observable states: No comparable metrics; unsupported trend evidence; bounded selection |
```

Installed behavior was independently checked by the focused run below, including the actual-worker test that orders before the cap. Its literal expected admitted positions are `[2, 1, 8]`, rather than source order `[1, 2, 3]`.

## Probe/check record

Read the authorized request, spec, complete contract/edge table, constraints, neutral summaries, check record, decided list, accepted correction instructions, harness and `verify-r1.md`. Read the correction-range product diff first, then full-range changed interfaces and their callers, including runner/save/close-selection, both keyword collectors, cost-controlled collection, supplementation, task admission, schedule authority, history defaults, capability readers and configuration serialization. Compared relevant legacy callers with `git show 8ca1200:<path>`. Searched tracked product docs for old source-order/future descriptions and the old engagement definition. No forbidden reports, secrets or live provider calls were used.

With the lead's explicit database lease, ran once:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -q -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/dispatches/S11-r2-review/l3-pytest-tmp tests/test_selection_policy.py tests/test_source_selection_tasks.py::test_r1_r3_policy_never_adds_records_and_keeps_the_admitted_set tests/test_source_selection_tasks.py::test_r2_r62_order_is_computed_first_then_the_cap_applies tests/test_source_selection_tasks.py::test_r7_no_policy_keeps_source_order_coverage_and_pins_only_capability tests/test_source_selection_tasks.py::test_r2_order_restart_and_resume_are_deterministic tests/test_source_selection_history.py tests/test_keyword_discovery.py::test_approved_query_filters_actual_subject_text_and_time_then_publishes_exact_lineage
```

Literal result, exit 0: `90 passed, 1 warning in 20.93s`. Log: `/Users/makinarocks/smi-h2/outputs/review/c413dd54f87a44a9878b181ae1e17dbd/runs/review-20261130163134-69814/stdout.log`.

The warning was `PytestConfigWarning: Unknown config option: cache_dir`: the cache provider was explicitly disabled while the managed wrapper supplied an external cache option. No test failed or skipped. No full suite or shared-check rerun. The second managed command was the pure rank-bound probe above; it exited 0. The database lease was then explicitly released. One final shell command exited 1 because its last `git grep` found no registry-version strings in the three selected selection test modules; it was a read-only search, not a failed product check. `git status --porcelain --untracked-files=no` was empty. All probe artifacts are under OUT; source was not written.

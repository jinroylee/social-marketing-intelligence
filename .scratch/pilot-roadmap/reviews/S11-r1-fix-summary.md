# S11 correction round 1 summary (neutral)

Range: `dc146f9..9aef968` (code). Findings: S11-R1-C1 to C18, except C13 (rejected). C12 and C14 have no code change.

## Changes

- `src/smi_tasks/store.py`:
  - `submit_scheduled` raises `live_schedule_route_configuration_changed` for a recorded `route_authority` that is not an object.
  - For a recorded authority with `capability`, the compared authority holds `capability` and `selection_policy` as `discovery_configuration` returns them.
  - The legacy branch is unchanged.
  - `_selection` returns `{"status": "not_applicable"}` for a `fixture-json` scope.
- `src/smi_ingestion/adapters/selection.py`:
  - New `utc()`: it gives None for a time with no UTC value.
  - `bucket` uses integer arithmetic (an exact floor).
  - `count` accepts 0..`MAX_RANK_VALUE` (10**18).
  - `rank` and `rank_inputs` use `utc` and `count`.
- `src/smi_ingestion/support/reader.py`: `_rank_projection` accepts a bucket with `abs(bucket) <= MAX_RANK_VALUE`, and an engagement value that `count` accepts.
- `src/smi_ingestion/evidence.py`: new `CollectionFailure(EvidenceError)` with `frontier`.
- `src/smi_ingestion/contracts.py`: new `CollectedBatch.frontier` (default None).
- `src/smi_ingestion/runner.py`:
  - On a collect raise of `CollectionFailure`, or on a failed save of a batch with a `frontier`, the run checkpoint is advanced to the frontier (0 requests, 0 bytes) in the `collection_failed` transaction.
  - The pending loop variable is renamed, and the inner observation is typed.
- `src/smi_ingestion/adapters/keyword_fixture.py`: an emission failure after ranking raises `CollectionFailure` with `{'position', 'selection'}`, and emitted batches carry that frontier.
- `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`: terminal record batches carry a frontier with the selection.
- `src/smi_tasks/worker.py`: before a worker-raised failure ends a discovery task with a pinned policy, `close_selection(run_id, 'not_collected_run_failed')` runs.
- `src/smi_tasks/supplementation/__init__.py`: the select-phase and profile checkpoints carry the primary `selection`, `phase` and `position` when the primary checkpoint has a selection.
- `src/smi_review/proposal_views.py`: the form and detail copy state source response order only without a selection policy.
- `src/smi_tasks/AGENTS.md`: the selection statuses include `not_applicable`, omission reasons come from the run checkpoint, and the tick compares the full authority.
- Docs:
  - `docs/tasks.md`: statuses, conditional source order, the live authority list and the refusals.
  - `docs/source-integrations.md`: six statuses.
  - `docs/data-model.md`: `not_applicable`, the tolerant reads and the S11-HG3 limit for `discovery_history.retrieval_context`.
  - `docs/development.md`: rows for `sources` and `offline.selection`, and `selection` in the `offline` row.
  - `docs/user-guide.md`: conditional source order.
  - `docs/roadmap.md`: bounded recency and engagement ordering is installed.
- `.scratch/pilot-roadmap/contracts/S11-contract.md`:
  - Status set and AC8 bullets.
  - Rows R14, R24, R52 and R86 amended.
  - New rows R93 to R99.
  - Risk known issues for C11 and C12.
- `.scratch/pilot-roadmap/reviews/`: `S11-constraints.md`, `S11-r1/accepted.md` and `S11-r1/candidates.md` are copied from the control checkout.

## Tests

- `tests/test_source_selection_live.py`:
  - C1: a policy added after activation.
  - C18: five recorded authority values.
  - C5: the live extreme offset.
  - C4: two supplemented cases.
  - Class F: a live save failure.
- `tests/test_selection_policy.py`:
  - C5: two out-of-range times.
  - C16: four edge buckets and the order across the epoch.
  - An engagement value above 10**18.
- `tests/test_source_selection_tasks.py`:
  - C5: the offline extreme offset, run twice.
  - C6: `not_applicable` for a new task and for a legacy-schema task.
- `tests/test_source_selection_gatefix.py`:
  - C17: the round trip, three cases.
  - C2: an oversized rank-1 record, and a failed first save.
  - C3: worker-raised `input_changed`.
- `tests/test_source_capability_docs.py`:
  - C7 to C11 docs tests.
  - The status lists include `not_applicable`.
  - The C7 test resolves `git` with `shutil.which`.
- `tests/test_source_capability_receipts.py` (C15):
  - `x-recent-search`: a receipt and limit + 1 inputs for four keys, plus a near-miss.
  - `monitoring-x`: one record per run.
  - `snapshot-json`: a receipt, and limit + 1 with a control.
  - A minimal oEmbed result.
  - A profile-only Bright Data result.
- `tests/test_source_namespaces.py`: the R66 batches include `tiktok:public`, and the expectations list four namespaces.
- `tests/test_source_selection_history.py`: R52 expects `not_applicable`.
- No test file that exists at the base changed beyond the approved `tests/test_runtime_health.py` line.

## Checks

- Static stages pass: ruff, mypy (25 files), import-linter, docs and the client catalog.
- Changed test files: 573 passed.
- Record: `9aef9686682a-1796018542857169000-1a6d424c854e43cdb418baaa9eb40b62.json`, exit 1. Its diagnostics are the 8 PROTECTED_CHANGE and `tests/test_runtime_health.py:250` TEST_CHANGE.
- Full serial managed run `implementor-20261130150242-25083`: 5502 passed, 0 failed.
- Node: 68 of 68.

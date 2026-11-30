# S11 gate fix 1 summary (neutral)

Range: `3c2b7c3..HEAD`. Contract amended in `c1978d7` (S11-GATE-P1..P4, S11-HG1..HG9; 92 rows).

## Changes

- `src/smi_ingestion/evidence.py`: new `EvidenceStore.close_selection(run_id, reason, *, connection)`. It appends `[source_position, reason]` to `checkpoint.selection.omitted` for each ranked candidate that was not collected and has no omission yet.
- `src/smi_tasks/worker.py`: after a discovery run with a pinned policy ends with issues or not completed, it calls `close_selection` with `not_collected_run_limit` (record or request limit issue) or `not_collected_run_failed`.
- `src/smi_tasks/store.py`:
  - The task read takes every omission reason from the checkpoint.
  - A pin is unreadable unless `registry_version ∈ capabilities.REGISTRY_VERSIONS`, `route == scope.route` and `entry_digest` matches `[0-9a-f]{64}`.
- `src/smi_ingestion/adapters/capabilities.py`: new `REGISTRY_VERSIONS = {'source-capabilities-v1'}`.
- `src/smi_ingestion/support/reader.py`:
  - `rank_inputs` decodes each member of the stored rank-inputs object separately: a member that cannot be read is null, and a non-object value is `legacy_unrecorded`.
  - `run_selection` decodes `selection`, `position` and `phase` separately.
- `docs/source-integrations.md`:
  - The oEmbed and tiktok-web table rows read "existing for supplied references, not task-integrated".
  - It lists the three omission reasons, the five selection statuses and the rank-inputs `include_synthetic=True` opt-in.
- `docs/local-review.md`: a `bash` block with `uv run --locked smi-review --config pilot.toml` and two `curl` lines for both routes, with their output keys.
- `docs/tasks.md`: the rank-inputs read signature, the opt-in and the member-null rule.

## Tests

- New `tests/test_source_selection_gatefix.py`, 48 tests. It covers:
  - the HG1 checkpoint omissions (R2, R85, R86, R90, recovery idempotence);
  - the HG2 pin values (11 cases, plus a control);
  - the GATE-P4 member tamper (20 cases) and non-object values (5);
  - the class check on an unrelated checkpoint key;
  - HG4 (R70 direct facet call), HG6 (snapshot capture time, two tests), HG7 (`ranked_count`) and HG8 (opt-in).
- `tests/test_source_capability_docs.py`: R39 is extended. New tests cover GATE-P2, GATE-P3 (a real HTTP server serves the documented paths) and HG8.
- `tests/test_source_selection_tasks.py`: two expectations follow the amended AC8 and R34.
- `tests/test_source_namespaces.py`: the graph check covers the two retained keyword namespaces (HG9).
- No existing test changed beyond the approved `tests/test_runtime_health.py` line.

## Checks

- Record: `5af9aef3a168-1796005434995927000-5bbbaa8ea3044be8a8abc3a847c189f5.json`, exit 1. It reports the 8 PROTECTED_CHANGE lines and `tests/test_runtime_health.py` TEST_CHANGE.
- Static stages pass.
- Node: 68 of 68.
- Focused managed run: 383 passed.
- Full managed run: 5,343 passed and 1 failed (`tests/test_ranked_recommendations.py::test_positive_fit_can_cite_only_exact_satisfied_candidate_support[True]`, `transport_uncertain`). A rerun of that file: 43 passed.

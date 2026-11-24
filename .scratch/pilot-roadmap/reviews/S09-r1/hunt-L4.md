# S09-R1-L4-1 — Installed owner failure codes are lost when tick results become health

- Class: `registry-drift` (C5).
- Severity: **BLOCKER** — AC10/AC15 disagree on a real, installed owner result.
- Location: `src/smi_runtime/codes.py:106`; consumers `src/smi_runtime/store.py:131–134`; emitters `src/smi_runtime/runtime.py:340`, `src/smi_runtime/runtime.py:355`.
- Input classification: **real**. A normal campaign task is admitted through `submit_campaign`, then its local input manifest changes before execution. This existing recovery case is already in `tests/test_tasks.py:134`. The test uses the repository's synthetic evidence fixture, but the input and execution path are documented, installed operations; no SQL corruption or invented owner exception is used.
- Expected: Contract AC5 requires the component reason to be the first failed item's code; AC10 requires health component values to come from that instance's last turns; AC15/R33 requires emitter/consumer registry agreement. `docs/user-guide.md:125` also promises the owner's `EvidenceError` code. A known `input_changed` failure must remain identifiable when the same turn is read through health.
- Actual: the worker emits the installed code `input_changed` (`src/smi_tasks/worker.py:305`, caught and returned as task failure at `:411–413`). Runtime tick forwards and stores it as a component reason. `STORED_REASONS` omits it, so the immediate public health read changes the component state to `unrecognized` and hides the real failure behind `runtime_reason_unrecognized`. This happens on runtime-written data, without tampering.

## Reproduction

The focused failing test is `L4-probes/test_l4_registry.py::test_real_task_failure_survives_runtime_health`, under this dispatch directory. Run from the pinned source cwd, after obtaining the shared DB test clearance:

```sh
PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L4-probes/uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L4-probes/tmp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L4-probes/test_l4_registry.py
```

Literal output, managed run `review-20261124214736-9190`:

```text
task_failure={"code": "input_changed", "phase": "collection"}
tick_component={"attempted": 0, "busy": 0, "failed": 1, "next_due": "2026-10-28T10:02:00+00:00", "reason": "input_changed", "state": "healthy", "waiting": 0}
health_component={"enabled": true, "last_attempt_at": "2026-10-28T10:01:00+00:00", "last_success_at": "2026-10-28T10:01:00+00:00", "next_due": "2026-10-28T10:02:00+00:00", "reason": "runtime_reason_unrecognized", "state": "unrecognized"}
E           AssertionError: assert 'runtime_reason_unrecognized' == 'input_changed'
1 failed, 1 warning in 1.24s
```

The first probe invocation failed at collection because the managed runner removes the caller's PYTHONPATH; the completed probe explicitly inserts the tracked tests path. That collection failure is not a product finding.

## Every instance found in this code-list class

The same unchecked forwarding path handles task outcome failure codes and item `EvidenceError` codes. The installed task-lineage allowlist in `src/smi_tasks/lineage/__init__.py:17–25` contains 27 known task failure codes; **all 27** are absent from runtime `STORED_REASONS`:

```text
byte_limit_reached, discovery_selection_unassessable, evidence_unavailable, incomplete_input,
ingested_support_not_found, input_changed, interpretation_selection_limit,
invalid_interpretation_caption, invalid_interpretation_support, invalid_interpretation_value,
knowledge_preparation_method_changed, knowledge_preparation_request_conflict, knowledge_support_changed,
normalization_failed, offline_input_unavailable, processing_not_permitted, provider_snapshot_canceled,
provider_snapshot_failed, provider_snapshot_pending_limit, publication_request_conflict,
publication_support_unavailable, record_limit_reached, replay_unavailable, request_limit_reached,
source_unavailable, supplementary_source_failure, unsupported_task_route
```

Direct worker literals in this set occur at `worker.py:305`, `:308`, `:328`, `:330`, `:331`, `:363`, `:386` and `:412`; report/interpretation failure codes also pass through `:330` and `:375`. `runtime.py:355` forwards every failed task's code without normalization.

The other item emitter, `QuantitativeAlerts.detect`, also has owner refusal literals absent from the runtime registry: `detection_request_conflict` (`src/smi_monitoring/alerts/store.py:219`), `monitoring_assessment_limit` (`:226`), `monitoring_detection_request_limit` (`:235`), plus argument guards `invalid_detection_request` (`:204`) and `invalid_monitoring_window_id` (`:209`). The argument guards were only statically enumerated; valid runtime-generated IDs do not establish their reachability. The task-manifest reproduction above, rather than these static additional instances, establishes severity.

The rerunnable non-DB audit is `L4-probes/audit_registry.py`, with its literal output in `L4-probes/audit_registry.txt`. It compares the installed owner lists with the actual imported runtime set. Each task-code literal was also searched with `git grep` across the runtime, task worker and task-lineage consumer; the alert guard literals were searched in the alert emitter. No runtime instance of these literals was found.

Not on the decided list. The runtime files do not exist at the ticket base; this is not a pre-existing runtime health defect.

## Other L4 probes and limits

- Activation: cwd `/Users/makinarocks/smi-h2/sources/review/8e837e0bdfad442c887d1a03c4644869/tree`; HEAD `a9aa0c0b9a2758da377cc84a8099bc29b60d3234`; detached branch output empty. `git diff --name-only 9ac635e a9aa0c0 -- src tests tools docs pyproject.toml implementation-roadmap` was empty, so inspected product files equal the review code head.
- Read the spec, contract AC1–AC17/R1–R68, constraints, decided list, neutral change/gatefix summaries, check records, REVIEW.md and the edge-case catalog. Reviewed the complete changed product-doc and AGENTS.md diff and runtime schema against implementation, plus current relevant docs/ADR statements. No independent doc-only finding established.
- Compared bounds, names, states, waiting set W, readiness shapes, CLI flags/statuses, migration ownership, service definitions and runtime table ERD with their consumers/tests. Searched installed runtime code/reason emitters with tracked-path `git grep` and inspected the actual unknown-code fallback.
- Checked tracked CLAUDE.md modes/targets in changed owners; the runtime pair is a relative sibling symlink. The eight protected-file diagnostics were excluded.
- No full suite, live provider, source edit, worktree, checkout, secret-file access or database command outside the managed wrapper was used. Only the one focused DB test completed; its assertion failed on the product mismatch above. The staged full-suite record was used for broad-check context.

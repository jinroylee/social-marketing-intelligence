# S03 validation, round 1

## Verdict

ACCEPTED FINDINGS: V1

Counts: ACCEPT 1, PARTIAL 0, REJECT 0. The Reviewer raised no findings. V1 is a new MINOR Validator finding that narrows informational observation 2 to a reproduced contract violation. The clean review is not fully justified.

I independently read the specification, neutral handoff, Reviewer report, complete product diff and relevant owners, callers, tests and documentation. HEAD was `d158de4`; its product tree matched `3123432`. Only this report was changed in the repository. Probe code lived in the operating system temporary directory.

## Per-finding judgments

### V1. ACCEPT: preserve the reachable fixed capture-conflict reason

Severity: MINOR.

Requirement: the specification requires owner reason codes in command errors. The handoff's binding **Output and errors** constraint explicitly requires known safe owner reason codes to survive projection. S03-A04 includes sanitized owner failures.

Location: `src/smi_review/configuration/operator.py:22`, `safe_reason` at line 59 and the polling-result projection at line 145. The existing owner raises `recent_x_capture_conflict` at `src/smi_monitoring/recent/store.py:255`.

The `REASONS` allowlist omits `recent_x_capture_conflict`. This is a fixed, source-free reason that is reachable through the shipped `run-x-due --once` command. The generic fallback therefore removes a required owner diagnosis.

I reproduced the path against real PostgreSQL with the existing operator fixture and counted fake HTTPS:

1. Configure the X scope, real `x-recent-search` binding and active ceiling through the shipped commands. Prepare the topic and policy through public owners, then activate through the command.
2. Return HTTP 200 with two records. Both have native ID `12345`, a publication time equal to the requested `start_time`, empty public metrics and text containing `cushion`. Give them different text and set `meta.result_count` to 2.
3. The request passes transport validation. The recent owner rejects the conflicting capture during save.
4. The command exits 1 with status `discarded` and reason `operator_command_failed`. Public `RecentPolling.read` records state `discarded` and reason `recent_x_capture_conflict` for the same occurrence.
5. Repeating the command returns the same projected failure. The fake HTTPS call count stays at 1.

The probe passed assertions for this exact mismatch. The defect is limited to the diagnostic projection. The existing owner still rejects the conflicting records and fences retries.

The Reviewer's observation about a maintained allowlist is accurate, but its conclusion that no relevant omission was reachable misses this case. A narrow allowlist correction and regression test are warranted. A broad reason-code refactor is unnecessary.

### Independent acceptance checks

| Criterion | Judgment and reproduced evidence |
| --- | --- |
| S03-A01 | Verified. The shipped-server journey test first observes `cost_scope_missing`, then uses CLI subprocesses for scope and ceiling setup. Its domain helpers do not configure accounting. It completes interpretation, explicit interpretation selection, a nonempty saved ranking with exact publication/observation support, and a supported knowledge answer. My added public reads found exactly three synthetic operations under `pilot-model`, with the configured human, `local-rule-preparation` automation and `campaign-criteria-model` automation as the actual actors. The scope operator is the configured human and actual usage is `0.006`. Model setup needs no invented source binding. The separate X test verifies the persisted ten-unit binding and its effect on requests. |
| S03-A02 | Verified. The shared suite runs immutable scope/binding retries after reconstruction, changed-rate conflict without replacing the scope, invalid route bounds without replacing the binding, explicit named-section application and canonical digest checks. It also covers mutable ceilings, a fresh allowance read, pause validation and preserved meter-health failure. The owner writes use conflict checks inside transactions. |
| S03-A03 | Verified. Three bounded fake-HTTP passes produce three requests and windows with distinct operation/occurrence identities. Reconstructed polling state records deactivation and further work sends nothing. My added read verifies `request_id = activation-S03`, topic version 1 and the original human on the activation. Pending-202 and lost-response tests preserve liability and send no second request after reconstruction, ceiling changes or final reconciliation. Source inspection confirms the persisted dispatched/uncertain check precedes new admission and HTTP. |
| S03-A04 | Identity and secrecy checks pass, with the fixed-reason defect V1 outstanding. My corrected parser probe rejects 124 actor/workspace/worker flag variants across all seven commands, including abbreviations and placement before or after the command, plus two legacy parse failures. Every rejection exits 2 with only fixed JSON and empty stderr. Existing tests cover secret/provider-handle sentinels in responses and exceptions, safe configuration/database/owner failures, legitimate abbreviations, storage behavior and S02 compatibility. |

### Informational observations

The following are assessments of the five informational observations, not five additional findings.

| Observation | Judgment |
| --- | --- |
| 1. Deactivation without a previous activation returns `deactivated` | Remains informational. The existing owner updates enabled activations and returns this status unconditionally after topic/policy checks. The required recorded deactivation applies to an existing activation; the handoff explicitly requires no separate deactivation receipt. There is no correction needed for this local MVP. |
| 2. Some owner reasons fall back to `operator_command_failed` | Promoted only for the reproduced reachable `recent_x_capture_conflict` path, as V1. Omitted reconciliation, recovery or otherwise unreachable codes do not justify a broad change in S03. |
| 3. Legacy parse failures now use fixed JSON on stdout | Remains informational. This change is disclosed and matches the binding sanitization requirement. The full compatibility suite passes, and the extra legacy parse probes confirm safe failures. |
| 4. Every command resolves all declared secret references | Remains informational. This follows the unchanged S02 composition contract, including disabled declared routes. S03 does not authorize weaker credential resolution for individual commands. |
| 5. Tests omit direct model attribution and activation request-ID assertions | Remains informational as a product finding. My extra public reads independently verified both properties. Missing those assertions alone does not establish a defect. |

## Implementor instructions

Fix V1 in `src/smi_review/configuration/operator.py` by adding the fixed literal `recent_x_capture_conflict` to `REASONS`. Preserve the generic fallback for unknown exception text.

Add a focused regression in `tests/test_operator_commands.py` using its existing `operator`, `setup_x`, `activate` and `invoke` helpers. Patch `OpenerDirector.open` to return the two conflicting records described in V1, with `created_at` taken from the request's `start_time`. Assert that the shipped command exits 1 with status `discarded` and reason `recent_x_capture_conflict`. Check that the persisted occurrence has the same reason, that stderr and logs contain no response text or sentinel, and that a retry leaves the HTTP call count at 1. This regression must fail against the current allowlist and pass after the literal is added.

Run the operator command tests and the shared check sequentially. No owner, schema, receipt model or retry change is required.

## Commands run

All database test runs were sequential. No live provider calls were made, no real provider secrets were set, and no secret files or isolated orchestration/implementor/answer/issue/dispatch paths were opened.

- `git status --short --branch`, `git rev-parse HEAD`, `git diff --stat 4861924..3123432 -- . ':!.scratch'` and `git diff --stat 3123432..HEAD -- . ':!.scratch'`. The product range contains ten changed files; HEAD has no product difference from `3123432`.
- `git diff 4861924..3123432 -- ...` over all ten changed product files, plus `cat`, `sed` and `git grep` restricted to the named inputs and tracked source, tests and documentation. Inspected accounting configuration/allowance, polling activation/deactivation/due fencing, parser destination tracking, composition, readiness and journey helpers.
- A read-only AST audit of tracked `smi_costs`, `smi_monitoring.polling` and `smi_monitoring.recent` files compared fixed owner reasons with `REASONS`. Follow-up source inspection identified the reachable capture-conflict path.
- `uv run --locked python tools/check.py`, run once. Exit 0. Ruff, documentation links, physical ERD coverage, instruction symlinks and PostgreSQL preflight passed. **1025 tests passed in 659.06 seconds.**
- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests:src uv run --locked python -m pytest -q -p conftest -p no:cacheprovider -c pyproject.toml --rootdir . /var/folders/k1/6clt98bn44v86twdnxh8cx180000gn/T/s03-validator-wgnybc2i/test_validator_probes.py`. Model attribution, activation identity and the V1 mismatch probe passed. One parser probe initially failed because my probe incorrectly treated `--a` as an identity option where it validly abbreviates `--adapter` or `--amount`. That was a probe error, not a product finding.
- After excluding those two legitimate scalar abbreviations, reran the same pytest command with `::test_identity_abbreviations_and_legacy_parse_errors`. Exit 0, **1 passed in 0.39 seconds**, covering all 126 intended invalid argument cases. The other three probes had already passed in the preceding run.
- `orca orchestration check --terminal term_3095ac6c-2c86-43e5-b1c9-8cb238fa6c40 --json` at checkpoints. No coordinator follow-ups were pending before report preparation.

# S13 round 3 blind votes

Each voter was a fresh independent agent and saw only its assigned candidate, authorized neutral inputs and voter template. No voter saw another vote or a hunter/verification report. Database probes were serialized through the managed review wrapper.

## C1 / claude-1

Vote: REAL
Severity: MAJOR — PARTIAL of accepted R2-C12 MAJOR
own_repro: true

AC11 (`S13-contract.md:149`) requires every text to use EN/KO `task.*` keys; E23/E24 require rendered phases/codes. AC11 also explicitly includes recorded phases in the TR4 facts (:147).
Independent real-input reproduction at pinned HEAD `20847f63881dccdb8575552030d4996398c860db`: `voter-C1-claude-1-probe.py` creates an F13 campaign through the installed producer, completes it, then separately runs the documented `SimulatedWait('provider_pending')`; real loopback reads feed the bundled client, initialized in KO by `voter-C1-claude-1-ui.mjs`. No owner SQL tamper or hand-installed rows.
Executed using the managed review wrapper, `python -m pytest -q -s -p no:cacheprovider -c <source>/pyproject.toml --basetemp=<OUT>/voter-C1-claude-1-tmp/pytest <OUT>/voter-C1-claude-1-probe.py`, with bytecode disabled, source/test PYTHONPATH and TMPDIR under OUT.
Managed run `review-20261210124814-29794`: exit 0; `2 passed, 1 warning in 3.18s` (cacheprovider disabled makes configured cache_dir unknown).
Literal own output:
```text
COMPLETED_KO_PHASES ['기록된 단계: collecting, evidence_committed, canonical_committed, publication_prepared, interpretation_prepared, completed']
COMPLETED_KO_RUN ['실행 3db40c1e-0987-4530-a327-f1f5e7f4ac7e: completed. 입력 완료: true. 사용한 요청: 1. 사용한 바이트: 64. 사용한 기록: 1. 문제: 0.']
WAIT_KO_FACT ['대기: {"code":"provider_pending","resumable":true,"retry_not_before":null}']
WAIT_KO_LOCALIZED_REASON ['대기: 제공자가 아직 완료하지 않았습니다.']
WAIT_KO_RUN_WAITING ['실행 대기: provider_pending. 재개 가능: true.']
```
The completed authority paragraph also contains raw `"origin":"campaign"`. These are normal owner-produced lifecycle/reason values, with existing TASK_PHASE_TEXT, TASK_ORIGIN_TEXT and TASK_CODE_TEXT mappings.
`workspace.mjs:379,392-400` and `tasks.mjs:367-368` bypass those mappings via `taskValue`; its string/JSON branches (`catalogs.mjs:1626-1631`) preserve raw values. `tasks.mjs:429` likewise formats discovery outcome generically; that additional path was inspected, not separately executed.
The decided-list exception permits revisiting these inspector limits upon a contract failure on real input. The reproduction supplies that evidence and demonstrates the same localization sentence remains partly unfulfilled, so REVIEW.md's partial-correction rule retains MAJOR. Passing staged checks do not cover these consumers.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C1 / claude-2

Vote: REAL
Severity: MAJOR — PARTIAL of accepted R2-C12 MAJOR
Own reproduction: true; pinned HEAD 20847f63881dccdb8575552030d4996398c860db; source remains clean.
AC11 requires every text to use task.* EN/KO catalog keys; E23/E24 require task phases/codes to render through those keys. E53/E82 require these real owner facts in T1 and its inspector.
The decided-list exception permits new real-input contract failures. These values already have TASK_PHASE_TEXT, TASK_OUTCOME_TEXT, TASK_ORIGIN_TEXT and TASK_CODE_TEXT maps; the remaining consumers bypass them.
Own probe: voter_c1_claude2_probe.py, real campaign/schedule/discovery producers plus the documented SimulatedWait('provider_pending'); no owner-row tamper or live provider.
The tracked HTTP helper ignores the locale query. My OUT-only voter-c1-claude2-http.mjs adds startShell.initialLocale from that query; the corrected probe asserts Korean labels exist. Only the corrected rerun supports KO evidence.
Command (PYTHONDONTWRITEBYTECODE=1; TMPDIR and --basetemp under OUT):
`/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -m pytest -q -s -p no:cacheprovider -c /Users/makinarocks/smi-h2/sources/review/86fca6c487b64a17bf3e0570ad398b75/tree/pyproject.toml --basetemp=/Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/voter-c1-claude2-pytest-tmp2 /Users/makinarocks/smi-h2/outputs/review/86fca6c487b64a17bf3e0570ad398b75/dispatches/S13-r3-review/voter_c1_claude2_probe.py`
Corrected log: voter-c1-claude2-probe-ko.log; managed run review-20261210124944-32800; literal output:
```text
campaign ko [data-phases]: 기록된 단계: collecting, evidence_committed, canonical_committed, publication_prepared, interpretation_prepared, completed
schedule ko [data-discovery=outcome]: 결과: usable_update
discovery ko [data-discovery=outcome]: 결과: no_usable_update
waiting ko [data-fact=waiting]: 대기: {"code":"provider_pending","resumable":true,"retry_not_before":null}
waiting ko [data-waiting-code]: 대기: 제공자가 아직 완료하지 않았습니다.
waiting ko [data-run-waiting]: 실행 대기: provider_pending. 재개 가능: true.
4 passed, 1 warning in 8.17s
```
Static instances agree: tasks.mjs:367-368 raw waiting/failure objects, :429 discovery outcome; workspace.mjs:379 authority, :392-393 phases, :396-398 run status, :400 wait code; catalogs.mjs:1626-1631 returns strings/JSON raw.
Real recorded phases and waiting codes still violate the same AC11 localization sentence after the accepted correction; REVIEW.md's partial-correction rule therefore retains MAJOR. Unknown-code behavior at these bypasses is apparent statically; my reproduction uses real known codes only.
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C2 / claude-1

# C2 — REAL / MINOR

own_repro: true. Independently reproduced at `20847f63881dccdb8575552030d4996398c860db`; synthetic SQL tamper only.
Expected: binding S13-G20 requires task reads to return HTTP 200 for wrong-type stored values. C3.7 explicitly includes existing owner loaders and driver decoding; E71's narrower examples do not exempt source columns.
Locations: `src/smi_tasks/status.py:293`, `src/smi_tasks/lineage/current.py:97`, `src/smi_tasks/notifications/store.py:68`, `src/smi_ingestion/support/reader.py:106,113,352,383`.
Own probe: `probe-C2-claude-1.py::test_c2_source_loaders_independent`, log `probe-C2-claude-1.log`; managed wrapper run `review-20261210124914-31730`, exit 0.
A real F13 worker produced a completed usable task and publication. I separately replaced policy with `[]`, coverage/assertion value with a 5,000-digit integer, and coverage with a depth-10,000 array; each original value was restored in `finally`.
Literal output:
```text
BASELINE TR2/TR3/TR4 [200, 200, 200]
policy-list TR2/TR3/TR4 [503, 200, 503] TypeError: list indices must be integers or slices, not str
policy-list RESTORED [200, 200, 200]
coverage-large-int TR2/TR3/TR4 [503, 200, 503] ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
coverage-large-int RESTORED [200, 200, 200]
assertion-large-int TR2/TR3/TR4 [503, 200, 503] ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
assertion-large-int RESTORED [200, 200, 200]
coverage-deep-array TR2/TR3/TR4 [503, 200, 503] RecursionError: maximum recursion depth exceeded
coverage-deep-array RESTORED [200, 200, 200]
1 passed, 1 warning in 2.90s
```
The reader/inbox defect predates S13 (both files have empty diffs from the ticket base), but the newly required TR2/TR4 reads expose it. This differs from the decided task/attempt JSON and ingestion-run waiting instances. MINOR follows REVIEW.md's synthetic-input ceiling; no producer path for this malformed state was demonstrated. Source status stayed clean; DB slot released.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C2 / claude-2

C2 — REAL — MINOR — own_repro=true.
S13-G20 requires task reads to return HTTP 200 for wrong-type stored values; C3.7 explicitly covers existing owner loaders and driver decoding. E71's named task columns do not limit that broader rule.
Independent probe: `probe-C2-claude-2.py::test_source_values_do_not_hide_task_reads`, real F13 admission/worker/publication, then SQL tamper and restoration per case; no hunter script read or rerun.
Managed review run `review-20261210125046-34231` at pinned HEAD `20847f63881dccdb8575552030d4996398c860db`: 1 passed; evidence `probe-C2-claude-2.log`.
Literal probe output (TR2/TR3/TR4 are the loopback routes; direct owner is `TaskLineage.current`):
```text
BASELINE TR2/TR3/TR4: [200, 200, 200]
policy TR2/TR3/TR4: [503, 200, 503] owner: TypeError: list indices must be integers or slices, not str
policy-int TR2/TR3/TR4: [503, 200, 503] owner: TypeError: 'int' object is not subscriptable
policy-long-number TR2/TR3/TR4: [503, 200, 503] owner: ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
policy-nested TR2/TR3/TR4: [503, 200, 503] owner: TypeError: list indices must be integers or slices, not str
coverage-long-number TR2/TR3/TR4: [503, 200, 503] owner: ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
coverage-nested TR2/TR3/TR4: [503, 200, 503] owner: RecursionError: maximum recursion depth exceeded
assertion-long-number TR2/TR3/TR4: [503, 200, 503] owner: ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
assertion-nested TR2/TR3/TR4: [503, 200, 503] owner: RecursionError: maximum recursion depth exceeded
RESTORED TR2/TR3/TR4: [200, 200, 200]
```
The probe covers all eight assigned cases: policy `[]`, `5`, 5000-digit integer, depth-5000 array; coverage/assertion 5000-digit integers and depth-10000 arrays.
Call sites `src/smi_tasks/status.py:293` and `src/smi_tasks/lineage/current.py:97` load full owner publications before safe projections; `src/smi_ingestion/support/reader.py:106,113` and its `read` query paths retain unsafe owner decoding/projection.
The loader defect is PRE-EXISTING: independent `git diff 4499aa6 HEAD -- src/smi_ingestion/support/reader.py src/smi_tasks/notifications/store.py` is empty. The S13 TR2/TR4 exposure is new and breaches the binding whole-read rule.
MINOR because only direct SQL tampering creates these malformed values; no producer reachability established. Distinct source columns from the decided task/attempt/ingestion-wait cases. Source remained clean; staged checks used; DB slot released.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## Vote records

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

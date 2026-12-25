# S22 round 1 blind votes

Review HEAD: `dfd355e439dc01bfb38fd7c86be80a96e655f7fc`.
Eight independent fresh voters received one candidate each and the neutral inputs, with no inherited context or other votes. Database commands were serialized through the managed review wrapper. The lead merged and tallied reports; the lead did not hunt or vote.

| Candidate | claude-1 | claude-2 | Tally severity | PRE-EXISTING |
| --- | --- | --- | --- | --- |
| C1 — stored timestamp decoding | REAL / MINOR | REAL / MINOR | MINOR | yes |
| C2 — structured stored policy reference | REAL / MINOR | REAL / MINOR | MINOR | no |
| C3 — readable recent loss beside damage | REAL / MINOR | REAL / MINOR | MINOR | no |
| C4 — screen-state documentation | REAL / MINOR | REAL / MINOR | MINOR | no |

All eight votes have `own_repro=true`. C1–C3 require synthetic stored damage and are capped at MINOR. C4 is MINOR documentation drift on recorded owner output. For C3, each voter states its reading of the damaged-alert exception and supplies an independent readable-withdrawal control; the candidate's interpretation caveat remains visible in `candidates.md`.

These are review votes, with no implementation or validation completion claimed. Focused C3 assertions failed as reproduced in the evidence; the other probes assert observed failures and repaired controls. The full suite was not rerun. The staged pre-sign-off guard failure remains an expected decided check result.

## C1 — claude-1

Vote: **REAL**; severity: **MINOR**; own_repro: **true**.

Evidence:
- At HEAD `dfd355e439dc01bfb38fd7c86be80a96e655f7fc`, the new damage boundaries at `src/smi_monitoring/context/store.py:205` and `src/smi_monitoring/promotion/store.py:114` omit the driver's timestamp decode errors.
- AC4 requires `knowledge` unreadable and explanation state `unreadable` when a needed KB value cannot be decoded; AC6 explicitly requires 409 `monitoring_state_unreadable` for damaged stored values of a selected capture's earlier publication; AC8 says damaged stored values never give 500 or 503.
- My independent probe creates the alert, KB publication, investigation and promotion through installed owner/test builders. It changes one SQL timestamp at a time to `10000-01-01 00:00:00+00`, restores it after each request, and proves normal behavior before damage and after repair. No hunter test or reproduction file was read or run.
- IR2 reproduces for `source_observations.{captured_at,source_as_of,ingested_at}`, `derivations.created_at`, `knowledge_publications.published_at`, `knowledge_query_results.queried_at`; IC2 reproduces for the first five. IC2 adds no promotion row.
- The input is synthetic stored damage, so MINOR is appropriate under REVIEW.md despite the explicit damage contract. Pre-existing underlying decode behavior does not satisfy these new S22 boundaries; no decided-list exception permits it.
- Probe: `voter-probes/C1-claude-1/test_independent_times.py`; literal full output: `voter-probes/C1-claude-1/independent-stdout.log`; wrapper run `review-20261226052313-59359` completed exit 0.
- Command: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/520c6e8315b549c89db4b708776d74e3/tree/src:/Users/makinarocks/smi-h2/sources/review/520c6e8315b549c89db4b708776d74e3/tree/tests uv run --locked python -B -m pytest -p no:cacheprovider --rootdir=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C1-claude-1 --basetemp=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C1-claude-1/tmp -q -s /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C1-claude-1/test_independent_times.py` (invoked with the permitted PATH prefix).

```text
IR2 year10000 source_observations.ingested_at 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
IR2 year10000 knowledge_query_results.queried_at 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
IC2 year10000 source_observations.ingested_at 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None} row_delta=0
2 passed, 3 warnings in 2.67s
```

Original vote: [votes/C1-claude-1.md](votes/C1-claude-1.md).

---

## C1 — claude-2

Vote: **REAL**. Severity: **MINOR**. own_repro: **true**.

Evidence:
- Independently reproduced at HEAD `dfd355e439dc01bfb38fd7c86be80a96e655f7fc`; source remained clean. No hunter probe was read or run.
- Contract AC4 requires an unreadable KB marker when the knowledge owner cannot decode a needed value, retaining other keys; AC8 says damaged stored values never give 500/503. AC6 requires 409 `monitoring_state_unreadable` for damaged prior publications and no write.
- `src/smi_monitoring/context/store.py:205` and `src/smi_monitoring/promotion/store.py:114` catch Python shape/decoding exceptions but omit `psycopg.DataError`; `src/smi_review/investigation_reads.py:371` converts the escaping read error to 503.
- My probe uses normal M2 commands and existing owner builders, then changes only `knowledge_query_results.queried_at` or the first promotion's `knowledge_publications.published_at` to `infinity`. This damage is **synthetic**, so severity is capped at MINOR.
- Independent probe: `voter-probes/C1-claude-2/test_timestamp_boundary.py`; wrapper receipt and literal output: `voter-probes/C1-claude-2/run.log` (managed run `review-20261226052653-63835`, exit 0).
- Invocation: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/520c6e8315b549c89db4b708776d74e3/tree/src:/Users/makinarocks/smi-h2/sources/review/520c6e8315b549c89db4b708776d74e3/tree/tests uv run --locked python -B -m pytest -p no:cacheprovider --rootdir=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C1-claude-2 --basetemp=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C1-claude-2/tmp -q -s /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C1-claude-2/test_timestamp_boundary.py`
```text
IR2 owner exception: DataError timestamp too large (after year 10K): 'infinity'
IR2 damaged: 503 {"code": "unavailable", "next_action": "retry-read", "phase": "request", "reason": null, "retry_kind": "same-read"}
IR2 restored: 200 shown
.IC2 damaged: 503 {"code": "unavailable", "next_action": "inspect", "phase": "command", "reason": null, "retry_kind": "unknown-external-response"} rows: 1 1
IC2 restored: 200 published
2 passed, 3 warnings in 2.17s
```
- Both repaired controls succeed, demonstrating stored damage rather than a broken database connection. IC2 correctly rolls back but returns the wrong failure/recovery contract. The underlying loader failure predates S22; the newly added damage boundaries fail the explicit S22 requirements. The decided GF3/GF4 policy/lost-support case does not exempt timestamp damage.

Original vote: [votes/C1-claude-2.md](votes/C1-claude-2.md).

---

## C2 — claude-1

Vote: **REAL**. Severity: **MINOR**. `own_repro=true`.

Evidence:
- At HEAD `dfd355e439dc01bfb38fd7c86be80a96e655f7fc`, `src/smi_monitoring/recent/documents.py:124–125` puts an unvalidated stored `source_policy_id` into a set. A JSON object/list raises before `RecentSnapshot.policy` can reject non-strings. This predicate is new relative to baseline `1ca76ac7`.
- Contract AC1 requires IR1 HTTP 200 for damaged windows; AC4 requires damage alone to give IR2 `unreadable`; AC2/AC6 require new commands to refuse with 409 `monitoring_state_unreadable`; AC8 explicitly forbids 500/503 for damaged stored values. The damaged-window definition includes damaged topic configuration. Intent is settled.
- My independent probe creates volume and controversy alerts and saved investigations through the real owners, then SQL-damages only the revision pinned by the selected window. Both structured forms fail through IR1/IR2 → context `alert` and IC1 → context `save` → `alert`, and IC2 → promotion `promote_with_disposition`; scalar `0` is a working damage-control case. No hunter reproduction file was read or executed.
- Input is **synthetic stored damage**: the configuration writer does not produce object/list policy IDs. MINOR follows the repository's synthetic-input severity cap.
- Probe: `voter-probes/C2-claude-1/test_policy_reference.py`; command (from WORKTREE):
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -m pytest -s -q -o pythonpath=tests -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C2-claude-1/tmp /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C2-claude-1/test_policy_reference.py
```
- Literal output excerpts (complete captured output: `voter-probes/C2-claude-1/probe.log`, managed run `review-20261226052411-60652`):
```text
{"method": "volume", "predicate": "TypeError: cannot use 'dict' as a set element (unhashable type: 'dict')", "reference": {}, "responses": {"IC1": [503, null], "IC2": [503, null], "IR1": [503, null], "IR2": [503, null]}, "rows_unchanged": true}
.{"method": "controversy", "predicate": "TypeError: cannot use 'list' as a set element (unhashable type: 'list')", "reference": [], "responses": {"IC1": [503, null], "IC2": [503, null], "IR1": [503, null], "IR2": [503, null]}, "rows_unchanged": true}
.{"method": "volume", "predicate": "True", "reference": 0, "responses": {"IC1": [409, "monitoring_state_unreadable"], "IC2": [409, "monitoring_state_unreadable"], "IR1": [200, null], "IR2": [200, null]}, "rows_unchanged": true}
6 passed, 2 warnings in 4.36s
```

Original vote: [votes/C2-claude-1.md](votes/C2-claude-1.md).

---

## C2 — claude-2

Vote: **REAL**
Severity: **MINOR**
own_repro: **true**

Evidence:
- At HEAD `dfd355e439dc01bfb38fd7c86be80a96e655f7fc`, `src/smi_monitoring/recent/documents.py:124–125` inserts an unvalidated stored policy reference into a set before calling the type-guarded `RecentSnapshot.policy`.
- This predicate is new relative to `1ca76ac785fa34728de4768471ac0b3a241f5586`. The callers are `context/store.py:101` (IR1, IR2, IC1; both alert kinds) and `promotion/store.py:79` (IC2).
- The contract defines damaged topic configuration as a damaged window. AC1 requires IR1 HTTP 200, AC4 requires IR2 `unreadable` for damage alone, AC2/AC6 require new commands to give 409 `monitoring_state_unreadable`, and AC8 forbids 500/503 for damaged stored values.
- My independent probe creates an alert and investigation through real owners, tampers only the detection window's frozen revision, exercises all four routes, and restores the revision after each case. Input damage is synthetic, so MINOR is the applicable ceiling.
- Probe: `voter-probes/C2-claude-2/test_reference.py`; managed run `review-20261226052754-65119` (exit 0; 1 passed). Command:
```sh
PYTHONDONTWRITEBYTECODE=1 PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -m pytest -s -q -o pythonpath=tests -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C2-claude-2/tmp /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C2-claude-2/test_reference.py
```
Literal output:
```text
stored_reference={"nested": "policy"} predicate="TypeError: cannot use 'dict' as a set element (unhashable type: 'dict')" routes={"IC1": [503, null], "IC2": [503, null], "IR1": [503, null], "IR2": [503, null]}
stored_reference=["offline-x"] predicate="TypeError: cannot use 'list' as a set element (unhashable type: 'list')" routes={"IC1": [503, null], "IC2": [503, null], "IR1": [503, null], "IR2": [503, null]}
stored_reference=null predicate=True routes={"IC1": [409, "monitoring_state_unreadable"], "IC2": [409, "monitoring_state_unreadable"], "IR1": [200, null], "IR2": [200, null]}
repair: IR1=200 IR2=200
```

Original vote: [votes/C2-claude-2.md](votes/C2-claude-2.md).

---

## C3 — claude-1

Vote: **REAL**
Severity: **MINOR**
own_repro: **true**

Evidence:
- At HEAD `dfd355e439dc01bfb38fd7c86be80a96e655f7fc`, my independent four-case probe reproduced the cross-window case; the other three controls passed.
- AC4 and S22-G8 rank independently known lost support above damage. `docs/monitoring.md:376` expressly names “an alert window” as an original dependency; ADR 0021 requires every original recent dependency to govern the explanation.
- AC4's damaged-alert exception prevents inferring loss solely from aggregate `current_support`/`usable`; this probe instead establishes a readable, undamaged baseline window containing a publicly withdrawn capture. Damage is in the separate detection window. Damage alone even leaves aggregate support `available` here.
- `src/smi_monitoring/context/store.py:107` suppresses loss whenever any alert window is damaged; `record` at lines 250–261 performs no separate recent-dependency loss check. The original baseline loss is consequently not stored.
- Owners publicly create the windows, alert, investigation and withdrawal. Only detection capture `10` receiving SQL `body=5` is synthetic; severity is capped at MINOR.
- Independent test: `voter-probes/C3-claude-1/test_independent_recent_states.py`; full literal output: `voter-probes/C3-claude-1/probe-output.log`; managed run `review-20261226052455-61368`.
- Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -c /Users/makinarocks/smi-h2/sources/review/520c6e8315b549c89db4b708776d74e3/tree/pyproject.toml -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C3-claude-1/pytest-temp /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C3-claude-1/test_independent_recent_states.py`

```text
withdraw=False damage=False baseline_state=available baseline_readable=True alert_damaged=False support=available explanation=shown flag=False
.withdraw=True damage=False baseline_state=source_withdrawn baseline_readable=True alert_damaged=False support=unavailable explanation=withheld flag=True
.withdraw=False damage=True baseline_state=available baseline_readable=True alert_damaged=True support=available explanation=unreadable flag=False
.withdraw=True damage=True baseline_state=source_withdrawn baseline_readable=True alert_damaged=True support=unavailable explanation=unreadable flag=False
E       AssertionError: assert 'unreadable' == 'withheld'
1 failed, 3 passed, 1 warning in 2.59s
```

Original vote: [votes/C3-claude-1.md](votes/C3-claude-1.md).

---

## C3 — claude-2

Vote: **REAL**
Severity: **MINOR**
own_repro: **true**

Evidence:
- Reviewed head `dfd355e439dc01bfb38fd7c86be80a96e655f7fc`; source unchanged. New aggregate guard at `src/smi_monitoring/context/store.py:108`, used by `record` at lines 250–261; baseline `1ca76ac7` had no equivalent guard.
- AC4 and S22-G8 require known lost support to win over damage in another dependency. `docs/monitoring.md:376` explicitly names **an alert window** as an original dependency; ADR 0021 says every original recent dependency governs the explanation.
- AC4's exception prevents treating damage-induced aggregate alert statuses as proof of loss. This probe independently establishes a readable `source_withdrawn` baseline; its loss is not inferred solely from the aggregate status. The damaged capture belongs to the different detection window.
- Independent probe: `voter-probes/C3-claude-2/test_independent_recent_loss.py`; literal full output: `voter-probes/C3-claude-2/probe.log`.
- Public owners produced the alert, windows, captures and investigation; `RecentMonitoring.withdraw` produced the baseline withdrawal. Only detection capture `missing_fields=5` is injected synthetic damage, so severity is capped at MINOR. No KB loss or damage is involved.
- Command (DB slot granted by lead; managed run `review-20261226052853-66225`):
```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/520c6e8315b549c89db4b708776d74e3/tree/src:/Users/makinarocks/smi-h2/sources/review/520c6e8315b549c89db4b708776d74e3/tree/tests uv run --locked pytest -c /Users/makinarocks/smi-h2/sources/review/520c6e8315b549c89db4b708776d74e3/tree/pyproject.toml -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C3-claude-2/pytest-temp /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C3-claude-2/test_independent_recent_loss.py
```
```text
withdraw=False baseline_readable=True baseline_state=available alert_support=available state=unreadable flag=False
.withdraw=True baseline_readable=True baseline_state=source_withdrawn alert_support=unavailable state=unreadable flag=False
E       AssertionError: assert 'unreadable' == 'withheld'
1 failed, 1 passed, 1 warning in 1.94s
```

Original vote: [votes/C3-claude-2.md](votes/C3-claude-2.md).

---

## C4 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- At HEAD `dfd355e439dc01bfb38fd7c86be80a96e655f7fc`, `docs/local-review.md:829` says screen state holds IDs/codes/flags/numbers only; line 927 says it never holds a source value. Both sentences are added after baseline `1ca76ac7`.
- AC10 explicitly includes applied answers in screen `state` and requires withheld values to leave it. AC11 R12 restricts the command/selection reducer. AC16 and E40 require accurate active documentation; no decided constraint permits these broader claims.
- `src/smi_review/static/client/investigation.mjs:242` stores the shown answer, and line 741 exposes its data under `state.answers`.
- Independent probe uses the tracked recorded owner response through the real mounted M2 client; it recursively locates the fixture source reference in screen state, checks its absence from reducer state, then withholds IR2 and checks removal. No invented source value or database is used.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C4-claude-1/check-retained-values.mjs`
- Exit: 0. Literal output:
```text
{"phase":"shown","source_reference":"https://example.test/account/cushion-context","retained_in_screen_state":true,"retained_in_reducer":false}
{"retained_paths":["state.answers.monitoring-investigation:09e121a7-348d-452b-bc36-47e388113ece:plain.data.knowledge.members.0.source_reference"]}
{"phase":"withheld","retained_in_screen_state":false}
```
- This is MINOR documentation drift: qualify the source-free guarantee as reducer state, and describe governed applied answers separately. The probe confirms proper removal after withholding; it does not establish a retention defect.
- Worktree remained unchanged (`git status --short` empty).

Original vote: [votes/C4-claude-1.md](votes/C4-claude-1.md).

---

## C4 — claude-2

Vote: **REAL**
Severity: **MINOR**
Own reproduction: **true**

Evidence:

- At HEAD `dfd355e439dc01bfb38fd7c86be80a96e655f7fc`, `docs/local-review.md:829` says screen state holds only IDs/codes/flags/numbers; `:927` says it never holds a source value.
- Contract AC10 explicitly includes reducer state, applied answers and label functions in screen `state`; AC11 R12 applies the source-free invariant within the command/selection reducer. AC16 requires current M2 documentation; E40/C4.8 checks absolute claims.
- `src/smi_review/static/client/investigation.mjs:242` retains shown answer data, and `:741` exposes it in `state.answers`. The window's label functions also retain source text while shown.
- Independent probe uses the tracked, recorded `tests/fixtures/s22/m2.json` via the real M2 modules and existing harness; it neither imports nor reruns the hunter probe. Both normal window and investigation navigation reproduce the mismatch without invented response values or DB changes.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/520c6e8315b549c89db4b708776d74e3/dispatches/S22-r1-review/voter-probes/C4-claude-2/independent.mjs`
- Literal output (exit 0):

```text
{"view":"window","retained_in_label_functions":"A cushion <sample>","reducer_retains_source":false}
{"view":"investigation","answer_state":"shown","retained_in_applied_answer":"https://example.test/account/cushion-context","reducer_retains_source":false}
{"after_withhold_source_reference_retained":false}
```

- The same probe confirms reducer state excludes these source values and withholding removes the tested reference. This is documentation drift, with no reproduced withholding failure.
- Both absolute screen-state sentences are additions in the reviewed range; the baseline instead says the server does not echo denied bodies into forms. No supplied decision exempts them. Both instances should distinguish reducer state from governed applied answers and labels.
- Input is real recorded owner output on documented navigation paths; MINOR follows REVIEW.md's documentation-drift scale. Worktree remains clean; no DB or full-suite run was needed.

Original vote: [votes/C4-claude-2.md](votes/C4-claude-2.md).


```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

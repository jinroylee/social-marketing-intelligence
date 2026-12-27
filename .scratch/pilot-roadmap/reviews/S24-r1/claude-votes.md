# S24 round 1 blind votes

Review HEAD: 60598d0d49bd9dda7d0ff3929e288d3c1369aa3a. Each of the ten voters was a fresh independent agent with no inherited context and received only its candidate and authorized neutral inputs. No voter saw another vote or a hunter report. Database probes ran one at a time through the managed review wrapper. The lead compiled these votes and did not cast a vote.

Tally: C1–C5 each have two REAL votes at MINOR, all with independent reproductions. This is a review-round tally, not product acceptance. Candidate C3 carries the PRE-EXISTING-class tag in candidates.md.

## C1 / claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- At pinned head `60598d0d49bd9dda7d0ff3929e288d3c1369aa3a`, `src/smi_monitoring/semantic/shift/store.py:492-493` returns `not_assessable` from the saved outcome before considering unusable judgments.
- AC8 explicitly requires `comparison.state = withheld` for a pair with a damaged item or failed stored-list membership/coverage. S24-G30 independently requires a failing stored list to give the marker, null coding and `withheld`. AC7's general outcome mapping does not waive this explicit damage rule; no decided exception applies.
- My probe builds both windows with `RecentMonitoring.poll`, saves an assessment through MC8, verifies succeeded/not_assessable/usable with `language_mix_incomparable`, then synthetically removes a stored judgment or changes its code to `angry` and rereads through MR8. Only the corruption is synthetic, so severity is MINOR.
- Command (lead granted DB slot; released after completion):
```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/1283e6ff60764d8e83bb0f3fe990d73c/tree/src:/Users/makinarocks/smi-h2/sources/review/1283e6ff60764d8e83bb0f3fe990d73c/tree/tests uv run --locked python -m pytest -p no:cacheprovider -q -s --basetemp=/Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/voter-C1-1-tmp /Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/voter-C1-1-probe.py
```
- Literal output excerpts from my managed run `review-20261228053201-13717`:
```text
{"coding": {"baseline": null, "detection": null}, "comparison_state": "not_assessable", "damage": "missing_judgment", "judgment_marker": {"code": "monitoring_value_unreadable", "state": "unreadable"}, "outcome": "not_assessable", "status": "succeeded", "usable": false}
F{"coding": {"baseline": null, "detection": null}, "comparison_state": "not_assessable", "damage": "invalid_code", "judgment_marker": {"code": "monitoring_value_unreadable", "state": "unreadable"}, "outcome": "not_assessable", "status": "succeeded", "usable": false}
E       AssertionError: assert 'not_assessable' == 'withheld'
2 failed, 2 warnings in 2.33s
```
- Probe: `voter-C1-1-probe.py`; full literal stdout: `voter-C1-1-stdout.log`; wrapper log: `voter-C1-1-probe.log` (all beside this vote).
- The branch applies to every saved `not_assessable` pair, including each AC7 result limitation. The whole shift/store.py is new in the review range (678 insertions), so this is not pre-existing.

## C1 / claude-2

# C1 — claude-2
Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Binding AC8 requires a damaged judgment item or a membership/coverage-failing list to yield an unreadable marker, null coding and pair comparison state `withheld`; S24-G30 expressly repeats the failing-list rule without an outcome exception.
- Head: `60598d0d49bd9dda7d0ff3929e288d3c1369aa3a`. At `src/smi_monitoring/semantic/shift/store.py:492-493`, the saved `not_assessable` outcome returns before usability is considered.
- My probe created both windows with `RecentMonitoring.poll`, assessed them through MC8 with the counted local model and a 20% English detection mix, verified a succeeded, usable, `language_mix_incomparable` result, then independently corrupted its stored judgments and read real MR8.
- Probe: `voter-C1-2-probe.py`; log: `voter-C1-2-probe.log`; full stdout: `../../runs/review-20261228053227-14594/stdout.log`.
- Command (lead granted and then released the DB slot):
```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/1283e6ff60764d8e83bb0f3fe990d73c/tree/src:/Users/makinarocks/smi-h2/sources/review/1283e6ff60764d8e83bb0f3fe990d73c/tree/tests uv run --locked python -m pytest -p no:cacheprovider -q -s --basetemp=/Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/voter-C1-2-tmp /Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/voter-C1-2-probe.py
```
- Literal output:
```text
{"after": {"coding": {"baseline": null, "detection": null}, "comparison_state": "not_assessable", "outcome": "not_assessable", "status": "succeeded", "support_purged": false, "unreadable_marker": true, "usable": false}, "before": {"comparison_state": "not_assessable", "outcome": "not_assessable", "usable": true}, "damage": "missing_member"}
F{"after": {"coding": {"baseline": null, "detection": null}, "comparison_state": "not_assessable", "outcome": "not_assessable", "status": "succeeded", "support_purged": false, "unreadable_marker": true, "usable": false}, "before": {"comparison_state": "not_assessable", "outcome": "not_assessable", "usable": true}, "damage": "invalid_code"}
E       AssertionError: assert 'not_assessable' == 'withheld'
2 failed, 2 warnings in 2.27s
```
- The later SQL corruption is synthetic; MINOR follows the review scale's synthetic-input cap. The shared comparison branch covers damaged judgments for any saved `not_assessable` pair, not only language mix.

## C2 / claude-1

# C2 vote: REAL

Severity: MINOR. own_repro=true. Input: synthetic SQL damage to a method document produced by public `SemanticShift.assess`.

Evidence:
- Contract AC12 explicitly includes “a method document, a version value or a pinned definition that cannot be read”; it excludes an **intact** different version or definition. Each damaged-method candidate must yield `assessment_not_usable`.
- AC8 says a method that cannot be read gives `usable` false. These requirements settle the composition order; G27/G28 do not authorize dropping other method damage.
- At `src/smi_monitoring/semantic/shift/store.py:534`, `_candidate` tests only bounded object/version type and stored definition before equality. At line 558 this excludes the damaged row; `_read` at line 440 correctly recognizes the whole method as unreadable.
- Independent probe saves fixture G, removes only `method.name`, then publicly reads assessment and history under LIVE_PAGE/D or V1/D with `minimum_change_points=38`. Both mismatches drop the damaged row. Intact counterparts correctly remain excluded.
- Both version and definition mismatch branches reproduce the class; the shared candidate filter affects every other required metadata field that can be damaged while version and definition remain readable.
- Probe: `voter-C2-1-probe.py`; ran with the lead-granted DB slot through `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<source>/src:<source>/tests uv run --locked python -m pytest -p conftest -p no:cacheprovider --basetemp=<OUT>/voter-C2-1-tmp <OUT>/voter-C2-1-probe.py -q -s`.
- Literal child output:
```text
voter-C2-1: {"assessment_id_present": false, "damaged": false, "difference": "version", "direct_usable": true, "reason": "not_assessed", "value": null}
.voter-C2-1: {"assessment_id_present": false, "damaged": false, "difference": "definition", "direct_usable": true, "reason": "not_assessed", "value": null}
.voter-C2-1: {"assessment_id_present": false, "damaged": true, "difference": "version", "direct_usable": false, "reason": "not_assessed", "value": null}
Fvoter-C2-1: {"assessment_id_present": false, "damaged": true, "difference": "definition", "direct_usable": false, "reason": "not_assessed", "value": null}
2 failed, 2 passed, 2 warnings in 2.52s
```
- Full output: `/Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/runs/review-20261228053254-15316/stdout.log`. Wrapper log: `voter-C2-1-probe.log`. Source remained clean. Check record was read; full suite was not rerun.

## C2 / claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- AC12 includes finished assessments when the method document cannot be read; each other candidate, including a damaged method, yields `assessment_not_usable`. Only an intact differing method version/definition is excluded.
- At head `60598d0d49bd9dda7d0ff3929e288d3c1369aa3a`, `src/smi_monitoring/semantic/shift/store.py:534-539` checks only bounded object/version type/pinned definition before applying equality. `_read` at line 440 requires full equality with `method_document` and marks the damaged assessment unusable at line 449.
- Independent probe `voter-C2-2-probe.py` creates Fixture G through public collection and `SemanticShift.assess`, verifies its usable result, verifies intact mismatches return `not_assessed`, then deletes only `method.name` by SQL. Public `assessment` and `points` reproduce the mismatch for a LIVE_PAGE reader and for a V1 reader with `minimum_change_points=38`.
- This is synthetic stored damage; MINOR is the REVIEW.md ceiling. Both version and definition branches share the same filter. Other missing/damaged method fields outside version/definition have the same unchecked path.
- Command: mandated `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<source>/src:<source>/tests uv run --locked python -m pytest -p conftest -p no:cacheprovider --basetemp=<OUT>/voter-C2-2-tmp <OUT>/voter-C2-2-probe.py -q -s` (DB slot granted and released).
- Literal output:
```text
voter-C2-2-version: {"damaged_direct_usable": false, "damaged_history_reason": "not_assessed", "damaged_history_value": null, "intact_mismatch_reason": "not_assessed"}
Fvoter-C2-2-definition: {"damaged_direct_usable": false, "damaged_history_reason": "not_assessed", "damaged_history_value": null, "intact_mismatch_reason": "not_assessed"}
E       AssertionError: assert 'not_assessed' == 'assessment_not_usable'
2 failed, 2 warnings in 1.64s
```
- Full output: `/Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/runs/review-20261228053432-17119/stdout.log`; wrapper log: `voter-C2-2-probe.log`.

## C3 / claude-1

Vote: REAL
Severity: MINOR
own_repro: true

AC8 requires unreadable typed columns (including time) to show a marker or null and says, "No such value gives a 503."
At HEAD 60598d0d49bd9dda7d0ff3929e288d3c1369aa3a, `shift/store.py:609,615` returns a null cursor position for null `recorded_at`; `monitoring_reads.py:1128` concatenates that position as text.
My independent probe builds both windows through `RecentMonitoring.poll` and an assessment through the real shift owner, verifies all three reads return 200, then drops the time's NOT NULL constraint and sets only that column to NULL.
This fault is synthetic, so MINOR is the severity ceiling. E142 explicitly permits fault DDL for typed-column tests; the general AC8 time requirement covers this case.
The failure affects both MR7 topic-filter variants. MR8 retains the readable row and returns the permitted unreadable marker. The older owner pattern exists at base; this vote concerns only S24's new shift instance.
Probe: `voter-C3-1-probe.py::test_null_recorded_at_breaks_only_list`; exact command and first-attempt correction are in `voter-C3-1-verification.md`.
Literal corrected-run output (`runs/review-20261228053550-19067/stdout.log`):
```text
BEFORE /assessments/semantic_shift/1deb36e6-345e-4598-927d-e730e2a94180 200
BEFORE /assessments 200
BEFORE /assessments 200
STORED_TIME_AND_POSITION {'recorded_at': None, 'position': None}
AFTER /assessments/semantic_shift/1deb36e6-345e-4598-927d-e730e2a94180 200 None {'state': 'unreadable', 'code': 'monitoring_value_unreadable'}
AFTER /assessments?method=semantic_shift 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None} None
AFTER /assessments?method=semantic_shift&topic=cushion 503 {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None} None
1 passed, 2 warnings in 1.74s
```

## C3 / claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- At review HEAD `60598d0d49bd9dda7d0ff3929e288d3c1369aa3a`, a real `RecentMonitoring.poll` pair and `SemanticShift.assess` produce a readable assessment; control MR7 returns 200.
- AC8 explicitly requires an unreadable typed time column to give the marker or null in its own key: “No such value gives a 503.” E142 establishes fault DDL in the test schema as an accepted damage-testing convention.
- After dropping `recorded_at` NOT NULL and setting that time to NULL, MR8 retains readable fields and marks only the time; both unfiltered and topic-filtered MR7 fail.
- `src/smi_monitoring/semantic/shift/store.py:609` selects a NULL epoch position and returns it at line 615; `src/smi_review/monitoring_reads.py:1128` concatenates it as text. The new shift instance is in range although the pattern predates S24 in other owners.
- Synthetic input: the normal producer and schema prohibit this NULL, so REVIEW.md caps severity at MINOR.
- Own probe: `voter-C3-2-probe.py`; command ran through the authorized `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<source>/src:<source>/tests uv run --locked python -B -m pytest -p no:cacheprovider -s -q <OUT>/voter-C3-2-probe.py --basetemp=<OUT>/voter-C3-2-tmp`.
- Full command output: `voter-C3-2-output.log`; managed run `review-20261228053524-18517`, source SHA matches review HEAD, exit 0.

Literal probe output:
```text
CONTROL 200 1
MR8 200 null
MR8_RECORDED_AT {"code": "monitoring_value_unreadable", "state": "unreadable"}
MR7 503 {"code": "unavailable", "next_action": "retry-read", "phase": "request", "reason": null, "retry_kind": "same-read"}
MR7_TOPIC 503 {"code": "unavailable", "next_action": "retry-read", "phase": "request", "reason": null, "retry_kind": "same-read"}
```

## C4 / claude-1

# C4 — REAL, MINOR

own_repro=true. Review head: `60598d0d49bd9dda7d0ff3929e288d3c1369aa3a`.

Evidence (real tracked guidance and documented configured application):
- AC12 requires registration when a shift definition is configured; AC16 requires `smi_monitoring/history/AGENTS.md` to describe the contract's interface and invariants.
- `src/smi_monitoring/history/AGENTS.md:15` still states, without a version or configuration qualification, that `coded_negative_share` has no method. The S23 label in an earlier sentence names the engagement registration; it does not qualify this separate absence sentence.
- The S24 diff adds registration at `src/smi_review/app.py:122` and contradictory current guidance at history `AGENTS.md:17`, leaving the older absence statement intact. This drift is introduced by S24, though the sentence predates it.
- C4.3 requires each old-version rule in a touched section to name its version or exception; C4.4 covers active absence claims. No supplied decision exempts this sentence. REVIEW.md classifies doc drift that misstates behavior as MINOR.
- Own reproduction (no database needed), log: `voter-C4-1-repro.log`:
```sh
git grep -n -F 'coded_negative_share` has no method' -- docs src implementation-roadmap
git grep -n -F "self.history.register('coded_negative_share'" -- src/smi_review/app.py
```
Literal output:
```text
src/smi_monitoring/history/AGENTS.md:15:The installed registered series is `matched_age_likes` (S23): `ReviewApp` registers it with the version `PRODUCT_METHOD_VERSION` of `smi_monitoring.engagement`, the unit `likes` and `read_points = EngagementAlerts.points`, only when the engagement owner is configured. Otherwise it stays `unavailable` with `method_not_installed`. `coded_negative_share` has no method. This owner does not import the engagement owner, and `POINT_REASONS` does not change.
src/smi_review/app.py:122:            self.history.register('coded_negative_share', shift.PRODUCT_METHOD_VERSION, self.semantic_shift.points, unit='percent')
```

## C4 / claude-2

# C4 vote — claude-2

Vote: **REAL**
Severity: **MINOR**
Own reproduction: **true**

Evidence:
- AC12 requires registration of `coded_negative_share` when a shift definition is configured; AC16 requires the history AGENTS.md to state the contract's interface and invariants.
- At review HEAD `60598d0d49bd9dda7d0ff3929e288d3c1369aa3a`, `src/smi_monitoring/history/AGENTS.md:15` still states without an exception that this series has no method. The configured path at `src/smi_review/app.py:121-122` installs it, and the added paragraph at history/AGENTS.md:17 describes that installation.
- The `(S23)` label describes `matched_age_likes` in a different sentence; it does not qualify the `coded_negative_share` sentence as historical. Catalog C4.3 requires each old-rule sentence in a touched section to name its version or exception.
- The base-to-head diff adds the installed method and the new paragraph while retaining the old absence sentence. The tracked configured application is a real path. REVIEW.md explicitly rates misleading doc drift MINOR; the added paragraph limits impact but does not remove the contradiction.
- Probe: `sh OUT/voter-C4-2-probe.sh` from the source checkout; saved output: `OUT/voter-C4-2-probe.log`. No database or live-provider call was needed.

Literal probe output:
```text
60598d0d49bd9dda7d0ff3929e288d3c1369aa3a
src/smi_monitoring/history/AGENTS.md:15:The installed registered series is `matched_age_likes` (S23): `ReviewApp` registers it with the version `PRODUCT_METHOD_VERSION` of `smi_monitoring.engagement`, the unit `likes` and `read_points = EngagementAlerts.points`, only when the engagement owner is configured. Otherwise it stays `unavailable` with `method_not_installed`. `coded_negative_share` has no method. This owner does not import the engagement owner, and `POINT_REASONS` does not change.
src/smi_review/app.py:121:        if monitoring_semantic_shift_definition is not None:
src/smi_review/app.py-122-            self.history.register('coded_negative_share', shift.PRODUCT_METHOD_VERSION, self.semantic_shift.points, unit='percent')
src/smi_monitoring/history/AGENTS.md:17:S24 adds the registered series `coded_negative_share`: `ReviewApp` registers it with the version `PRODUCT_METHOD_VERSION` of `smi_monitoring.semantic.shift`, the unit `percent` and `read_points = SemanticShift.points`, only when a shift definition is configured. Otherwise it stays `unavailable` with `method_not_installed`. A point comes from the newest usable assessment of the window as detection window with the version and definition of the owner (a newer purged one wins), and it has the detection negative share, the negative posts as `numerator` and the resolved posts as `denominator`. A model route that is None does not remove the series. This owner calls no shift rule and imports no shift module.
```

## C5 / claude-1

# C5 vote — REAL, MINOR

own_repro=true. Input is real: the tracked accepted ADR and production method registry/dispatch.
Evidence:
- `docs/adr/0021-pinned-local-alert-context.md:5` describes two retained methods without a historical qualification; status remains accepted at line 3.
- AC11 explicitly adds the third context kind and M2 wire method `semantic_shift`; S24-Q11 agrees. The repository documentation rule requires current architecture/interface documentation, and REVIEW.md expressly includes ADR drift as a finding; C4.8 says to check ADRs the ticket makes false.
- This ADR remains an active dependency of `src/smi_monitoring/context/AGENTS.md:3` and `docs/monitoring.md:606`; the new ADR 0029 does not qualify or supersede its count.
- Independent command (lead-authorized standard-library probe): `PYTHONDONTWRITEBYTECODE=1 python3 -B /Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/voter-C5-1-probe.py`
- Literal output:
```text
HEAD: 60598d0d49bd9dda7d0ff3929e288d3c1369aa3a
ADR line 3: Status: accepted
ADR line 5: An alert investigation composes one of the two retained alert methods with one bounded literal query.
BASE M2 methods (2): volume, controversy
HEAD M2 methods (3): volume, controversy, semantic_shift
HEAD context dispatch quantitative: volume reader
HEAD context dispatch semantic: controversy reader
HEAD context dispatch semantic_shift: semantic shift reader
ADR unchanged from base: True
```
- The probe parses the real base/head registry and executes the tracked head `_reader` body without I/O. This establishes the claimed count mismatch; no database is needed for this documentation finding.
- MINOR matches REVIEW.md's explicit doc-drift severity. The base had two methods, so the mismatch is introduced by S24. No decided point exempts ADR 0021.
- Initial uv launch failed because the read-only source has no `.venv`; the lead authorized `python3 -B` for this static probe. The failure and clean source status are retained in `voter-C5-1-verification.log`.

## C5 / claude-2

# C5 vote: REAL — MINOR

own_repro=true. Input classification: real tracked interface/documentation; no synthetic state or database required.

Evidence:
- `docs/adr/0021-pinned-local-alert-context.md:5` still unqualifiedly states “two retained alert methods”; line 3 remains `Status: accepted`.
- S24-Q11 / AC11 adds `semantic_shift` to the context owner and M2. `src/smi_review/investigation_reads.py:56` now registers volume, controversy and semantic_shift; `src/smi_monitoring/context/store.py:109` dispatches the new kind.
- `src/smi_monitoring/context/AGENTS.md:3` still directs maintainers to ADR 0021. The new ADR 0029 adds the method but does not scope or supersede ADR 0021’s count.
- Repository documentation guidance requires interface descriptions to match the implementation; C4.8 explicitly says to check ADRs that the ticket makes false. REVIEW.md assigns doc drift MINOR.
- Own command (exit 0): `python3 -B /Users/makinarocks/smi-h2/outputs/review/1283e6ff60764d8e83bb0f3fe990d73c/dispatches/S24-r1-review/voter-C5-2-probe.py`

Literal output:
```text
HEAD: 60598d0d49bd9dda7d0ff3929e288d3c1369aa3a
ADR status: Status: accepted
ADR statement: An alert investigation composes one of the two retained alert methods with one bounded literal query.
Base public M2 methods: volume, controversy | count: 2
Head public M2 methods: volume, controversy, semantic_shift | count: 3
ADR unchanged from base: True
ADR count is stale: True
```

## Machine-readable votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

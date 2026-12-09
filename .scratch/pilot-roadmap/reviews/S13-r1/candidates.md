# S13 round 1 candidates

Pinned review worktree HEAD: 81f0be22db7d82adfb86c822c6f21d01d7c5cb58.
Review range: 4499aa6f0cb1b8f15847295e998d1f7ce03073a2..1e7657256b4d83e5c49fd5e3a3b8215c13fd42fd.
The coordinator corrected the merge-step baseline typo and authorized L1–L3 together, then fresh L4 when a slot opened.
All reproduction inputs are synthetic; all proposed severities are MINOR.
PRE-EXISTING is checked against the corrected baseline with git show; see baseline-checks.json.

No decided finding is repeated: the S13-decided.md entries address approved test/guard changes, defined support caps, projection omissions, generated planning files and known test evidence. These seven claims concern separate reproduced violations of the retained contract. No vote is recorded here.

Merge map: L4-1 duplicates L2-1 (C3) and L2-2 (C4); L4-2 duplicates the TR2 instance of L2-4 (C6). Other hunter findings are distinct. The L4 database batch used a control-checkout Python executable; that runner deviation is recorded in execution-notes.md and is not relied on as compliant database evidence. C3/C4/C6 retain the independent L2 managed-uv reproductions.

## C1

- Lenses: L1
- Tag: spec-intent
- Proposed severity: MINOR
- Reproduction input: synthetic
- PRE-EXISTING: no
- Baseline evidence: status.py does not exist at the baseline. TR2 wrong-type progress projection is new; current store.py:549 supplies a fallback before status.py:228 projects it.

## S13-R1-L1-1 — Wrong-type progress is displayed as recorded progress

- Class: `spec-intent` (C3.7); severity: **MINOR**.
- Input: **synthetic**, explicit SQL tamper of a queued F13 task's `progress` to a JSON string. The task itself is admitted by the real campaign producer. No claim that a documented producer stores this value.
- Location: `src/smi_tasks/status.py:212`, `src/smi_tasks/status.py:228`; fallback source `src/smi_tasks/store.py:552`.
- Expected: AC4's final bullet and `docs/tasks.md:837` say a wrong-type stored `progress` object reads as `{"state":"unreadable","code":"task_value_unreadable"}` and TR2 still answers 200.
- Actual: TR2 returns `{"phase":"queued"}`. The shared reader turns the damaged value into a task-status fallback; the new status projection then presents that fallback as recorded progress. Unlike `scope`, `limits` and `coverage`, it never preserves the unreadable marker. Existing E19 coverage asserts `waiting.code` and `resumable`, so it does not catch the wrong `progress` projection.
- All instances found: the TR2 `progress` projection at line 228; it applies to every non-object stored progress value. The tested instance is a JSON string.
- Decided-list status: not a decided point. This is the more specific wrong-type projection required by AC4, not a request to change valid legacy values.
- Reproduction: `test_l1_probe.py::test_progress_wrong_type` in this directory. The probe admits the task, applies `UPDATE acquisition_tasks SET progress='"not-an-object"'::jsonb WHERE id=%s`, and reads the real HTTP TR2.

Location clarification from lead's source read: the shared fallback is current store.py:549 (not the hunter's :552); the new TR2 projection is status.py:212,228.

### Reproduction command and run evidence (verbatim hunter record)

Both database probes were run sequentially under the expressly granted review lease with this exact command:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/tests:/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/src UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/uv-cache uv run --locked --no-sync python -m pytest -p no:cacheprovider --basetemp /Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/l1-tmp -s -q /Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/test_l1_probe.py
```


Literal output:

```text
PROGRESS {"http": 200, "progress": {"phase": "queued"}}
E       AssertionError: assert {'phase': 'queued'} == {'state': 'un...e_unreadable'}
2 failed, 1 warning in 3.73s
```
The total is the two-test batch; this candidate concerns only test_progress_wrong_type.


## C2

- Lenses: L1
- Tag: spec-intent
- Proposed severity: MINOR
- Reproduction input: synthetic
- PRE-EXISTING: no
- Baseline evidence: progress.py does not exist at the baseline. New record() writes deduplication identity only in the retained event row.

## S13-R1-L1-2 — Retention removes the replay identity with the event

- Class: `spec-intent` (C2.8/C6.4); severity: **MINOR**.
- Input: **synthetic**. The probe invokes the task owner's event writer directly with a replayed effect after 1,000 later owner-written events; the chosen `waiting:original` / `waiting:later:N` effect strings are synthetic, rather than worker-produced attempt/recovery identities. No documented end-to-end worker path to this replay is claimed.
- Location: `src/smi_tasks/progress.py:139`, `src/smi_tasks/progress.py:142`.
- Expected: the Effect identity definition (S13-G5) says only a replay of the same commit is not written again; AC1 says a replay writes no event. Retention should remove display history without making an already recorded effect new.
- Actual: the only deduplication record is the retained event row. Once it is deleted, `ON CONFLICT (task_id,effect)` no longer recognizes its effect. The replay inserts a fresh event and advances the head. The E70 test checks only a replay whose original event is still retained; the retention tests do not compose this behavior with replay.
- All instances found: the shared `progress.record` writer, affecting any effect whose original row has left the retained 1,000-event window. No independent deduplication state was found in the schema or worker call paths.
- Decided-list status: not a decided point. The reproduction composes the accepted retention and replay rules; it does not object to the 1,000-event cap.
- Reproduction: `test_l1_probe.py::test_replay_after_retention` in this directory. It writes an original effect, writes 1,000 later events, then replays the original effect and compares heads.

### Reproduction command and run evidence (verbatim hunter record)

Both database probes were run sequentially under the expressly granted review lease with this exact command:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/tests:/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/src UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/uv-cache uv run --locked --no-sync python -m pytest -p no:cacheprovider --basetemp /Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/l1-tmp -s -q /Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/test_l1_probe.py
```


Literal output:

```text
FREPLAY {"after_head": 1003, "before_head": 1002, "removed_through": 3}
E       assert 1003 == 1002
2 failed, 1 warning in 3.73s
```
The total is the two-test batch; this candidate concerns only test_replay_after_retention.


## C3

- Lenses: L2, L4
- Tag: hostile-input; registry-drift
- Proposed severity: MINOR
- Reproduction input: synthetic
- PRE-EXISTING: no
- Baseline evidence: status.py does not exist at the baseline. Baseline lineage/__init__.py interpretation projection explicitly checks isinstance(status, str) before membership.

## S13-R1-L2-1 — Wrong-type interpretation status crashes TR2

- Class: `hostile-input` (C3.7); severity: **MINOR**; input: **synthetic**.
- Location: `src/smi_tasks/status.py:126`.
- Expected: AC4 and S13-G20 require a stored scalar of a wrong type to read as null, with TR2 HTTP 200. AC13 permits the shared reader to tolerate wrong-type stored values. The interpretation projection should become null.
- Actual: set membership is attempted before checking that the stored interpretation status is a string. A list or object raises TypeError, and the public route answers HTTP 503.
- Reproduction: `test_l2_probe.py::test_task_json`, with SQL `UPDATE acquisition_tasks SET coverage=%s::jsonb WHERE id=%s`, values `{"interpretation":{"status":[]}}` and `{"interpretation":{"status":{}}}`; read through `tasks.status` and real HTTP TR2. Literal output (unrelated variable envelope suffix omitted):

```text
CASE coverage {"interpretation": {"status": []}}
OWNER_READ RETURN
STATUS TypeError: cannot use 'list' as a set element (unhashable type: 'list')
LINEAGE RETURN
TR2 HTTP 503
TR4 HTTP 200
CASE coverage {"interpretation": {"status": {}}}
OWNER_READ RETURN
STATUS TypeError: cannot use 'dict' as a set element (unhashable type: 'dict')
LINEAGE RETURN
TR2 HTTP 503
TR4 HTTP 200
```

- Instances found: both list and object status values in `_interpretation`; the existing `TaskLineage.read` interpretation projection already checks `isinstance(status, str)` and is the passing control.
- Baseline: **not pre-existing**; `status.py` and TR2 are new in this range.

### Reproduction command and run evidence (verbatim hunter record)

Let `OUT=/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review` and `TREE=/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree`. From TREE, the successful real-database commands were:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$OUT/l2-probes" --basetemp="$OUT/l2-probes/tmp" -s -q "$OUT/l2-probes/test_l2_probe.py"
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$OUT/l2-probes" --basetemp="$OUT/l2-probes/tmp-more" -s -q "$OUT/l2-probes/test_l2_more.py" "$OUT/l2-probes/test_l2_probe.py::test_first_filesystem_save"
```

The probe file was corrected between runs only for `test_first_filesystem_save`: its first version blocked the constructor, rather than the first payload save. That original failure is preserved, and is not a finding. The current file blocks the payload root after constructing the worker. The first successful fixture batch logged `13 passed` plus that initial filesystem-probe failure; the second batch logged `12 passed` (the probes print actual results rather than asserting a favorable result).

Raw real-run logs:

- `/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/runs/review-20261209170316-63017/stdout.log`
- `/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/runs/review-20261209170414-63905/stdout.log`

An earlier wrapper launch failed before tests because pre-wrapper PYTHONPATH was stripped (`Error importing plugin "conftest": No module named 'conftest'`); preserved in `l2-probes/probe.log`. Successful launches set explicit PYTHONPATH inside the wrapped command. All DB commands ran sequentially under the managed review wrapper. Database lease released to the lead after the second batch.


## C4

- Lenses: L2, L4
- Tag: hostile-input; registry-drift
- Proposed severity: MINOR
- Reproduction input: synthetic
- PRE-EXISTING: no
- Baseline evidence: Both progress.py and lineage/current.py are absent at the baseline; known_actor() and its new projections are new.

## S13-R1-L2-2 — Wrong-type actor kind crashes TR4 instead of becoming null

- Class: `hostile-input` (C3.7); severity: **MINOR**; input: **synthetic**.
- Location: `src/smi_tasks/progress.py:79`; caller `src/smi_tasks/lineage/current.py:57`.
- Expected: Definitions “Known values”, AC6 and S13-G22 require a stored actor whose kind is not `human` or `automation` to read as null; TR4 stays HTTP 200.
- Actual: the new actor validator uses an unchecked kind as a set member. An actor with list/object kind raises TypeError. The attempt loader returns the otherwise valid resumed_by list, then TR4 fails during projection.
- Reproduction: `test_l2_probe.py::test_actor_json`; SQL `UPDATE acquisition_attempts SET resumed_by=%s::jsonb WHERE task_id=%s`; real lineage composition and real HTTP read. Literal output (unrelated envelope suffix omitted):

```text
RESUMED [{"actor_id": "w", "kind": []}] TypeError: cannot use 'list' as a set element (unhashable type: 'list')
TR4 HTTP 503
RESUMED [{"actor_id": "w", "kind": {}}] TypeError: cannot use 'dict' as a set element (unhashable type: 'dict')
TR4 HTTP 503
```

- Instances found: list and object kind values in each `resumed_by` item. The same validator also serves the stored TR2 execution actor (`status.py:218`); this sibling call shares the defect, though that live-owner variant was not independently SQL-probed. Producer and initiator kinds come from text columns, so those callers cannot supply these JSON shapes.
- Baseline: **not pre-existing**; validator and TR4 projection are new.

### Reproduction command and run evidence (verbatim hunter record)

Let `OUT=/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review` and `TREE=/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree`. From TREE, the successful real-database commands were:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$OUT/l2-probes" --basetemp="$OUT/l2-probes/tmp" -s -q "$OUT/l2-probes/test_l2_probe.py"
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$OUT/l2-probes" --basetemp="$OUT/l2-probes/tmp-more" -s -q "$OUT/l2-probes/test_l2_more.py" "$OUT/l2-probes/test_l2_probe.py::test_first_filesystem_save"
```

The probe file was corrected between runs only for `test_first_filesystem_save`: its first version blocked the constructor, rather than the first payload save. That original failure is preserved, and is not a finding. The current file blocks the payload root after constructing the worker. The first successful fixture batch logged `13 passed` plus that initial filesystem-probe failure; the second batch logged `12 passed` (the probes print actual results rather than asserting a favorable result).

Raw real-run logs:

- `/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/runs/review-20261209170316-63017/stdout.log`
- `/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/runs/review-20261209170414-63905/stdout.log`

An earlier wrapper launch failed before tests because pre-wrapper PYTHONPATH was stripped (`Error importing plugin "conftest": No module named 'conftest'`); preserved in `l2-probes/probe.log`. Successful launches set explicit PYTHONPATH inside the wrapped command. All DB commands ran sequentially under the managed review wrapper. Database lease released to the lead after the second batch.


## C5

- Lenses: L2
- Tag: hostile-input; PRE-EXISTING
- Proposed severity: MINOR
- Reproduction input: synthetic
- PRE-EXISTING: yes
- Baseline evidence: Baseline store.py:497-498 subtracts keys from non-object scope; :522 converts supplementation with dict(...); :524 iterates its support entries without guards. Baseline lineage/__init__.py:71 performs membership on scope.schedule without checking its type. The same operations remain at current store.py:538,566,568 and lineage/__init__.py:72.

## S13-R1-L2-3 — Shared owner still throws for several wrong-type stored JSON fields

- Class: `hostile-input` (C3.7); severity: **MINOR**; input: **synthetic**; **PRE-EXISTING** owner defects, now contrary to the explicit S13 tolerant-read requirement.
- Locations: `src/smi_tasks/store.py:538`, `src/smi_tasks/store.py:566`, `src/smi_tasks/store.py:568`, `src/smi_tasks/lineage/__init__.py:72` (called by new `lineage/current.py:69` and `status.py:210`).
- Expected: AC4, AC6 and S13-G20 require wrong-type task JSON to read as unreadable or empty; AC13 explicitly permits this change in the shared reader. TR2/TR4 must answer 200, and owner reads must return.
- Actual: three unchecked shapes still throw. Root scope scalars hit PostgreSQL JSON subtraction; scope.schedule scalars hit a membership check; supplementation scalars and malformed support entries hit dict/iteration/subscript conversions. TR2 and/or TR4 answer 503.
- Reproduction: both command batches above, `test_task_json` and `test_more`; each test stores the named JSON through SQL before invoking owner reads and both HTTP routes. Literal output (unrelated envelope suffix omitted):

```text
CASE scope null len=4
OWNER_READ InvalidParameterValue: cannot delete from scalar
TR2 HTTP 503
TR4 HTTP 503
CASE scope "text" len=6
OWNER_READ InvalidParameterValue: cannot delete from scalar
TR2 HTTP 503
TR4 HTTP 503
CASE scope 12 len=2
OWNER_READ InvalidParameterValue: cannot delete from scalar
TR2 HTTP 503
TR4 HTTP 503
CASE scope {"schedule": null}
OWNER_READ RETURN
STATUS RETURN
LINEAGE TypeError: argument of type 'NoneType' is not a container or iterable
TR2 HTTP 200
TR4 HTTP 503
CASE scope {"schedule": 4}
OWNER_READ RETURN
STATUS RETURN
LINEAGE TypeError: argument of type 'int' is not a container or iterable
TR2 HTTP 200
TR4 HTTP 503
CASE supplementation "secret /srv/private.json"
OWNER_READ ValueError: dictionary update sequence element #0 has length 1; 2 is required
STATUS ValueError: dictionary update sequence element #0 has length 1; 2 is required
LINEAGE ValueError: dictionary update sequence element #0 has length 1; 2 is required
TR2 HTTP 503
TR4 HTTP 503
CASE supplementation {"support": 1}
OWNER_READ TypeError: 'int' object is not iterable
TR2 HTTP 503
TR4 HTTP 503
CASE supplementation {"support": [null]}
OWNER_READ TypeError: 'NoneType' object is not subscriptable
TR2 HTTP 503
TR4 HTTP 503
```

- All additional reproduced instances: supplementation JSON integer of 5,001 digits and nested arrays of depth 10,000 each decode to text/marker then fail at the same `dict(...)` conversion, with owner ValueError and TR2/TR4 503. Controls scope `[]`, scope.schedule `[]`, limits null/string, progress null return through the tested routes. No SQL NULL was stored in NOT NULL columns.
- Baseline check: `git show 4499aa6f0cb1b8f15847295e998d1f7ce03073a2:src/smi_tasks/store.py` and the same command for `lineage/__init__.py` contain all four failing operations unchanged. Reported separately so the lead can retain the PRE-EXISTING tag rather than calling these new regressions.

### Reproduction command and run evidence (verbatim hunter record)

Let `OUT=/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review` and `TREE=/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree`. From TREE, the successful real-database commands were:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$OUT/l2-probes" --basetemp="$OUT/l2-probes/tmp" -s -q "$OUT/l2-probes/test_l2_probe.py"
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$OUT/l2-probes" --basetemp="$OUT/l2-probes/tmp-more" -s -q "$OUT/l2-probes/test_l2_more.py" "$OUT/l2-probes/test_l2_probe.py::test_first_filesystem_save"
```

The probe file was corrected between runs only for `test_first_filesystem_save`: its first version blocked the constructor, rather than the first payload save. That original failure is preserved, and is not a finding. The current file blocks the payload root after constructing the worker. The first successful fixture batch logged `13 passed` plus that initial filesystem-probe failure; the second batch logged `12 passed` (the probes print actual results rather than asserting a favorable result).

Raw real-run logs:

- `/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/runs/review-20261209170316-63017/stdout.log`
- `/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/runs/review-20261209170414-63905/stdout.log`

An earlier wrapper launch failed before tests because pre-wrapper PYTHONPATH was stripped (`Error importing plugin "conftest": No module named 'conftest'`); preserved in `l2-probes/probe.log`. Successful launches set explicit PYTHONPATH inside the wrapped command. All DB commands ran sequentially under the managed review wrapper. Database lease released to the lead after the second batch.


## C6

- Lenses: L2, L4
- Tag: hostile-input; doc-drift; PRE-EXISTING (partial)
- Proposed severity: MINOR
- Reproduction input: synthetic
- PRE-EXISTING: yes
- Baseline evidence: PARTIAL: baseline lineage/__init__.py:67-72 copies the same authority.route, route_version and schedule values without scalar validation. That instance is PRE-EXISTING. status.py and lineage/current.py are absent at baseline: TR2 projection and public TR4 forwarding are new. The candidate retains this distinction rather than treating all instances as regressions.

## S13-R1-L2-4 — Scope/authority projection echoes tampered paths and prose from closed metadata fields

- Class: `hostile-input` (C3.7); severity: **MINOR**; input: **synthetic**, no real secret used.
- Locations: `src/smi_tasks/status.py:85` and `src/smi_tasks/status.py:88`; `src/smi_tasks/lineage/current.py:112` forwards `trace['authority']` from `src/smi_tasks/lineage/__init__.py:68`.
- Expected: AC7 permits free text only in TR2 scope.purpose, scope.search_queries and scope.discovery.query. No S13 read may contain a file/manifest path, source prose or non-app URL. S13-G20 also says wrong-type scalars read as null.
- Actual: this is a key allowlist only; arbitrary stored values are copied wholesale under accepted metadata keys. TR2 and TR4 return 200 containing a fabricated private path, caption text and external URL, including an object in route_version. The reply budget bounds size but does not sanitize these values.
- Reproduction: `test_l2_probe.py::test_scope_text_leak`, stores the following scope through `UPDATE acquisition_tasks SET scope=%s::jsonb WHERE id=%s`, then reads both real HTTP routes. Literal returned scope/authority output:

```text
LEAK /tasks/84c0a207-34fd-4c07-bed7-2b4d1722be3e 200 {"route": "secret /srv/private.json", "route_version": {"caption": "private caption"}, "manifest_hash": "https://provider.invalid/secret", "subject_ids": ["secret /tmp/private.json"], "discovery": {"subject_ids": ["private caption"]}, "schedule": {"operator_id": "https://provider.invalid/secret"}}
LEAK /tasks/84c0a207-34fd-4c07-bed7-2b4d1722be3e/lineage?synthetic=true 200 {"origin": "campaign", "initiator": {"actor_id": "task-marketer", "kind": "human"}, "scope_version": "campaign-offline-v1", "route": "secret /srv/private.json", "route_version": {"caption": "private caption"}, "approval": null, "schedule": {"operator_id": "https://provider.invalid/secret"}}
```

- Instances found by SQL probe: TR2 route, route_version, manifest_hash, subject_ids, discovery.subject_ids, schedule.operator_id; TR4 authority.route, authority.route_version, authority.schedule.operator_id. A separate wrong-type route array is also returned 200 in both routes.
- Baseline: TR2 scope projection is **new**. The owner authority-copy operation is **PRE-EXISTING**, but its new public TR4 forwarding is in this range. The baseline had no S13 TR2/TR4 routes; preserve this distinction when merging.

Location clarification from lead's source read: the new TR4 authority forwarding is current lineage/current.py:115 (not the hunter's :112). PRE-EXISTING applies to the unchanged owner authority-copy instance, not to the new TR2 scope projection.

### Reproduction command and run evidence (verbatim hunter record)

Let `OUT=/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review` and `TREE=/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree`. From TREE, the successful real-database commands were:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$OUT/l2-probes" --basetemp="$OUT/l2-probes/tmp" -s -q "$OUT/l2-probes/test_l2_probe.py"
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TREE/src:$TREE/tests" uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir="$OUT/l2-probes" --basetemp="$OUT/l2-probes/tmp-more" -s -q "$OUT/l2-probes/test_l2_more.py" "$OUT/l2-probes/test_l2_probe.py::test_first_filesystem_save"
```

The probe file was corrected between runs only for `test_first_filesystem_save`: its first version blocked the constructor, rather than the first payload save. That original failure is preserved, and is not a finding. The current file blocks the payload root after constructing the worker. The first successful fixture batch logged `13 passed` plus that initial filesystem-probe failure; the second batch logged `12 passed` (the probes print actual results rather than asserting a favorable result).

Raw real-run logs:

- `/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/runs/review-20261209170316-63017/stdout.log`
- `/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/runs/review-20261209170414-63905/stdout.log`

An earlier wrapper launch failed before tests because pre-wrapper PYTHONPATH was stripped (`Error importing plugin "conftest": No module named 'conftest'`); preserved in `l2-probes/probe.log`. Successful launches set explicit PYTHONPATH inside the wrapped command. All DB commands ran sequentially under the managed review wrapper. Database lease released to the lead after the second batch.


## C7

- Lenses: L3
- Tag: composition-order
- Proposed severity: MINOR
- Reproduction input: synthetic
- PRE-EXISTING: no
- Baseline evidence: lineage/current.py is absent at baseline; the new pair-aggregating consumer is new. Baseline support/reader.py:75 already requires unique observation IDs.

# S13-R1-L3-1 — Two derivations of one observation cannot compose through TR4

- Class: `composition-order` (pair deduplication and owner validity batching).
- Severity: **MINOR**; reproduction input is **synthetic**. Both derivations are created by the real canonical owner, but SQL installs both pairs in the task's prepared support. The current worker does not produce this two-derivation prepared-support shape.
- Location: `src/smi_tasks/lineage/current.py:88` (aggregation at lines 74–81).
- Expected: contract AC6 and `docs/tasks.md` §TR4 define each distinct `(observation_id, derivation_id)` pair as a support item. Every item below 10,000 is checked; superseded support is excluded and counted in `support_restricted`, while the remaining lineage stays visible. For two real derivations of one observation, the expected result is HTTP 200, `support_count=2`, `support_restricted=1`, and one visible current pair.
- Actual: pair deduplication preserves both distinct pairs, then sends them together to `IngestedEvidence.validity`. That port's `_pairs` validator requires unique **observation** IDs (`src/smi_ingestion/support/reader.py:75`), so the read fails before it can classify either pair. The public route returns HTTP 400 `invalid_request` and no lineage data. Adding an older derivation to otherwise readable support removes the entire result.
- All instances: the single ingestion-validity call in `TaskLineage.current`, used by `GET /api/v1/tasks/{task_id}/lineage`. Both attempt support and publication support enter the same aggregate.
- Baseline: the unique-observation restriction of the validity port existed at `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`; `lineage/current.py` and this new consumer did not exist. This is a new composition mismatch, not a change to the existing validity port.
- Decided list: no decided item covers multiple derivations of one observation.

Reproduction file: `OUT/l3-pair-probe.py::test_distinct_derivations_of_one_observation`. It builds a real published F13 task, remaps its observation through `CanonicalWriter.apply` to create a second derivation (which supersedes the first), installs both pairs through the existing SQL tamper helper, and calls the real HTTP route.

Command (OUT is the request's parent directory):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR="$OUT/l3-uv-cache" PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/tests uv run --locked pytest -q -s -p no:cacheprovider -p conftest --basetemp="$OUT/l3-pair-tmp" "$OUT/l3-pair-probe.py"
```

Literal output from managed run `review-20261209170741-66309`:

```text
HTTP 400 {'api_version': 1, 'kind': 'error', 'correlation_id': '2e44a3d5-fd38-4ab9-9204-77e51bb40a46', 'data': {}, 'allowed_actions': [], 'checked_at': '2026-12-09T08:07:47.161550+00:00', 'frontier': None, 'display_valid_until': None, 'content_state': 'source_free', 'error': {'code': 'invalid_request', 'phase': 'request', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None}}
>       assert code == 200
E       assert 400 == 200
1 failed, 2 warnings in 2.20s
```

Other probes: the focused managed filter/subset, filter-before-limit, 130-task pagination, E29 owner/inbox/CLI/runnable/S12 caller, and revoked-support-before-cap checks passed (7 tests, run `review-20261209170631-65602`). `node --test tests/client/tasks.test.mjs` passed all 17 tests. Baseline diffs and old-route/ticket/retention/default/table-count searches found no additional L3 candidate. Source `git status --short` remained empty.

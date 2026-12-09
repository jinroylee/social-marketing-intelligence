# L2 hostile-input findings

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree`; HEAD `81f0be22db7d82adfb86c822c6f21d01d7c5cb58`; `git branch --show-current` returned an empty line. Source was not changed (`git status --short` returned empty). Scope baseline checked with the corrected `4499aa6f0cb1b8f15847295e998d1f7ce03073a2`.

All four findings below use **synthetic SQL tamper input**, so each is **MINOR**. The underlying F13 task, run and publication are written by the real producers; only the named stored field is changed by SQL. No live provider is used. None repeats a decided finding.

## Reproduction commands and artifacts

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

## Other probes and passing controls

- `l2-probes/parser_probe.py` runs the real TR1/TR3/TR4 parsers on Unicode/CJK, NFC/NFD accents, full-width forms, case-folding characters, empty/whitespace/emoji, exclusion strings, 5,000-digit numbers, depth-10,000 text, long traversal-looking text, signs, leading zeros and cursor bounds. Corrected parser invocation output: `PARSER_CASES 189`; no unexpected exception. C1 human-text matching is inapplicable to S13 (contract states closed codes and UUID filters); these values are refused rather than matched. No new CLI flags or path parser is introduced, so abbreviated flags and CLI path-alias matching are inapplicable.
- Real first-payload filesystem failure: the worker is constructed with its valid evidence directory, then its EvidenceStore root is made a path occupied by a file. The first save fails at the real filesystem boundary. Literal result: `FS_RESULT failed failure {'phase': 'collection', 'code': 'offline_input_unavailable'}` and `FS_EVENTS ['accepted', 'collecting', 'completed']`. Existing task state is recorded; no false evidence/canonical/publication event is written. No finding.
- Oversized/deep stored controls tested through SQL and real HTTP: scope.purpose `1e400`, scope.purpose arrays at depth 5,000, null/string limits, null progress; TR2/TR4 returned 200 in these probes.

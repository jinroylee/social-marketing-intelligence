FINAL
# S13 review round 2 — hunter L2 (hostile input)

Code head 4f7940209f9f (source HEAD 002bceb). Probes: `hunt-L2-work/pure_probe.py` (no DB), `hunt-L2-work/probes/test_l2_probe.py` and `test_l2_probe2.py` (real PostgreSQL through the managed wrapper, real HTTP `/api/v1` reads via `served_tasks`). Run logs: `hunt-L2-work/run1.log`, `hunt-L2-work/run2.log`; full stdout of run 1: `outputs/review/c06d67952f1b4571b8bdd09ddbe0b74a/runs/review-20261210072128-9338/stdout.log`.

Probe command (each DB run):
`PATH="$PATH:/opt/miniconda3/bin" .../dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 [PYTHONPATH=<work>/probes] uv run --locked python -m pytest -q -s -p no:cacheprovider --basetemp=<work>/tmp -c <tree>/pyproject.toml --rootdir=<tree> <work>/probes/<file>`
Result: run 1: 12 passed; run 2: 4 passed (the probes print results; they do not assert). The tree stayed clean (`git status --short --ignored` empty).

Not re-reported: decided known limits (supplementation status/reason, discovery_history, daily_allowance shapes; non-identifier operator values read as null; TR4 withheld reason `unavailable`).

---

## S13-R2-L2-1 — A tampered supplementation support entry of the checked shape still makes TR2 and TR4 answer 400 or 404
- Tag: hostile-input. Severity: MINOR (synthetic SQL tamper only).
- Location: `src/smi_tasks/store.py:587-592`. `_support_entry` checks only the Python types. `SupportReference(...)` at :589 and `IngestedEvidence.read` at :591 then raise.
- Expected: S13-G20, S13-R1-C56 ("the shared task reader reads the three wrong-type shapes as unreadable or empty so that TR2 and TR4 answer HTTP 200"), AC4 and AC6 ("TR2 answers HTTP 200", "TR4 answers HTTP 200"). The R1 fix (C5 d) skips only the entries whose fields are not str or list. An entry with strings that are not UUIDs, more than 100 entries, or unknown IDs still raises in the shared reader.
- Actual (probe `test_p1_supplementation_support_entry`, `UPDATE acquisition_tasks SET supplementation=<value>` on a completed F13 task):
  - `{"support":[{"observation_id":"secret","derivation_id":"x","assertion_ids":[],"metric_ids":[]}]}`: the owner read raises `EvidenceError invalid_support_reference`. TR2 400 and TR4 400 (`invalid_request`).
  - `assertion_ids: [1]` with UUID observation and derivation IDs: `invalid_support_reference`. TR2 400, TR4 400.
  - 101 well-formed entries: `invalid_support_selection`. TR2 400, TR4 400.
  - One entry with canonical but unknown UUIDs: `ingested_support_not_found`. TR2 404 `not_found`, TR4 404 `not_found`, so an existing task reads as not found.
  - TR3 is 200 in each case.
- Literal output: `PROBE P1-non-uuid-strings TR2 status=400 ... error={'code': 'invalid_request', ...}`, `PROBE P1-unknown-uuids TR2 status=404 ... error={'code': 'not_found', ...}`, `PROBE P1-101-entries TR4 status=400`.
- Instances: TR2 (`AcquisitionTasks.status` calls `tasks.read`) and TR4 (`TaskLineage.read` and `current` both call `AcquisitionTasks.read`).
- PRE-EXISTING: partly. The raise in `AcquisitionTasks.read` exists at 4499aa6 (store.py:524, with no shape check). TR2 and TR4 and their HTTP 400/404 are new in S13. The R1 correction made the class smaller but left these shapes.
- New relative to decided C5: the C5 test tampers (`[null]`, `{"observation_id": 1}`) are wrong Python types. These are string or list values of the right type that the support owner refuses.

## S13-R2-L2-2 — A tampered `coverage` on a task that is recoverable after the publication commit (S13-G1 state) makes TR2 and TR4 answer 503
- Tag: hostile-input. Severity: MINOR (synthetic SQL tamper only).
- Location: `src/smi_tasks/store.py:631-632` and :644 (`read_committed_publication`). `AcquisitionTasks.read` calls it at store.py:574 when `outcome` is NULL and `progress.phase` is `publication_prepared` or `interpretation_prepared`. It reads the coverage on a plain connection (no tolerant decoder) and indexes it with no type check. The `except` at the end catches only `EvidenceError`, so `TypeError`, `KeyError`, `AttributeError` and `ValueError` escape.
- Expected: AC6: "A stored JSON value of a wrong type, or a JSON column that does not decode (an integer of more than 4,300 digits ...), in the task row ... reads as the empty value of its type or as the unreadable value; TR4 answers HTTP 200". AC4 says the same for TR2 (S13-G20). S13-G1 makes the recoverable state a state that TR2 and TR4 must read.
- Actual (probe `test_p2_recoverable_prepared_task_with_tampered_coverage`). Setup: a completed F13 task set back to `status='publishing', outcome=NULL, progress={"phase":"publication_prepared"}`. This is the same setup as the existing `test_e71_a_wrong_type_interpretation_status_of_a_prepared_task_keeps_the_reads_at_200`. Control without a tamper: TR2 200, TR3 200, TR4 200.
  - `coverage.interpretation = "x"`: `TypeError string indices must be integers`. TR2 503, TR4 503.
  - `coverage.interpretation = [1]`: `TypeError list indices must be integers`. TR2 503, TR4 503.
  - `coverage.interpretation = {"status":"prepared"}` (no `interpretation_ids`): `KeyError 'interpretation_ids'`. TR2 503, TR4 503.
  - `coverage = []`: `AttributeError 'list' object has no attribute 'get'`. TR2 503, TR4 503.
  - `coverage` = an integer of 5,001 digits: `ValueError Exceeds the limit (4300 digits)` at the driver decode. TR2 503, TR4 503.
- Literal output: `PROBE P2-control TR2 status=200`, `PROBE P2 coverage-list owner read raised AttributeError 'list' object has no attribute 'get'`, `PROBE P2-coverage-list TR2 status=503 ... error={'code': 'unavailable', ...}`, `PROBE P2-coverage-digits TR4 status=503`.
- Instances: all five tampers above, on both TR2 and TR4. The E71 tests use these coverage values only on a completed task, which does not take this path. The R1 C3 fix added only the `status` type check in the same block.
- PRE-EXISTING: partly. The lines without a guard exist at 4499aa6 (store.py:565-566). TR2 and TR4 are new.

## S13-R2-L2-3 — TR3 events and the TR2/TR4 `scope_version` copy stored text columns as stored
- Tag: hostile-input. Severity: MINOR (synthetic SQL tamper only).
- Location:
  - `src/smi_tasks/progress.py:179-180`: TR3 copies `phase`, `status` and `outcome` from `task_progress_events`. These columns have no CHECK (schema.sql, `task_progress_events`).
  - `src/smi_tasks/status.py:289`: TR2 copies `scope_version` as stored. `acquisition_tasks.scope_version` is `text NOT NULL` with no CHECK.
  - `src/smi_tasks/lineage/current.py:87`: `_authority` passes each key that is not a scope key, `scope_version` included, through with no change.
- Expected: AC7: "No S13 read holds ... a file or manifest path, a URL other than an in-app link ... or arbitrary error text. Codes come only from the event code list, the installed lineage allowlists or the S13 unreadable codes". `src/smi_tasks/AGENTS.md`: the reads "return only closed codes, IDs, times and counts; a stored value of a wrong type reads as null". The same reads already close `code` (`event_code`), the TR4 `phases` (`unknown`) and `failure.phase` (S13-G22), but not these columns.
- Actual (probe `test_p3_tampered_event_text_and_scope_version`). Tamper: `UPDATE task_progress_events SET phase='secret /tmp/x.json', status='https://provider.invalid/secret', outcome='private caption' WHERE sequence=2` and `UPDATE acquisition_tasks SET scope_version='secret /srv/private.json'`. Output:
  - `PROBE P3 TR3 event2 {"sequence": 2, "phase": "secret /tmp/x.json", "status": "https://provider.invalid/secret", "outcome": "private caption", ...}` (HTTP 200)
  - `PROBE P3 TR2 scope_version secret /srv/private.json`
  - `PROBE P3 TR4 authority.scope_version secret /srv/private.json`
- Instances: TR3 `events[].phase`, `events[].status` and `events[].outcome`; TR2 `scope_version`; TR4 `authority.scope_version`. The TR1/TR2 `status`, `outcome` and `origin` are safe because `acquisition_tasks` has CHECK constraints on them. S14 plans agent tools over TR2 and TR3, so this stored text would reach an agent.
- PRE-EXISTING: no for TR3 (the table and the read are new). `TaskLineage.read` copied `scope_version` into the authority at 4499aa6 (the old lineage page), but TR2 and the closed TR4 `_authority` projection are new.

## S13-R2-L2-4 — The closed identifier form accepts URL-scheme and file-name values (mailto:, file:, javascript:, data:, tel:, urn:)
- Tag: hostile-input / text. Severity: MINOR (synthetic SQL tamper only).
- Location: `src/smi_tasks/status.py:87`, `_IDENTIFIER = '[A-Za-z0-9][A-Za-z0-9._:@+-]{0,199}'`. It checks `route_version`, `subject_ids`, `platforms`, `unsearched_platforms`, `coverage_profile`, `discovery.subject_ids`, `schedule.keyword_key` and `schedule.operator_id` (status.py:127-134). TR4 `authority` uses the same form (current.py:84-88).
- Expected: AC7: "No S13 read holds ... a file or manifest path, a URL other than an in-app link". The code comment at status.py:81-82 says "no key other than ... purpose, search_queries and discovery.query can hold free text, a path or a URL". S13-R1-C56.
- Actual: the form allows `:`, `@` and `.`, so a scheme URL with no slash passes. Pure probe (`pure_probe.py`, tree code):
  `route_version 'mailto:secret@provider.invalid' -> mailto:secret@provider.invalid`, `'javascript:alert.call' -> javascript:alert.call`, `'file:secret.json' -> file:secret.json`, `'C:private.json' -> C:private.json`, `'data:text' -> data:text`, `'tel:+1555' -> tel:+1555`, `'urn:x:y' -> urn:x:y`. Controls: `'１２３' -> None`, `'ａbc' -> None`, and full-width digits in a time give None.
  DB probe `test_p4_url_forms_in_closed_identifier_keys` (`scope || {"route_version":"mailto:secret@provider.invalid","subject_ids":["file:private.json"],"coverage_profile":"javascript:alert.call"}`): `PROBE P4 TR2 status=200 hits=['mailto:secret@provider.invalid', 'file:private.json', 'javascript:alert.call']`, `PROBE P4 TR4 status=200 hits=['mailto:secret@provider.invalid']`.
- Instances: each key that uses `_identifier` in TR2 `scope` and TR4 `authority` (TR4 shows `route_version` and `schedule.*`). The T1 client renders text nodes only, so this is not markup injection. It is a URL or path in a body that AC7 closes.
- PRE-EXISTING: no. The round-1 correction (4f79402) added this form.

## S13-R2-L2-5 — TR2 `proposal_approval.request_id` and TR4 `authority.approval.request_id` copy the free text entered at approval (real input)
- Tag: hostile-input. Severity: MINOR (contract conflict; real input).
- Location: `src/smi_tasks/store.py:370` (`_approval_view` returns the stored `request_id`). `src/smi_tasks/status.py:289` copies it into TR2 `proposal_approval`. `src/smi_tasks/lineage/__init__.py:73` copies it into the authority, and `current.py:87` passes it through: `approval` is not in `AUTHORITY_SCOPE_KEYS`.
- Expected: AC7: "The only free text is the human-entered `purpose`, `search_queries` and `discovery.query` of the TR2 `scope`", and no "file or manifest path, a URL other than an in-app link". But AC4 lists `request_id` in `proposal_approval`, and E82 requires equality with `AcquisitionTasks.read`. The contract conflicts with itself, so the owner must choose.
- Actual: `approve_proposal` accepts any non-blank text of at most 200 characters (`_request_id`, store.py:347-349). The text comes from the HTML form field `request_id` (app.py:389/462), the CLI `approve-proposal --request-id`, or `AssistantEnrichment.approve`. Probe `test_p5_proposal_approval_request_id_free_text` (real producers, no SQL), request_id `https://provider.invalid/secret /srv/private.json`: `PROBE P5 TR2 status=200 hits=['https://provider.invalid/secret', '/srv/private.json']`, `PROBE P5 TR4 status=200 hits=['https://provider.invalid/secret', '/srv/private.json']`.
- Instances: TR2 `proposal_approval.request_id` and TR4 `authority.approval.request_id`, for each assistant-origin task.
- PRE-EXISTING: no. TR2 and TR4 are new; the retired HTML page showed the same value.

## S13-R2-L2-6 — A tampered `ingestion_runs.waiting` of the task run makes TR4 answer 503
- Tag: hostile-input. Severity: MINOR (synthetic SQL tamper. The ingestion owner owns this column, and it is not in the AC6 list of task columns).
- Location: `src/smi_ingestion/support/reader.py:128-129`. `run_lineage` runs `run['waiting'].get('code') in {...}` with no type check. Each TR4 reaches it through `TaskLineage.read` (lineage/__init__.py:79).
- Expected: S13-G20: "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty". Owner approval 2026-12-02 theme C: stored values are untrusted. The R1 C3/C4 class rule: "every test of a stored value against a closed set ... first requires isinstance(value, str)". The explicit G20 clause of AC6 names only the task row and three attempt columns, so the Validator decides whether this owner column is in scope.
- Actual (probe `test_p6_run_waiting`, `UPDATE ingestion_runs SET waiting=<v> WHERE id=<task run>`): `{"code": []}` (a list cannot be tested against a set), `"x"` and `[1]` each give `TR4 status=503 ... error={'code': 'unavailable', ...}`. TR2 and TR3 stay 200. Control `{"code":"provider_pending","resumable":true}`: TR4 200.
- Instances: the three tampers, on TR4 only.
- PRE-EXISTING: yes. The reader.py line is the same at 4499aa6. TR4 is the new public read that reaches it.

---

Probes that found no defect:
- `closed_scope` gives null for full-width digits, non-ASCII identifiers and a time with trailing text.
- `_time` and `_day` refuse full-width digits. `_time` accepts the ISO basic and week forms (`20260101T000000Z`, `2026-W01-1T00:00Z`), which are times, not free text.
- TR3 stayed 200 for each task-row and coverage tamper above.
- The client `tasks.mjs` builds text nodes only. It has no markup sink for stored text.

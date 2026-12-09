# S13 review round 2 — blind votes (Claude voters)

Two fresh, independent voters per candidate (claude-1, claude-2); each saw only its candidate text (without the proposed severity), the inputs, REVIEW.md and harness/templates/voter.md, and reproduced independently at review head 002bceb (product code 4f79402). Each section below is the voter's own file (votes/<C>-<voter>.md) copied verbatim without its FINAL status line.

---

## C1-claude-1

# Vote: C1 (voter claude-1)

Vote: REAL. Severity: MINOR (synthetic input: SQL tamper only; R1-C5 was accepted as MINOR, so the partial-correction rule does not raise it). own_repro: true.

Evidence:
- Requirement: contract AC6 line 126 ("A stored JSON value of a wrong type, or a JSON column that does not decode (an integer of more than 4,300 digits ...), in the task row ... reads as the empty value of its type or as the unreadable value; TR4 answers HTTP 200 (S13-G20)"); AC4 line 95 ("`coverage` reads as the unreadable value ... TR2 answers HTTP 200"); AC13 (shared reader gives the empty value instead of raising); E71 (`coverage` = `"x"`, `[]`, 5,000 digits: each read 200). These sentences do not limit the rule to completed tasks, and S13-G1 makes the prepared (`recoverable`) state a state the reads must serve.
- Code at 002bceb: `src/smi_tasks/store.py:572-579` `read()` calls `read_committed_publication` when `outcome is None` and phase is `publication_prepared`/`interpretation_prepared`, and catches only `EvidenceError`. `read_committed_publication` (`:620-644`) reads `t.coverage` through a plain (non-tolerant) connection and calls `attempt['task_coverage'].get('interpretation')` and `interpretation['interpretation_ids']` with no type guard. Base 4499aa6 store.py:565 has the same line (PRE-EXISTING), but TR2 (`status.py:284`) and TR4 (`lineage/__init__.py:67`) are new S13 reads that reach it.
- Own probe: OUT/vote-work/C1-claude-1/test_c1_vote_probe.py (F13 `campaign_task` + `run`, then optionally the prepared-state SQL from the repo's own test_task_status.py E71 prepared test, then `UPDATE acquisition_tasks SET coverage=%s::jsonb`). Run through dbtest_lock.sh; log OUT/vote-work/C1-claude-1/probe.log (14 passed). Literal output (error bodies shortened):
  PROBE state=completed coverage='null' owner=returned TR2=200 None TR4=200 None
  PROBE state=prepared coverage='{}' owner=returned TR2=200 None TR4=200 None
  PROBE state=prepared coverage='null' owner=AttributeError: 'NoneType' object has no attribute 'get' TR2=503 {'code': 'unavailable', ...} TR4=503 {'code': 'unavailable', ...}
  PROBE state=prepared coverage='"x"' owner=AttributeError: 'str' object has no attribute 'get' TR2=503 ... TR4=503
  PROBE state=prepared coverage='[]' owner=AttributeError: 'list' object has no attribute 'get' TR2=503 ... TR4=503
  PROBE state=prepared coverage='5' owner=AttributeError: 'int' object has no attribute 'get' TR2=503 ... TR4=503
  PROBE state=prepared coverage='999999999999' (5,000 digits) owner=ValueError: Exceeds the limit (4300 digits) for integer string conversion TR2=503 ... TR4=503
  PROBE state=prepared coverage='{"interpreta' ({"interpretation":"x"}) owner=TypeError: string indices must be integers, not 'str' TR2=503 ... TR4=503
  All the same tampers on the completed task give owner=returned, TR2=200, TR4=200 (controls).
- Severity: the input is synthetic (no writer in the tree stores a non-object `coverage`; F13 allows it only as a named SQL tamper), so MINOR at most per REVIEW.md. The prepared state itself is real (E44 fault before completion).

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C1-claude-2

# Vote C1 (voter claude-2): REAL, MINOR, own_repro=true

Requirement: S13-G20 ("The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty, and the shared task reader may change only for this case"), contract AC4 (coverage of a wrong type reads as `task_value_unreadable`; TR2 answers 200), AC6 (TR4 answers 200), AC13, S13-R1-C56; S13-G1 makes a prepared task in state `recoverable` a state the reads serve.
Code (review head 002bceb, code 4f79402): `store.py` `read` calls `read_committed_publication` for phase `publication_prepared`/`interpretation_prepared`; that function decodes `t.coverage` on a plain cursor and does `attempt['task_coverage'].get('interpretation')` and `interpretation['interpretation_ids']` unchecked; `read` catches only `EvidenceError`. TR2 (`status.py:284`, `tasks.read`) and TR4 (`TaskLineage.read`) reach it.
Own probe: vote-work/C1-claude-2/test_c1_vote_probe.py (F13 `campaign_task` + `run`, then SQL: status publishing / progress publication_prepared, then coverage tamper); log vote-work/C1-claude-2/probe.log. Literal output (abridged):
  prepared=True coverage=KEEP owner_read='ok' TR2=200 state=recoverable TR4=200
  prepared=True coverage={} owner_read='ok' TR2=200 state=recoverable TR4=200
  prepared=True coverage=null owner_read="AttributeError: 'NoneType' object has no attribute 'get'" TR2=503 err2={'code': 'unavailable', ...} TR4=503
  prepared=True coverage=[] owner_read="AttributeError: 'list' object has no attribute 'get'" TR2=503 TR4=503
  prepared=True coverage="x" -> AttributeError 'str'; TR2=503 TR4=503
  prepared=True coverage=7 -> AttributeError 'int'; TR2=503 TR4=503
  prepared=True coverage={"interpretation": "x"} -> TypeError string indices; TR2=503 TR4=503
  prepared=True coverage={"interpretation": [1]} -> TypeError list indices; TR2=503 TR4=503
  prepared=True coverage={"interpretation": {"status": "prepared"}} -> KeyError 'interpretation_ids'; TR2=503 TR4=503
  prepared=False (completed task), every same coverage value: owner_read='ok' TR2=200 TR4=200
  18 passed (probe prints only)
So the claim holds: the wrong-type coverage tolerance exists on the completed path but not on the prepared/recoverable path, and TR2/TR4 answer 503 instead of 200, contrary to S13-G20/AC4/AC6. The existing test test_e71_a_wrong_type_interpretation_status_of_a_prepared_task_keeps_the_reads_at_200 covers only `interpretation.status` = [] / {}, not these shapes.
Severity: input is synthetic (SQL tamper of `coverage`; no producer in the tree writes a non-object coverage or an interpretation without `interpretation_ids`). REVIEW.md: "A finding that reproduces only on synthetic input is MINOR at most." The R1 parent C5 was accepted as MINOR, so the partial-correction MAJOR rule does not apply. PRE-EXISTING in the shared reader; TR2/TR4 are new reads that reach it. Severity MINOR.
I did not reproduce the >4,300-digit driver-decode cases; the shapes above are enough for the vote.

```jsonl
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C2-claude-1

# Vote C2 (voter claude-1)

**Vote: REAL. Severity: MINOR. own_repro: true.**

Evidence:
- Requirement: S13-G20, S13-R1-C56, AC4 and AC6 say that a stored JSON value of a wrong type in the task row reads as empty or unreadable and that "TR2 answers HTTP 200" / "TR4 answers HTTP 200". `docs/tasks.md:874` says "the read skips a support entry of another shape". `src/smi_tasks/AGENTS.md:38` says "never an exception".
- Code: `store.py:58-61` `_support_entry` checks only that `assertion_ids`/`metric_ids` are lists. It does not check their members. `store.py:589-591` then builds `SupportReference`, which raises `invalid_support_reference` for a null or integer member (`reader.py:44-59`). `faults.py` maps the error to 400 `invalid_request` on TR2 and TR4.
- Own probe at HEAD 002bceb: vote-work/C2-claude-1/test_probe_c2.py (log probe.log). A completed F13 task, then SQL `UPDATE acquisition_tasks SET supplementation=%s::jsonb` with one support entry:
```
PROBE assertion_null: owner read=EvidenceError:invalid_support_reference TR2=400 {"code": "invalid_request", "retry_kind": "new-human-request", "reason": null} TR3=200 TR4=400 {"code": "invalid_request", "retry_kind": "new-human-request"}
PROBE metric_int: owner read=EvidenceError:invalid_support_reference TR2=400 {"code": "invalid_request", ...} TR3=200 TR4=400 {"code": "invalid_request", ...}
PROBE non_uuid_obs: owner read=EvidenceError:invalid_support_reference TR2=400 ... TR3=200 TR4=400 ...
PROBE unknown_uuids: owner read=EvidenceError:ingested_support_not_found TR2=404 {"code": "not_found", "retry_kind": "same-read", "reason": null} TR3=200 TR4=404 ...
```
- Why REAL: a `null` or a number inside `assertion_ids`/`metric_ids` is a stored JSON value of a wrong type in the task row (`supplementation`). The contract requires HTTP 200 for that case, but the routes give 400 `invalid_request`. That is a client-fault code for a valid GET of an existing task. The doc says that such an entry is skipped, but here it is not skipped. The round 1 test (`ROW_TAMPERS`) tampers only entries that `_support_entry` already rejects.
- Scope note: the non-UUID, duplicate, over-100 and unknown-UUID instances have the correct JSON types but bad values. G20 covers wrong types, so it is less clear that it covers these. They count toward the claim only through the 404/400 mapping in AC5 and the "skips an entry of another shape" wording in the doc. The wrong-type members alone are enough to make the finding REAL.
- Severity MINOR: only a synthetic SQL tamper reaches it. The only writer (`supplementation/__init__.py:56`) writes valid references, and no code path deletes the referenced observations or derivations. The owner `read` behaviour existed before S13 (the base `store.py:524` had no check). TR2 and TR4 are new routes, so they expose it through HTTP.

```jsonl
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C2-claude-2

# Vote: C2 (voter claude-2)

Vote: REAL. Severity: MINOR (synthetic input: SQL tamper of `acquisition_tasks.supplementation`; no file or documented writer stores such entries). own_repro: true.

Evidence:
- Requirement: S13-G20 / S13-R1-C56 / AC4 / AC6: "A stored JSON value of a wrong type ... reads as the empty value of its type or as the unreadable value; TR2 [TR4] answers HTTP 200." `docs/tasks.md:874`: "the read skips a support entry of another shape"; `src/smi_tasks/AGENTS.md:38`: "a stored value of a wrong type reads as null ... never an exception". AC5 gives 404 only for an unknown task ID.
- Code: `store.py:58-61` `_support_entry` checks only the container types; the members go unchecked into `SupportReference(...)` (`store.py:589-591`), whose `__post_init__` (`support/reader.py:48-59`) raises `EvidenceError('invalid_support_reference')`; `faults.py:57-65` maps that to 400 `invalid_request` and any `*_not_found` to 404.
- Own probe: vote-work/C2-claude-2/test_vote_c2.py (campaign_task + run, then `UPDATE acquisition_tasks SET supplementation=%s::jsonb`), run through dbtest_lock.sh at HEAD 002bceb (product 4f79402). Literal output (vote-work/C2-claude-2/probe.log):
  VOTE control_entry_null: owner=returned TR2=200  TR3=200 TR4=200
  VOTE assertion_null_member: owner=EvidenceError:invalid_support_reference TR2=400 {"code": "invalid_request", "retry_kind": "new-human-request"} TR3=200 TR4=400 {"code": "invalid_request", "retry_kind": "new-human-request"}
  VOTE metric_obj_member: owner=EvidenceError:invalid_support_reference TR2=400 {"code": "invalid_request", "retry_kind": "new-human-request"} TR3=200 TR4=400 {"code": "invalid_request", "retry_kind": "new-human-request"}
  VOTE non_uuid_observation: owner=EvidenceError:invalid_support_reference TR2=400 {...same...} TR3=200 TR4=400 {...same...}
  VOTE canonical_unknown: owner=EvidenceError:ingested_support_not_found TR2=404 {"code": "not_found", "retry_kind": "same-read"} TR3=200 TR4=404 {"code": "not_found", "retry_kind": "same-read"}
  5 passed
- Why REAL: the `assertion_ids: [null]` and `metric_ids: [{}]` cases are stored JSON values of a wrong type (list members that are not strings). G20 says TR2 and TR4 then answer 200, and the docs say such an entry is skipped and the read does not raise. The read raises, and TR2/TR4 answer 400 `invalid_request` for a valid request. That is enough for REAL.
- Part of the class is weaker: non-UUID strings, canonical unknown IDs (404), duplicate observations and more than 100 entries are values of the right type. G20 and AC13 do not plainly require these to read as empty. But a TR2/TR4 404 for an existing task, or a 400 for a valid request, still conflicts with AC5. I count the wrong-type members as the reproduced defect and these as related instances.
- Severity: every case needs an SQL tamper, so it is synthetic and MINOR at most (REVIEW.md). The partial-correction MAJOR rule needs real input, so it does not apply. The doc drift (`docs/tasks.md:874`, `src/smi_tasks/AGENTS.md:38`) is also MINOR. Note: the R1 instruction C5(d) named only the container-type check, and the code does that check. The binding sentence G20 is wider than that check.

```jsonl
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C3-claude-1

# Vote: C3 (voter claude-1)

**Vote: REAL. Severity: MINOR. own_repro: true.**

Evidence (tree at 002bceb, code head 4f79402):
- Requirement: AC7 (contract line 127) says "No S13 read holds ... a URL other than an in-app link". The C6 correction instruction (S13-R1-C56) says "No value other than `purpose`, `search_queries` and `discovery.query` may hold free text, a path or a URL". The code comment at `src/smi_tasks/status.py:81-82` says the same.
- Code: `status.py:87` `_IDENTIFIER = '[A-Za-z0-9][A-Za-z0-9._:@+-]{0,199}'` blocks `/`, but it allows a scheme colon and `@`. As a result, slash-free URI forms pass. TR4 `authority` uses the same `closed_scope` function (`lineage/current.py:84-88`).
- Reachability (real input): the operator config `offline.version` is checked only by `settings.text` (1-200 chars, no control characters; `settings.py:44-49,324`) and `OfflineRoute.validate` (nonblank, at most 100 chars; `contracts.py:69-71`). `settings.text('mailto:secret@provider.invalid', 'offline.version')` returned the value unchanged.
- Own probe: `vote-work/C3-claude-1/test_c3_probe.py`, run through dbtest_lock (`probe2.log`):
  PURE 'mailto:secret@provider.invalid' -> {'route_version': 'mailto:secret@provider.invalid', 'subject_ids': ['mailto:secret@provider.invalid'], 'schedule': {'operator_id': 'mailto:secret@provider.invalid'}}
  PURE 'javascript:alert.call' -> {... all three echoed ...}
  PURE 'file:private.json' -> {... echoed ...}; 'data:text' -> echoed; 'urn:x:y' -> echoed
  PURE 'https://provider.invalid/x' -> {'route_version': None, 'subject_ids': [None], 'schedule': {'operator_id': None}}   (control)
  REAL TR2 200 scope.route_version = mailto:secret@provider.invalid
  REAL TR4 200 authority.route_version = mailto:secret@provider.invalid
  (real producer: AcquisitionTasks with replace(route, version=...), route.validate() passes, submit_campaign, worker run, HTTP reads)
- The `known limits` note in S13-decided.md accepts only that non-identifier values read as null. It does not accept URL-scheme values in closed keys. Thus the requirement settles the case, and this is not a product decision.
- Severity: MINOR. The route_version path is real, but an operator who sets a URL-scheme version is a rare input. The other keys need SQL tampering, so they are synthetic. The value comes from the operator's own configuration, so there is no secret exposure. The parent finding C6 was accepted as MINOR (S13-r1-accepted.md line 12). Thus the REVIEW.md partial-correction rule, which keeps MAJOR only for a partly fixed accepted MAJOR, does not apply.

```jsonl
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C3-claude-2

# Vote: C3 (voter claude-2)

Vote: REAL. Severity: MINOR. own_repro: true.

## Evidence
- Requirement: AC7 says no S13 read holds "a URL other than an in-app link". The binding correction instruction C6 (S13-R1-C56) says "No value other than `purpose`, `search_queries` and `discovery.query` may hold free text, a path or a URL." The code comment at `src/smi_tasks/status.py:81-82` says the same.
- Code: `src/smi_tasks/status.py:87` `_IDENTIFIER = '[A-Za-z0-9][A-Za-z0-9._:@+-]{0,199}'` allows `scheme:rest` values. It rejects `https://...` only because of the slash. `closed_scope` is used by TR2 `_scope` and by TR4 `_authority` (`lineage/current.py:84-88`).
- The input is real for `route_version`. `smi_review/configuration/settings.py:324` reads `offline.version` from the operator config with `text()` (1 to 200 characters, no control characters). `OfflineRoute.validate` (`contracts.py:69-71`) accepts any nonblank version of at most 100 characters. Own probe `vote-work/C3-claude-2/probe_route.py`:
  `config text() -> mailto:secret@example.com ; OfflineRoute.validate accepted version mailto:secret@example.com`
- Own pure probe (`vote-work/C3-claude-2/probe_pure.py`, closed_scope at HEAD 002bceb):
  `'mailto:secret@example.com' -> mailto:secret@example.com ['mailto:secret@example.com'] {'keyword_key': 'mailto:secret@example.com', 'operator_id': 'mailto:secret@example.com'}`
  `'javascript:alert.call'`, `'file:private.json'`, `'data:text'`, `'tel:+15551234'` and `'C:private.json'` all pass unchanged; `'https://x.invalid/a' -> None`.
- Own DB probe through the real producer and HTTP (`vote-work/C3-claude-2/test_c3_probe.py`, dbtest_lock run review-20261210074607-36653, 1 passed):
  `PROBE version='mailto:secret@example.com' TR2 status=200 scope.route_version='mailto:secret@example.com' TR4 status=200 authority.route_version='mailto:secret@example.com' in_body=True`
  `PROBE version='javascript:alert.call' TR2 status=200 ... TR4 status=200 authority.route_version='javascript:alert.call' in_body=True`
  `PROBE version='file:private.json' TR2 status=200 ... TR4 status=200 authority.route_version='file:private.json' in_body=True`
- The other keys that the candidate lists use the same `_identifier` form (see the pure probe). For those keys the input is synthetic (SQL tamper).

## Severity
MINOR. The wrong result occurs on a reachable input that is rare: an operator must configure a route version that is a URI. The other keys need synthetic tampering. The accepted R1 C6 was MINOR (tally and Validator), so the "PARTIAL of an accepted MAJOR" rule does not apply. The value is the operator's own configuration and it is shown to the same workspace, so this is not a secret exposure.

```jsonl
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C4-claude-1

# Vote C4 (voter claude-1)

Vote: REAL. Severity: MINOR (synthetic input). own_repro: true.

Requirement: contract AC7 says "No S13 read holds ... a file or manifest path, a URL other than an in-app link, ... The only free text is the human-entered `purpose`, `search_queries` and `discovery.query` of the TR2 `scope`, as stored." The Definitions make the TR3 `phase` "one value of the closed phase list" and `status`/`outcome` stored values from closed lists. `src/smi_tasks/AGENTS.md:38` says the reads "return only closed codes, IDs, times and counts". `scope_version` is not one of the three free-text keys.
Code: `status.py:289` copies `row['scope_version']`; `lineage/__init__.py:70` copies `task['scope_version']` into the authority, and `lineage/current.py:_authority` passes it through (only `AUTHORITY_SCOPE_KEYS` are projected); `progress.py:179` copies `r['phase']`, `r['status']`, `r['outcome']` as stored (only `code` goes through `event_code`). The `scope_version`, `phase`, `status` and `outcome` columns are `text` with no CHECK (`schema.sql:7,37,158-160`).
Own reproduction: `vote-work/C4-claude-1/test_c4_vote_probe.py` (F13 campaign task, run to completion, then SQL tamper), run through dbtest_lock.sh (run review-20261210074657-38339, log `vote-work/C4-claude-1/probe.log`):
```
CONTROL 200 200 200 TR2.scope_version campaign-offline-v1 TR4.authority.scope_version campaign-offline-v1 TR3 event2 {"sequence": 2, "phase": "collecting", "status": "collecting", "outcome": null}
TAMPER 200 200 200
TAMPER TR2.scope_version secret /srv/private.json
TAMPER TR4.authority.scope_version secret /srv/private.json
TAMPER TR3 event2 {"sequence": 2, "phase": "secret /tmp/x.json", "status": "https://provider.invalid/secret", "outcome": "private caption"}
LEAKED ['secret /srv/private.json', 'secret /tmp/x.json', 'https://provider.invalid/secret', 'private caption']
1 passed
```
Severity: the input is synthetic. Every producer writes a fixed `scope_version` constant (`store.py:67`, `315`, and the schedule route) and `progress.record` writes only closed-list values, so only an SQL tamper reaches it. REVIEW.md caps synthetic input at MINOR. The contract does count SQL tamper as an AC7 test vector (E19, E20, E72), and S13-G22 / S13-R1-C56 already close the sibling fields (`failure_phase`, the scope keys, the TR4 attempt `phases` -> `unknown`). Not in S13-decided.md: the round 1 known-limits list names supplementation, discovery_history and daily_allowance, but not `scope_version` or the event columns. One note: the base `TaskLineage.read` already copied `scope_version`. TR2, TR3 and the event table are new in S13.

```jsonl
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C4-claude-2

# Vote C4 (voter claude-2)

Vote: REAL. Severity: MINOR (synthetic input: SQL tamper; no installed producer writes these values). own_repro: true.

Evidence (≤25 lines)
- Requirement: contract AC7: "No S13 read holds ... a caption, ... a file or manifest path, a URL other than an in-app link ... The only free text is the human-entered `purpose`, `search_queries` and `discovery.query` of the TR2 `scope`". Definitions: TR3 `phase` is "one value of the closed phase list", `status` a stored task status of a closed list, `outcome` a closed outcome. Binding S13-R1-C56: "the scope and authority projections keep only values of the closed shape ... free text only where AC7 allows it". `src/smi_tasks/AGENTS.md`: the reads "return only closed codes, IDs, times and counts"; antipattern "free text ... in an event". The contract already treats SQL tamper of `text` columns as covered (E20 `failure_code`, E72 `failure_phase` = `secret /tmp/x.json` -> null).
- Code at review head: `src/smi_tasks/status.py:289` copies `row['scope_version']`; `src/smi_tasks/lineage/current.py:84-89` `_authority` passes non-scope keys (incl. `scope_version`, set raw at `lineage/__init__.py:70`) through; `src/smi_tasks/progress.py:179` copies `phase`, `status`, `outcome` raw (only `code` goes through `event_code`). Columns are `text` with no CHECK (`schema.sql:7,158-160`). Installed producers write only `campaign-offline-v1` / `assistant-offline-v1` etc.
- Own probe: OUT/vote-work/C4-claude-2/test_c4_probe.py (via dbtest_lock.sh --managed review; log OUT/vote-work/C4-claude-2/probe.log). Completed F13 campaign task, then
  `UPDATE acquisition_tasks SET scope_version='secret /srv/private.json'` and
  `UPDATE task_progress_events SET phase='secret /tmp/x.json', status='https://provider.invalid/secret', outcome='private caption' WHERE sequence=2`. Literal output:
  CONTROL 200 200 200 scope_version campaign-offline-v1 campaign-offline-v1 event2 {"sequence": 2, "phase": "collecting", "status": "collecting", "outcome": null}
  TAMPER HTTP 200 200 200
  TAMPER TR2 scope_version secret /srv/private.json
  TAMPER TR4 authority.scope_version secret /srv/private.json
  TAMPER TR3 event2 {"sequence": 2, "phase": "secret /tmp/x.json", "status": "https://provider.invalid/secret", "outcome": "private caption", ...}
  1 passed
- So TR2 `scope_version`, TR4 `authority.scope_version` and TR3 `events[].phase/status/outcome` echo stored paths, URLs and caption text, which AC7 and the closed-list definitions forbid. All five instances confirmed.
- Severity: the input exists only through direct SQL (no file in the tree or documented caller writes it) -> synthetic -> MINOR at most (REVIEW.md). The partial-correction rule does not raise it: R1 C6 was accepted as MINOR, not MAJOR. Note: the T1 screen maps phases to `task.phase.*` keys, so the leak is in the API bodies, not the rendered text.
- Note on AC13: TR4 `authority` is defined as "the installed `TaskLineage.read` authority", and C6 already set the precedent that the TR4 projection (not the owner read) closes the values. So a fix in `_authority`/`status.py`/`read_events` does not conflict with AC13.

```jsonl
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C5-claude-1

# Vote C5 (voter claude-1)

Vote: REAL. Severity: MINOR. own_repro: true.

## Evidence
- Requirement. AC7: "No S13 read holds ... a file or manifest path, a URL other than an in-app link ... The only free text is the human-entered `purpose`, `search_queries` and `discovery.query` of the TR2 `scope`." Binding rule S13-R1-C56 (S13-r1-accepted.md): "the scope and authority projections keep only values of the closed shape (... free text only where AC7 allows it)". TR4 `authority.approval` is part of the authority projection.
- Code. `src/smi_tasks/store.py:347-349` accepts any non-blank text of at most 200 characters as the approval `request_id`. `store.py:370` copies it. `src/smi_tasks/status.py:289` (TR2 `proposal_approval`) and `src/smi_tasks/lineage/__init__.py:73` (TR4 `authority.approval`) pass it through with no shape check. The R1 C6 closed projection covers only scope keys.
- Real input path. The CLI `approve-proposal --request-id` (src/smi_ingestion/cli.py:188) takes free human text. docs/tasks.md:482 and docs/user-guide.md:589 show human-chosen values (`approval-1`, `guide-approval-1`). `AssistantEnrichment.approve` also accepts it. The HTML form sends a uuid4 hidden field by default (proposal_views.py:79).
- Own reproduction: vote-work/C5-claude-1/test_c5_probe.py, run through dbtest_lock.sh. It uses the real producers (save_proposal, approve_proposal, submit_approved, worker run), then TR2 and TR4 over loopback HTTP. request_id = `https://provider.invalid/secret /srv/private.json`. Literal output (probe.log):
      VOTER TR2 status=200 hits=['https://provider.invalid/secret', '/srv/private.json']
      VOTER TR4 status=200 hits=['https://provider.invalid/secret', '/srv/private.json']
      VOTER TR2 proposal_approval.request_id = 'https://provider.invalid/secret /srv/private.json'
      VOTER TR4 authority.approval.request_id = 'https://provider.invalid/secret /srv/private.json'
      VOTER TR2 content_state = source_free | TR4 content_state = governed
      VOTER equals AcquisitionTasks.read: True
- No conflict with E82. E82 needs equality with the owner read only for the E53 tasks. Their request IDs ('approval') have the identifier form. A shape check like the R1 rule for `operator_id` (a value that is not identifier-shaped reads as null) satisfies AC4, E82 and AC7 together. This is the same treatment that S13-decided.md lists as a known limit for operator identifiers.
- Severity. The input is real but rare: a human must type a URL or path as their own idempotency key. Workspace-scoped readers see it, and the person who typed it entered it. That is not a secret exposure. MINOR (wrong result on a rare reachable input). It could be argued MAJOR because AC7 is absolute, but the reach is narrow.

```jsonl
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C5-claude-2

# Vote C5 (voter claude-2)

Vote: REAL. Severity: MINOR. own_repro: true.

Evidence:
- Own probe `OUT/vote-work/C5-claude-2/test_c5_claude2_probe.py` (log `probe.log` there), run through dbtest_lock.sh at 002bceb (code 4f79402). It builds an assistant-origin task with the real producers (`save_proposal`, `approve_proposal`, `submit_approved`, `run`). The approver request_id is `https://provider.invalid/secret /srv/private.json`. Then it reads TR2 and TR4 over loopback HTTP:
  CLAUDE2 TR2 status=200 hits=['https://provider.invalid/secret', '/srv/private.json']
  CLAUDE2 TR4 status=200 hits=['https://provider.invalid/secret', '/srv/private.json']
  CLAUDE2 TR2 proposal_approval.request_id = https://provider.invalid/secret /srv/private.json
  CLAUDE2 TR4 authority.approval.request_id = https://provider.invalid/secret /srv/private.json
  CLAUDE2 owner read equal = True
- Reachable with no SQL. `store.py:347-349` `_request_id` accepts any non-blank text of at most 200 characters. `cli.py:188` `approve-proposal --request-id` takes any string. The HTML route `app.py:457-464` passes the form field through (its default is a UUID). `AssistantEnrichment.approve` passes it through. `status.py:289` copies `view['proposal_approval']`. `lineage/__init__.py:73` puts it in `authority.approval`, and `current._authority` keeps `approval` as installed because it is not in AUTHORITY_SCOPE_KEYS.
- Requirement: AC7 says "No S13 read holds ... a file or manifest path, a URL other than an in-app link ... The only free text is the human-entered `purpose`, `search_queries` and `discovery.query` of the TR2 `scope`". The binding rule S13-R1-C56 says "the scope and authority projections keep only values of the closed shape (... free text only where AC7 allows it)". TR4 `authority.approval` is part of the authority projection.
- No conflict with AC4/E82. AC4 lists `request_id`, and E82 requires equality with `AcquisitionTasks.read` on the E53 tasks, whose request_id is `approval`. A closed identifier form that reads other text as null meets AC4, E82 and AC7 together. The round-1 C6 correction used the same approach for the other keys.
- Alternative reading (the reason this vote is not PRODUCT DECISION): request_id is an opaque idempotency key, not "free text", so AC4 needs it shown as stored. AC7 still names a URL and a path explicitly, whatever the field. The round-1 instruction says that showing arbitrary stored text in a non-listed key is the product decision, and that AC7 as written does not allow it.
- Severity MINOR, not MAJOR. The input is real but rare: a configured human approver must type a URL or path as their own request ID, and the HTML form defaults to a UUID. The text is the approver's own, not provider or source data, so this is not a secret exposure.

```jsonl
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C6-claude-1

# Vote C6 (voter claude-1)

Vote: NOT REAL. Severity if real: MINOR (synthetic input; only an SQL tamper can produce it). own_repro: true.

Evidence (≤25 lines):
- My own probe (vote-work/C6-claude-1/test_c6_claude1_probe.py, log probe.log), at HEAD 002bceb: completed F13 task, `UPDATE ingestion_runs SET waiting=<v> WHERE id=<attempt run_id>`, then TR2/TR3/TR4 over loopback HTTP:
    PROBE waiting={"code": []} /lineage?synthetic=true status=503 error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
    PROBE waiting="x" /lineage?synthetic=true status=503 (same error)
    PROBE waiting=[1] /lineage?synthetic=true status=503 (same error)
    PROBE waiting={"code": {"a": 1}} /lineage?synthetic=true status=503 (same error)
    PROBE waiting={"code":"provider_pending","resumable":true} /lineage?synthetic=true status=200
    TR2 (/tasks/{id}) and TR3 (/events) answer 200 in every case.  5 passed.
  So the behaviour is as the candidate describes it.
- But the cited requirements do not cover this column:
  - Contract AC6, last bullet, gives the scope of S13-G20 for TR4: "A stored JSON value of a wrong type ... in the task row or the attempt columns `publication_support`, `phases` and `resumed_by`, reads as the empty value ... TR4 answers HTTP 200 (S13-G20)." `ingestion_runs.waiting` is an ingestion-owned column, not one of these. The candidate itself says the column "is not in the AC6 list".
  - The R1-C3/C4 class rule applies to "the S13 read code", and C4 (c) names that code: status.py, progress.py, lineage/current.py. `smi_ingestion/support/reader.py` (`run_lineage`) is not on that list.
  - AC13 and S13-G20 allow changes only to the shared *task* reader. The contract's change list for S13 names `smi_tasks` files and no `smi_ingestion` reader change.
  - The owner's writer only stores valid values: `EvidenceStore.advance` (evidence.py:254-259) refuses any waiting code outside {provider_pending, provider_operation_ambiguous} and stores `{'code': <code>, 'resumable': bool}`. A wrong type can come only from SQL against another owner's table.
  - I could not check the "owner approval 2026-12-02 theme C" in my inputs. REVIEW.md cites only theme A.
- Pre-existing: reader.py:128-129 is the same at base, as the candidate says.
- Weak counter-reading: the S13-G20 constraint text ("a stored value of a wrong type") has no table limit. But the contract states the merged scope of G20 for TR4 as task-owned columns. So I vote NOT REAL and not PRODUCT DECISION. If it were REAL, it would be MINOR (synthetic input).

```jsonl
{"candidate":"C6","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
```

---

## C6-claude-2

# Vote: C6 (voter claude-2)

Vote: REAL. Severity: MINOR (synthetic input). own_repro: true.

Evidence:
- Requirement. S13-G20 (binding, S13-constraints.md:26) says: "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty". The contract TR4 shape (S13-contract.md:57) puts the run `waiting` inside each TR4 attempt `run`, so it is a stored value that a task read shows. AC6 (contract:126) names only task-row and attempt columns. G20 has no such limit, and no text allows a 503 for a wrong-type stored value that TR4 shows.
- Code. `src/smi_ingestion/support/reader.py:128-129` calls `run['waiting'].get(...)` and `... in {set}` with no type check. `TaskLineage.read` (`src/smi_tasks/lineage/__init__.py:79`) calls this through `current` (TR4). This line is the same at base 4499aa6 (PRE-EXISTING), and TR4 is the new public read that reaches it. The ingestion owner's own test `tests/test_h3_registries_db.py:41-48` (R53) shows the intent: a tampered code gives `unclassified_wait` and no exception. A list or object code, or a non-object `waiting`, escapes that fallback.
- Own reproduction: `vote-work/C6-claude-2/test_c6_vote_probe.py`. It uses an F13 campaign task run by the worker, then `UPDATE ingestion_runs SET waiting=<v>` on the attempt's run, then TR2, TR3 and TR4 over loopback HTTP. It ran through dbtest_lock.sh (log: `vote-work/C6-claude-2/probe.log`, 5 passed). Literal output:
  PROBE waiting={"code": []} TR2=200 TR3=200 TR4=503 tr4_error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None} tr4_run_waiting=None
  PROBE waiting="x" TR2=200 TR3=200 TR4=503 tr4_error={'code': 'unavailable', ...} tr4_run_waiting=None
  PROBE waiting=[1] TR2=200 TR3=200 TR4=503 tr4_error={'code': 'unavailable', ...} tr4_run_waiting=None
  PROBE waiting={"code": {"a": 1}} TR2=200 TR3=200 TR4=503 tr4_error={'code': 'unavailable', ...} tr4_run_waiting=None
  PROBE waiting={"code": "provider_pending", "resumable": true} TR2=200 TR3=200 TR4=200 tr4_error=None tr4_run_waiting={'code': 'provider_pending', 'resumable': True}
  An extra instance that the candidate did not name: `{"code": {"a": 1}}` also gives 503.
- Severity. The input is synthetic: no writer in the tree stores a non-object `waiting` or a non-string code (SQL tamper only). REVIEW.md says such a finding is MINOR at most. The failure is a closed, retryable `unavailable` envelope. It leaks no data and corrupts no data.
- Caveat. AC6 and docs/tasks.md:866 list only the task row and attempt columns. A reader who takes that list as the full scope of G20 would call this out of scope. I follow the binding G20 sentence, which has no column limit.

```jsonl
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C7-claude-1

# Vote C7 (voter claude-1): REAL, MAJOR, own_repro=true

Evidence (review head 002bceb, product code 4f79402):
- Consumer `src/smi_tasks/status.py:248` projects `value.get('status')`. The view is built in `src/smi_tasks/store.py:587-592`: the stored document is copied and `current_support` is added. Nothing maps `state` to `status`.
- The owner writes only `state` (`supplementation/__init__.py:65` stopped, `:143` selected, `:207` returned, `:226` completed) and `decision`. `git grep "'status'" src/smi_tasks/supplementation` finds only `:199` (`result['status']`, a provider result, not the stored document).
- So TR2 `supplementation.status` is null on every real task. The selection/stop state and `decision` are in no S13 read. T1 (`tasks.mjs:462`) shows "Status: None". `tests/client/tasks.test.mjs:309` stubs `status: 'not_requested'`, which no producer writes. `tests/test_supplementation.py:139` checks only `field_observed` (the reason).
- Requirement: contract AC12/E53 lists supplementation among the old `/tasks/{id}` facts. The base page (`task_views.py:59` at 4499aa6) printed the whole object, including `state` and `decision`. `docs/tasks.md:835` says "Each is a closed projection of the installed owner value". The projection reads a key that the owner never writes. The S13-decided known-limit note only covers tampered shapes, not this untampered key mismatch.
- Own probe (real proposal, approval and worker path of test_supplementation, simulated Bright Data boundary, no network), `vote-work/C7-claude-1/test_vote_c7.py`, run through dbtest_lock.sh. Literal output:
```
VOTE COMPLETED stored keys=['basis', 'checks', 'decided_at', 'decision', 'http_attempts', 'operation_id', 'policy', 'reason', 'state', 'support'] state=completed decision=retrieve reason=field_observed source_outcome=None has_status=False
VOTE COMPLETED TR2 200 supplementation={"status": null, "reason": "field_observed", "current_support_count": 1, "available_count": 1}
VOTE COMPLETED T1 texts=['Selective supplementation', 'Status: None', 'Reason: field_observed', 'Current support: 1', 'Available: 1', 'Timeline']
VOTE STOPPED stored keys=['basis', 'checks', 'decided_at', 'decision', 'http_attempts', 'operation_id', 'policy', 'reason', 'state'] state=stopped decision=retrieve reason=source_failure source_outcome=None has_status=False
VOTE STOPPED TR2 200 supplementation={"status": null, "reason": "source_failure", "current_support_count": 0, "available_count": 0}
VOTE STOPPED T1 texts=['Selective supplementation', 'Status: None', 'Reason: source_failure', 'Current support: 0', 'Available: 0', 'Timeline']
2 passed, 1 warning in 4.40s
```
- Severity MAJOR (REVIEW.md: "wrong result on a reachable input the spec or contract covers"). The input is real and every supplementation task is affected. It is not BLOCKER: `reason` and the support counts still carry part of the fact, and the old page's whole-object fact may be shown through a closed projection. In this probe `source_outcome` was not written, because the stop came from `complete()`. That part of the candidate applies only on the empty-batch stop path at `:204`. The doc drift (`docs/local-review.md`, `src/smi_review/AGENTS.md:47` "Render the persisted choice") follows from the same defect.

```jsonl
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
```

---

## C7-claude-2

# C7 vote, voter claude-2

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence:
- Consumer `src/smi_tasks/status.py:248` projects `value.get('status')`. The owner `src/smi_tasks/supplementation/__init__.py` writes only `state` (`stopped`, `selected`, `returned`, `completed`) and `decision`; it never writes a `status` key (only `result['status']` of the operation result is read, line ~150 of the module). So TR2 `supplementation.status` is null for every real task.
- Requirement: contract AC12 "TR2 and TR4 carry the parity keys ..., each a closed projection of the installed owner value"; E53 "each fact of the AC12 lists is in TR1, TR2 or TR4 with an equal value (or its closed projection), and T1 renders it". The base `/tasks/{id}` page printed the whole supplementation JSON (base `src/smi_review/task_views.py:57-59`), so `state` and `decision` were shown facts. `docs/local-review.md:406` and `src/smi_review/AGENTS.md:47` still say task detail shows the persisted selection/stop and source outcome. A projection key that no owner writes is not a projection of the owner value.
- The decided note ("supplementation.status and reason ... keep their earlier shape") is a known limit about round-1 tamper tolerance; it does not decide that the status is null on untampered data.
- Test gap: `tests/client/tasks.test.mjs:309` stubs `status: 'not_requested'`, a key/value no producer writes; `tests/test_supplementation.py` HTTP test checks only the reason text.
- Input is real: the documented proposal -> approval -> worker path of `tests/test_supplementation.py` (simulated provider boundary, no network).

Own reproduction (`vote-work/C7-claude-2/probes/test_c7_claude2_probe.py`, run through dbtest_lock.sh, log `vote-work/C7-claude-2/probe.log`):
```
C2PROBE owner keys: ['basis', 'checks', 'current_support', 'decided_at', 'decision', 'http_attempts', 'operation_id', 'policy', 'reason', 'state', 'support']
C2PROBE owner state/decision/reason: completed retrieve field_observed | 'status' in owner: False
C2PROBE TR2 supplementation: {"status": null, "reason": "field_observed", "current_support_count": 1, "available_count": 1}
C2PROBE owner state/decision/reason: stopped retrieve source_failure | 'status' in owner: False
C2PROBE TR2 supplementation: {"status": null, "reason": "source_failure", "current_support_count": 0, "available_count": 0}
2 passed, 1 warning in 2.56s
```
Severity: MAJOR (wrong result on a reachable, contract-covered input: the persisted selection/stop state is lost from TR2 and T1 shows "Status: none"). Not BLOCKER: the reason and support counts survive, so the supplementation fact is partly present.

```jsonl
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
```

---

## C8-claude-1

# Vote: C8 (voter claude-1)

Vote: REAL. Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour"). own_repro: true.

Evidence:
- `docs/local-review.md:401` (HEAD 002bceb): "Task details show the retrieval history of discovery, the freshness and policy at decision time, the exact query and processing context, and the governed identity and time metadata of captures."
- At base 4499aa6 (`docs/local-review.md:407`) this was true: old `task_views.py` printed `json.dumps(history)` of the whole owner value. S13 retired that page (AC12/E52).
- Now TR2 uses `_closed(view['discovery_history'], HISTORY_KEYS)` (`src/smi_tasks/status.py:34,304`); HISTORY_KEYS = decision, reason, decided_at, prior_task_id, prior_publication_id, publication_id, processing_complete, outcome. T1 `discovery()` (`src/smi_review/static/client/tasks.mjs:408-429`) renders only those. Contract TR4 key list has no discovery fields.
- Own probe (`vote-work/C8-claude-1/test_c8_voter_probe.py`, real discovery task from `test_task_parity.built('discovery')`, via dbtest_lock.sh run review-20261210075156-50300), literal output:
  C8 owner keys missing from TR2: ['capture_basis_task_id', 'captures', 'failure', 'freshness', 'policy', 'query_scope', 'recorded_usable_publication_ids', 'retrieval_context', 'usable_publication_ids']
  C8 owner has captures: 1 freshness non-null: True policy non-null: True
  C8 TR2 anywhere has freshness/policy/query_scope/retrieval_context/captures/captured_at: {'freshness': False, 'policy': False, 'query_scope': False, 'retrieval_context': False, 'captures': False, 'captured_at': False}
- So the documented facts exist in the owner value but no task-details surface shows them. Input is real (any discovery task).
- The projection itself is allowed (AC12: "shown through its closed projection"; `docs/tasks.md:835` states it). Only the prose is wrong, which contradicts AC14/CLAUDE.md docs alignment.
- Severity: stale prose, no wrong runtime result -> MINOR, not BLOCKER. AC14 as a whole still holds through `docs/tasks.md:835`.
- Extra instance not listed by the candidate: `src/smi_review/AGENTS.md:43` "Show task-owned discovery history through `AcquisitionTasks.read`, including governed capture identity/time metadata" also misstates the T1 behaviour.
- Note: my TR4 request with `?include_synthetic=yes` returned 400 (my query form), so I relied on the contract TR4 key list for TR4, not a probe.

```jsonl
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C8-claude-2

# C8 vote (voter claude-2)

Vote: REAL. Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour"). own_repro: true.

Evidence:
- `docs/local-review.md:401` (review head, text unchanged from base `:407`): "Task details show the retrieval history of discovery, the freshness and policy at decision time, the exact query and processing context, and the governed identity and time metadata of captures."
- At base, the retired `/tasks/{id}` page (`src/smi_review/task_views.py:60-63` at 4499aa6) printed the whole owner `discovery_history` as JSON, so the sentence was true then.
- At the head, TR2 projects the history to `HISTORY_KEYS` (`src/smi_tasks/status.py:34`, used at `:304`), and T1 `discovery()` (`src/smi_review/static/client/tasks.mjs:408-430`) renders only those keys. A `git grep` for `retrieval_context|query_scope|capture_basis|usable_publication_ids` in `src/smi_review` and `src/smi_tasks/lineage` finds nothing, so TR4 and the inspector do not show them either.
- Own probe (no DB; `vote-work/C8-claude-2/probe_c8.py`, log `probe_c8.log`). It feeds the owner keys of `discovery/history.py` `read()` through `status._closed(..., HISTORY_KEYS)` and scans the T1 renderer:
  ```
  TR2 keys  : ['decided_at', 'decision', 'outcome', 'prior_publication_id', 'prior_task_id', 'processing_complete', 'publication_id', 'reason']
  DROPPED   : ['capture_basis_task_id', 'captures', 'failure', 'freshness', 'policy', 'query_scope', 'recorded_usable_publication_ids', 'retrieval_context', 'usable_publication_ids']
  T1 renders: ['decided_at', 'decision', 'outcome', 'prior_publication_id', 'prior_task_id', 'processing_complete', 'publication_id', 'reason']
  T1 mentions freshness: False
  T1 mentions policy: False
  T1 mentions query_scope: False
  T1 mentions retrieval_context: False
  T1 mentions captures: False
  ```
- Requirement: AC14/E54 say the docs state each changed behaviour (AC1-AC12), and REVIEW.md:18 lists docs that state behaviour the code no longer has. AC12 allows the closed projection, so the code is acceptable. The only defect is the sentence, which now claims facts that the task details UI does not show.
- Reachable: any discovery task (real input). The sentence that the page labels prior-task and publication navigation, and the sentence about a skip, are still true. The defect is only in the first sentence of the paragraph.

```jsonl
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C9-claude-1

# Vote C9 (voter claude-1)

Vote: REAL. Severity: MINOR (synthetic input only). own_repro: true.

Evidence:
- Requirement: contract row E27: "`resumable` true exactly when `runnable` lists the task as `resume_wait` at a due time". AC4 says `resumable` is true "only when" the code is retryable, the stored `progress.resumable` is true and no live session holds the task. "Only when" gives necessary conditions, so it does not conflict with E27. One rule satisfies both: also require a readable `retry_not_before`. This is not a product decision.
- Code: `src/smi_tasks/status.py:219-221` (`_waiting`) computes `resumable` from the code, `progress.resumable` and `running` only. `src/smi_tasks/runnable.py` `classify` (lines 123-127) excludes the row as `runtime_wait_unreadable` when `retry_not_before` is present but unreadable, so the task is never listed at any `now`.
- My probe: OUT/vote-work/C9-claude-1/test_c9_voter_probe.py (F13 `provider_pending` wait, then an SQL tamper of `progress.retry_not_before`; runnable at 2026-12-10 and 9999-12-30, run through dbtest_lock.sh, 5 passed). Literal output:
  C9 null | TR2.waiting {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} | runnable [(2026, [], {'runtime_wait_unreadable': 1}), (9999, [], {'runtime_wait_unreadable': 1})]
  C9 "0001-01-01T00:00:00+05:00" | TR2.waiting {... 'resumable': True, 'retry_not_before': None} | runnable [(2026, [], {'runtime_wait_unreadable': 1}), (9999, [], {'runtime_wait_unreadable': 1})]
  C9 "9999-12-31T23:59:59-05:00" | TR2.waiting {... 'resumable': True, 'retry_not_before': None} | runnable [(2026, [], {'runtime_wait_unreadable': 1}), (9999, [], {'runtime_wait_unreadable': 1})]
  C9 "2026-10-04T00:00:00" | TR2.waiting {... 'resumable': True, 'retry_not_before': None} | runnable [(2026, [], {'runtime_wait_unreadable': 1}), (9999, [], {'runtime_wait_unreadable': 1})]
  control C9 "2026-10-04T09:00:00Z" | TR2.waiting {... 'resumable': True, 'retry_not_before': '2026-10-04T09:00:00+00:00'} | runnable [(2026, [{... 'disposition': 'resume_wait'}], {}), (9999, [{... 'disposition': 'resume_wait'}], {})]
- Severity: the input is synthetic. The only producer, the `tiktok_keyword` adapter line 94, writes `due.isoformat()` of an aware time that `parse_time` gives. The E21 tamper forms reach the code only through SQL. Under REVIEW.md, a finding on synthetic input is MINOR at most.
- Test gap confirmed: `tests/test_task_status.py:352` (E21) asserts only `retry_not_before`, so it does not check the `resumable` disagreement.
- Log: OUT/vote-work/C9-claude-1/probe.log

```jsonl
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C9-claude-2

# C9 vote — claude-2

Vote: REAL. Severity: MINOR (synthetic input only). own_repro: true.

Requirement: contract AC4 `waiting` cites (E27, G23); the header says G23 "follows from ... row E27". E27: "`resumable` true exactly when `runnable` lists the task as `resume_wait` at a due time". AC4's three conditions are written as "true only when", which is a necessary condition, so AC4 does not conflict with E27; E27 adds the "exactly when" (sufficiency) rule. A stored wait whose `retry_not_before` is present but unreadable is never listed by `runnable` at any time (`runnable.classify` -> `RUNTIME_WAIT_UNREADABLE`), so by E27 TR2 must give `resumable` false. `status._waiting` (src/smi_tasks/status.py:219-221) does not check `retry_not_before`, so it gives true.

Own probe: vote-work/C9-claude-2/test_c9_vote.py (log vote-work/C9-claude-2/probe.log), run through dbtest_lock.sh --managed review; F13 campaign task, SimulatedWait('provider_pending'), no live session, SQL jsonb_set of progress.retry_not_before:
```
C9 stored="0001-01-01T00:00:00+05:00" TR2.waiting={'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} runnable(9999-12-30).tasks=[] excluded={'runtime_wait_unreadable': 1}
C9 stored="9999-12-31T23:59:59-05:00" TR2.waiting={'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} runnable(9999-12-30).tasks=[] excluded={'runtime_wait_unreadable': 1}
C9 stored=null TR2.waiting={'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} runnable(now).tasks=[] excluded={'runtime_wait_unreadable': 1}
C9 stored="2026-10-04T00:00:00" TR2.waiting={'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} runnable(9999-12-30).tasks=[] excluded={'runtime_wait_unreadable': 1}
control "2026-10-04T09:00:00+09:00": resumable True, retry_not_before '2026-10-04T00:00:00+00:00', runnable(now).tasks=[{..., 'disposition': 'resume_wait'}]
control (key absent): resumable True, runnable(now).tasks=[{..., 'disposition': 'resume_wait'}]
6 passed
```
(`true` is the same path as `null`: has_not_before with a non-string type.)

Input: synthetic. The only producer (src/smi_ingestion/adapters/tiktok_keyword/__init__.py:94 -> worker.py:488) writes `due.isoformat()` of an aware parsed time, so only SQL tamper (E21's own input forms) gives an unreadable value. Per REVIEW.md, a synthetic-only finding is MINOR at most. Test gap confirmed: tests/test_task_status.py:352 (E21) asserts only `retry_not_before`, not `resumable`.

```jsonl
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C10-claude-1

# Vote: C10 (voter claude-1)

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence (own probe `vote-work/C10-claude-1/test_c10_probe.py`, E44 setup: `before_commit` raises at phase `completion`; run through dbtest_lock.sh, log `vote-work/C10-claude-1/probe.log`, 1 passed):
```
STORED status publishing outcome None progress.phase interpretation_prepared coverage {'published_members': 0, 'unpublished_members': 1}
OWNER read coverage {'published_members': 1, 'unpublished_members': 0} progress publication_committed execution recoverable
TaskLineage.read historical_coverage {'published_members': 1, 'unpublished_members': 0}
TR2 http 200 state recoverable progress {'phase': 'publication_committed'} publication_ids 1 historical_coverage {'published_members': 0, 'unpublished_members': 1} interpretation {... 'published_claims': 0}
TR2 after successor state completed_usable historical_coverage {'published_members': 1, 'unpublished_members': 0}
```
Cause: `status.py:294` projects `row['coverage']` (raw column) and `_interpretation(row['coverage'])` at `:303`; the owner read
(`store.py:569-583`) overlays the committed publication (`published_members=committed`, `unpublished_members=0`) for this exact
state, and TR2 already uses that owner view for `progress` (`:302`). One TR2 body says `publication_committed` + 1 publication ID
and 0 published / 1 unpublished at the same time.
Requirement: AC12/E53 say each old-page fact ("coverage" of the old `/tasks/{id}`, "historical coverage" of the old lineage page)
is in TR1, TR2 or TR4 "with an equal value (or its closed projection)". TR4 has no coverage key (wire table), so TR2
`historical_coverage` is the only home, and the old pages (owner read and `TaskLineage.read`, unchanged by AC13) showed 1/0 here.
On AC4 "`historical_coverage` holds the stored counts; current usability is only in TR4": I read it as historical vs current
validity, not raw column vs owner read; `TaskLineage.read` itself names the overlaid value `historical_coverage`, so the two
texts agree only under the owner-value reading. Not a product decision in my view.
`interpretation.published_claims` (a parity key, "closed projection of the installed owner value") has the same root cause by
code reading (`published = bool(_count(stored.get('published_members')))` on the raw column); my probe task has no claims, so not shown.
Severity: real input (a process fault between the publication commit and completion, the G1/E36/E44 state the contract covers);
wrong counts on a reachable, contract-covered state -> MAJOR. It heals after the successor completes, and the window is a
fault window; a voter weighting rarity could say MINOR. Test gap: E44 asserts only `state` and `publication_ids`.

```jsonl
{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
```

---

## C10-claude-2

# C10 vote, claude-2

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence:
- Code: `src/smi_tasks/status.py:294` builds `historical_coverage` from the raw `row['coverage']` column, and `_interpretation(row['coverage'])` (`:198`, `:303`) derives `published_claims` from the raw `published_members`. In the same body, `progress` comes from the owner view `tasks.read` (`:302`). The owner read (`src/smi_tasks/store.py:572-583`) overlays `published_members=<committed members>, unpublished_members=0` when a publication has committed but completion has not.
- The retired `/tasks/{id}` page ("Coverage") and the retired lineage page ("Historical coverage", via `TaskLineage.read` -> `task['coverage']`) both showed the overlaid owner value. AC12 and E53 require each such fact in TR2 "with an equal value (or its closed projection)", and AC12 calls the parity keys (`interpretation` is one) "a closed projection of the installed owner value". S13-G1: "the read still shows the committed publication".
- My own probe (`vote-work/C10-claude-2/test_vote_c10.py`, E44 fault: `before_commit` raises at `completion`; TR2 read over HTTP). Run via dbtest_lock.sh, run_id review-20261210075333-54272, `1 passed`:
  ```
  RECOVERABLE stored progress phase: publication_committed
  RECOVERABLE TR2 state recoverable progress {'phase': 'publication_committed'} publication_ids 1 interpretation {'status': 'prepared', ..., 'published_claims': 0}
  RECOVERABLE TR2 historical_coverage {'published_members': 0, 'unpublished_members': 1}
  RECOVERABLE owner read coverage    {'published_members': 1, 'unpublished_members': 0}
  AFTER SUCCESSOR TR2 state completed_usable historical_coverage {'published_members': 1, 'unpublished_members': 0}
  ```
  So one TR2 body says that the publication committed (progress, publication_ids) and also says 0 members published. The old page showed 1/0 for the same state.
- Other reading: AC4 says "`historical_coverage` holds the stored counts". In context, that line separates historical coverage from current usability (TR4). It does not choose the raw column over the owner value that the retired pages showed. The AC12/E53 equality requirement for the coverage fact still applies. I do not think this is only a product decision.
- Severity: the input is real (a fault between the publication commit and completion, the S13-G1/E44 path), and the contract covers that path. The wrong value lasts only until the successor completes, and the `interpretation.published_claims` instance was confirmed by reading the code, not by a probe (this task has no claims; the probe shows 0). So MAJOR, not BLOCKER. Test gap: E44 asserts only `state` and `publication_ids`.

```jsonl
{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
```

---

## C11-claude-1

# Vote C11 (voter claude-1): REAL, MINOR, own_repro=true

Requirement: contract AC4 (S13-contract.md:95) "A stored JSON value of a wrong type ... an object or list (`scope`, ...) reads as the unreadable value with code `task_value_unreadable`. TR2 answers HTTP 200."; S13-G20; S13-R1-C56 ("so that TR2 and TR4 answer HTTP 200").
Code at 002bceb: `status.py:285` calls `CompletionInbox.read_task` whenever `outcome` is set; `notifications/store.py:89` indexes `task['scope']['campaign_id']` for `campaign-coverage-discovery-v1`. After the R1-C5 fix `AcquisitionTasks.read` returns `scope={}` for a non-object scope, so the KeyError now escapes and TR2 maps it to 503.
Own probe: vote-work/C11-claude-1/test_c11_probe.py (F12-tiktok `completed_offer`, then `UPDATE acquisition_tasks SET scope=%s::jsonb`, in-process `/api/v1` client), run via dbtest_lock.sh, log vote-work/C11-claude-1/probe.log. Literal output (abridged to one tamper, others identical):
```
TASK {'origin': 'campaign', 'scope_version': 'campaign-coverage-discovery-v1', 'outcome': 'usable_update'}
VALUE "text" PATH /tasks/<id> STATUS 503 {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
VALUE "text" PATH /tasks/<id>/lineage?synthetic=true STATUS 200 "ok"
VALUE "text" owner read OK
VALUE "text" owner status RAISED KeyError('campaign_id') campaign = {'campaign_id': task['scope']['campaign_id'], ...
VALUE "text" inbox list RAISED KeyError('campaign_id')
```
Same 503 / KeyError for scope `12`, `[]` and `{"other": 1}`; control (no tamper) gives TR2 200, owner status OK, inbox list OK. 5 passed.
Assessment:
- Wrong-type scope (`"text"`, `12`, `[]`) is exactly the AC4/G20 case; TR2 must answer 200 with `scope` unreadable and does not. Reachable through the documented HTTP read for any finished campaign-discovery task. REAL.
- The object-without-keys case (`{"other":1}`) is a missing key, not a wrong type; G20 arguably does not cover it. It does not change the vote.
- Severity: the input is a SQL tamper of the immutable `scope`, which only admission writes (always an object with `campaign_id`/`shortlist_id` for this scope version). No file or documented path produces it -> synthetic -> MINOR at most (REVIEW.md 1). The partial-correction rule needs real input, so it does not raise this to MAJOR.
- Side note: `CompletionInbox.list` also raises for this task; at the base the reader raised earlier, so that is not new behaviour, but TR2 is new in S13.

```jsonl
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C11-claude-2

# Vote C11 — voter claude-2

Vote: REAL. Severity: MINOR (input is synthetic: SQL tamper of `acquisition_tasks.scope`; REVIEW.md caps synthetic at MINOR; the partial-correction rule needs real input, so it does not apply).

Requirement: contract AC4 "A stored JSON value of a wrong type (S13-G20): ... an object or list (`scope`, ...) reads as the unreadable value with code `task_value_unreadable`. TR2 answers HTTP 200." Constraints S13-G20 and S13-R1-C56 ("... so that TR2 and TR4 answer HTTP 200").
Code: `src/smi_tasks/status.py:285` calls `CompletionInbox.read_task` for every task with an outcome; `src/smi_tasks/notifications/store.py:89` indexes `task['scope']['campaign_id']` / `['shortlist_id']` for `campaign-coverage-discovery-v1`. After the R1-C5 fix, `AcquisitionTasks.read` returns `scope={}` for a non-object scope, so the KeyError now reaches TR2. The R1 test covers only the F13 `campaign-offline-v1` task.

Own reproduction: vote-work/C11-claude-2/test_c11_vote.py (F12-tiktok `completed_offer`, task origin `campaign`, scope_version `campaign-coverage-discovery-v1`, outcome `usable_update`), run via dbtest_lock.sh; log vote-work/C11-claude-2/probe.log:
```
C11 control GET /tasks/<id> 200 {"route": "offline-keyword-json", ...
C11 control inbox.read_task OK
C11 string GET /tasks/<id> 503 {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
C11 string GET /tasks/<id>/lineage?synthetic=true 200 "ok"
C11 string GET /tasks/<id>/events 200 "ok"
C11 string GET /tasks?limit=5 200 "ok"
C11 string tasks.read OK
C11 string inbox.read_task RAISED KeyError KeyError('campaign_id')
C11 string tasks.status RAISED KeyError KeyError('campaign_id')
C11 list GET /tasks/<id> 503 {"code": "unavailable", ...}
C11 list inbox.read_task RAISED KeyError KeyError('campaign_id')
C11 object_no_campaign GET /tasks/<id> 503 {"code": "unavailable", ...}
4 passed, 1 warning in 8.62s
```
Note: the scalar and list scopes are wrong types and fail AC4/G20 directly. The object scope without `campaign_id`/`shortlist_id` is not a wrong type, so G20 binds it less clearly; the vote does not depend on it.

```jsonl
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C12-claude-1

# Vote C12 (voter claude-1)

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence:
- Requirement: contract AC11 last bullet, "Every text uses `task.*` catalog keys with EN and KO values"; spec S13 §UI, "add this screen's EN/KO catalog keys". Client AGENTS.md: the inspector "maps every view state, body state and code through one finite catalog map".
- Code at 4f79402: `tasks.mjs:154` option text = `filters.value('option', value)` (raw code); `:201-202` row status/outcome/origin via `taskValue` (returns the string as is, `catalogs.mjs:1431-1437`); `FACT_VALUES` (`:68-77`) status/outcome/origin/execution/progress go through `taskValue` too. `workspace.mjs:371` stage values are raw codes in `task.lineage.*` templates. No `task.status.*`/`task.outcome.*`/`task.origin.*` namespace exists.
- Own probe (stub API, locale `ko`): vote-work/C12-claude-1/ko-probe-c12.mjs, log ko-probe-c12.log:
```
KO status options: 전체, queued, collecting, ingesting, publishing, waiting, completed, failed
KO outcome options: 전체, usable_update, partial_update, no_usable_update, failure
KO origin options: 전체, campaign, assistant, schedule
KO row: state=사용 가능한 업데이트로 완료 | status=completed | outcome=usable_update | origin=schedule | submitted=2026-11-01T00:00:00+00:00
KO fact status: 상태: completed
KO fact outcome: 결과: usable_update
KO fact origin: 시작 경로: schedule
KO fact execution: 실행: recoverable
KO fact progress: 진행 상태: collecting
catalog keys task.status.*/task.outcome.*/task.origin.*: 0
```
- Note: `recoverable` (state list, has `task.state.recoverable` KO text) and `collecting` (phase list, has `task.phase.collecting`) show raw even though the client already has KO text for them, so this is not only a missing namespace.
- Reachable on real input: every KO user who opens `/tasks` sees the English filter choices; every list row and detail page shows them.
- Why MAJOR, not BLOCKER: the explicit oracle rows (E23-E25, element text contract) pass. The contract gives value keys only for phase, state and code, and gives facts only a `task.fact.*` label. The `client_catalog` check passes. The defect is a wrong (untranslated) result on reachable input that AC11 covers. The other reading is that closed codes are data values like IDs. That reading does not fit the filter `<option>` labels, which the client writes itself, or the values that already have KO text.

```jsonl
{"candidate":"C12","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
```

---

## C12-claude-2

# Vote C12 (voter claude-2)

Vote: REAL. Severity: MAJOR. own_repro: true.

Evidence (own probe `vote-work/C12-claude-2/ko-probe.mjs`, Node, real `tasks.mjs`/`catalogs.mjs`/`i18n.mjs`, locale `ko`, stub API; log `ko-probe.log`):
```
KO status options: 전체, queued, collecting, ingesting, publishing, waiting, completed, failed
KO outcome options: 전체, usable_update, partial_update, no_usable_update, failure
KO origin options: 전체, campaign, assistant, schedule
KO row: state=부분 업데이트로 완료 | status=completed | outcome=partial_update | origin=assistant
KO state: 안전하게 대기 중
KO fact status: 상태: waiting
KO fact origin: 시작 경로: schedule
KO fact execution: 실행: waiting
KO fact progress: 진행 상태: waiting
```
- Cause: `tasks.mjs:154` builds filter options with `filters.value('option', value)` (the raw code); `tasks.mjs:201-202` and the facts (`:340-343`) pass status/outcome/origin/execution/progress through `taskValue` (`catalogs.mjs:1434`: a string is returned as is). No `task.status.*`, `task.outcome.*`, `task.origin.*` key exists.
- Requirement: AC11 "Every text uses `task.*` catalog keys with EN and KO values"; spec §UI "add this screen's EN/KO catalog keys". The filter option labels are fixed UI text of a closed control (the closed lists are in `FILTERS`), not stored data, so they fail the sentence directly.
- The change's own docs also state it: `docs/local-review.md` "Each text comes from a literal `task.*` key or from the finite task maps of `catalogs.mjs`, with EN and KO values" and T1 browser checklist step 7 "Switch the locale between EN and KO. Make sure that all T1 and inspector text changes" — the option and row/fact values do not change.
- Precedent: the S12 client maps closed status/outcome/execution codes to catalog text (`decision-text.mjs` `STATUS_TEXT`, `OUTCOME_TEXT`, `EXECUTION_TEXT`); T1 shows the same kind of closed codes raw.
- Input is real (any KO user opening `/tasks` or `/tasks/{id}`). Tests pin the raw codes (`tests/client/tasks.test.mjs:409-410`), so the test gap is real too.
- Severity: MAJOR (wrong result on a reachable input the contract covers). Not BLOCKER: the measurable AC11 checks (E23-E25 keys, `client_catalog` check) pass, and the contract's element text contract names only `task.state/phase/code/fact` maps; the gap is in values the contract did not enumerate as separate maps.

```jsonl
{"candidate":"C12","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
```

---

## C13-claude-1

# Vote C13 (voter claude-1): The E30 no-write oracle runs at only 6 of the 10 T1 states

Vote: REAL. Severity: MINOR. own_repro: true.

Evidence (review head 002bceb, code head 4f79402):
- Requirement: contract E30 says "TR1–TR4 at each T1 state, each with the rows of the AC8 tables before and after". The closed state list (`progress.STATES`, contract §T1 state rules 1-8) has 10 values.
- The only E30 test, `tests/test_task_reads_http.py:310` `test_e30_e45_reads_at_each_state_change_no_row_and_hold_no_source_value`, is new in the range (file added, 448 lines). At :350 it asserts 6 states only. The task it names `running` is paused after `evidence_committed`, so it reads as `retrieved_not_usable` and never as `running`. `git grep` shows that no other Python test reads `published`, `running`, `completed_partial` or `completed_no_update` through TR1–TR4 with the AC8 oracle.
- Own probe: vote-work/C13-claude-1/test_c13_probe.py. It uses only real F13 producers (`campaign_task`, `OfflineTaskWorker` through `run`/`paused`), runs through dbtest_lock.sh, and its logs are probe.log and probe2.log:
  ```
  E30-TEST test_e30_e45_reads_at_each_state_change_no_row_and_hold_no_source_value covers ['completed_usable', 'queued', 'waiting', 'failed', 'recoverable', 'retrieved_not_usable']
  E30-MISSING ['completed_partial', 'completed_no_update', 'published', 'running']
  STATE partial ('partial_update', [200, 200, 200, 200, 200], True, 'completed_partial')
  STATE published ([200, 200, 200, 200, 200], True, 'published')
  STATE no_update ('no_usable_update', [200, 200, 200, 200, 200], True, 'completed_no_update')
  STATE running ([200, 200, 200, 200, 200], True, 'running') {'state': 'running', 'owner': {'actor_id': 'offline-task-worker', 'kind': 'automation'}}
  ```
  Each tuple holds the HTTP codes of TR2, TR3, TR4, TR4 synthetic and TR1, then whether the AC8 rows are equal, then the TR2 state.
- Conclusion: real input can reach all four missing states (real producers, no tamper). The test code at the review head does not do what contract row E30 requires. The REVIEW.md class "tests that pass because they assert the implementation's own reading instead of the spec" applies here: the test treats its own 6-state list as "each state". The product behaviour is correct, because my probe shows AC8 holds in all four states. So no acceptance criterion fails and no result is wrong, only the required evidence is missing. Severity: MINOR, not MAJOR or BLOCKER.
- All instances: the four states above, all missing from E30. The fix is to extend E30 with these four states, using a pause at `before_commit('checkpoint')` for `running` and at `before_commit('completion')` for `published`.

```jsonl
{"candidate":"C13","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C13-claude-2

# Vote C13 (voter claude-2): REAL, MINOR

The contract requires E30 (S13-contract.md:191): "TR1–TR4 at each T1 state, each with the rows of the AC8 tables before and after". The T1 state list has 10 values (contract line 39, rules 1-8; `progress.STATES`, src/smi_tasks/progress.py:42). The only E30 test, `tests/test_task_reads_http.py::test_e30_e45_reads_at_each_state_change_no_row_and_hold_no_source_value` (lines 310-350), asserts the state list `['completed_usable','queued','waiting','failed','recoverable','retrieved_not_usable']`. That is 6 states. `running`, `published`, `completed_partial` and `completed_no_update` have no TR1-TR4 row-equality oracle. I ran `git grep table_rows tests`. Every other user of the oracle is a queued, completed or waiting task: the bad-query tests E05/E13, E43 (waiting), E76 (completed_usable) and E51 (completed). E39 and E40 reach partial and no-update, but they do not compare rows. No test reaches `published` (rule 6) or `running` (rule 8) through a TR read. The required test evidence is therefore incomplete as the candidate says, and the test name ("at each state") overstates what it covers.

The product behaviour is correct. My own probe reaches all 4 missing states on the real F13 path. It reads TR2, TR3, TR4 (with and without synthetic) and TR1, and compares the AC8 rows before and after:
- File: vote-work/C13-claude-2/test_c13_probe.py
- Log: vote-work/C13-claude-2/probe.log
- How it reaches each state:
  - running: the worker is paused at the first `checkpoint` before_commit, so the attempt is committed and the evidence is not.
  - published: the worker is paused at on_progress `publication_committed`.
  - completed_partial: E39 input.
  - completed_no_update: E40 input.

Literal output:
```
C13-PROBE pause@before-first-checkpoint-commit ([200, 200, 200, 200, 200], True, 'running')
C13-PROBE after-run first ([200, 200, 200, 200, 200], True, 'completed_usable')
C13-PROBE no-update task ([200, 200, 200, 200, 200], True, 'completed_no_update')
.C13-PROBE pause@publication_committed ([200, 200, 200, 200, 200], True, 'published')
.C13-PROBE partial ([200, 200, 200, 200, 200], True, 'completed_partial')
3 passed, 1 warning in 6.44s
```

Severity is MINOR. The finding is real against the approved contract evidence row E30: the tests do not have the coverage that the row requires. But the code gives no wrong result, because AC8 holds in all 4 states. So it is not BLOCKER (no acceptance criterion fails) and not MAJOR (no wrong result on reachable input).

```jsonl
{"candidate":"C13","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C14-claude-1

# Vote C14 (voter claude-1): REAL, MINOR, own_repro=true

Requirement: contract E71 says the SQL tamper of `acquisition_attempts.publication_support`, `phases` and `resumed_by` to nesting depth 10,000 (control 5,000) must read as "attempt `phases` and `resumed_by` [] or unreadable". The 5,000 control reads unchanged. So depth 10,000 must not come back as the list.
Code: `tolerant_loads` (src/smi_ingestion/stored_json.py) gives `UNREADABLE` only on RecursionError/ValueError. `_list_or` (src/smi_tasks/store.py:43) returns any decoded list unchanged. No depth check exists, so the result depends on the interpreter's decoder recursion limit.
Own reproduction (managed run review-20261210075739-60773; log vote-work/C14-claude-1/run1.log, probe vote-work/C14-claude-1/probe_decoder.py):
  PY 3.14.9 /Users/makinarocks/smi-h2/environments/review/c06d67952f1b4571b8bdd09ddbe0b74a/bin/python arm64
  depth 5000 list
  depth 10000 list
  FAILED ...test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return[nested-depth-10000]
  FAILED ...test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty[depth-10000-publication_support]
  FAILED ...[depth-10000-phases]
  FAILED ...[depth-10000-resumed_by]
  4 failed, 3 passed, 12 deselected, 1 warning in 4.57s
Interpreter comparison (plain json.loads): miniconda CPython 3.13.9 gives RecursionError at depth 10,000, so the tests pass there. CPython 3.14.0/3.14.9 decodes it. pyproject has `requires-python = ">=3.12"`, so 3.14 is a supported runtime, and it is the review runtime.
Assessment:
- Attempt columns: REAL. On 3.14 `phases` and `resumed_by` keep the depth-10,000 list, and `publication_support` keeps it too. This is not "[] or unreadable" (E71). The tests use a decoder-dependent oracle, and the recorded 6301-passed suite hides the problem.
- Nested coverage subcase: E71 lists no nested coverage value. E20 expects a nested count to read as null, so `{'requested_inputs': None}` matches E20. This part is only a test-oracle defect, not a contract deviation.
Severity: the input is synthetic (an SQL tamper that no tree file or documented caller can produce), so REVIEW.md caps it at MINOR. The HTTP reads still return 200. The 4 test failures appear only on interpreters that decode depth 10,000. The recorded full suite passed, so I do not treat this as "the check fails".

```jsonl
{"candidate":"C14","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## C14-claude-2

# C14 vote (voter claude-2)

Vote: REAL. Severity: MINOR (synthetic input: SQL tamper only). own_repro: true.

Evidence (review head 002bceb, code 4f79402):
- E71 expects, for `phases` and `resumed_by` stored as nesting depth 10,000 (control 5,000): "attempt `phases` and `resumed_by` [] or unreadable". G20: a wrong-type stored value reads as unreadable or empty.
- The reads depend on the decoder raising: `smi_ingestion/stored_json.tolerant_loads` maps RecursionError to UNREADABLE; `store._list_or` keeps any list; `status._coverage` keeps any dict. So the result for depth 10,000 depends on the interpreter.
- Interpreter probe (`json.loads('['*10000+']'*10000)`): 3.12.12 and 3.13.9 -> RecursionError; 3.14.0 and 3.14.9 -> decodes. pyproject `requires-python = ">=3.12"`; CI (.github/workflows/checks.yml) pins 3.13; the managed review environment is 3.14.9.
- Own run: dbtest_lock.sh --managed review, run review-20261210075908-63773, `pytest tests/test_task_status.py -k depth`:
    runtime .../environments/review/c06d.../bin/python 3.14.9
    depth10000 decodes
    tests/test_task_status.py:395: AssertionError: assert {'requested_inputs': None} == {'state': 'un...e_unreadable'}
    tests/test_task_status.py:422: assert [[[[[[[...]]]]]]] == None   (publication_support)
    tests/test_task_status.py:422: assert [[[[[[[...]]]]]]] == []     (phases, resumed_by)
    FAILED ...[nested-depth-10000], [depth-10000-publication_support], [depth-10000-phases], [depth-10000-resumed_by]
    4 failed, 3 passed, 112 deselected, 1 warning in 4.41s
- So on a supported interpreter (3.14) the depth-10,000 `phases`/`resumed_by` read back as the nested list, the same as the depth-5,000 control. This differs from E71 as claimed. The E71 tests fail there. The 6301-passed suite log and CI use an interpreter where the decoder raises.
- Partial qualification: the coverage case `{"requested_inputs": DEEP}` reading `{'requested_inputs': None}` matches G20/E20 (a wrong-type count reads null). E71 lists only "x", [] and the 5,000-digit integer for coverage. That part is an oracle that depends on the decoder, not a product deviation. The attempt-column part is a real deviation.
- Severity: only a SQL tamper produces the input, so it is synthetic, and REVIEW.md caps it at MINOR. Note: the repository's own check fails in the managed 3.14.9 environment (not in CI 3.13). If the tally reads "the check fails" as covering a supported interpreter, the case for a higher severity rests on that, not on the product input.

```jsonl
{"candidate":"C14","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

---

## Final votes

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
{"candidate":"C6","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C13","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C14","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C14","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

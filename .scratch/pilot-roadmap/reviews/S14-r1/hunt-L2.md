# S14 R1 — L2 fresh hostile-input findings

Head: `e4df64e208c4157cf53d07d525dbba5fc588088b`; base: `7cc96c9efbeb1ce9b158e8fead289be231c24490`.

All four candidates below require deliberate SQL corruption of a test-owned row. They are **synthetic-only, MINOR** under REVIEW.md; no claim of a normal user producing these stored values. No candidate repeats a decided finding. Fixtures use the public answer/proposal owners; tampering and observations run against real PostgreSQL through the real A1 router. No worker or provider was executed.

## Reproduction command

After obtaining the lead's exclusive DB slot, use this command. Add `-k <selection>` as specified below. All probe source is in `l2-fresh/test_l2_probe.py`; the pytest config supplies explicit source/test paths. These are observation probes: their printed mismatches are the evidence; pytest's exit 0 does not mean the contract held.

```sh
L2=/Users/makinarocks/smi-h2/outputs/review/4bb8efe87d0d44febe58b954c749ae5c/dispatches/S14-r1-review/l2-fresh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -c "$L2/pytest.ini" -p no:cacheprovider --basetemp="$L2/repro-temp" -s -q "$L2/test_l2_probe.py"
```

Actual serial managed runs: `review-20261214112741-32401` (3 probes, 5.63s), `review-20261214112926-33484` (2 probes, 3.52s), `review-20261214130511-36381` (1 probe, 3.54s). All exit 0. Each reports one pytest warning, `Unknown config option: cache_dir`, because cacheprovider is disabled. Each slot was released after completion.

## S14-R1-L2-1 — AR3 bypasses tolerant journey JSON decoding

- **Class/severity:** hostile-input (C3.7), MINOR, synthetic-only.
- **Location:** `src/smi_tasks/assistant/__init__.py:85`.
- **Expected:** Contract AC3 requires AR3 to reopen the answer's saved journeys; its untrusted-value rules and harness C3.7 require an oversized stored number not to fail at the driver. Contract E29 establishes damaged `proposal_body` as readable through the real journey path. AR3 needs no proposal-body contents for its summary.
- **Actual:** The new `context` implementation selects `*` with the connection's default JSON decoder, bypassing `_row`'s tolerant cursor loader. Setting `proposal_body` to `{"purpose": <5000-digit integer>}` makes AR3 return 503. This happens even for a linked journey whose pending body is not displayed. Direct `context` raises `ValueError`. AR4 on the same linked row returns 200.
- **All instances found:** The one JSONB column selected by this loader is `assistant_enrichment_requests.proposal_body`; both positive and negative 5,000-digit integers fail. Both signs at 4,300 digits, both signs of 10**400, 1e400, nesting 5,000/10,000, boolean and wrong-type-string controls returned 200. The failure affects every caller of `context` including AR3 and the retained answer follow-up composition.
- **Reproduction:** Command above with `-k 'journey_json_and_times or followup_owner_and_pending_failures'`. Probe changes the field with `UPDATE assistant_enrichment_requests SET proposal_body=%s::jsonb`, then reads `/answers/{answer_id}/enrichments?synthetic=true` and `/assistant-enrichments/{journey_id}`. Literal output (`l2-fresh/observations-1.log`, `observations-2.log`):

```text
AR3 proposal_body positive5000 HTTP 503 error {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
AR4 proposal_body positive5000 HTTP 200 error None
AR3 proposal_body negative5000 HTTP 503 error {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
AR3 proposal_body positive4300 HTTP 200 error None
AR3 proposal_body negative4300 HTTP 200 error None
context oversized integer ValueError Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
```

## S14-R1-L2-2 — AR1 cursor lookup decodes an otherwise-readable damaged timestamp

- **Class/severity:** hostile-input (C3.7), MINOR, synthetic-only.
- **Location:** `src/smi_tasks/proposals.py:254`.
- **Expected:** Contract AR1 and AC2 define paging through proposal IDs. The new module's documented readable-time rule (`proposals.py:1–7,37–45`) turns an out-of-Python-range stored time into null and says stored values never raise. Reading the next page of an item already returned by AR1 must retain that tolerance.
- **Actual:** The first page safely projects `created_at` with `readable_time`, but the cursor lookup selects the raw timestamptz into Python. A PostgreSQL-storable year 10000 or infinity therefore turns a valid returned-ID cursor into 503 (`psycopg.DataError`), stopping pagination.
- **All instances found:** The new AR1 cursor lookup is the new instance. On the same proposal rows, AR2 and AR1 without a cursor return 200. Existing raw `created_at` reads in `AcquisitionTasks.read_proposal` (`store.py:366,375`) and `AssistantEnrichment._row/context` (`assistant/__init__.py:85,159,205`) also cause AR3/AR4 to return 503 for out-of-range proposal/journey times. Those raw-time mechanisms predate S14; they are recorded as sibling coverage, not asserted as independent new regressions.
- **Reproduction:** Command above with `-k 'journey_json_and_times or followup_owner_and_pending_failures'`. SQL sets `enrichment_proposals.created_at` to `10000-01-01 00:00:00+00`, then to `infinity`; real AR1 is called first without a cursor, then with the proposal ID. Literal output (`observations-1.log`, `observations-2.log`):

```text
enrichment_proposals AR1 10000-01-01 00:00:00+00 HTTP 200 error None
enrichment_proposals AR1 cursor 10000-01-01 00:00:00+00 HTTP 503 error {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
enrichment_proposals AR2 10000-01-01 00:00:00+00 HTTP 200 error None
enrichment_proposals AR1 infinity HTTP 200 error None
enrichment_proposals AR1 cursor infinity HTTP 503 error {'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
enrichment_proposals owner DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
```

## S14-R1-L2-3 — The new intact gate accepts damaged executable discovery and invalid route limits

- **Class/severity:** hostile-input (C3.7), MINOR, synthetic-only.
- **Locations:** `src/smi_tasks/proposals.py:190–206` (gate), `src/smi_tasks/proposals.py:140` (limit predicate).
- **Expected:** Contract AC5: unreadable/missing stored scope or limits gives 409 `proposal_input_changed` and no row. The gate's own docstring promises every executable scope/limit value is readable. `OfflineRoute.validate` (`contracts.py:74–80`) limits requests/pages/records to 1–100 and bytes to 1–10,485,760. `src/smi_tasks/AGENTS.md` states an out-of-range stored value is unreadable and sets `intact` false.
- **Actual:** `SCOPE_FIELDS` omits the executable `scope.discovery` object, while `_limit` permits zero and values up to the generic JSON-safe count maximum. AR2 therefore advertises approval and AC2 commits an approval for these damaged values. A `discovery: []` row even admits a queued task; a 5,001-digit discovery integer approves and then makes AC3 return 503. Invalid route limits approve and only AC3 reports 400 with no reason, rather than refusing before the approval write with the prescribed 409.
- **All instances found:** `discovery` values `[]`, null, 10,000 nesting and a 5,001-digit integer all passed AR2/AC2 (the last two submission outcomes were tested for `[]` and the integer). Invalid limits tested: `max_requests=0,101`, `max_pages=0`, `max_records=0`, `max_bytes=0,10485761`; all advertise approval and commit AC2, then return AC3 400. The same bound predicate applies to all four limits. The AC2 and AC3 owner gate both use this predicate.
- **Reproduction:** Command above with `-k 'followup_tampered_discovery_submit or final_pending_fields_and_limits'`. SQL uses `jsonb_set(scope, '{discovery}', ...)` or `jsonb_set(limits, '{max_requests}', ...)` on proposals saved through AC1, then calls AR2, AC2 and AC3 with the saved digest and returned approval ID. Literal output (`observations-2.log`, `observations-3.log`):

```text
discovery wrong-object AR2 allowed_actions ['approve']
discovery wrong-object AC2 HTTP 200 status approved error None
discovery wrong-object AC3 HTTP 200 status accepted error None
discovery huge-integer AR2 allowed_actions ['approve']
discovery huge-integer AC2 HTTP 200 status approved error None
discovery huge-integer AC3 HTTP 503 status None error {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
discovery tamper tasks_created 1
limit tamper max_requests 0 AR2 200 allowed_actions ['approve']
limit tamper max_requests 0 AC2 200 error None
limit tamper max_requests 0 AC3 400 error {'code': 'invalid_request', 'phase': 'command', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None}
limit tamper max_bytes 10485761 AR2 200 allowed_actions ['approve']
limit tamper max_bytes 10485761 AC2 200 error None
limit tamper max_bytes 10485761 AC3 400 error {'code': 'invalid_request', 'phase': 'command', 'retry_kind': 'new-human-request', 'next_action': 'new-request', 'reason': None}
```

## S14-R1-L2-4 — AR4 pending-scope projection treats oversized JSON numbers as human text

- **Class/severity:** hostile-input (C3.7), MINOR, synthetic-only.
- **Location:** `src/smi_review/research_reads.py:182–196`, reached through `src/smi_tasks/assistant/__init__.py:157–160`.
- **Expected:** Contract's A1 unreadable-value definition and AC3/E29's damaged pending-scope behavior require wrong-type stored scope values to be unreadable. `_pending` explicitly documents that rule. A numeric purpose/subject/time must not become string data.
- **Actual:** `_row` uses existing `tolerant_loads`, which converts an integer over 4,300 digits into a plain string. The new `_pending` cannot distinguish this marker from legitimate text, so all six declared fields display digit strings rather than the unreadable marker. List elements have the same problem. AR3's crash in finding 1 is a separate path; this finding is the wrong AR4 projection when decoding succeeds.
- **All instances found:** scalar fields `purpose`, `intent`, `published_from`, `published_before`; elements of `subject_ids` and `search_queries`. Each was separately tampered through SQL and read through AR4 with `proposal_id` null.
- **Reproduction:** Command above with `-k final_pending_fields_and_limits`. Save a real journey, SQL sets `proposal_id=NULL`, and replaces each field with a 5,000-digit JSON integer (a one-element numeric list for the list fields). Literal output (`observations-3.log`):

```text
pending number field purpose HTTP 200 result_type str element_type str length 2000 unreadable False
pending number field intent HTTP 200 result_type str element_type str length 2000 unreadable False
pending number field subject_ids HTTP 200 result_type list element_type str length 5000 unreadable False
pending number field search_queries HTTP 200 result_type list element_type str length 2000 unreadable False
pending number field published_from HTTP 200 result_type str element_type str length 2000 unreadable False
pending number field published_before HTTP 200 result_type str element_type str length 2000 unreadable False
```

## Other probes and limits

- Real filesystem failure at the first proposal save: a test seam replaced the actual manifest file with a directory immediately before calling the real `AcquisitionTasks.save_proposal`. Output: `first-save directory error HTTP 503` with `configuration_required/invalid_offline_route`; one pending journey, no proposal link and zero tasks; AR4 pending read 200; restoring the file and exact AC1 retry returned 200 `saved`. No candidate from this case. This uses a real `IsADirectoryError` boundary, not a stub that merely raises an exception.
- `l2-fresh/pure_probe.py` runs actual AC1 parsing and `AgentTools.call` with bounded owner stubs, without PostgreSQL. It verified literal CJK/Latin, both fragment directions, NFC/NFD, accents, full-width forms, ß/İ folding differences, one-character CJK/particles, punctuation, emoji and negation; empty/whitespace and 501-code-point query refusals; deep tool input, huge integers, invalid cursors, U+0000/lone surrogate and oversized tool-name refusals. No candidate. The exact-match Unicode calls use a stub only after the real tool comparison; they do not establish persistence behavior.
- Full suite/shared `tools/check.py` was not rerun, as instructed. The staged check record and full-suite log were read only at their stated commits. No live providers, human browser checklist, concurrent approval/submission stress, process-kill recovery, exhaustive AR5 governed-value SQL matrix, full reply-budget matrix, CLI/path-alias probes or complete Node suite were run by this hunter. There is no changed CLI for abbreviated-flag testing. Existing staged results are not claimed as review-head passes.
- Probe code and logs are under `l2-fresh/`; no source edits. `git status --short --untracked-files=no` was empty after the probes. No other hunter outputs or implementor/answers/holdout material were read.

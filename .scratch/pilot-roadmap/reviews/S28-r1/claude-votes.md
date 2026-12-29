# S28 round 1 blind votes

Each voter was a fresh independent agent with no inherited context. Voters received only their isolated candidate, the authorized neutral inputs and the review/template guidance. No voter received another vote. The lead compiled these records without changing verdicts.

## C1 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- AC4 explicitly requires: “A key that was not requested causes no refusal.” S28-G-Q8 preserves the raw response and limits mapped facts to requested names; E53 permits extra provider keys.
- At `src/smi_ingestion/adapters/bright_data.py:728`, `_detail_rows` parses every member before mapping. `cut_deep` introduces rejected NaN for deep unused containers; the default integer decoder rejects a 5,000-digit unused integer. Collector eligibility at line 885 and mapper normalization at line 929 share this path.
- Independent probe `c1-v1/test_unused_member.py` supplies one valid identity row, unchanged requested values, and only an additional `unused_metadata` member. It validates each complete body with `json.loads(..., parse_int=str)`, verifies the byte cap and byte-equal draft retention, and calls the real collector and mapper with a local response replacement. No database or network I/O occurs in the probe.
- Both detail kinds reproduce. Ordinary unused metadata maps all requested metrics; the two other valid JSON members make the response ineligible and raise `invalid_detail_response`. E48’s huge requested count is not used here. Inputs are synthetic, so MINOR under REVIEW.md.
- Command: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONPYCACHEPREFIX=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c1-v1/pycache uv run --locked --no-sync pytest -c /Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/pyproject.toml -o pythonpath=/Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/tests -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c1-v1/tmp -s -q /Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c1-v1/test_unused_member.py`
- Literal stdout excerpt (`c1-v1/pytest-stdout.log`; dots and F are pytest progress):
```text
C1 profile_metrics ordinary bytes=171 eligible=1 metrics=4
.C1 post_history ordinary bytes=294 eligible=1 metrics=5
.C1 profile_metrics deep bytes=356 eligible=0 ValueError:invalid_detail_response
FC1 post_history deep bytes=479 eligible=0 ValueError:invalid_detail_response
FC1 profile_metrics large_integer bytes=5155 eligible=0 ValueError:invalid_detail_response
FC1 post_history large_integer bytes=5278 eligible=0 ValueError:invalid_detail_response
4 failed, 2 passed, 1 warning in 0.63s
```

## C1 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- At review head `79efeaa4abb02918c4c833222b350d8b3adf5592`, AC4 expressly requires: “A key that was not requested causes no refusal.” S28-G-Q8 preserves the raw response and maps only requested names.
- My independently written `c1-v2/test_unrequested_metadata.py` changes only `unused_metadata` in otherwise accepted PM/PH rows. Each payload validates with `json.loads(..., parse_int=str)` and stays below 262,144 bytes; requested identities and metrics are unchanged.
- The probe uses the installed `s28_support.py` HTTP stub, real detail collector and mapper. Synthetic input only; no live-provider evidence. MINOR follows REVIEW.md’s synthetic-input ceiling.
- `_detail_rows` at `src/smi_ingestion/adapters/bright_data.py:728` parses unused values before selection. Its `cut_deep`/rejecting constant parser and default integer parser reject the entire response. Both kinds use it in collector eligibility and mapper normalization (`:885`, `:929`); the new path is absent at base `8cacd7d4`.
- E48’s 5,000-digit value is specifically “as a count”; my huge value is an unrequested metadata member. Normal metadata is accepted, so the unrequested-key guarantee is not being tested against malformed JSON or a byte/row-bound violation.
- Command: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONPYCACHEPREFIX=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c1-v2/pycache uv run --locked --no-sync pytest -c /Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/pyproject.toml -o pythonpath=/Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/tests -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c1-v2/tmp -s -q /Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c1-v2/test_unrequested_metadata.py`
- Literal relevant output (`c1-v2/probe-output.txt`; tests assert the observed behavior):
```text
profile_metrics extra=absent json_valid=true bytes=149 eligible=1 mapped_metrics=4
.post_history extra=absent json_valid=true bytes=278 eligible=1 mapped_metrics=5
.profile_metrics extra=small json_valid=true bytes=187 eligible=1 mapped_metrics=4
.post_history extra=small json_valid=true bytes=316 eligible=1 mapped_metrics=5
.profile_metrics extra=integer_5000 json_valid=true bytes=5168 eligible=0 ValueError=invalid_detail_response
.post_history extra=integer_5000 json_valid=true bytes=5297 eligible=0 ValueError=invalid_detail_response
.profile_metrics extra=array_80 json_valid=true bytes=329 eligible=0 ValueError=invalid_detail_response
.post_history extra=array_80 json_valid=true bytes=458 eligible=0 ValueError=invalid_detail_response
8 passed, 1 warning in 1.22s
```

## C2 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Contract “Field support” requires `requested == bounds.records` and `unsupported` equal to the route capability's `unavailable_fields`; AC1 gives the five detail-route names. AC11 requires an unreadable stored support to become the marker for that key with HTTP 200. The plan owner rules require damaged stored values to be marked at the smallest member; catalog C5.5 requires the reader to check the producer's rules.
- At review head `79efeaa4abb02918c4c833222b350d8b3adf5592`, `src/smi_tasks/plans/store.py:348` checks only the kind maximum, `:358` checks only membership in the union of both routes' unsupported names, and `:373` passes neither saved bounds nor route into the validator.
- My independent probe `c2-v1/test_c2_independent.py::test_support_matches_saved_route_and_bound` creates a completed post-history task through `Detail`/`OfflineTaskWorker`, mutates only its stored `field_support` by SQL, and reads the actual owner and loopback TR2 handler. The unknown-name control verifies the unreadable path.
- Managed run `review-20261229152742-23045`; wrapper log `c2-v1/probe.log`, full output `c2-v1/full-output.log`. Exact invocation:
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONPYCACHEPREFIX=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c2-v1/pycache uv run --locked --no-sync pytest -c /Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/pyproject.toml -o pythonpath=/Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/tests -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c2-v1/tmp -s -q /Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c2-v1/test_c2_independent.py
```
Literal output:
```text
PRODUCER bound=10 requested=10 returned=2 unsupported=['account_equivalence_unestablished', 'biography', 'caption', 'comparison_grade_post_history', 'nickname']
omit_all_unsupported: owner=recorded http=200/recorded requested=10 unsupported=[]
wrong_route_unsupported: owner=recorded http=200/recorded requested=10 unsupported=['profile_metrics']
requested_smaller_than_saved_bound: owner=recorded http=200/recorded requested=2 unsupported=['account_equivalence_unestablished', 'biography', 'caption', 'comparison_grade_post_history', 'nickname']
unknown_unsupported_control: owner=unreadable http=200/unreadable requested=None unsupported=None
E       AssertionError: invalid support remains readable: ['omit_all_unsupported', 'wrong_route_unsupported', 'requested_smaller_than_saved_bound']
1 failed, 1 warning in 4.65s
```
- Synthetic SQL damage only: no documented producer is claimed to emit these inconsistencies, so severity is MINOR. The shared validator feeds all detail kinds and both owner/TR2 reads; my stored-row reproduction covers post_history. The source checkout remained clean.

## C2 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Contract Definitions require `requested` to equal saved `bounds.records` and `unsupported` to be the route capability's `unavailable_fields` list; AC11 requires unreadable stored support to become this member's unreadable marker with HTTP 200. Neither constraints nor decided limits waive these invariants.
- At review head `79efeaa4abb02918c4c833222b350d8b3adf5592`, `src/smi_tasks/plans/store.py:348` checks only the kind maximum; `:358` accepts any unique subset of the union of both routes' unsupported names. This new shared reader serves all three detail kinds through owner and TR2 reads.
- Independent probe `c2-v2/test_c2_independent.py` produces a real completed `post_history` task through `Detail`/`OfflineTaskWorker`, saves its original support, changes only `field_support` by SQL, and compares `AcquisitionTasks.read` with actual HTTP TR2. The damage is synthetic, so MINOR is the severity ceiling.
- HTTP uses installed `task_events_support.served_tasks` → `decisions_support.served` → `tests.test_review.running` → `smi_review.server.ReviewServer`, bound to `127.0.0.1` (`server.py:28`). Provider replies are intercepted in memory by the installed `Detail` helper.
- Lead-granted serialized slot; mandatory managed wrapper run `review-20261229152945-26045`; `uv run --locked --no-sync pytest -c <source>/pyproject.toml -o pythonpath=<source>/tests -p no:cacheprovider --basetemp=<OUT>/c2-v2/tmp -s -q <OUT>/c2-v2/test_c2_independent.py`. Bytecode/cache paths were outside source. Full output: `c2-v2/pytest-stdout.log`; wrapper output: `c2-v2/probe.log`.
- Literal output:
```text
PRODUCED requested=10 returned=2 records=2 unsupported=["account_equivalence_unestablished", "biography", "caption", "comparison_grade_post_history", "nickname"]
unsupported_empty owner=recorded HTTP=200/recorded requested=10 bound=10 unsupported=[]
unsupported_wrong_route owner=recorded HTTP=200/recorded requested=10 bound=10 unsupported=["profile_metrics"]
unsupported_missing_one owner=recorded HTTP=200/recorded requested=10 bound=10 unsupported=["account_equivalence_unestablished", "biography", "caption", "comparison_grade_post_history"]
unsupported_reverse owner=recorded HTTP=200/recorded requested=10 bound=10 unsupported=["nickname", "comparison_grade_post_history", "caption", "biography", "account_equivalence_unestablished"]
requested_differs_from_saved_bound owner=recorded HTTP=200/recorded requested=2 bound=10 unsupported=["account_equivalence_unestablished", "biography", "caption", "comparison_grade_post_history", "nickname"]
unknown_unsupported_control owner=unreadable HTTP=200/unreadable requested=None bound=10 unsupported=null
E       AssertionError: ['recorded', 'recorded', 'recorded', 'recorded', 'recorded', 'unreadable']
1 failed, 1 warning in 4.11s
```

## C3 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- AC2 and binding S28-G-Q5 require an approval under a retired version to stop with `capability_unavailable` before a detail request. AC3/E96 expressly preserve recovery from `selected`; neither creates a retirement exception.
- At HEAD `79efeaa4abb02918c4c833222b350d8b3adf5592`, `src/smi_tasks/plans/__init__.py:299` runs `_select` only for `planned`; its installed-triple check is at line 342. `_permission` at line 364 rechecks support, gates and cost binding without that check. `src/smi_tasks/worker.py:389` omits the retired mapper, after which the unnecessary request fails ingestion.
- Independent probe: `c3-v1/test_retired_checkpoint.py::test_retirement_after_selected`, parameterized for both new kinds. Real owners create the approval, broad evidence, selected checkpoint and cost admission; only the E197-style v2 registration is synthetic. No plan rows are fabricated; HTTP is entirely monkeypatched.
- Command (SRC is the review source path; OUT is this dispatch): `PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX="$OUT/c3-v1/pycache" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync pytest -c "$SRC/pyproject.toml" -o pythonpath="$SRC/tests" -q -s -o cache_dir="$OUT/c3-v1/pytest-cache" --basetemp="$OUT/c3-v1/tmp" "$OUT/c3-v1/test_retired_checkpoint.py"`
- Lead serialized slot granted; managed run `review-20261229153027-26964`, exit 1. Literal output from `c3-v1/child-output.log`:
```text
profile_metrics: checkpoint=selected, requests=1, outstanding=1
profile_metrics: resumed=(('stopped', 'source_failure', 'source_failed'), 2, '2')
Fpost_history: checkpoint=selected, requests=1, outstanding=1
post_history: resumed=(('stopped', 'source_failure', 'source_failed'), 2, '10')
2 failed in 3.32s
```
- Both required refusal assertions fail. Each resume makes a second HTTP request and increases outstanding cost after v1 is no longer installed. The synthetic registration transition caps severity at MINOR under REVIEW.md. Source remains unchanged.

## C3 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

AC2 requires: "Only the triples of `INSTALLED_DETAILS` can run" and an approval under another version stops with `capability_unavailable` before a detail request. Binding S28-G-Q5 repeats the refusal without a selected-state exception; AC3/E96 explicitly permit selected recovery.
At HEAD `79efeaa4abb02918c4c833222b350d8b3adf5592`, `plans/__init__.py:292-300` calls `_select` only for `planned`; the installed check is at line 342. `_permission:364-385` rechecks other gates but omits this one. `worker.py:389-390` omits the retired mapper, after which the extra response fails.
Independent probe: `c3-v2/test_retirement_recovery.py::test_retirement_is_enforced_after_selected_recovery`. It creates/approves/runs a task through real owners, interrupts at `plan_permission`, verifies its selected checkpoint, then registers the E197-style v2 successor and retires v1. No plan rows are fabricated; HTTP is fully simulated in process.
Run: the required `dbtest_lock.sh --managed review -- uv run --locked --no-sync pytest` command, with the source pyproject/tests and all caches/temp files under `c3-v2`, recorded in `c3-v2/probe.log`; managed run `review-20261229153119-27754`.
Literal output from my run (`c3-v2/stdout.log`):
```text
before_retirement={"outstanding": "1", "requests": 1, "state": "selected", "version": "supplementary-detail-v1"}
after_retirement={"outcome": "partial_update", "outstanding": "2", "requests": 2, "result": ["stopped", "source_failure", "source_failed"]}
E         At index 1 diff: 'source_failure' != 'capability_unavailable'
1 failed in 2.42s
```
The same execution branch serves both new detail kinds; my reproduction exercises `profile_metrics`. The retirement transition is synthetic at this head, so REVIEW.md caps severity at MINOR. The base has neither detail-policy versions nor this retirement contract; the supplied decided limits provide no exception.

## C4 — claude-1

Vote: REAL
Severity: MINOR
Own reproduction: true

Evidence:
- At pinned head `79efeaa4`, `docs/source-integrations.md:215` newly states: “A response with no mapped record, or with more rows than the record bound, is refused as a whole.”
- Binding S28-G-Q3 and contract AC5/AC6/E185 explicitly accept HTTP 200 `[]` for `post_history`, completing with zero records and `field_still_unknown`.
- My independent fake-transport probe sends that exact documented response through the real collector. This is a reachable contract input, not an invented stored shape.
- Command: `PYTHONDONTWRITEBYTECODE=1 TMPDIR=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c4-v1/tmp /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync pytest -c /Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/pyproject.toml -o pythonpath=/Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/tests -o cache_dir=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c4-v1/pytest-cache --basetemp=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c4-v1/tmp/pytest -q -s /Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c4-v1/test_empty_source_contract.py`
- Literal probe output (full wrapper log: `c4-v1/probe.log`):
```text
HTTP 200 []: observations=0 checkpoint={'profile_result': 'no_rows_returned'}
source contract: A response with no mapped record, or with more rows than the record bound, is refused as a whole.
.
1 passed in 0.39s
```
- `bright_data.py:888-889` handles this success branch; `plans/__init__.py:415-429` routes it to `completed`, `field_still_unknown`, rather than `source_failure`.
- The earlier “no observation” sentence at doc line 211 describes storage, not refusal, and does not qualify line 215. The blanket no-mapped-record statement should name the nonempty-response exception.
- The range diff confirms this paragraph is new; a scoped `git grep` found only this blanket rule. No supplied decided point exempts it. REVIEW.md assigns doc drift MINOR.

## C4 — claude-2

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- `docs/source-integrations.md:215` newly states that a response with no mapped record is refused as a whole. HTTP 200 `[]` contains no mapped record.
- Binding S28-G-Q3 and contract AC5/AC6/E185 explicitly exempt an empty `post_history` list: complete with 0 records and `field_still_unknown`. This is a documented reachable provider response, not a synthetic stored shape.
- The nearby statement at line 211 that an empty list gives no observation does not say it succeeds or qualify the blanket refusal sentence. The source paragraph therefore misstates behavior; the contract settles the intended behavior.
- Independent probe uses the real approved-task worker through `Detail` with simulated HTTP `(200, [])`, record bound 9. It asserts the imported adapter belongs to the pinned source tree. No live provider call.
- Command (exit 0; full log `c4-v2/run.log`):
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked --no-sync pytest -c /Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/pyproject.toml -o pythonpath=/Users/makinarocks/smi-h2/sources/review/29aab7f1eb524cc1a83b2cae5afcad79/tree/tests -o cache_dir=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c4-v2/pytest-cache --basetemp=/Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c4-v2/tmp -q -s /Users/makinarocks/smi-h2/outputs/review/29aab7f1eb524cc1a83b2cae5afcad79/dispatches/S28-r1-review/c4-v2/test_empty_response.py
```
Literal output:
```text
DOC: A row with a provider error, another profile, another author or a repeated post ID stays unresolved with one reason. A response with no mapped record, or with more rows than the record bound, is refused as a whole. The posts are not a complete history of the account.
TASK: outcome=usable_update; failure=None; provider_requests=2
DETAIL: state=completed; reason=field_still_unknown; source_outcome=None; returned=0; records=0
.
1 passed in 2.09s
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
```

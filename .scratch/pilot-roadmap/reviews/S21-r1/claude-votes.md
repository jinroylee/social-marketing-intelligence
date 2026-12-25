# S21 round 1 blind votes

Review head: `6bb85528747f1508ab888d6d723736630841a583`. Sixteen isolated fresh voter agents, two per candidate; no voter received another vote or a hunter report. All sixteen votes have an independent reproduction. The lead transcribes votes without acting as a voter.

| Candidate | claude-1 | claude-2 |
|---|---|---|
| C1 | REAL / MINOR / own_repro=true | REAL / MINOR / own_repro=true |
| C2 | REAL / BLOCKER / own_repro=true | REAL / BLOCKER / own_repro=true |
| C3 | REAL / MINOR / own_repro=true | REAL / MINOR / own_repro=true |
| C4 | REAL / MINOR / own_repro=true | REAL / MINOR / own_repro=true |
| C5 | REAL / MINOR / own_repro=true | REAL / MINOR / own_repro=true |
| C6 | REAL / MINOR / own_repro=true | REAL / MINOR / own_repro=true |
| C7 | REAL / MINOR / own_repro=true | REAL / MINOR / own_repro=true |
| C8 | REAL / MINOR / own_repro=true | REAL / MINOR / own_repro=true |

The individual vote evidence is preserved below. The final JSONL block is the canonical one-line-per-vote record.

## C1 / claude-1

Source: [vote-C1-claude-1.md](vote-C1-claude-1.md)

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- AC16 requires a positive oracle and a named mutation found by the checker for each HF start/end and FR1–FR4; GF2 explicitly names `ended/unavailable` as an entry-ending failure with retry.
- `tests/client/monitoring-history-check.mjs:32,165` generates only expired, withheld and invalid_metadata lease-end reasons. `lost` generates `failed`, which intentionally preserves a shown page.
- The independent probe wraps the real reducer to ignore only `ended` with reason `unavailable`; every other event uses the original reducer unchanged.
- The default checker accepts that mutant. Adding only unavailable to the checker reasons detects it on `openA > answer > unavailable`.
- The direct GF2 test covers the original reducer correctly, but does not fulfill AC16's requirement that the checker find the mutation. This is a checker coverage defect, not a current product reducer defect.
- New checker file is absent at the comparison base. No source files were changed; no database commands were run. The mutant is synthetic, so severity is MINOR.
- Own command: `node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C1-claude-1-probe.mjs`
- Literal output (exit 0):
```jsonl
{"probe":"default checker on unavailable-only mutant","states":146654,"transitions":1414250,"depth":9,"exhausted":true,"violations":{},"unavailableSeen":false,"unavailableInAlphabet":false}
{"probe":"shown page then ended unavailable","reducer":"original","pageCleared":true,"failure":"unavailable","retry":true}
{"probe":"shown page then ended unavailable","reducer":"mutant","pageCleared":false,"failure":null,"retry":false}
{"probe":"control adds unavailable to reasons","violations":{"HF4 page entry: unavailable":1},"paths":{"HF4 page entry: unavailable":["openA","answer","unavailable"]}}
```

## C1 / claude-2

Source: [vote-C1-claude-2.md](vote-C1-claude-2.md)

Vote: REAL
Severity: MINOR

Evidence:
- AC16 requires a positive oracle and a checker-detected named mutation for each HF start/end; GF2 makes `ended {key, reason: "unavailable"}` a documented lease-end event that clears the page and offers retry.
- At `tests/client/monitoring-history-check.mjs:32`, `REASONS` omits `unavailable`; line 165 generates lease ends only from that list. `lost` delivers `failed`, which deliberately preserves a shown page.
- Independent probe wraps the real reducer, changing only `ended/unavailable` to a no-op. The default checker accepts it, although a direct current-key journey demonstrates the GF2 violation.
- The GF2 unit test at `tests/client/monitoring-history.test.mjs:162` covers all four reasons; this finding concerns the separately required model checker, not a current reducer defect. The mutation input is synthetic, hence MINOR.
- Probe: `node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C1-claude-2-probe.mjs`

Literal own-probe output:
```jsonl
{"probe":"unavailable-only no-op mutant","states":146654,"transitions":1414250,"depth":9,"exhausted":true,"violations":{},"alphabetHasUnavailable":false,"seenUnavailable":false}
{"name":"original","pageCleared":true,"failure":"unavailable","retry":true}
{"name":"mutant","pageCleared":false,"failure":null,"retry":false}
```

## C2 / claude-1

Source: [vote-C2-claude-1.md](vote-C2-claude-1.md)

# C2 — claude-1

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
- AC16's final bullet requires: “The run writes the number of states and transitions, the depth, the seconds and the controls offered per reached state.”
- Catalog C6.13 independently specifies “a table of the controls offered per reached state”; request scope (d) repeats this requirement.
- At review HEAD `6bb85528747f1508ab888d6d723736630841a583`, `inspect` at `tests/client/monitoring-history-check.mjs:194` replaces each state's offered booleans and row/point keys with global counters.
- `done` at line 220 returns those counters; the CLI at lines 251–252 writes them. No state-to-controls association is retained or emitted.
- `tests/client/monitoring-history.test.mjs:24` prints the same aggregate and line 30 asserts only aggregate count thresholds.
- Independent reproduction: `node tests/client/monitoring-history-check.mjs` (exit 0; no source mutation).
- Literal complete stdout:
```json
{"states":146654,"transitions":1414250,"depth":9,"exhausted":true,"seconds":9.517548292,"controls":{"metric":146206,"size":146206,"table":146206,"older":49948,"rows":50144,"points":50144,"retry":60081,"newest":39290}}
```
- Own stdout artifact: `V-C2-claude-1-cli.log`.
- This is the committed checker's documented CLI input, so it is real under REVIEW.md; the model's simulated server does not make the invocation synthetic.
- The explicit AC16 output requirement fails, so REVIEW.md assigns BLOCKER. This demonstrates missing required verification evidence, without establishing a production reducer defect.
- The checker path is absent at comparison base `747f505bb0b7d0706a203d44afdca66a5838e9c7`; the finding is not pre-existing.

## C2 / claude-2

Source: [vote-C2-claude-2.md](vote-C2-claude-2.md)

# C2 — claude-2

Vote: REAL
Severity: BLOCKER
own_repro: true

Evidence:
1. Verified review HEAD `6bb85528747f1508ab888d6d723736630841a583`.
2. AC16 expressly requires: “The run writes the number of states and transitions, the depth, the seconds and the controls offered per reached state.”
3. C6.13 likewise requires “a table of the controls offered per reached state”; no binding S21 constraint relaxes this requirement.
4. `tests/client/monitoring-history-check.mjs:194` increments `controls[name]` once for a reached state offering that control; it retains neither the state identity nor its offered booleans/row keys/point keys.
5. `:220` returns these counters; the CLI at `:252` serializes the same counters. `tests/client/monitoring-history.test.mjs:24` prints them and `:30` merely requires each counter to exceed 100.
6. Own reproduction: `node tests/client/monitoring-history-check.mjs` (exit 0; complete stdout below; retained in `V-C2-claude-2-checker.log`).
```json
{"states":146654,"transitions":1414250,"depth":9,"exhausted":true,"seconds":9.276853958,"controls":{"metric":146206,"size":146206,"table":146206,"older":49948,"rows":50144,"points":50144,"retry":60081,"newest":39290}}
```
7. This is the checker's documented default invocation with unchanged committed code, so the reproduction is real, not synthetic.
8. Aggregate totals cannot recover which controls were offered in each reached state. The explicitly required verification artifact is absent; this meets REVIEW.md's BLOCKER rule for a failed acceptance criterion. No production control failure is claimed.
9. Baseline check: `git cat-file -e 747f505bb0b7d0706a203d44afdca66a5838e9c7:tests/client/monitoring-history-check.mjs` exits 128: `fatal: path 'tests/client/monitoring-history-check.mjs' exists on disk, but not in '747f505bb0b7d0706a203d44afdca66a5838e9c7'`.

## C3 / claude-1

Source: [vote-C3-claude-1.md](vote-C3-claude-1.md)

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Binding S21-G11 says a new window or policy never refuses the cursor; AC3 repeats this, and E138 specifically imports an older window under a new policy after issuing the cursor.
- `docs/monitoring.md:63` permits a trusted UTC clock. Neither that interface nor AC1 requires distinct timestamps for consecutive operations.
- `src/smi_monitoring/recent/snapshot.py:175` includes imports at `imported_at <= read_time`. A later import sharing that clock value therefore adds its policy to the old digest.
- Independently built H1 with the real owners, issued its limit-3 cursor, created a new permitted policy/revision, and imported a 04:00 offline window. No SQL mutation, old-policy edit, withdrawal, or provider call was used.
- The unchanged-clock case refused the cursor; an otherwise identical +1-second control returned the expected H1 rows 4–6. The boundary is rare and is MINOR.
- Probe: `V-C3-claude-1-probe.py`; full literal output: `V-C3-claude-1-probe.log`. Managed review run `review-20261225150015-93809`; serial grant held and released.
- Invocation used the required managed review wrapper, bare `python -B -m pytest`, `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`, and OUT-only basetemp. Source status remained clean.

Literal own-probe output:
```text
advance=0; issued=2026-10-28T13:30:00+00:00; imported=2026-10-28T13:30:00+00:00; status=400; reason=invalid_monitoring_cursor; older_rows_unchanged=False
Fadvance=1; issued=2026-10-28T13:30:00+00:00; imported=2026-10-28T13:30:01+00:00; status=200; reason=None; older_rows_unchanged=True
>       assert status == 200
E       assert 400 == 200
1 failed, 1 passed, 1 warning in 2.61s
```
The warning was `PytestConfigWarning: Unknown config option: cache_dir` because the cache plugin was disabled; both cases executed.

## C3 / claude-2

Source: [vote-C3-claude-2.md](vote-C3-claude-2.md)

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- AC3 says: “A new window, attempt, due end, topic version or policy does not refuse the cursor.” Binding S21-G11 says a new window or policy “never refuses the cursor”; docs/monitoring.md:468 repeats this behavior.
- Independently built H1 through its public producers, read a limit=3 cursor and its next page, created a new permitted policy, configured it on the topic, and imported one offline 04:00 window without advancing the documented injected trusted clock. No SQL modification or old policy/capture mutation was used.
- src/smi_monitoring/recent/snapshot.py:175 includes imports equal to the cursor read time; the new older window introduces its new policy into the recomputed frontier. The cursor is rejected despite unchanged previously covered evidence.
- The same independent probe with a one-second advance returns 200 and exactly the original three next-page rows. Equal clock instants are permitted by the trusted UTC-clock interface (docs/monitoring.md:63); no unique/strictly advancing clock contract exists.
- Probe: V-C3-claude-2-probe.py; log: V-C3-claude-2-probe.log; managed run review-20261225150202-95068. Ran bare python -B -m pytest through the required managed review wrapper, bytecode/cache disabled, artifacts outside source.
- Rare reachable boundary warrants MINOR under REVIEW.md. Own probe literal output:
```text
advance=0; issued=2026-10-28T13:30:00+00:00; imported=2026-10-28T13:30:00+00:00; status=400; reason=invalid_monitoring_cursor
Fadvance=1; issued=2026-10-28T13:30:00+00:00; imported=2026-10-28T13:30:01+00:00; status=200; reason=None
unchanged_next_rows=True; count=3
E       assert 400 == 200
1 failed, 1 passed, 1 warning in 2.55s
```
- The warning is the expected unknown cache_dir setting after disabling pytest's cache plugin. Both cases executed; the database grant was released.

## C4 / claude-1

Source: [vote-C4-claude-1.md](vote-C4-claude-1.md)

# C4 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- AC1 explicitly requires the history read to write nothing except the existing owner reconciliation and purge. The callback's topic-key mutation is neither exception.
- AC7 requires an invalid individual point to become `point_unreadable`; preserving the other points does not authorize this unrelated database write.
- `src/smi_monitoring/history/store.py:331` exits the successful callback savepoint after checking only the outer dict and window keys. Individual validation at line 314 occurs afterward.
- I registered an independent callback through `MonitoringHistory.register`; it updated a real owner-created topic and returned `{window_id: []}` for one real owner-created offline window.
- MR10 returned its normal page with `point_unreadable`; a separate connection then read the committed mutation. Thus the read violates AC1 even though the invalid point is correctly withheld.
- This callback is intentionally faulty and synthetic; no installed series is claimed to produce this mutation. MINOR follows REVIEW.md's synthetic-input ceiling.
- Probe: `V-C4-claude-1-probe.py::test_invalid_individual_point_commits_callback_write`, run through the managed review DB wrapper with `python -B -m pytest -p no:cacheprovider`, bytecode disabled and external basetemp.
- Pinned source: `6bb85528747f1508ab888d6d723736630841a583`; managed run `review-20261225150253-95719`, exit 0.

Literal own-probe output:
```text
INDEPENDENT_C4 point_reasons=['point_unreadable'] committed_topic_key='independent-invalid-point'
.
1 passed, 2 warnings in 1.24s
```

## C4 / claude-2

Source: [vote-C4-claude-2.md](vote-C4-claude-2.md)

Vote: REAL
Severity: MINOR
Candidate: C4
Voter: claude-2
own_repro: true

Evidence:
- AC1 explicitly requires the read to write nothing except existing owner reconciliation/purge. AC7 rejects invalid individual points, and history/AGENTS.md promises that a bad result shape retains none of the callback's writes.
- Independently created one real window through `History.live`, registered a synthetic callback through `MonitoringHistory.register`, and called the real MR10 router. The callback updated the topic key and returned `{window_id: []}`.
- MR10 returned 200 and `point_unreadable`; a separate database connection observed the changed topic key committed. This violates AC1 regardless of whether AC7's enumerated whole-result failure cases are read narrowly.
- `store.py:331-335` releases the callback savepoint after checking only the mapping and window keys. Individual validation at `store.py:314` occurs afterward. Individual failures handled by `valid_point` share this boundary.
- Synthetic callback only; no installed series produces this mutation. MINOR under REVIEW.md. The history owner is absent at comparison base, so this is not pre-existing.
- Probe: `V-C4-claude-2-probe.py::test_rejected_point_rolls_back_callback`; managed run `review-20261225150517-98217`, review head `6bb85528747f1508ab888d6d723736630841a583`; schema cleaned by the real stack fixture.
- Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/eaa5986c692c424c96618b27fcfa0bc4/tree/src:/Users/makinarocks/smi-h2/sources/review/eaa5986c692c424c96618b27fcfa0bc4/tree/tests python -B -m pytest -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C4-claude-2-pytesttmp /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C4-claude-2-probe.py -s -q`

Literal own-probe output:
```text
INDEPENDENT HTTP=200 points=1 reasons=['point_unreadable'] committed_keys=['probe-mutated']
E       AssertionError: invalid point must not persist callback writes
E       assert ['probe-mutated'] == ['cushion']
1 failed, 2 warnings in 1.30s
```

## C5 / claude-1

Source: [vote-C5-claude-1.md](vote-C5-claude-1.md)

# C5 — REAL

Severity: MINOR. Own reproduction: true.

Evidence:
- Contract E66 explicitly includes `status: future_status` and requires “the unknown-code or unreadable text; no exception; no number drawn.”
- At pinned head `6bb85528747f1508ab888d6d723736630841a583`, `src/smi_review/static/client/monitoring-history.mjs:132` computes the numeric value without checking row status; `:164` consumes that result.
- My probe imports the real client module and the committed PostgreSQL-produced H1 recording, changes only the status of its three-post row, then calls `chartRows` and `chartLayout`.
- The malformed statuses are synthetic; the documented server emits a closed status set. REVIEW.md therefore caps this finding at MINOR.
- Command: `node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C5-claude-1-status.mjs` (exit 0).
- Literal output:
```text
{"status":"collected","statusText":"Collected","valueText":"3 posts","number":3,"marker":"value","y":139.2}
{"status":"future_status","statusText":"Unrecognized value","valueText":"3 posts","number":3,"marker":"value","y":139.2}
{"status":{},"statusText":"The stored value cannot be read","valueText":"3 posts","number":3,"marker":"value","y":139.2}
{"status":[],"statusText":"The stored value cannot be read","valueText":"3 posts","number":3,"marker":"value","y":139.2}
{"status":null,"statusText":"The stored value cannot be read","valueText":"3 posts","number":3,"marker":"value","y":139.2}
```

## C5 / claude-2

Source: [vote-C5-claude-2.md](vote-C5-claude-2.md)

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Contract E66 explicitly lists `status` `future_status` and requires “the unknown-code or unreadable text; no exception; no number drawn.” No binding constraint overrides this row.
- At review HEAD `6bb85528747f1508ab888d6d723736630841a583`, `src/smi_review/static/client/monitoring-history.mjs:132` validates the point independently of status; `:164` uses that numeric result in the shared chart row.
- I independently imported the real reducer, geometry, locale and recorded H1 fixture, changed only the status of the value-3 row, and retained a valid `collected` control.
- The unknown status and wrong-type statuses still produce a value marker at y=139.2 and numeric value text; the expected fallback status text alone does not satisfy “no number drawn.”
- This is synthetic response damage: the documented MR10 producer emits a closed status set. REVIEW.md therefore caps severity at MINOR.
- Own command: `node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C5-claude-2-status.mjs` (exit 0).
- Literal output:
```text
{"status":"collected","statusText":"Collected","number":3,"valueText":"3 posts","marker":"value","y":139.2}
{"status":"future_status","statusText":"Unrecognized value","number":3,"valueText":"3 posts","marker":"value","y":139.2}
{"status":{},"statusText":"The stored value cannot be read","number":3,"valueText":"3 posts","marker":"value","y":139.2}
{"status":[],"statusText":"The stored value cannot be read","number":3,"valueText":"3 posts","marker":"value","y":139.2}
{"status":null,"statusText":"The stored value cannot be read","number":3,"valueText":"3 posts","marker":"value","y":139.2}
```

## C6 / claude-1

Source: [vote-C6-claude-1.md](vote-C6-claude-1.md)

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- At pinned head `6bb85528747f1508ab888d6d723736630841a583`, `docs/local-review.md:666` says: “A failed read while the lease is live removes nothing.”
- Contract AC13 explicitly calls FR1–FR4 “Failed answer[s]”; FR1–FR3 end the entry even with a lease, whereas FR4 retains it. E79 requires the refused cursor page to disappear; E165 requires the leased posts page to disappear after 400.
- The documentation sentence is newly added in the reviewed diff. It needs the 400 exception; the following restart sentence does not state that the leased page is removed while its replacement is pending.
- Independent probe uses the real M1 screen, API and freshness modules through the existing transport/DOM harness and recorded MR10 envelopes. The stale-cursor scenario is a documented path; no database or provider is used.
- Probe: `node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C6-claude-1-probe.mjs` (exit 0).
- At 15 seconds of the original 30-second lease, a 503 retains values, but 400 removes them. The cursor case also starts one newest-page read and shows the restart notice while that read is held.

Literal own-probe output:
```jsonl
{"error":"unavailable","secondsElapsed":15,"originalLeaseSeconds":30,"beforeValues":117,"afterValues":117,"failure":null,"retry":0,"historyReads":2}
{"error":"invalid_request","secondsElapsed":15,"originalLeaseSeconds":30,"beforeValues":117,"afterValues":0,"failure":"unavailable","retry":1,"historyReads":2}
{"case":"cursor_refused_with_newest_pending","secondsElapsed":15,"originalLeaseSeconds":30,"beforeValues":28,"afterValues":0,"restartNotice":1,"newestReadStarted":true}
```

## C6 / claude-2

Source: [vote-C6-claude-2.md](vote-C6-claude-2.md)

Vote: REAL
Severity: MINOR

Evidence:
- `docs/local-review.md:666` states: “A failed read while the lease is live removes nothing.” This sentence is new in the reviewed range and absent at the comparison base.
- AC13 explicitly calls FR1–FR4 “failure rules”: current-key 400 ends the leased entry in FR1–FR3, while only FR4 retains it. E79 requires page removal on cursor refusal; E165 also requires removal for a 400 without a cursor.
- This is documentation drift: the implementation follows the required 400 behavior, but the failure-retention sentence omits the exception. The following Restart sentence does not say that values disappear while the replacement read is pending.
- Own probe uses the recorded real MR10 pages, real API/freshness/panel modules and existing stub transport. It opens page 2, confirms its live lease, returns the documented stale-cursor 400 and holds the newest-page response. This is a documented reachable input, with simulated transport.
- Probe command: `node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C6-claude-2-probe.mjs` (exit 0).
- Literal output:
```jsonl
{"stage":"before-400","leaseAvailable":true,"rows":2}
{"stage":"after-400-before-newest-answer","pageNull":true,"restartNotice":true,"values":0,"requests":["older","newest"],"newestPending":true}
```
- MINOR under REVIEW.md's explicit doc-drift severity. No database or full-suite command was run.

## C7 / claude-1

Source: [vote-C7-claude-1.md](vote-C7-claude-1.md)

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Contract Definitions, Registered point: the callback returns exactly the point keys without `method_version`; history adds the registered version. AC17/E104 require the installed registration contract in `docs/monitoring.md`.
- `docs/monitoring.md:456` includes `method_version` in a point; line 464 describes callback output as `{window_id: point}` without distinguishing that output shape.
- `src/smi_monitoring/history/store.py:138` sends callers to that document, while line 139 rejects any key set unequal to `_POINT_KEYS`, which excludes `method_version` (line 50).
- `_points` replaces that rejected callback value with `point_unreadable` (line 321). This is a documentation mismatch; the validator follows the approved contract.
- The new registration section is absent at the comparison base. A callback following its documented shape is a reachable caller input; no damaged stored state is required.
- Independent probe registers `probe_percent`, returns the documented eleven-key point, and calls the actual validator; its control removes only `method_version`.
- Command: `PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C7-claude-1-probe.py`
- Managed run `review-20261225151149-2876`, source SHA `6bb85528747f1508ab888d6d723736630841a583`, exit 0. Literal child output:
```text
registration succeeds: available
documented point accepted: False
without method_version accepted: True
```

## C7 / claude-2

Source: [vote-C7-claude-2.md](vote-C7-claude-2.md)

Vote: REAL
Severity: MINOR

Evidence:
- Contract Definitions “Registered point” excludes `method_version`; the history owner adds the registered version. AC17/E104 requires `docs/monitoring.md` to describe the registration contract.
- `docs/monitoring.md:456` defines a point with `method_version`; line 464 calls the callback result `{window_id: point}` without distinguishing its shape. `store.py:138` directs validator callers to that documentation.
- `store.py:50,139` rejects the extra field, while `store.py:321` adds the registered version after validation. This is documentation drift; the implementation agrees with the approved contract.
- Own probe calls the actual validator, registers the documented callback, and exercises `_points` with a transaction context stub. No database query or provider call is made. The callback payload is producible by a documented registration caller.
- The ticket-base diff adds both documentation paragraphs, so this mismatch is not pre-existing. MINOR follows the REVIEW.md category for documentation drift.
- Probe: `V-C7-claude-2-probe.py`, run from the pinned source through the authorized serial managed wrapper, run ID `review-20261225151211-3356`, exit 0.

```text
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C7-claude-2-probe.py
Documented point accepted: False
Same point without method_version accepted: True
documented callback: value=None, reason='point_unreadable', method_version='probe-v1'
contract callback: value=25, reason=None, method_version='probe-v1'
```

## C8 / claude-1

Source: [vote-C8-claude-1.md](vote-C8-claude-1.md)

# C8 — claude-1

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Binding S21-GF6b allows `data-monitoring-panel` on the outer panel beside `data-value`; the code conforms to that decision.
- AC17 requires the named `AGENTS.md` files to describe installed behavior. `src/smi_review/static/client/AGENTS.md:33` instead permits only `data-value` as an exception.
- `src/smi_review/static/client/monitoring-history-view.mjs:113` constructs the outer section with `data-monitoring-panel="stream"`.
- Independent probe mounts the real M1/history client through its existing harness with the checked-in recorded H1 answer, confirming this on the normal eight-row panel.
- The new S21 instruction is absent at base `747f505bb0b7d0706a203d44afdca66a5838e9c7`; the drift is introduced in this range.
- `CLAUDE.md` resolves to the same `AGENTS.md`; it is the same instruction, not a second independent source.
- This is documentation drift, which REVIEW.md explicitly assigns MINOR; it does not dispute the permitted marker or claim a runtime defect.

Own probe: `node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C8-claude-1-probe.mjs` (exit 0).
Literal output:
```text
recorded H1 rows rendered: 8
outer marker: {"data-monitoring-panel":"stream"}
local instruction: Each data attribute in the panel starts with `data-history`, except `data-value` (the shared S20 convention, S21-GF6).
CLAUDE.md target: AGENTS.md
```

## C8 / claude-2

Source: [vote-C8-claude-2.md](vote-C8-claude-2.md)

Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Binding S21-GF6b permits `data-monitoring-panel` on the outer history element beside `data-value`; the implementation follows that decision.
- `src/smi_review/static/client/AGENTS.md:33` instead says each data attribute in the panel starts with `data-history`, with only the `data-value` exception. It omits the installed outer marker exception.
- `monitoring-history-view.mjs:113` creates that outer section during the normal M1 topic mount. The independent probe mounts the actual M1/history modules with the checked-in recorded response and loads eight rows.
- This is new documentation evidence, not a dispute of the allowed GF6b marker. The S21 paragraph is absent at comparison base (confirmed with `git diff 747f505bb0b7d0706a203d44afdca66a5838e9c7 e4289bc4 -- src/smi_review/static/client/AGENTS.md`).
- REVIEW.md explicitly includes AGENTS.md that misstates behavior and rates documentation drift MINOR. AC17 requires the named AGENTS.md files to describe installed behavior.
- The same text is exposed by the `CLAUDE.md` relative symlink; these are one source of truth.
- Own command: `node /Users/makinarocks/smi-h2/outputs/review/eaa5986c692c424c96618b27fcfa0bc4/dispatches/S21-r1-review/V-C8-claude-2-probe.mjs` (exit 0).

Literal own-probe output:
```text
mounted outer marker: stream
loaded history rows: 8
outer data attributes: ["data-monitoring-panel"]
instruction: Each data attribute in the panel starts with `data-history`, except `data-value` (the shared S20 convention, S21-GF6).
CLAUDE.md symlink: AGENTS.md
```

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"BLOCKER","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```

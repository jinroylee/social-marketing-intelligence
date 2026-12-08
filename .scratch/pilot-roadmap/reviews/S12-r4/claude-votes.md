# S12 round 4 — blind votes (all candidates)

Source HEAD 4b5030db8eef4f5bc0555e93af16bd6d2a6e36a6; product head 47ed05442ffe50e27d8986e4f37c1ebf2d7bb6f7; baseline 5460afeec3b5c26901d48767cdc8d208e706d04f.
Two fresh, independent voters per candidate (claude-1, claude-2), each with only its candidate text, the staged inputs and harness/templates/voter.md. The voters did not hunt and did not see one another's votes.
Votes C1-claude-1, C1-claude-2, C2-claude-1, C2-claude-2 and C3-claude-1 came from voters that the Codex lead started. C3-claude-2, C4-claude-1 and C4-claude-2 came from voters that the Claude fallback lead started. The first C3 voter 2 run was interrupted before it wrote a vote: its probe files vote-C3-2-* exist, but no vote from it is counted. The replacement voter used the prefix vote-C3-3-.

| Candidate | Proposed | claude-1 | claude-2 |
|---|---|---|---|
| C1 | MAJOR, not PRE-EXISTING | REAL, MINOR, own repro | REAL, MINOR, own repro |
| C2 | MINOR, not PRE-EXISTING | REAL, MINOR, own repro | REAL, MINOR, own repro |
| C3 | MINOR, PRE-EXISTING | REAL, MINOR, own repro | REAL, MINOR, own repro |
| C4 | MINOR, PRE-EXISTING | REAL, MINOR, own repro | REAL, MINOR, own repro |

---

## C1 — claude-1 (verbatim from vote-C1-claude-1.md)

### C1 — independent vote claude-1

Vote: **REAL**. Severity: **MINOR**. `own_repro=true`.

Evidence:
- AC5 reply-budget rule says “the largest values become unreadable first”; `reply.py:7–12` says only values no command admits can need replacement.
- At `reply.py:97–105`, header fitting reserves only an unreadable marker, then the first item's fields shrink against the remaining budget.
- Independent probe: `vote-C1-1-probe.py::test_vote_c1_producer_path`, using producer-built F12 and only public R1/R5 to create saved data; no SQL tamper.
- Command (from source cwd): `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python -B -m pytest -p conftest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/vote-C1-1-tmp /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/vote-C1-1-probe.py::test_vote_c1_producer_path`
- Relevant literal output; [full managed probe log](/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/runs/review-20261208085250-56551/stdout.log):
```text
producer item 6 manifest_bytes 987 evidence_bytes 796 item_bytes 2951 reason_state available
R14 digits 6 query default status 200 bytes 18113 selected 4 date_retained True manifest list evidence list reason_state available
R1 digits 1039785 status 200
R9 digits 1039785 status 200 bytes 1042404 date_exact True
R5 digits 1039785 status 200
producer item 1039785 manifest_bytes 987 evidence_bytes 796 item_bytes 2951 reason_state available
R14 digits 1039785 query default status 200 bytes 1048307 selected 1 date_retained True manifest dict evidence dict reason_state available
R14 digits 1039785 query ?limit=1 status 200 bytes 1048307 selected 1 date_retained True manifest dict evidence dict reason_state available
R14 digits 1039785 query ?limit=23 status 200 bytes 1048307 selected 1 date_retained True manifest dict evidence dict reason_state available
1 passed, 1 warning in 3.04s
```
- The passing probe asserts both dicts exactly equal `{"state":"unreadable","code":"shortlist_unreadable"}` and the full admitted date remains in the reply.
- New evidence beyond decided S12-R2-C1: ordinary selected support fields, rather than oversized header fields, are replaced. Reproduced all three claimed R14 limits; no R13/cursor claim.
- MINOR per REVIEW.md's rare-reachable-input rule: this requires a million-digit timestamp, returns 200 within the byte cap, and loses no stored data. The accepted MAJOR oversized-response failure is not reproduced, so its partial-correction severity rule does not establish MAJOR for this narrower replacement-order defect.

Limitations: no full suite or live provider; the first probe attempt failed on my diagnostic's nonexistent `support_state` key, corrected to the public `reason_state` key before the successful run. Source unchanged.


---

## C1 — claude-2 (verbatim from vote-C1-claude-2.md)

Vote: REAL. Severity: MINOR. own_repro=true.
Candidate: C1. Voter: claude-2. Review HEAD: 4b5030db8eef4f5bc0555e93af16bd6d2a6e36a6.
Evidence:
- Independent loopback HTTP reproduction uses documented R1 → R5 → R9/R14 and F12 real producers; no SQL tamper. Thus real, although extremely rare, input.
- `docs/local-review.md:83` says only stored data no command admits can need replacement; AC5 requires largest values first. R14 instead preserves a 1,039,811-character date while replacing ordinary 987/796-byte support fields.
- Root: `src/smi_review/decisions/reply.py:97` reserves only marker-sized item room; line 105 then shrinks the first item's ordinary fields.
- New evidence beyond the decided date display issue: the date remains exact and the supported item's manifest/evidence become unreadable. Tested instances: R14 first page, default, limit 1 and limit 23.
- MINOR under REVIEW.md's rare-reachable-input rule. S12-r2-accepted C2 explicitly excluded long dates from the MAJOR correction (date-bound instruction and combined-test dates superseded); this is not an uncorrected ordinary-profile MAJOR instance.
Command:
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l2-venv/bin/python -B -m pytest -p conftest -p no:cacheprovider -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/vote-C1-2-tmp /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/vote-C1-2-probe.py::test_independent_c1
```
Literal output (run review-20261208085340-57812):
```text
admission 6 R1=200 R5=200 R9= 200 r9_bytes= 2625 date_exact=True
owner 6 reason_state= available manifest_bytes= 987 evidence_bytes= 796 item_bytes= 2951
R14 6 default http= 200 bytes= 18113 selected= 4 date_exact= True manifest_marker= False evidence_marker= False
R14 6 ?limit=1 http= 200 bytes= 10207 selected= 1 date_exact= True manifest_marker= False evidence_marker= False
R14 6 ?limit=23 http= 200 bytes= 18113 selected= 4 date_exact= True manifest_marker= False evidence_marker= False
admission 1039785 R1=200 R5=200 R9= 200 r9_bytes= 1042404 date_exact=True
owner 1039785 reason_state= available manifest_bytes= 987 evidence_bytes= 796 item_bytes= 2951
R14 1039785 default http= 200 bytes= 1048307 selected= 1 date_exact= True manifest_marker= True evidence_marker= True
R14 1039785 ?limit=1 http= 200 bytes= 1048307 selected= 1 date_exact= True manifest_marker= True evidence_marker= True
R14 1039785 ?limit=23 http= 200 bytes= 1048307 selected= 1 date_exact= True manifest_marker= True evidence_marker= True
1 passed, 1 warning in 2.83s
```
Initial probe failed on my nonexistent `support_state` observation key, then corrected to `reason_state`; no product failure was inferred from that run. No unresolved reproduction limitation.


---

## C2 — claude-1 (verbatim from vote-C2-claude-1.md)

REAL — MINOR — own_repro=true

Evidence:
- Reviewed pinned HEAD `4b5030db8eef4f5bc0555e93af16bd6d2a6e36a6`; C2 only. No database commands, source writes, providers or full-suite run.
- Binding AC5/S12-R3-B1 permits unreadable replacement objects throughout S12 replies; AC13 requires the interpretation and shortlist screens and their usable actions. These screens cannot consume two newly permitted list replacements.
- `decision-briefs.mjs:362` iterates `data.interpretations` before `renderActions`; `decision-results.mjs:373` iterates `item.support_ids`. Neither guards an unreadable object.
- Independently called the actual `bounded` producer with a 1,200,000-character reason and a separate oversized support list. Both become the claimed markers. The R9 client probe uses real `createApi` parsing and `mountDecisions`, with the staged route response as its base. The R14 probe uses the produced page in the renderer callback.
- Control arrays render without errors; the R9 marker is accepted as a successful read but prevents all three action sections and displays no unreadable notice. The R14 marker throws too.
- Synthetic only: no documented command/provider produces these oversized values. MINOR follows REVIEW.md's synthetic-input ceiling; this is not a remaining ordinary-input MAJOR admission defect.
- Baseline checks with `git show 5460afeec3b5c26901d48767cdc8d208e706d04f:<client path>` report both client files absent; PRE-EXISTING=no. This is distinct from the decided missing catalog text for `candidate_identity_unreadable`.
- Commands (run from the source root; OUT is this report's directory): `PYTHONPATH=src:tests "$OUT/l2-venv/bin/python" -B "$OUT/vote-C2-1-budget.py"`; `node "$OUT/vote-C2-1-client.mjs"`.

Literal output:
```text
R9 budget marker: {"code": "campaign_brief_unreadable", "state": "unreadable"}
R14 budget support_ids: {"code": "shortlist_unreadable", "state": "unreadable"}
{"case":"R9 control","apiKind":"read","errors":[],"actionNodes":3,"unreadableNodes":0}
{"case":"R9 marker","apiKind":"read","errors":["TypeError: object is not iterable (cannot read property Symbol(Symbol.iterator))"],"actionNodes":0,"unreadableNodes":0}
{"case":"R14 control","error":null}
{"case":"R14 marker","error":"TypeError: object is not iterable (cannot read property Symbol(Symbol.iterator))"}
```

---

## C2 — claude-2 (verbatim from vote-C2-claude-2.md)

Vote: REAL
Severity: MINOR
own_repro: true
Head: 4b5030db8eef4f5bc0555e93af16bd6d2a6e36a6 (detached; pinned head verified).
Requirement: AC5/S12-R3-B1 permits unreadable objects for oversized stored values; AC13 requires the interpretation and shortlist screens and their usable actions. The marker must not crash rendering.
Locations: decision-briefs.mjs:362 iterates R9 interpretations; decision-results.mjs:373 iterates R14 support_ids. Producer: reply.py:85,95,105.
Independent non-DB probes call current bounded(), then actual exported client screens; controls replace only marker values with arrays. R9's generated marker also matches the authorized persisted HTTP response verify-r9-reply.json.
Command: PYTHONPATH=src:tests /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/l2-venv/bin/python -B /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/vote-C2-2-producer.py
Literal output:
{"case": "R9 budget", "bytes": 2345, "interpretations": {"state": "unreadable", "code": "campaign_brief_unreadable"}, "matches_saved_route_marker": true}
{"case": "R14 budget", "bytes": 210, "support_ids": {"state": "unreadable", "code": "shortlist_unreadable"}}
Command: node /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/vote-C2-2-client.mjs
Literal output:
{"case":"R9 array control","errors":[],"actionNodes":3,"unreadableNodes":0}
{"case":"R9 marker","errors":["TypeError: object is not iterable (cannot read property Symbol(Symbol.iterator))"],"actionNodes":0,"unreadableNodes":0}
{"case":"R14 array control","error":null}
{"case":"R14 marker","error":"TypeError: object is not iterable (cannot read property Symbol(Symbol.iterator))"}
Input classification: synthetic stored tampering; neither oversized outcome reason nor repeated oversized support list is an admitted ordinary command. REVIEW.md caps synthetic-only findings at MINOR.
Scope: both claimed unguarded loops verified; R15 count observation excluded. No independent SQL/HTTP rerun, database command, full suite or provider call was made. The client and budget reproduction are independent; the persisted real-route response is corroborating supplied evidence.
Decided/baseline: distinct from missing candidate_identity_unreadable text; all three relevant files are additions after the ticket base, confirmed by the full-range diff.

---

## C3 — claude-1 (verbatim from vote-C3-claude-1.md)

Vote: **REAL**. Severity: **MINOR**. `own_repro=true`. PRE-EXISTING: yes.

Evidence:
- Head independently checked: `4b5030db8eef4f5bc0555e93af16bd6d2a6e36a6`; branch output empty (detached).
- Contract E41 requires each 400/403/409 command refusal to leave table contents byte-identical. AC1 permits only a named succeeded interpretation of the current brief; AC3 maps `criteria_interpretation_not_executable` to HTTP 400.
- Own real-input probe uses loopback HTTP R1/R3/R5/R8, normal F12 producers and the documented simulated offline worker. No tampering, owner stub or live provider.
- `src/smi_review/decisions/commands.py:380` calls regenerate after checking heads; `src/smi_tasks/campaigns/__init__.py:228` commits the claim before recommendation checks the interpretation (`:232`). Both method branches share that sequence; independently executed deterministic branch.
- `git show 5460afeec3b5c26901d48767cdc8d208e706d04f:src/smi_tasks/campaigns/__init__.py` independently confirms the same commit-before-recommend sequence at baseline. The decided inputs contain no exemption for this HTTP 400 refusal.
- MINOR: rare explicit selection of a blocked interpretation; observed harm is a dangling action and claimed retry ID, with no saved shortlist changed or duplicate successor. The normal offer list contains only succeeded interpretations.
- Executed command:
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/vote-C3-1-tmp /Users/makinarocks/smi-h2/outputs/review/f39b92968d6346349f98adca099bce37/dispatches/S12-r4-review/vote-C3-1-probe.py::test_blocked_interpretation_refusal_has_no_durable_effect
```
- Literal output (managed run `review-20261208085544-60971`; full stdout in generation `runs/review-20261208085544-60971/stdout.log`):
```text
R3 status: blocked
R8 refusal: 400 invalid_request criteria_interpretation_not_executable
Changed tables: ['campaign_regeneration_requests']
Offer actions: 1 outcome: None
Corrected body same request: 409 campaign_regeneration_request_conflict
E           AssertionError: E41: HTTP 400 refusal changed table contents
1 failed, 1 warning in 3.32s
```


---

## C3 — claude-2 (verbatim from vote-C3-claude-2.md)

### Vote C3 — voter claude-2

Vote: **REAL**. Severity: **MINOR**. own_repro: true. PRE-EXISTING owner order agreed (the owner `regenerate` inserts `campaign_regeneration_requests` before `recommend_with_disposition` resolves the interpretation, `src/smi_tasks/campaigns/__init__.py:228-231`). S12 adds the R8 route, and that route does not check this refusal before the owner writes (`src/smi_review/decisions/commands.py:360-388` pre-checks only the request identity and stale heads).

Requirement: contract E41 (AC2) says "Each 400/403/409 command refusal ... Table contents byte-identical before and after". AC3 maps `criteria_interpretation_not_executable` to 400 `invalid_request`. AC1 says R8 uses only "the named succeeded interpretation of the same current brief". The parenthetical in E41 gives examples. "Each" covers this 400 too. The decided list does not cover it.

Evidence. My own probe at review head 4b5030d, with real input only: public R1, R5, `completed_offer` (documented offline coverage task) and R3 with no model route. It uses no SQL tamper.
```
PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- python -B -m pytest -q -s -p no:cacheprovider \
  --basetemp=$OUT/vote-C3-3-tmp $OUT/vote-C3-3-probe.py      (run review-20261208090042-72879)
R3: 200 blocked model_route_unavailable
R5 control: 400 criteria_interpretation_not_executable changed: []
R8: 400 invalid_request criteria_interpretation_not_executable
R8 changed tables: ['campaign_regeneration_requests']
rows: [{'request_id': '858b627e-...', 'outcome': None}]
R15 action_count: 1 allowed: ['accept_regeneration'] actions: [('858b627e-...', None)]
R8 retry same id, null interpretation: 409 campaign_regeneration_request_conflict
E  AssertionError: E41: 400 refusal changed tables
1 failed, 1 warning in 2.82s
```
Results:
- R5 gets the same refusal with the same interpretation and writes nothing. R8 gets it and leaves a row with no outcome.
- R15 then counts and lists this refused action.
- The request ID stays claimed: the same ID with a corrected body gets a 409 request conflict.

Why MINOR and not MAJOR:
- The input is real: any HTTP caller can send it. But the shipped screen cannot easily reach it, because R15 lists only succeeded interpretations of the current brief.
- The effect is small: no successor, no data loss and no change to the shortlist. `accept_regeneration` stays offered, and a new request ID works.
- The result is one extra action-history row with outcome null. This is wrong behaviour on a rare input that a person can reach.


---

## C4 — claude-1 (verbatim from vote-C4-claude-1.md)

### Vote C4 — claude-1

Vote: REAL. Severity: MINOR (synthetic input only). own_repro: true.

Evidence:
- Requirement: S12-contract AC5 stored-values rule (line 116): a stored value is unreadable when the loader cannot decode it, nests deeper than 32, "or when a key has the wrong type"; the read "then returns 200". E79: "Each read 200, never 503". Catalog hostile-input item 3 lists out-of-range numbers; item 7 expects that nothing raises at the loader or projection.
- Mechanism: `_decode` (src/smi_campaigns/reads.py:59) uses `json.loads`, which turns a finite JSONB decimal of 400 nines + `.1` into float `inf` without error. `_readable_brief` checks neither `context` values nor the profile `importance`, so the value passes. Then `contracts.encoded(..., allow_nan=False)` (src/smi_review/api/contracts.py:236), which the reply budget calls in src/smi_review/decisions/reply.py:75, raises. The result is 503.
- Probe: OUT/vote-C4-1-probe.py. Each case uses a new R1 campaign, then a `jsonb_set` SQL tamper of one leaf, then R9 and R10.
  Command:
  PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python -B -m pytest -p conftest -p no:cacheprovider -s -q --basetemp=$OUT/vote-C4-1-tmp $OUT/vote-C4-1-probe.py
  Output (run review-20261208090031-72433):
  PROBE document {context,budget} 999999...9.1 len 402 -> 503 unavailable unreadable [] before [{'v': None}]
  PROBE document {context,budget} -99999...9.1 len 403 -> 503 unavailable unreadable [] before [{'v': None}]
  PROBE executable_profile {criteria,0,importance} 999999...9.1 len 402 -> 503 unavailable unreadable [] before [{'v': 'requirement'}]
  PROBE executable_profile {criteria,0,importance} -99999...9.1 len 403 -> 503 unavailable unreadable [] before [{'v': 'requirement'}]
  PROBE document {context,budget} 100000...000 len 401 -> 200 None unreadable [] before [{'v': None}]   (control)
  PROBE document {context,budget} 12.5...2.5 len 4 -> 200 None unreadable [] before [{'v': None}]       (control)
  PROBE document {objective} 999999...9.1 len 402 -> 200 None unreadable ['document']                   (control)
  R10 was 200 in every case. 1 passed.
- Real or synthetic: synthetic. `Brief.validate` (src/smi_campaigns/contracts.py) accepts only text or None for `context` values, and `importance` comes from `structured_profile`. No documented writer can store a numeric budget or importance, so only an SQL tamper produces this input. REVIEW.md therefore caps the severity at MINOR.
- Decided-list check: S12-R2-C5 says that wrong-type criterion leaves stay readable. Here the whole R9 read fails with 503 instead, so the outcome is different. The `context.budget` leaf is also outside the criteria. S12-R2-C4 covers native owner loaders on R13, R14 and R15, not R9's text decoder.
- I did not check the PRE-EXISTING tag at the baseline myself. My vote covers only whether the defect is real and its severity.


---

## C4 — claude-2 (verbatim from vote-C4-claude-2.md)

### Vote C4 — voter claude-2

Vote: REAL. Severity: MINOR (synthetic input: SQL tamper only; no documented writer stores a number at these leaves). PRE-EXISTING in class (baseline 5460afe has the same `_decode`, and the overview route GET /campaigns/{id} existed there); the new R9 route exposes it.

Evidence:
- Requirement: S12-contract AC5 "Stored values (all S12 reads)": a stored value is unreadable when the loader cannot decode it; "The read then returns 200 and puts {state: unreadable, code} in place of the whole stored value". E79 (R9 on tampered `document`/`executable_profile`): "Each read 200, never 503". Catalog hostile-input item 7: on a stored-JSON tamper "nothing raises at the driver decode, the loader or the projection".
- Code: src/smi_campaigns/reads.py:54-62 `_decode` uses `json.loads`, which turns a 400-digit decimal into float inf without error; `_readable_brief` (reads.py:69) checks neither `context` nor `importance`; the serializer `encoded`/`json_response` (src/smi_review/api/contracts.py:217,236, `allow_nan=False`) then raises, and the read becomes 503 `unavailable`.
- My own probe (F12 brief through R1, one `jsonb_set` tamper per case, then R9 GET /briefs/{id} and the overview GET /campaigns/{id}):
  `dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python -B -m pytest -p conftest -p no:cacheprovider -s -q --basetemp=OUT/vote-C4-2-tmp OUT/vote-C4-2-probe.py` (run review-20261208090054-73548). Output:
```
PROBE document {context,budget} 999999.. before='None' R9=503 err=unavailable value=readable overview=503
PROBE document {context,budget} -99999.. before='None' R9=503 err=unavailable value=readable overview=503
PROBE document {context,budget} 1.5.. before='None' R9=200 err=None value=readable overview=200
PROBE document {objective} 999999.. before='Orbelle skincare' R9=200 err=None value={'state': 'unreadable', 'code': 'campaign_brief_unreadable'} overview=200
PROBE document {extra} 999999.. before='None' R9=200 err=None value=readable overview=503
PROBE executable_profile {criteria,0,importance} 999999.. before='requirement' R9=503 err=unavailable value=readable overview=503
PROBE executable_profile {criteria,0,importance} -99999.. before='requirement' R9=503 err=unavailable value=readable overview=503
PROBE executable_profile {criteria,0,importance} 1.5.. before='requirement' R9=200 err=None value=readable overview=200
8 passed, 1 warning in 5.82s
```
  (999999.. = '9'*400+'.1'; "value=readable" on the 503 lines only means no data was shown.) The finite control 1.5 at the same leaves gives 200, so the 503 is caused by the overflow, not by the wrong type alone.
- Additional instance beyond the candidate: an overflowing decimal under an unknown document key `{extra}` keeps R9 at 200 (R9 drops the key) but the overview GET /campaigns/{id} answers 503.
- Distinct from decided items: S12-R2-C4 covers native owner loaders in R13/R14/R15; S12-R2-C5 covers wrong-type criterion leaves that stay readable (a display issue). Here the text decoder of R9 and the overview fails the whole read with 503. E23/E24 test `1e400`, but PostgreSQL writes that as a 401-digit integer, so no contract test reaches the float overflow path.
- Why MINOR: the input is synthetic. R1/R2 accept no numeric budget or importance, and only a hand-edited row can hold these values (REVIEW.md: synthetic input is at most MINOR).


---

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

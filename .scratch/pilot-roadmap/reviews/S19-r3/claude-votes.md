# S19 review round 3 — blind Claude votes

Head e1935e9437bc362dbfbf5a1ac4462387772e6b54. Two fresh voters per candidate, no cross-visibility. Full vote texts: `votes/C<n>-claude-<k>.md` in this directory. Candidate text: `candidates.md`.

## Tally

| Candidate | Claim | claude-1 | claude-2 |
|---|---|---|---|
| C1 | `RecursionError` from a ~10000-deep stored value in the window read (PRE-EXISTING) | REAL, MINOR | REAL, MINOR |
| C2 | no test control for `-` + 4300-digit integer | NOT REAL (MINOR if counted) | REAL, MINOR |
| C3 | docs:237 "complete empty detection window" unscoped | NOT REAL | NOT REAL |
| C4 | docs:288 `no_signal` unscoped | NOT REAL | NOT REAL |
| C5 | docs:269 no-call "incomplete" unscoped | NOT REAL | NOT REAL |
| C6 | docs:195/200/342 | NOT REAL | NOT REAL |

## Votes

### C1
- claude-1: REAL, MINOR, own repro. At e1935e9 via the managed wrapper with `hunt-L2-probe.py -k test_deep`: `DEPTH 10000 READ RAISES RecursionError`; depths 20000/40000/60000 rejected by PostgreSQL (`StatementTooComplex`); 4 passed. Cause: `_window_json_loads` guards only the oversized-integer `ValueError`. Requirement: S19-R1-C1 ("never raise for any stored `elapsed_seconds`"), R16/R22, constraint 4, catalog "deep nesting". PRE-EXISTING; tamper-only, narrow band (about 5000 to under 20000 deep). Caveat: accepting it extends the round-1/2 instructions from integers and timestamps to any decode failure of the stored window JSON.
- claude-2: REAL, MINOR, own repro. Same probe and same output (`DEPTH 10000 READ RAISES RecursionError`; 20000+ rejected by PostgreSQL). Reachable by direct DB write only, same tamper route as the other S19 receipt tests; not on the decided or constraint-30 lists (it is the window reader). MINOR: tamper-only, narrow band, explicit exception rather than wrong data.

### C2
- claude-1: NOT REAL (MINOR if a test gap is counted), own repro. Mutant `store._int_or_digits = lambda s: s if len(s) > 4300 else int(s)`: all 10 tests in the file pass; a probe on `('-'||repeat('9',4300))` fails under the mutant (`assert <class 'str'> is int`), passes without it. Reason for NOT REAL: REVIEW.md defines a finding as a difference between spec and what the head code does; the head code gives `int` here. The R2-C1 instruction required two controls (`repeat('9',4300)` and `20`), both present, plus 0, -1, 21. A missing extra control is test weakness, not a wrong assertion.
- claude-2: REAL, MINOR, own repro. Same mutant: `10 passed`; the signed probe gives `TYPE int` without and `TYPE str` with the mutant. The R2-C1 instruction says "Every integer of 4300 digits or fewer gives exactly the same read result as before, including the raw `acquisition` value"; `-` + 4300 nines is in that class; the sign-counting loader passes every test. Precedent: S19-R1-C4 (test-proof gap) was accepted as MINOR. Fix: one new control in the new test file.
- Split vote: the behaviour claim (mutant survives) is reproduced by both. The disagreement is whether a missing control that lets a wrong loader pass counts as a finding under REVIEW.md class (d), "tests that could pass on wrong code" (scope item (d) of this round names that class).

### C3
- claude-1: NOT REAL, own repro (pure probe, psycopg stubbed). Behaviour claim accurate: live-page empty unsaturated window gives `no_change`, v1 gives `not_assessable`/`collection_incomplete`. Doc claim not: line 237 states a necessary condition ("only with complete support ... creates no increase alert"); for the live-page empty window all three conditions hold and no alert is created, so the sentence stays true. "Complete" is not tied to stored `collection_status`; the live text uses "complete sample" and `complete_sample`.
- claude-2: NOT REAL, own_repro false (read docs, `sample.py`, hunter's probe output). The sentence is true for both versions; the live-page exception already appears at lines 231-236 above it. Round-1 C2 fixed two sentences that stated wrong live-page rules; this one is not of that kind. At most an editorial ambiguity; REVIEW.md MINOR is "doc drift that misstates behaviour".

### C4
- claude-1: NOT REAL, reported own_repro true (read-only reading of docs 255-299, code and test lines; no database test run, behaviour uncontested). Line 288 is in the paragraph describing v1 (line 259 names it). The next paragraph (line 290) introduces the live-page version; line 297 states the `no_signal`/saturated exception. Round-1 C2 named line 288 as scoped by surrounding text; no new evidence.
- claude-2: NOT REAL, own_repro false (code and docs reading; wrapper returned `busy` twice). `saturation()` is non-empty only for the live-page version, so the sentence is exactly true for v1. Residual: a short "(for `bounded-quality-controversy-v1`)" would remove doubt; polish, not a contradiction.

### C5
- claude-1: NOT REAL, own repro (pure probe: live window `partial` + `complete_sample` gives `eligible(v1) = ['collection_incomplete']`, `eligible(live-page) = []`). The code differs as the candidate says, but line 269 is in the v1 description; the live-page paragraph says it "replaces only the complete-collection check" and defines its own incomplete class. Three of the four conditions are shared. Round-1 C2 named line 269 as scoped.
- claude-2: NOT REAL, own_repro false (pure probe failed: `psycopg` missing and `uv` cannot create `.venv` in the read-only tree; vote by code and docs reading). The sentence never states the v1 predicate; "incomplete" is still a no-call under live-page for class `incomplete`.

### C6
- claude-1: NOT REAL, reported own_repro true (probe could not run in the read-only tree; reproduction by sed/grep of doc and code literals). Line 195 is in the v1 `detect` list and matches `_UNCERTAINTY[V1]` (live value at line 224); line 200 is the weakest (stale adjective, no behavioural rule); line 342 is true for both versions (suffix documented at 297).
- claude-2: NOT REAL for all three, own repro (read-only checks incl. `git diff b1f744d HEAD -- docs/monitoring.md`: lines 195 and 200 unchanged from baseline). Lines 195/200 are inside the v1 description, scoped by position; line 342 is fixed text with an optional documented suffix.

## Votes as jsonl

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":false}
{"candidate":"C4","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":false}
{"candidate":"C5","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":false}
{"candidate":"C6","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"NOT REAL","severity":"MINOR","own_repro":true}
```

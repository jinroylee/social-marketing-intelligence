# S22 review round 1: Validator vote (blind third vote)

Activation (step 0):

- `pwd`: `/Users/makinarocks/smi-h2/sources/validator/b59bfa0aee8a48bea672bfb33623646b/tree`
- `git rev-parse HEAD`: `907e7ee26c8494af8e1d93db55cd24b3daab50e9` (equal to the pinned SHA)
- `git branch --show-current`: empty (detached)

The S22 product files at this head equal `a5e01948`, except `docs/local-review.md` (one line), `src/smi_knowledge/queries/store.py` and `src/smi_knowledge/store.py`, which hold the S30 lock fix.

| Candidate | Vote | Severity | Own reproduction |
|---|---|---|---|
| C1 | REAL | MINOR (synthetic input) | yes |
| C2 | REAL | MINOR (synthetic input) | yes |
| C3 | PRODUCT DECISION | MINOR if reading A is selected (synthetic input) | yes |
| C4 | REAL | MINOR (document drift) | yes |

C1 and C2 give the same symptom (503 for a damaged stored value), but they do not have one root cause. C1 is a driver error that the owner does not handle. C2 is a hash of a value with a wrong type. Each has its own instruction. C3 and C4 are independent.

All probes are in `probe/`. The probes use the real owners and the real routes. Only the damaged value is a test write.

## C1: REAL, MINOR, own reproduction

**Evidence** (`probe/test_v_s22.py`, `probe/test_v_s22b.py`). I wrote `infinity` and `9999-12-31T23:59:59-05:00` (the E131 value) in each column. Both values gave the same result.

| Stored time | IR2 | IC2 of a capture that was promoted before |
|---|---|---|
| `source_observations.captured_at`, `source_as_of`, `ingested_at` | 503, reason null, `same-read` | 503, reason null, `unknown-external-response` |
| `derivations.created_at` | 503 | 503 |
| `knowledge_publications.published_at` | 503 | 503 |
| `knowledge_query_results.queried_at` | 503 | not read (200) |
| `metric_observations.measured_at` (**not in the candidate**) | 503 | 503 |
| `ingestion_runs.created_at` | 200 | 200 |
| `source_observation_dependencies.retain_until` | no row in this case | 200 |

The control and the read after the repair gave 200. No IC2 refusal changed an owner table.

Cause: `AlertInvestigations._knowledge` (`src/smi_monitoring/context/store.py:205`) and `MonitoringPromotion._published` (`src/smi_monitoring/promotion/store.py:114`) handle `ValueError`, `TypeError` and similar errors. The driver raises `psycopg.DataError`, which is none of these. IR2 then takes the branch at `src/smi_review/investigation_reads.py:371`.

**Severity.** AC8 fails ("A damaged stored value never gives 500 or 503"), as do AC4 ("When the knowledge owner cannot decode a value that it needs ... `knowledge` is the unreadable marker") and AC6 ("A damaged stored value of the publication of a selected capture that was promoted before gives the same answer"), but no file in the tree and no documented path writes such a time, so the input is synthetic and the maximum is MINOR.

"Pre-existing" is correct only for the knowledge readers. The two handlers and the routes are new in S22, so the finding is in the S22 range.

**Correction instruction**

Behaviour to reach:

1. IR2 gives HTTP 200 when a stored time of the pinned KB result or its members cannot be decoded. `knowledge` is the unreadable marker, `explanation_state` is `unreadable`, `explanation` is null, and the stored flag does not change (AC4, as E26 and E27).
2. If another dependency lost support in the same read, the state is `withheld` and the flag is stored (AC4, S22-G8, S22-GF3).
3. IC2 of a capture that was promoted before gives 409 `monitoring_state_unreadable`, retry kind `operator-reconciliation`, and writes no row (AC6, E133).
4. A true database failure stays 503 (AC8: "A database failure of a read gives 503 with reason null").

Layers: `AlertInvestigations._knowledge`, `AlertInvestigations._lost_member` and `MonitoringPromotion._published`. The installed `read` and `investigate` use the same functions.

Non-binding: handle `psycopg.DataError` in these three functions, inside the savepoints that they already have. Do not handle `psycopg.Error`, because that would hide a lost connection (point 4). I tried this patch in the probe only: each failing IR2 case gave 200 `unreadable`, each failing IC2 case gave 409 with no row, and a damaged time beside a revoked member gave `withheld` with the flag stored.

Failing tests to commit first:

- `tests/test_s22_reads.py::test_s22_r1_c1_a_stored_time_that_cannot_be_read_is_unreadable`. Input: `volume_case`, `kb_post`, `kb_account`, one KB account with a metric, one saved investigation; then one run for each of the seven columns with `infinity` and `9999-12-31T23:59:59-05:00`. Expected: point 1, then `shown` after the repair.
- The same file, one case: `captured_at` damaged for one member and `revoked` true for another. Expected: point 2.
- `tests/test_s22_commands.py::test_s22_r1_c1_a_promoted_capture_with_an_unreadable_time`. Input: `promotion_case`, one promoted capture; then one run for each column of the table that gives 503 in IC2. Expected: point 3, with `M2.refusal`.

Scope limits: do not change `KnowledgeQueries.read`, `statuses` or `_lock_support` (S22-GF4, S30-D3), the reader of another screen, the schema or the installed codes.

**Related behaviour for the coordinator (not in the candidate): IC1.** A new IC1 request searches the KB. It gives 503 `unknown-external-response` when a KB row in the search has one of these damaged times (all columns except `queried_at`). It gives the same for a damaged stored KB policy (`true`, or an integer of 5,000 digits). AC8 excludes a 503, but no contract row says what IC1 must do: AC2 and S22-G6 speak only of the alert windows. Two readings: (a) refuse with 409 `monitoring_state_unreadable` and no row; (b) ignore the damaged KB member and save. I recommend (a), because it adds no selection rule and agrees with S22-G6. This needs a decision before an Implementor changes it. It is not part of the C1 instruction.

## C2: REAL, MINOR, own reproduction

**Evidence** (`probe/test_v_s22.py::test_c2`, volume and controversy, same results):

| `source_policy_id` in the topic revision | IR1 | IR2 | IC1 and IC2 | IR3 and MR5 |
|---|---|---|---|---|
| `null`, `0`, `""`, `true`, `"unknown"` | 200 | 200 `unreadable` | 409 `monitoring_state_unreadable` | 200 |
| `{}`, `[]`, `{"a":1}`, `["x"]` | **503** | **503** | **503** `unknown-external-response` | 200 |

No table changed and the stored flag stayed false. Cause: `window_damaged` (`src/smi_monitoring/recent/documents.py:124-125`) puts the stored value in a set before a type check. An object or a list raises `TypeError: unhashable type`. Its two callers are `context/store.py:101` and `promotion/store.py:79`. The sibling reader of S21 already has the check (`src/smi_monitoring/history/store.py:277-278`), and `RecentSnapshot.policy` accepts only text. I found no other instance.

**Severity.** AC8 fails ("A damaged stored value never gives 500 or 503"), as do AC1 ("An alert with a damaged window gives HTTP 200"), AC2 and AC6, but the topic owner accepts only text for this setting (`src/smi_monitoring/recent/store.py:42`), so the input is synthetic and the maximum is MINOR.

**Correction instruction**

Behaviour to reach: a `source_policy_id` that is not text makes the window damaged, and `window_damaged` never raises for a stored value. IR1 gives 200, IR2 gives 200 `unreadable` with no change of the flag, and IC1 and IC2 give 409 `monitoring_state_unreadable` with no row (AC1, AC2, AC4, AC6, S22-D2).

Layer: `window_damaged` only. Its two callers then need no change.

Non-binding: return true before the set is made when the configuration is an object and its `source_policy_id` is not text.

Failing tests to commit first:

- `tests/test_s22_owners.py::test_s22_r1_c2_a_policy_reference_of_a_wrong_type_makes_the_window_damaged`. Input: the readable window of that file with `source_policy_id` `{}`, `[]`, `{"a":1}` and `["x"]`. Expected: `window_damaged` gives true and does not raise.
- `tests/test_s22_commands.py::test_s22_r1_c2_a_policy_reference_of_a_wrong_type`, for `volume` and `controversy` with `case`. Input: the same four values in `monitoring_topic_revisions.document`. Expected: the behaviour above.

Scope limits: do not change `window_readable` or `body_readable` (contract, Interfaces touched), `RecentSnapshot` or the history owner. One damage rule stays; do not add a check in the two callers.

## C3: PRODUCT DECISION (MINOR if reading A is selected), own reproduction

**Evidence** (`probe/test_v_s22.py`, `probe/test_v_s22c.py`):

| Case | State | Stored flag |
|---|---|---|
| One capture withdrawn, another capture of the same window has `body` `5` (volume and controversy) | `unreadable` | false |
| The same, after the `body` is repaired | `withheld` | true |
| Baseline capture withdrawn, detection capture damaged | `unreadable` | false |
| `can_display` or `can_process` false, one `captured_at` damaged | `unreadable` | false |
| The same, after the permission returns and the time is repaired | **`shown`** | **false** |
| `can_display` or `can_process` false, no damage; then the permission returns | `withheld` | true |

The explanation is null while the damage exists, so no denied value shows. For a withdrawal, the result is only late: a read after the repair stores the flag. For a permission change, the difference is permanent. MR5 shows `source_withdrawn` for the withdrawn capture in the same state, so the loss is readable.

**The two readings**

- **Reading A, `withheld`.** AC4: "IR2 finds lost support of one or more original dependencies; the state is `withheld`". The definition of lost support includes "a readable permission, retention, withdrawal ... state". A capture with `source_withdrawn`, or a readable policy that denies, is such a state. `docs/monitoring.md:376` names "an alert window" as one original dependency.
- **Reading B, `unreadable` (installed).** AC4: "When an alert window is damaged, `current_support` other than `available` and `usable` false of that alert are not lost support of the alert", and only "Lost support of another dependency still gives `withheld`". The definition makes "the retained alert with its windows" one dependency. S22-G8 also speaks of "one dependency" and "another". `_alert_lost` (`src/smi_monitoring/context/store.py:107`) does exactly this.

AC4 removes the two aggregate values as evidence. It does not say what a readable withdrawal or denial of the same alert means. E106, E135 and E139 do not have this case, and S22-GF3 and S22-GF4 decide it only for KB members. Thus I do not vote REAL: the code follows the literal text of AC4.

**Recommendation:** reading A. The recorded reason of S22-G8 applies here too ("A permanent denial must not depend on a second fault"), and S21 has the same order for a window ("Lost support comes before a document that cannot be read", `src/smi_monitoring/history/store.py`, `_sample`).

**Severity.** With reading A, AC4 bullet 2 fails ("the owner stores the withheld flag, also when another dependency is damaged"), but the case needs a damaged stored value that no file and no documented path writes, so the maximum is MINOR.

**Correction instruction (only if reading A is selected)**

Behaviour to reach:

1. IR2 and the installed `read` give `withheld` and store the flag when an alert window is damaged and a readable state of an alert window denies support. A readable state is: a readable source policy that denies process, display or retain; or a capture whose body was removed with a stored reason.
2. Damage alone stays `unreadable` with no flag (E135). A policy that cannot be read is damage, not a denial. `current_support` and `usable` of a damaged alert stay unused as evidence (AC4).
3. IC1 keeps its order: damage gives 409 `monitoring_state_unreadable` before the support check (AC2).

Layer: the loss decision of `AlertInvestigations` (`_alert_lost`, used by `record` and `save`). The coordinator must first add the decision to the constraints and one sentence to AC4. The Implementor then changes the same rule in `src/smi_monitoring/context/AGENTS.md`, `docs/monitoring.md` and `docs/local-review.md`.

Failing test to commit first: `tests/test_s22_lost_support.py::test_s22_r1_c3_readable_lost_support_beside_a_damaged_capture`. Cases: `volume` and `controversy` with one capture withdrawn through `RecentMonitoring.withdraw` and another with `body` `5`; and `can_display` false with one `captured_at` `9999-12-31T23:59:59-05:00`. Expected: `withheld`, explanation null, flag true; after the permission returns and the value is repaired: `withheld`. Control: damage alone gives `unreadable` and flag false.

Scope limits: do not change the alert owners, `window_damaged` or `explanation_state`.

If reading B is selected: no product change. Add one sentence to AC4 and to `docs/local-review.md` that a readable loss of the same alert is found only after the damage is repaired.

## C4: REAL, MINOR, own reproduction

**Evidence** (`probe/c4.mjs`, `probe/c4b.mjs`, real fixture `tests/fixtures/s22/m2.json` through `mountedM2`). I read `screen.investigation.state` after each view loaded:

| View | Source values in `state.answers` | In the reducer state |
|---|---|---|
| Investigation | topic wording `cushion`, KB scope text, `https://example.test/account/cushion-context` | none |
| Alert | topic wording `cushion` | none |
| Window, promotion | none; also times, counts, flags and actor names | none |

After a withheld IR2 the entry has no `data`. Thus the product obeys AC10, and only the text is wrong. The reducer obeys AC11 R12.

- `docs/local-review.md:829` says "The screen state holds IDs, codes, flags and numbers only". This is false for the investigation and alert views: the applied answers stay in `entry.data` (`src/smi_review/static/client/investigation.mjs:242`, given by `state` at `:741`).
- `docs/local-review.md:927` says "The screen state holds IDs and codes only, never a source value." This is false for the same screen object. For the window view alone, the state also has times, counts and actor names, and the shared MR5 entry of `monitoring.mjs` (`resources`) keeps the capture text while the view is open.

S22 added both sentences. I found no third instance in `docs/`. `src/smi_review/static/client/AGENTS.md:41` and the header of `investigation.mjs` state the fact correctly.

**Severity.** AC10 says that the property `state` "holds each value that the screen keeps between two events: the reducer state, the applied answers and the label functions", so the two sentences misstate behaviour that a user reaches with each normal read; REVIEW.md gives MINOR for document drift, and the input is real.

**Correction instruction**

Behaviour to reach: the two sentences agree with AC10 and AC11 R12. They must say these facts: the command and selection state holds IDs, codes, flags and numbers only; the screen also keeps the applied answers of the open view in memory; a withheld read removes all values of its answer; the end of a lease removes the values that the section already names; the screen uses no browser storage.

Failing test to commit first: `tests/test_s22_docs.py::test_s22_r1_c4_the_documents_state_what_the_screen_keeps`. Input: `docs/local-review.md`. Expected: neither old sentence is present, and the M2 section names the applied answers and the command and selection state separately.

Scope limits: `docs/local-review.md` and that test only. Do not change the client, R12 or the correct sentences in `AGENTS.md`. Keep the phrase about browser storage.

## Checks

- Database runs, all through the managed wrapper, one at a time: C1 2 passed; C2 and C3 7 passed; C3 second probe 5 passed; C1 wide probe 2 passed; IC1 and IC2 trial 3 passed. "Passed" means that the probe completed; the results are the printed values above.
- Two runs of `test_v_s22b.py` had 2 failures each. Both were errors in my probe setup (a promotion on the fixture clock, then a wrong constructor call). I corrected the probe and ran it again.
- Not run: the full suite (the check record exists) and the existing S22 tests.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```

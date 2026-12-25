# S30 round 1 — VALIDATOR vote (blind third vote)

## Activation
- `pwd`: `/Users/makinarocks/smi-h2/sources/validator/be00bc0417874af7b34b39260f0d82c9/tree`
- `git rev-parse HEAD`: `5a4926289d25aba42ea1095c5722dd386df0a47f` (equal to the pinned SHA)
- `git branch --show-current`: empty (detached HEAD)
- `git diff --stat 871a9ea4 HEAD -- src tests tools docs pyproject.toml`: only S26 files differ, so the S30 code that I tested is the reviewed code.
- The coordinator note was applied: the expected guard diagnostics are those of `S30-decided.md` (6 existing-test entries and its protected paths).

## Method
- All reproductions are my own. Client probes use the real `learning.mjs`, `learning-form.mjs`, `freshness.mjs` and `api.mjs` with the committed recording. Stored-damage probes use real owners and the real router on PostgreSQL through `dbtest_lock.sh --managed validator` (run `validator-20261225202248-78403`, 1 passed; the probe prints observations and asserts only its setup).
- Database log: `/Users/makinarocks/smi-h2/outputs/validator/be00bc0417874af7b34b39260f0d82c9/runs/validator-20261225202248-78403/stdout.log`.
- The full suite was not run again. I opened no vote, hunt or Implementor file.

## Summary

| Candidate | Vote | Severity | Input |
|---|---|---|---|
| C1 | REAL | MINOR (proposed MAJOR) | real, rare timing plus a second actor |
| C2 | REAL | MAJOR (proposed BLOCKER) | real timing |
| C3 | REAL | MINOR | synthetic (SQL damage) |
| C4 | REAL | MINOR | synthetic (SQL damage) |
| C5 | NOT REAL | none | mutant only |
| C6 | REAL | MINOR | synthetic |
| C7 | REAL | MINOR | synthetic (SQL damage) |
| C8 | REAL | MINOR | real |
| C9 | REAL | MINOR | real |

Root causes: no two candidates share one root cause. C1 and C2 are two defects of the same receipt path in `learning.mjs` (C1: the display gate; C2: a coalesced refresh). C4 and C6 are two layers (server and client) that both let a wrong-type stored value through. Each needs its own correction and test.

---

## C1 — REAL, MINOR

**Evidence.** Sequence: LR1 #1 applied; focus sends #2; a plan receipt sends #3; #2 answers first and holds a brief B2 with a new shortlist S2 that another tab saved.

```text
C1 before Revision 1 · Generated
C1 LR1 sent 3 shown Revision 1 · Generated
C1 after #2 (below floor 3) shown Revision 77 · Generated,Revision 1 · Generated | objective field: BRIEF TWO | shortlist select 88888888-…
C1 edit in the split: notes [ 'shortlistGone' ] select 88888888-…
C1 after #3: notes [ 'briefChanged' ] submit offered true
C1 sent brief B1 shortlist S2(of B2)
C1 receipt read failed: shown Revision 77 · Generated,Revision 1 · Generated
```

The reducer refuses #2 (`learning-form.mjs:397`), but `learning.mjs:559` and `:635` show it, because they test only `shownSeq`. The form then draws B2 while the reducer holds B1. An edit in that window makes a draft that joins brief B1 with a shortlist of B2. LC1 always refuses that pair (`planning_reference_mismatch`).

**Severity.** AC16 R5 fails: "an LR1 read with a read number below the F6 `read` changes no fact except its own end". The input is reachable, but it is rare: it needs an LR1 read in flight across a receipt AND a brief or shortlist change by another tab between #1 and #2. The visible values are newer than those they replace (#2 against #1), so the AC19 sentence "An older response never replaces a newer one" does not fail. The receipt read corrects the display; no row is wrong. This is "wrong result on a rare reachable input".

**CORRECTION INSTRUCTION (if accepted)**
- Behaviour (binding: AC16 R5, E102, E152): the campaign view shows an LR1 answer only when the reducer applied that answer. A refused answer changes no visible value and no form default. Both paths change: `answer` (receipt reads) and `onShow` of the `learning-campaign:<id>` view.
- Non-binding: compare `states.get(campaign).last_read` with the read number of the answer, and remove `shownSeq`. I tried this in a scratch copy: the split disappears, and `learning.test.mjs`, `learning-parity.test.mjs`, `learning-gate.test.mjs` and `learning-display.test.mjs` pass.
- Failing test first, in `tests/client/learning.test.mjs`: `E102, R5: an LR1 read below the receipt floor changes nothing on the screen`.
  - Input: LR1 #1 normal; edit `plan.objective`; focus (#2 deferred); `plan.submit`, receipt (#3 deferred); answer #2 with another `brief.brief_id`, `objective` `BRIEF TWO` and one more shortlist, version 77.
  - Expected: no `Revision 77` link, `plan.objective` is not `BRIEF TWO`. Then answer #3 with the same body: `Revision 77` shows.
  - Second case: a plan receipt (#2) and then a note receipt (#3); #2 answers first; expected: not shown until #3.
  - Third case: #3 fails; expected: the values of #1 stay, and the next focus read shows the new values.
- Scope limits: `learning.mjs` and its test only. No change to `learning-form.mjs`, `freshness.mjs` or the read count of R4.

---

## C2 — REAL, MAJOR

**Evidence.** "RACING" means that a focus read of the first history page is pending when the command is sent and answers after the receipt.

```text
C2 plan control first commands 1 LR1 +1 list +1 after settle +1 saved visible true
C2 plan RACING first commands 1 LR1 +1 list +0 after settle +0 saved visible false
C2 plan RACING duplicate commands 1 LR1 +1 list +0 after settle +0 saved visible false
C2 note RACING first commands 1 LR1 +1 list +0 after settle +0 saved visible false
C2 note RACING duplicate commands 1 LR1 +1 list +0 after settle +0 saved visible false
C2 export RACING first commands 1 LR1 +1 list +0 after settle +0 saved visible false
C2 export RACING duplicate commands 1 LR1 +1 list +0 after settle +0 saved visible false
timer LR3 reads 2 saved visible false draft field "" status [ 'Note recorded.', … ]
timer after the next tick: LR3 reads 3 saved visible true
```

`learning.mjs:587` calls `refresh('explicit')`; `freshness.mjs:77-78` returns the read that is already pending. The same result occurs when the timer started the read. The server is a `ThreadingHTTPServer` (`server.py:21`), so a slow history read can answer after a later command.

**Severity.** AC16 R4 fails on this path: "a `receipt` of `plan` or `note` starts exactly one LR1 read and one read of the first page of its list"; also E124 "exactly one LR1 and one LR2 request by URL after the screen settles" and E195. The input is reachable: return to the tab and save, or a timer tick at the save. MAJOR and not BLOCKER: the criterion holds on its ordinary path, the row is stored, the status says that it is saved, no data is lost, and the next revalidation shows it. This is "wrong result on a reachable input the spec or contract covers".

**CORRECTION INSTRUCTION (if accepted)**
- Behaviour (binding: AC16 R4, E124, E195, S30-G41): each `receipt` (`proposed`, `recorded`, `exported` and `duplicate`) causes exactly one first-page request of its list that STARTS after the receipt, also when a focus or timer read of that page is pending. After the screen settles, the history comes from that request. Without a pending read the count stays exactly one.
- Binding limit: the contract section "Interfaces touched" says that `freshness.mjs` does not change. Correct it in `learning.mjs` (`EFFECTS.read`), which serves LR2, LR3 and LR4 together.
- Non-binding: when `handle.state.pending` is not 0, wait for the promise of `handle.refresh('explicit')`, then call `refresh('explicit')` again. In a scratch copy this gave "+1" and "saved visible true" for all six racing cases, and the same four test files passed. Do not use `invalidate()` without care: it withholds the view, so the governed notes disappear for a moment.
- Failing test first, in `tests/client/learning.test.mjs`: `E124, E195, R4: a receipt reads the first page again while an older read of that page is pending`.
  - Input, for each of `plan`/LR2, `note`/LR3 and `export:<shortlist_id>`/LR4, with a first receipt and with `duplicate`, and with the pending read started by focus and by the timer: defer the second first-page answer, submit, take the receipt, then answer the deferred read with the old page. The third answer holds the saved item.
  - Expected: exactly one more request of that URL after the receipt, exactly one LR1 request from the receipt, and the saved item is visible with no more focus or tick. Control: no pending read, exactly one request.
- Scope limits: no new timer or poll, no change of R4 for LR1, no change of `learning-form.mjs`. If the view closes before the older read ends, no request is sent. Keep E194 (later pages drop) and E119 (one request for each key per tick) green.

---

## C3 — REAL, MINOR

**Evidence.** (session time zone `Etc/UTC`)

```text
C3 measurement_plan_revisions.recorded_at infinity [(200, None)]
C3 measurement_plan_revisions.recorded_at 9998-06-01 00:00:00+00 [(200, None)]
C3 measurement_plan_revisions.recorded_at 10000-01-01 00:00:00+00 [(503, 'unavailable')]
C3 decision_note_revisions.recorded_at 0001-01-01 00:00:00+00 BC [(503, 'unavailable')]
C3 operational_review_packets.exported_at 10000-01-01 00:00:00+00 [(503, 'unavailable'), (503, 'unavailable')] LC3 replay 503 unavailable CLI DataError
C3 operational_review_records.recorded_at 9999-12-31 23:59:59-05 [(503, 'unavailable')] LC3 replay 200 duplicate CLI DataError
```

All four columns fail for all three values. A damaged record time does not stop the LC3 replay; only a damaged packet time does.

**Severity.** AC11 fails: "No P1 read answers 503 for a damaged value", and "LC3 replay of a packet with damaged columns: 200 `duplicate`". Only SQL can produce the value, so the input is synthetic: MINOR at most.
**Note for the coordinator.** The contract definition "Tolerant fetch rule" itself prescribes `CASE WHEN isfinite(col) THEN col END`. The code follows that sentence, and the sentence cannot give the AC11 result. Edit the definition in the same correction.

**CORRECTION INSTRUCTION (if accepted)**
- Behaviour (binding: AC11, QO4, E88, E90, E168; the values come from catalog C3.7): a stored time that Python cannot hold is the marker at that leaf only. LR2–LR5 give 200, the CLI `read` returns, and an exact LC3 replay gives 200 `duplicate`.
- Every place: `planning/store.py:279` and `:309`; `quality/store.py:30` (`_PACKET`), `:32` (`_RECORDS`) and `:392` (`packet_page`).
- Non-binding: use the range guard that is installed in `src/smi_knowledge/graph/store.py:404-405` (`isfinite` and the year from 1 to 9999 in the session time zone). The replay can also select no time at all, as `_prior` does.
- Failing tests first:
  - `tests/test_s30_reads.py::test_e24_lr2_infinite_recorded_at`: add the values `10000-01-01 00:00:00+00`, `0001-01-01 00:00:00+00 BC` and `9999-12-31 23:59:59-05`. Expected: 200 and `recorded_at` the marker.
  - The same values for the note (`test_e33_lr3_damaged_time`), for LR4 and LR5 `exported_at`, and for LR5 `records[0].recorded_at`; also the LC3 replay (200 `duplicate`) and `OperationalReviews.read` (owner marker). Control: `9998-06-01 00:00:00+00` shows as a time.
- Scope limits: no schema change, no change of the `CampaignPlanning.read` method (the contract keeps it), no change of the SQL order or of the LR4 cursor (E87).

---

## C4 — REAL, MINOR

**Evidence.**

```text
C4 no marketer_usefulness 503 unavailable
C4 CLI KeyError 'marketer_usefulness'
C4 no correction on a material error 503 unavailable
C4 body item_id=None 200 None
C4 body translation=999 200 999
C4 body translator=999 200 999
C4 body ambiguity=[] 200 []
C4 body error={} 200 {}
C4 item 1 twice 200 ('recorded', {'selected': 2, 'submitted': 2, 'countable': 2, 'unavailable': 0})
C4 foreign member 200 recorded
C4 attribution reviewer=[] 200 ([], 2)
C4 attribution reviewed_at=100 200 (100, 2)
C4 attribution method_version={} 200 ({}, 2)
C4 attribution translators=7 200 (7, 2)
C4 attribution reviewed_item_ids=[None] 200 (1, {'state': 'unreadable', …})
C4 control: item 0 is a number 200 (True, True)
```

"foreign member" is one more instance that the candidate does not list: an item ID outside the packet membership also gives `recorded`.

**Severity.** AC11 fails: "A damaged … record attribution or record body gives the marker at that leaf and HTTP 200"; so does AC10: "A missing or ambiguous review never gives `recorded` for an item that it does not cover". `records.validate` refuses each of these bodies at the write, so only SQL can produce them: synthetic, MINOR at most.

**CORRECTION INSTRUCTION (if accepted)**
- Behaviour (binding: AC9, AC10, AC11, QO4, E86, E90):
  1. No stored review body or attribution makes LR5 answer 503 or makes the CLI `read` raise.
  2. A value of a type that `records.validate` never writes does not leave the owner; the marker is in its place.
  3. `translation_assisted` is never `recorded` when the items do not cover each selected member exactly one time.
  4. `reviewed_item_count` and `denominators.submitted` use the same rule for `reviewed_item_ids`.
- Every layer: `_body` and the attribution projection of `_read` in `quality/store.py` (LR5, `read`, `record` and `export` share them), and `_record` in `learning_reads.py` (the count).
- Non-binding: the existing whole-body marker (`review` unreadable) is sufficient for a body that does not have the producer shape; markers for each item field are not required. For the attribution, use one marker for each key.
- Failing tests first, in `tests/test_s30_governed.py`: `test_e86_lr5_review_shapes_that_no_producer_writes`, parametrized with the lines above. Expected for each body line: 200, `review_items` the marker (or the marker at the leaf), `quality.translation_assisted` not `recorded`, no value `999`, `[]` or `{}` at the damaged leaf. Expected for each attribution line: the marker at that key; for `[null]`, `reviewed_item_count` and `submitted` both the marker. In `tests/test_s30_owners.py`: `OperationalReviews.read` returns for the two 503 bodies. Controls: a valid partial review stays `pending`, a valid full review stays `recorded`.
- Scope limits: `records.py`, `sources.py` and `schema.sql` do not change (contract, "Interfaces touched"). Add no new length limit to the read. A valid stored row keeps every result (E143).

---

## C5 — NOT REAL

**Evidence.** I ran the checker and the two test files on three scratch copies, each without one reason of `NOTE_CLEARING_REASONS`.

```text
mutant without decision_note_support_unavailable: checker 1106 violations of e3; tests fail 3
mutant without planning_reference_mismatch:       checker 0 violations (452246 states); tests fail 2
mutant without shortlist_not_found:               checker 8302 violations of e3; tests fail 3
```

The observation is correct: the checker world does not send `planning_reference_mismatch` to a note. The cited requirement does not ask for it:
- AC17 closes the alphabet: "`ALPHABET` (fixed, 30 labels)". `conflict(support)` and `conflict(version)` are labels; no label is a reason.
- AC17 closes the mutations: "one for each rule R1–R12 (M01–M12) and one for each fact end e1–e20 (M13–M32). Each mutation fails the checker". M15 is the mutation of e3, and it fails the checker. A mutation for each reason of e3 is not in the list.
- AC17 asks for "a positive oracle for each rule R1–R12 and each `learningEvent` row". Both exist.
- E101 is the contract row for the three reasons. Two tests cover all three, and both kill the mutant: `E101: a note support, reference or shortlist refusal removes the note text…` (`learning-form.test.mjs`) and `E101, P69: …` (`learning.test.mjs`).
- The catalog sentence "The checker alphabet holds each reason of each event" is a guide for contract authors. The approved contract resolved it with the fixed list above.

The product is correct, and the shared check fails for this mutant. There is no wrong result and no unprotected contract row.

**CORRECTION INSTRUCTION (only if the tally accepts it; all of it is beyond the contract, so non-binding)**
- In `tests/client/learning-form-check.mjs`, let a note command in flight also get the 409 `planning_reference_mismatch` under the existing label `conflict(version)`. Keep the 30 labels and the 32 mutations.
- Test first, in `tests/client/learning-form.test.mjs`: `AC17: the checker fails when one e3 reason is not a clearing reason`. Input: the module with `planning_reference_mismatch` removed from `NOTE_CLEARING_REASONS`. Expected: `violations` is not empty.
- Scope limits: tests only; the default profile stays exhausted below 2,000,000 states.

---

## C6 — REAL, MINOR

**Evidence.** Each leaf of `LEARNING_DISPLAY` shown with the number 999 (EN and KO give the same counts):

```text
{"id":{"leaves":26,"raw":26},"count":{"leaves":28,"raw":28},"text":{"leaves":38,"raw":38},"code":{"leaves":23,"raw":0},"flag":{"leaves":10,"raw":0},"time":{"leaves":8,"raw":0}}
text leaf for {}: This stored value cannot be read. | true: This stored value cannot be read.
```

26 ID leaves and 38 text leaves show `999`. The count leaves show it correctly. `learning-display.test.mjs` uses `{}` as the only wrong type of a data leaf, so it does not see this.

**Severity.** AC15 fails: "Null, the marker, a wrong type and an unknown code each have a catalog text"; also E129 "each schema leaf of AC15 with null, the marker, a wrong type | its catalog text". A number reaches such a leaf only through stored damage (C4), so the input is synthetic: MINOR at most.

**CORRECTION INSTRUCTION (if accepted)**
- Behaviour (binding: AC15, E129): a number at an `id` or `text` leaf shows `learning.value.unreadable`, also inside a list or a record. A string of digits still shows as text. Count and version leaves do not change.
- Layer: `ID`, `TEXT` and `FACT` in `learning-display.mjs`, and thus `none(TEXT, …)`, `none(ID, …)` and `planFact`. This correction does not replace C4: C4 is the server layer.
- Non-binding: the shared engine already has a kind that accepts only strings: `{kind: 'template', prefix: '', maps: []}`. I checked that it gives the unreadable text for `999` and `{}` and the text for `'999'`. `spending-display.mjs:60` uses the same pattern.
- Failing test first, in `tests/client/learning-display.test.mjs`, in the E129 test: for each leaf with `leaf` `id` or `text`, add the wrong values `999` and `true`. Expected: the unreadable text in EN and KO, for exactly 64 leaves. Control: `'999'` shows `999`. Keep `{}` as a wrong value for these leaves; the present test selects it by `kind.kind === 'data'`, so select by `kind.leaf`.
- Scope limits: no change of `DATA` or `createDisplay` in `catalogs.mjs` (other screens use them) and no new catalog key.

---

## C7 — REAL, MINOR

**Evidence.** Each line changes only the stored catalog document and then sends a valid LC1.

```text
C7 version v2 503 unavailable None owner code unsupported_catalog_version plans 1
C7 duplicate brand 503 unavailable None owner code duplicate_catalog_reference plans 1
C7 duplicate product 503 unavailable None owner code duplicate_catalog_reference plans 1
C7 unknown brand of product 503 unavailable None owner code catalog_brand_not_found plans 1
C7 bad specificity 503 unavailable None owner code invalid_product_specificity plans 1
C7 control: products a string 409 conflict learning_state_unreadable owner code invalid_catalog_entries plans 1
```

The candidate says that three codes escape. There are FOUR: `invalid_product_specificity` also does not start with `invalid_catalog`.

**Severity.** AC6 fails: "A stored brief document or catalog document that the owner cannot read … is 409 `learning_state_unreadable` and writes nothing (PO2)". No row is written, but the status is 503 with reason null, which the client shows as an uncertain send. Registration validates each catalog, so only SQL can produce the input: synthetic, MINOR at most.

**CORRECTION INSTRUCTION (if accepted)**
- Behaviour (binding: AC6, AC11, PO2, E167): each refusal of `Catalog.from_document` for the stored document, and `knowledge_catalog_not_found`, raises `planning_state_unreadable` from `save_plan`; LC1 gives 409 `learning_state_unreadable` and writes no row. "Another `EvidenceError` passes unchanged" stays true, for example a workspace refusal.
- Layer: `CampaignPlanning._plan_scope` in `planning/store.py:154-157`. Correct also the comment at `:155`, which names only the `invalid_catalog*` codes.
- Non-binding: a named set with the four codes beside the prefix rule.
- Failing test first, in `tests/test_s30_owners.py`: `test_po2_each_catalog_refusal_is_planning_state_unreadable`, parametrized: `version` `v2`; the first brand two times; the first product two times; a product with `brand_id` `gone`; a product with `specificity` `other`. Expected: `planning_state_unreadable`, `plan_head` stays 0. In `tests/test_s30_commands.py`: one LC1 case gives 409 `learning_state_unreadable`. Control: a refusal that is not a catalog refusal keeps its code.
- Scope limits: no change in `src/smi_knowledge/`, no new reason in `P1_REASONS`.

---

## C8 — REAL, MINOR

**Evidence.** Real `validate` and `packet_data`, each text of 2,001 code points:

```text
{'translation': 2000, 'error': 2000, 'correction': 2000, 'ambiguity': 2001} translator {'actor_id': 2001, 'kind': 10, 'method_version': 2001, 'model_version': 2001} record method 2001 original 2000
['review_items[0].correction', 'review_items[0].error', 'review_items[0].translation', 'sources[0].texts[0].original_text']
```

The code is correct (AC9 names exactly four fields). The two sentences are not: ADR 0027 line 29 "A text above 2,000 code points is cut at 2,000 code points" and `docs/user-guide.md:1301` "It cuts a text above 2,000 code points". `docs/evaluation.md:166` names the four fields correctly. I found no other instance; the catalog text "Some long texts are shortened" is correct.

**Severity.** AC23 fails: the documents "state the installed behaviour" (also E148). The input is real: the documented CLI `record` accepts an `ambiguity` of up to 16,000 characters. This is "doc drift that misstates behaviour": MINOR.

**CORRECTION INSTRUCTION (if accepted)**
- Behaviour (binding: AC9, AC23, E148): both sentences name `original_text`, `translation`, `error` and `correction` as the only values that the preview cuts. Say nothing that implies a cut of `ambiguity`, translator or method texts.
- Failing test first: `tests/test_s30_docs.py` does not exist. Add it with `test_e148_the_preview_cut_names_its_four_fields`. Input: the "Preview rules" section of ADR 0027 and the "P1 preview." paragraph of the guide. Expected: the sentence with "2,000 code points" holds the four field names. In `tests/test_s30_governed.py`, extend `test_e78_e80_e184_cut_and_reply_budget` or add a case: an `ambiguity` of 2,001 code points comes back with 2,001 and is not in `truncated_fields`.
- Scope limits: documents and tests only. Do not start to cut `ambiguity`: AC9 fixes the list.

---

## C9 — REAL, MINOR

**Evidence.** Two-tab conflict; `heads` are the `expected_head` values that the screen sent. The owner head is 1.

```text
C9 plan heads sent [ 0, 0, 0 ]                 (conflict; focus read, index, Back, save; then discard, write, save at once)
C9 plan read,discard,write heads [ 0, 0 ]
C9 plan discard,read,write heads [ 0, 1 ]
C9 note read,discard,write heads [ 0, 0 ]
C9 note discard,read,write heads [ 0, 1 ]
```

`docs/user-guide.md:1095` says: "your draft stays. Read the current history, then save again." That save conflicts each time.
**New fact:** "discard and write again" is also not sufficient. The head moves only with an LR1 read that is applied AFTER the discard (F7: "It moves to the head of each later applied LR1 read while F1 does not hold").

**Severity.** AC23 fails: the documents "state the installed behaviour"; the guide step contradicts F7 and E103. The input is real: an ordinary conflict of two tabs. This is doc drift: MINOR. `S30-decided.md` accepts the reducer behaviour ("until discard"); the vote is on the guide step only.

**CORRECTION INSTRUCTION (if accepted)**
- Behaviour (binding: AC23, F7, E103, S30-G43): step 7 gives a sequence that ends in a save when followed literally: copy the text that you want to keep; select **Discard**; let the screen read the campaign again (return to the window, wait for the next refresh, or load the page again); write the text again; save. Say that a page load also removes the drafts of the other form.
- Failing test first, in `tests/client/learning.test.mjs`: `E103, AC23: the conflict recovery of the user guide sends the current head`. Input, for `plan` and `note`: conflict at head 0, LR1 then gives head 1; discard, focus, edit, submit. Expected: the second `expected_head` is 1. Also assert the present behaviour without a discard: 0. This test passes on the present code, so the failing test is the docs assertion in `tests/test_s30_docs.py`: step 7 names **Discard** and does not hold "Read the current history, then save again".
- Scope limits: `docs/user-guide.md` step 7 only. The catalog texts stay: P57 and P58 fix them. No reducer change: a different recovery (for example, a head that moves at the discard) is a product decision and not part of this finding.

---

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"NOT REAL","severity":"NONE","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```

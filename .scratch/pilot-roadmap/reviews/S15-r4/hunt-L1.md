# S15-R4-L1-1 — Loading another tab’s identical draft is still followed by an automatic clear

- Class: `spec-intent`, `test-gap`.
- Severity: **MAJOR — PARTIAL of accepted MAJOR R3-C1**.
- Location: `src/smi_review/static/client/composer.mjs:197` (followed by the `flush` at line 201).
- Reachability: **real user input**, through the documented two-tab draft conflict UI. Both tabs may contain the same question; no malformed state, direct reducer-state construction, database tamper or unavailable caller is required.

**Expected.** The authorized `inputs/S15-r3-accepted.md`, C1 correction instruction, requires that when “Load the stored draft” and Send overlap, “in each order and with each response first, the stored draft stays. No CC5 goes without a later input”; the box must hold the stored text or show the conflict again. This clarifies AC14/E93/S15-G18. AC14 also says no save occurs when the local text equals the last loaded text.

**Actual.** `sendAccepted` uses string inequality to recognize that Load stored completed during the send. If the loaded text equals the sent input, it chooses `""`. Because the choice has just observed the draft version and text, the next branch calls `flush`, which emits CC5 `""` at that version. The other tab’s draft is erased and the box empties, despite the explicit Load choice and no subsequent input.

**New evidence beyond decided R3-C1.** Its committed test always uses distinct strings (`Mine` versus `NOTE_OF_B`), and the checker’s generated A/B strings are distinct. The correction therefore handles unequal text but leaves the same binding behavior broken for equal text. This is not the known R3-C2 input-reversion issue: there is no input after the conflict choice or any successful CC5 in flight.

**Reproduction.** `hunt-L1-equal-draft.test.mjs` is an external copy of the committed conversation UI test with imports made absolute. In only the existing R3-C1 scenario, B saves `Mine` instead of `NOTE_OF_B` and the expected stored text is correspondingly `Mine`. A also types `Mine`, its CC5 at version 0 conflicts with B’s version 1, then the user clicks Load stored and presses Enter while CR2/CC2 responses are held. Release CR2 before CC2. No later input is made.

```sh
node --test --test-name-pattern 'E93: load the stored draft together with a send keeps' /Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/hunt-L1-equal-draft.test.mjs
```

Literal output (excerpts):

```text
{"name":"load, send first: false, first response: read","serverText":"","version":2,"box":"","saves":[[0,"Mine",false],[1,"",false]]}
✖ E93: load the stored draft together with a send keeps the draft of the other tab (26.286792ms)
AssertionError [ERR_ASSERTION]: load, send first: false, first response: read
+ actual - expected
  [
+   '',
+   2
-   'Mine',
-   1
  ]
ℹ tests 1
ℹ pass 0
ℹ fail 1
```

**Every instance found in scope.** The external matrix probe `hunt-L1-equal-draft-orders.test.mjs` exercises all eight combinations from the existing test. The two failing Load orders are:

```text
{"name":"load, send first: false, first response: read","serverText":"","version":2,"box":"","saves":[[0,"Mine",false],[1,"",false]]}
{"name":"load, send first: true, first response: read","serverText":"","version":2,"box":"","saves":[[0,"Mine",false],[1,"",false]]}
```

Both Load cases with CC2 first preserve `Mine` at version 1 and make only the original conflicting CC5. All four Keep mine controls clear the stored draft as intended. Enter and the Send button share the `send`/`trySend` path. No other instance of this class was found in the requested range.

Focused regression check: `node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs` — 78 passed, 0 failed. No full-suite, shared-check, database or provider run was performed.

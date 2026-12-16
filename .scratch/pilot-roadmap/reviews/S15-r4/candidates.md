# S15 round 4 candidates

Source HEAD: `6d02155b11932470c8859212fac2941bf45e633f`.
Focused correction range: `git diff 8c3b744e badbc5f5 -- src tests docs`.
Product files under src/tests/docs equal badbc5f5. This file contains candidates only; no votes.

## C1 — Loading an equal-text stored draft during a send still erases that draft

- Lenses: L1, L3; independently reproduced by the focused verifier.
- Merged source IDs: S15-R4-verify-r3-1, S15-R4-L1-1, S15-R4-L3-1.
- Tag: `composition-order`.
- Proposed severity: **MAJOR — PARTIAL of accepted MAJOR R3-C1** (REVIEW.md partial-correction rule).
- Location: `src/smi_review/static/client/composer.mjs:197`; the empty text reaches `flush` at line 201. The mounted screen delivers receipts through `src/smi_review/static/client/conversations.mjs:205`; its closed-page receipt path at line 196 shares the reducer.
- Input: **real**, producible through the ordinary two-tab draft-conflict UI. Equal question/draft strings require no malformed state or undocumented caller.
- PRE-EXISTING: **no** at the ticket baseline `0c17ac1c4cef7995c941dc4943cdbb42b757868c` (module absent; exact check below). The pre-correction S15 code also failed this case; it is the unresolved remainder of the accepted correction, not a new claim that the baseline already had the defect.

### Expected

`inputs/S15-r3-accepted.md`, C1 correction instruction items 1–2: choosing “Load the stored draft” together with a send, in each action order and with each response first, preserves the stored draft; no CC5 follows without later input; the box holds the stored text or the conflict with its two actions. This rule has no unequal-text exception. AC14/E93 and S15-G18 support the explicit load choice. AC4 leaves the stored draft unchanged when CC2 carries an older draft version.

### Actual

The correction recognizes a load during a send only by `state.text !== state.sending.body.input`. Loading B's draft with the same text changes the observed draft pair and the user choice, but not that string comparison. When the action CR2 result arrives before the receipt, `sendAccepted` empties the box and `flush` emits CC5 `""` at B's now-observed version. That command succeeds, erasing the stored text, with no later input and no conflict left visible.

### New evidence relative to decided R3-C1

The committed regression and the checker's generated A/B strings cover different text. All prescribed distinct-text cases pass. The equal-text mounted-client reproduction below still fails the same binding preservation sentence. It is not decided R3-C2 (putting text back during a CC5): no input follows the load/send actions, and there is no successful draft save in flight. No other decided known issue is reopened.

### Reproduction 1 — mounted-client matrix (verbatim command and output from L3)

The external probe uses the tracked test's `setup`, `twoTabs` and response-holding helpers against the pinned production modules. The variation is `server.otherTab(equal ? 'Mine' : NOTE_OF_B)`.

```sh
node /Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/hunt-L3-equal-draft.mjs
```

```jsonl
{"equal":false,"sendFirst":false,"first":"read","sent":["Mine"],"stored":"long unsent note of tab B","version":1,"box":"long unsent note of tab B","conflict":false,"saves":[[0,"Mine",false]]}
{"equal":false,"sendFirst":false,"first":"send","sent":["Mine"],"stored":"long unsent note of tab B","version":1,"box":"long unsent note of tab B","conflict":false,"saves":[[0,"Mine",false]]}
{"equal":false,"sendFirst":true,"first":"read","sent":["Mine"],"stored":"long unsent note of tab B","version":1,"box":"long unsent note of tab B","conflict":false,"saves":[[0,"Mine",false]]}
{"equal":false,"sendFirst":true,"first":"send","sent":["Mine"],"stored":"long unsent note of tab B","version":1,"box":"long unsent note of tab B","conflict":false,"saves":[[0,"Mine",false]]}
{"equal":true,"sendFirst":false,"first":"read","sent":["Mine"],"stored":"","version":2,"box":"","conflict":false,"saves":[[0,"Mine",false],[1,"",false]]}
{"equal":true,"sendFirst":false,"first":"send","sent":["Mine"],"stored":"Mine","version":1,"box":"Mine","conflict":false,"saves":[[0,"Mine",false]]}
{"equal":true,"sendFirst":true,"first":"read","sent":["Mine"],"stored":"","version":2,"box":"","conflict":false,"saves":[[0,"Mine",false],[1,"",false]]}
{"equal":true,"sendFirst":true,"first":"send","sent":["Mine"],"stored":"Mine","version":1,"box":"Mine","conflict":false,"saves":[[0,"Mine",false]]}
```

The matrix logs rather than aborting at the first failure; exit 0 is not an all-pass claim. Steps: B saves `Mine` at version 1; A knows version 0 and types `Mine`; A's timer CC5 conflicts; A loads and sends in either order with both responses held; release the action CR2 first, then CC2; settle and advance 5,000 ms. Expected: one turn `Mine`, draft `['Mine',1]`, only the original failed CC5 `[0,'Mine',false]`, box `Mine` or conflict with both actions.

### Reproduction 2 — failing regression (verbatim command and output excerpts from L1)

```sh
node --test --test-name-pattern 'E93: load the stored draft together with a send keeps' /Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/hunt-L1-equal-draft.test.mjs
```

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

This is an external copy of the authorized existing UI test with absolute imports, and B's text and expected stored text changed from `NOTE_OF_B` to `Mine`. Exit 1.

### Reproduction 3 — duplicate receipt (verbatim command/output from verification)

```sh
node '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-duplicate-matrix.mjs' '/Users/makinarocks/smi-h2/sources/review/4efc00afd26743ec90057c0349cfecd6/tree/src/smi_review/static/client/conversations.mjs' same > '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-duplicate-equal-matrix.log' 2>&1
```

```jsonl
{"action":"load","sendFirst":false,"first":"read","same":true,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":false}
{"action":"load","sendFirst":false,"first":"send","same":true,"turns":["Mine"],"draft":["Mine",2],"saves":[[0,"Mine",false]],"box":"Mine","conflict":false,"oracle":true}
{"action":"load","sendFirst":true,"first":"read","same":true,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":false}
{"action":"load","sendFirst":true,"first":"send","same":true,"turns":["Mine"],"draft":["Mine",2],"saves":[[0,"Mine",false]],"box":"Mine","conflict":false,"oracle":true}
```

A's first send was accepted but its response lost; B then saves `Mine` at version 2; A's old automatic save conflicts; A loads and resends its exact original command. Expected: one turn, draft `['Mine',2]`, only the original failed CC5. Action CR2 first causes the extra empty CC5 at version 2. This is distinct from the passing R1-C2 own-text resend control.

### All instances

| Receipt | Action order | Response order | Actual draft | Extra CC5 |
|---|---|---|---|---|
| accepted | load → send | action CR2 → CC2 | `['',2]` | `[1,'',false]` |
| accepted | send → load | action CR2 → CC2 | `['',2]` | `[1,'',false]` |
| duplicate | load → resend | action CR2 → CC2 | `['',3]` | `[2,'',false]` |
| duplicate | resend → load | action CR2 → CC2 | `['',3]` | `[2,'',false]` |

Each ends with an empty box and no conflict. CC2-first equal-text cases preserve the loaded draft. Distinct-text cases pass all four orders. Keep-mine controls preserve their pre-correction traces. Enter and the Send button share the reducer send path; no separate faulty implementation was found.

### Baseline evidence

Lead ran:

```sh
git show 0c17ac1c4cef7995c941dc4943cdbb42b757868c:src/smi_review/static/client/composer.mjs
```

Exit 128, literal output:

```text
fatal: path 'src/smi_review/static/client/composer.mjs' exists on disk, but not in '0c17ac1c4cef7995c941dc4943cdbb42b757868c'
```

### Focused evidence and limits

Verifier independently ran 78 client tests (all pass), the full requested `composer-check.mjs --acts 1` budget (3,837,076 states, zero violations), and a pre-fix sensitivity control (5 violations / 208 states; corresponding HEAD budget zero / 198). L1 reran 78 tests; L3 ran 20 selected regression controls, all passing. The checker does not generate equal A/B text, so its zero violations do not refute this concrete reproduction. No live provider call, database test, full shared check or full Python suite was run by this review pool. The staged check record's expected guard exit 1 and staged full-suite result are retained without claiming a fresh passing shared check.


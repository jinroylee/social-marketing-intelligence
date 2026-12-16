# S15 round 4 focused verification of R3-C1

Verdict: **PARTIAL — accepted MAJOR remains MAJOR.** The distinct-text correction works in all four prescribed load/send orders. When the loaded draft equals the sent input, both action orders still erase the other tab's draft when the action CR2 response arrives before the CC2 receipt. The same failure occurs for an accepted receipt and for an exact duplicate receipt.

Source: `/Users/makinarocks/smi-h2/sources/review/4efc00afd26743ec90057c0349cfecd6/tree` at `6d02155b11932470c8859212fac2941bf45e633f`. Product files in `src`, `tests`, `docs` equal `badbc5f5` (`git diff --exit-code badbc5f5 HEAD -- src tests docs`: exit 0, no output). Source remained unchanged (`git status --short`: exit 0, no output). All generated files and logs are in this report's directory. No database test, full shared check, full Python suite, provider call, browser automation, checkout operation or source write was performed.

Read the authorized neutral spec/contract/constraints, round summaries/accepted instructions/decided points, staged record/log, plan gate, REVIEW.md and edge-case catalog; followed repository, review/client, client-test and conversation-owner AGENTS.md. This is only verification of accepted C1 and named controls. Known issues are not re-reported.

## Candidate-ready remainder

**S15-R4-verify-r3-1 — C2 composition-order / C8.4 oracle near-miss — MAJOR — PARTIAL of accepted MAJOR R3-C1.**

Location: `src/smi_review/static/client/composer.mjs:197` (text-equality heuristic), with the empty save started at `composer.mjs:201`. The actual screen delivers the receipt at `src/smi_review/static/client/conversations.mjs:205`; its closed-page receipt path at line 196 uses the same reducer. No distinct second implementation of the faulty decision was found in the correction range.

Binding expected behavior: `inputs/S15-r3-accepted.md`, C1 correction instruction items 1–2: selecting **Load the stored draft** together with sending preserves the stored draft in each action/response order; no CC5 follows without later input; the box holds the stored text or the conflict and both actions show. AC14's conflict-load action, E93, S15-G18 and AC4 support that rule. `plan-gate.md` PG1 resolves AC14's unconditional clearing sentence in favor of accepted C1; PG5 explicitly includes equal text. There is no unequal-text exception in accepted C1.

Actual: `sendAccepted` infers that a load occurred only when `state.text !== state.sending.body.input`. Loading the same literal `Mine` changes the user's choice and observed draft pair but leaves string equality true. The receipt clears the box and `flush` emits an automatic CC5 `text: ''` at B's observed version. It succeeds, erasing B's stored draft, and leaves neither loaded text nor conflict. No typing occurs after the load/send actions. This is the same preservation sentence and same failure class as accepted R3-C1; partial-correction severity follows REVIEW.md, not the rarity of equal text.

Real reachable input, **not synthetic-only**: two tabs of the same conversation can both type `Mine`. Tab B saves at version 1; tab A still knows version 0, types `Mine`, and its timer CC5 conflicts. A clicks Load and presses Enter in either order while both responses are pending. CC2 carries the observed old version 0, so the real owner's AC4 rule leaves B's draft intact. When action CR2 is delivered first, it loads `Mine` at version 1. Delivering the receipt then starts the unauthorized empty CC5. The screen probe uses the actual production client/API/freshness/reducer with the repository's element fixtures and a source-free server stub. Its CC2/CC5 behavior matches `store.py:353`–359 and `store.py:458`–466: mismatched send draft version preserves text; matching CC5 version writes and increments. This establishes a real user/event path, not rendered-browser quality or a database execution claim.

Duplicate instance: A first sends `Mine`; server accepts and clears the draft but its reply is lost. B saves `Mine` at version 2. A's automatic CC5 with old version 0 conflicts; A then loads and resends its exact original command in either order. The replay returns duplicate with current draft version 2. Delivering the load first again causes one empty CC5 at version 2. The turn map still has one turn. This complements, and does not replace, the R1-C2 control where an own saved sent text must be emptied.

All reproduced failing instances:

| Receipt | Action order | Response order | Actual final draft | Extra CC5 | Box / conflict |
|---|---|---|---|---|---|
| accepted | load → send | action CR2 → CC2 | `['', 2]` | `[1, '', false]` | empty / false |
| accepted | send → load | action CR2 → CC2 | `['', 2]` | `[1, '', false]` | empty / false |
| duplicate | load → resend | action CR2 → CC2 | `['', 3]` | `[2, '', false]` | empty / false |
| duplicate | resend → load | action CR2 → CC2 | `['', 3]` | `[2, '', false]` | empty / false |

Expected accepted final draft is `['Mine', 1]`, duplicate final draft `['Mine', 2]`; each has only the pre-choice failed CC5 `[0, 'Mine', false]`, and box `Mine` or conflict with both actions.

The deterministic reducer regression exits 1 and prints both failed orders; the actual-client probe independently confirms the server mutation. Reproductions and their exact outputs follow below.

## Coverage matrix

`read` means the **action's** CR2 response, not the post-receipt freshness refresh. Every client case settles responses, advances the fake clock 5,000 ms, and settles again. CC5 tuples are `[expected version, text, keepalive]`; the first version-0 CC5 is the failed save that creates the conflict.

| Case | load→send, read first | send→load, read first | load→send, receipt first | send→load, receipt first |
|---|---|---|---|---|
| distinct `Mine` / B note, accepted | FIXED | FIXED | FIXED | FIXED |
| equal `Mine` / `Mine`, accepted | NOT FIXED | NOT FIXED | FIXED | FIXED |
| distinct, duplicate after lost acceptance | FIXED | FIXED | FIXED | FIXED |
| equal, duplicate after lost acceptance | NOT FIXED | NOT FIXED | FIXED | FIXED |

| Regression control | Coverage | Result |
|---|---|---|
| Keep mine + send | four action/response orders, distinct and equal, accepted and duplicate | Preserved: version-0 conflict save then one empty save at current B version; box and draft empty. All four distinct accepted traces exactly match the pre-correction baseline. |
| R1-C2 exact resend, save held | before releasing CC5 only one CC2 exists; original ID/body and draft version 3 reused; one turn | PASS: CC5 `[3, 'question to send', false]`, then exactly one `[4, '', false]`; final draft empty v5. |
| R1-C2 exact resend, save completed | original ID/body and old draft version 3 reused; one turn | PASS: same save trace and final draft as held case. |
| Resend with no save | original ID/body reused; one turn | PASS: no CC5, draft empty v4. |
| Existing E89/E90/E93/E112–E114/E117 controls | complete composer and conversation Node suites | 78 passed, 0 failed. |
| Checker `--acts 1` | full stated bounded budget, including returns 0 | 3,837,076 states, zero violations. |
| Checker sensitivity | smaller explicit budget, pre-fix versus HEAD | pre-fix: 5 C1 violation states / 208; HEAD: none / 198. |

The checker result is bounded supporting evidence. Its A inputs are `aN` and its B draft is `B0`; it does not generate this equal-text load/send boundary. `returns` defaults to zero and the unrelated known R3-C2 case was not reopened. The choice model now leaves overwrite permission unset at load, grants it at keep-mine, or after later input/send in an unlocked box; a later keep replaces an earlier load. Zero violations does not supersede the concrete equal-text reproduction.

## Exact commands

Commands run from `/Users/makinarocks/smi-h2/sources/review/4efc00afd26743ec90057c0349cfecd6/tree`. Output redirections target only OUT. Probe scripts and baseline modules are retained beside this report; `verify-r3-matrix.mjs` includes fixture helpers extracted from the authorized source test, absolute imports of source modules, and independent literal oracles. Baseline modules are `git show 8c3b744e:...` copies with imports rewritten to absolute paths; the old conversation module imports the old composer. No checkout was changed.

**Focused suites** (exit 0)

```sh
node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs > '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-focused-tests.log' 2>&1
```

**Full requested checker** (exit 0)

```sh
node tests/client/composer-check.mjs --acts 1 > '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-checker.log' 2>&1
```

**Accepted client matrix** (exit 0)

```sh
node '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-matrix.mjs' > '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-matrix.log' 2>&1
```

**Pre-correction baseline matrix** (exit 0)

```sh
node '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-matrix.mjs' '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-baseline-conversations.mjs' > '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-baseline-matrix.log' 2>&1
```

**Equal-text client matrix** (exit 0)

```sh
node '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-matrix.mjs' '/Users/makinarocks/smi-h2/sources/review/4efc00afd26743ec90057c0349cfecd6/tree/src/smi_review/static/client/conversations.mjs' same > '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-equal-matrix.log' 2>&1
```

**Duplicate equal-text client matrix** (exit 0)

```sh
node '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-duplicate-matrix.mjs' '/Users/makinarocks/smi-h2/sources/review/4efc00afd26743ec90057c0349cfecd6/tree/src/smi_review/static/client/conversations.mjs' same > '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-duplicate-equal-matrix.log' 2>&1
```

**Duplicate distinct-text client matrix** (exit 0)

```sh
node '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-duplicate-matrix.mjs' > '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-duplicate-distinct-matrix.log' 2>&1
```

**Failing reducer regression** (exit 1)

```sh
node '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-equal-regression.mjs' > '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-equal-regression.log' 2>&1
```

**Pre-fix checker sensitivity** (exit 0)

```sh
node tests/client/composer-check.mjs --acts 1 --inputs 1 --sends 1 --lost 0 --leaves 0 --pages 0 --polls 0 --composer '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-baseline-composer.mjs' > '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-checker-baseline-sensitivity.log' 2>&1
```

**HEAD checker sensitivity** (exit 0)

```sh
node tests/client/composer-check.mjs --acts 1 --inputs 1 --sends 1 --lost 0 --leaves 0 --pages 0 --polls 0 > '/Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-checker-head-sensitivity.log' 2>&1
```

Client matrix probes deliberately log oracle booleans for every permutation instead of aborting at the first failure; their process exit 0 is not an all-pass claim. The dedicated failing reducer regression provides a failing exit status.

## Literal outputs

Focused suites (tail; full literal output retained in `verify-r3-focused-tests.log`):

```text
✔ AC13: an older AR3 response does not replace a newer one, and a turn that comes back shows its research status (5.449125ms)
ℹ tests 78
ℹ suites 0
ℹ pass 78
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 13487.709375
```

### `verify-r3-checker.log`

```text
{"budget":{"inputs":2,"sends":2,"bsaves":1,"lost":1,"leaves":1,"pages":1,"polls":1,"acts":1,"returns":0},"states":3837076,"violations":{}}
```

### `verify-r3-checker-baseline-sensitivity.log`

```text
{"budget":{"inputs":1,"sends":1,"bsaves":1,"lost":0,"leaves":0,"pages":0,"polls":0,"acts":1,"returns":0},"states":208,"violations":{"a CC5 replaced the text of tab B":5}}
a CC5 replaced the text of tab B
  A types > B saves > 1,000 ms pass > A sends > the server runs CC5 'a1' at 0 > the reply of CC5 'a1' at 0 arrives > A loads the saved text > the server runs CC2 'a1' at 0 > the server runs CR2 > the reply of CR2 arrives > the reply of CC2 'a1' at 0 arrives > the server runs CC5 '' at 1
```

### `verify-r3-checker-head-sensitivity.log`

```text
{"budget":{"inputs":1,"sends":1,"bsaves":1,"lost":0,"leaves":0,"pages":0,"polls":0,"acts":1,"returns":0},"states":198,"violations":{}}
```

### `verify-r3-equal-regression.log`

```text
{"sendFirst":false,"readFirst":true,"text":"","conflicted":false,"saves":[{"kind":"saveDraft","text":"","expectedVersion":1,"keepalive":false}],"ok":false}
{"sendFirst":false,"readFirst":false,"text":"Mine","conflicted":false,"saves":[],"ok":true}
{"sendFirst":true,"readFirst":true,"text":"","conflicted":false,"saves":[{"kind":"saveDraft","text":"","expectedVersion":1,"keepalive":false}],"ok":false}
{"sendFirst":true,"readFirst":false,"text":"Mine","conflicted":false,"saves":[],"ok":true}
node:internal/modules/run_main:107
    triggerUncaughtException(
    ^

AssertionError [ERR_ASSERTION]: loading the stored draft must preserve it in every action/response order
+ actual - expected

+ [
+   {
+     readFirst: true,
+     sendFirst: false
+   },
+   {
+     readFirst: true,
+     sendFirst: true
+   }
+ ]
- []

    at file:///Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/verify-r3-equal-regression.mjs:19:8
    at ModuleJob.run (node:internal/modules/esm/module_job:413:25)
    at async onImport.tracePromise.__proto__ (node:internal/modules/esm/loader:654:26)
    at async asyncRunEntryPointWithESMLoader (node:internal/modules/run_main:101:5) {
  generatedMessage: false,
  code: 'ERR_ASSERTION',
  actual: [
    { sendFirst: false, readFirst: true },
    { sendFirst: true, readFirst: true }
  ],
  expected: [],
  operator: 'deepStrictEqual',
  diff: 'simple'
}

Node.js v25.2.1
```

### `verify-r3-matrix.log`

```text
{"action":"load","sendFirst":false,"first":"read","same":false,"turns":["Mine"],"draft":["long unsent note of tab B",1],"saves":[[0,"Mine",false]],"box":"long unsent note of tab B","conflict":false,"oracle":true}
{"action":"load","sendFirst":false,"first":"send","same":false,"turns":["Mine"],"draft":["long unsent note of tab B",1],"saves":[[0,"Mine",false]],"box":"long unsent note of tab B","conflict":false,"oracle":true}
{"action":"load","sendFirst":true,"first":"read","same":false,"turns":["Mine"],"draft":["long unsent note of tab B",1],"saves":[[0,"Mine",false]],"box":"long unsent note of tab B","conflict":false,"oracle":true}
{"action":"load","sendFirst":true,"first":"send","same":false,"turns":["Mine"],"draft":["long unsent note of tab B",1],"saves":[[0,"Mine",false]],"box":"long unsent note of tab B","conflict":false,"oracle":true}
{"action":"keep","sendFirst":false,"first":"read","same":false,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":false,"first":"send","same":false,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":true,"first":"read","same":false,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":true,"first":"send","same":false,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"exactResend":"save held","sendsBeforeRelease":1,"sends":[{"request_id":"3f2d9479-84ba-4b16-9c65-db0d64906b7c","expected_head":1,"payload":{"input":"question to send","draft_version":3}},{"request_id":"3f2d9479-84ba-4b16-9c65-db0d64906b7c","expected_head":1,"payload":{"input":"question to send","draft_version":3}}],"sameBody":true,"turns":1,"saves":[[3,"question to send",false],[4,"",false]],"draft":["",5],"box":""}
{"exactResend":"save finished","sendsBeforeRelease":2,"sends":[{"request_id":"94e567c2-ee2a-4463-b709-63a64bb1dd5c","expected_head":1,"payload":{"input":"question to send","draft_version":3}},{"request_id":"94e567c2-ee2a-4463-b709-63a64bb1dd5c","expected_head":1,"payload":{"input":"question to send","draft_version":3}}],"sameBody":true,"turns":1,"saves":[[3,"question to send",false],[4,"",false]],"draft":["",5],"box":""}
{"exactResend":"no save","sendsBeforeRelease":2,"sends":[{"request_id":"f84c4c1c-aa4a-4a80-a73e-553ec5100363","expected_head":1,"payload":{"input":"question to send","draft_version":3}},{"request_id":"f84c4c1c-aa4a-4a80-a73e-553ec5100363","expected_head":1,"payload":{"input":"question to send","draft_version":3}}],"sameBody":true,"turns":1,"saves":[],"draft":["",4],"box":""}
```

### `verify-r3-baseline-matrix.log`

```text
{"action":"load","sendFirst":false,"first":"read","same":false,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":false}
{"action":"load","sendFirst":false,"first":"send","same":false,"turns":["Mine"],"draft":["long unsent note of tab B",1],"saves":[[0,"Mine",false]],"box":"long unsent note of tab B","conflict":false,"oracle":true}
{"action":"load","sendFirst":true,"first":"read","same":false,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":false}
{"action":"load","sendFirst":true,"first":"send","same":false,"turns":["Mine"],"draft":["long unsent note of tab B",1],"saves":[[0,"Mine",false]],"box":"long unsent note of tab B","conflict":false,"oracle":true}
{"action":"keep","sendFirst":false,"first":"read","same":false,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":false,"first":"send","same":false,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":true,"first":"read","same":false,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":true,"first":"send","same":false,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"exactResend":"save held","sendsBeforeRelease":1,"sends":[{"request_id":"27e6e60f-f54f-4d72-b259-42d2e73e2e0c","expected_head":1,"payload":{"input":"question to send","draft_version":3}},{"request_id":"27e6e60f-f54f-4d72-b259-42d2e73e2e0c","expected_head":1,"payload":{"input":"question to send","draft_version":3}}],"sameBody":true,"turns":1,"saves":[[3,"question to send",false],[4,"",false]],"draft":["",5],"box":""}
{"exactResend":"save finished","sendsBeforeRelease":2,"sends":[{"request_id":"c4e798f3-a688-456f-88ad-9b610d512245","expected_head":1,"payload":{"input":"question to send","draft_version":3}},{"request_id":"c4e798f3-a688-456f-88ad-9b610d512245","expected_head":1,"payload":{"input":"question to send","draft_version":3}}],"sameBody":true,"turns":1,"saves":[[3,"question to send",false],[4,"",false]],"draft":["",5],"box":""}
{"exactResend":"no save","sendsBeforeRelease":2,"sends":[{"request_id":"931723fe-202e-40aa-a177-e75c322c65bd","expected_head":1,"payload":{"input":"question to send","draft_version":3}},{"request_id":"931723fe-202e-40aa-a177-e75c322c65bd","expected_head":1,"payload":{"input":"question to send","draft_version":3}}],"sameBody":true,"turns":1,"saves":[],"draft":["",4],"box":""}
```

### `verify-r3-equal-matrix.log`

```text
{"action":"load","sendFirst":false,"first":"read","same":true,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":false}
{"action":"load","sendFirst":false,"first":"send","same":true,"turns":["Mine"],"draft":["Mine",1],"saves":[[0,"Mine",false]],"box":"Mine","conflict":false,"oracle":true}
{"action":"load","sendFirst":true,"first":"read","same":true,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":false}
{"action":"load","sendFirst":true,"first":"send","same":true,"turns":["Mine"],"draft":["Mine",1],"saves":[[0,"Mine",false]],"box":"Mine","conflict":false,"oracle":true}
{"action":"keep","sendFirst":false,"first":"read","same":true,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":false,"first":"send","same":true,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":true,"first":"read","same":true,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":true,"first":"send","same":true,"turns":["Mine"],"draft":["",2],"saves":[[0,"Mine",false],[1,"",false]],"box":"","conflict":false,"oracle":true}
{"exactResend":"save held","sendsBeforeRelease":1,"sends":[{"request_id":"a97641b5-944f-4949-81c8-717bbd969473","expected_head":1,"payload":{"input":"question to send","draft_version":3}},{"request_id":"a97641b5-944f-4949-81c8-717bbd969473","expected_head":1,"payload":{"input":"question to send","draft_version":3}}],"sameBody":true,"turns":1,"saves":[[3,"question to send",false],[4,"",false]],"draft":["",5],"box":""}
{"exactResend":"save finished","sendsBeforeRelease":2,"sends":[{"request_id":"3aa85305-6d84-4fa6-a387-4f2e8c18df24","expected_head":1,"payload":{"input":"question to send","draft_version":3}},{"request_id":"3aa85305-6d84-4fa6-a387-4f2e8c18df24","expected_head":1,"payload":{"input":"question to send","draft_version":3}}],"sameBody":true,"turns":1,"saves":[[3,"question to send",false],[4,"",false]],"draft":["",5],"box":""}
{"exactResend":"no save","sendsBeforeRelease":2,"sends":[{"request_id":"6a819879-d17b-4b0b-9177-e7929f017cf8","expected_head":1,"payload":{"input":"question to send","draft_version":3}},{"request_id":"6a819879-d17b-4b0b-9177-e7929f017cf8","expected_head":1,"payload":{"input":"question to send","draft_version":3}}],"sameBody":true,"turns":1,"saves":[],"draft":["",4],"box":""}
```

### `verify-r3-duplicate-equal-matrix.log`

```text
{"action":"load","sendFirst":false,"first":"read","same":true,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":false}
{"action":"load","sendFirst":false,"first":"send","same":true,"turns":["Mine"],"draft":["Mine",2],"saves":[[0,"Mine",false]],"box":"Mine","conflict":false,"oracle":true}
{"action":"load","sendFirst":true,"first":"read","same":true,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":false}
{"action":"load","sendFirst":true,"first":"send","same":true,"turns":["Mine"],"draft":["Mine",2],"saves":[[0,"Mine",false]],"box":"Mine","conflict":false,"oracle":true}
{"action":"keep","sendFirst":false,"first":"read","same":true,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":false,"first":"send","same":true,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":true,"first":"read","same":true,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":true,"first":"send","same":true,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":true}
```

### `verify-r3-duplicate-distinct-matrix.log`

```text
{"action":"load","sendFirst":false,"first":"read","same":false,"turns":["Mine"],"draft":["long unsent note of tab B",2],"saves":[[0,"Mine",false]],"box":"long unsent note of tab B","conflict":false,"oracle":true}
{"action":"load","sendFirst":false,"first":"send","same":false,"turns":["Mine"],"draft":["long unsent note of tab B",2],"saves":[[0,"Mine",false]],"box":"long unsent note of tab B","conflict":false,"oracle":true}
{"action":"load","sendFirst":true,"first":"read","same":false,"turns":["Mine"],"draft":["long unsent note of tab B",2],"saves":[[0,"Mine",false]],"box":"long unsent note of tab B","conflict":false,"oracle":true}
{"action":"load","sendFirst":true,"first":"send","same":false,"turns":["Mine"],"draft":["long unsent note of tab B",2],"saves":[[0,"Mine",false]],"box":"long unsent note of tab B","conflict":false,"oracle":true}
{"action":"keep","sendFirst":false,"first":"read","same":false,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":false,"first":"send","same":false,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":true,"first":"read","same":false,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":true}
{"action":"keep","sendFirst":true,"first":"send","same":false,"turns":["Mine"],"draft":["",3],"saves":[[0,"Mine",false],[2,"",false]],"box":"","conflict":false,"oracle":true}
```

## Staged shared-check evidence and limits

`inputs/S15-r3fix-check-record.json`: SHA `badbc5f575b0417df599e2dcbe08d63877357158`, `valid: true`, `source_unchanged: true`, `exit_code: 1`, stages Node/Python `not_run`. The neutral decided summary identifies the unchanged guard diagnostics as expected (7 PROTECTED_CHANGE, 16 TEST_CHANGE, 32 ASSERTION_CHANGE); they are not a new finding or a passing shared-check claim.

`inputs/S15-full-suite.log` ends literally:

```text
6596 passed, 1 warning in 6731.04s (1:52:11)
```

That is staged evidence at the fix head, not a suite independently rerun by this verifier. The 78 Node test pass and checker counts above were independently rerun. The probe evidence uses element-contract fixtures and model server behavior, not real browser rendering or live external I/O.

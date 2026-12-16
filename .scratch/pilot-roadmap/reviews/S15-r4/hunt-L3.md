# S15-R4-L3-1 — Loading an equal-text draft during a send still erases the other tab’s draft

- Class: `behaviour-change`
- Severity: **MAJOR — PARTIAL of accepted MAJOR S15 round 3 C1**.
- Location: `src/smi_review/static/client/composer.mjs:197` (the resulting empty text reaches `flush` at line 201).
- Expected: `inputs/S15-r3-accepted.md`, C1 correction instructions 1–2 require that selecting Load the stored draft together with a send preserves the stored draft, emits no CC5 without later input, and ends with the loaded text or the conflict. Contract E93 also requires the CR2 text in the box and no CC5 after loading. AC4 leaves the draft unchanged when CC2 carries an older draft version.
- Actual: the fix identifies a loaded draft by its string being different from the sent input. If tab B saved the same text A is sending, loading B’s draft changes its version/ownership but not the string. When this CR2 result arrives before CC2’s receipt, line 197 clears the box and line 201 emits CC5 `""` at B’s observed version, deleting B’s draft without further input.
- Reachability: **real user path**, using two tabs of the same thread, ordinary equal question text, a draft conflict, Load the stored draft, and Enter. No malformed or synthetic-only reducer state is required.
- New evidence relative to the decided finding: R3-C1’s regression test and correction cover different strings (`Mine` / `NOTE_OF_B`). This probe uses equal strings through the actual mounted screen and establishes the uncorrected part of the same binding class. It is not the known R3-C2 “put back saved text during CC5” issue: no input happens after the conflict action and no successful CC5 is in flight before the failing CC2 receipt.

Reproduction (probe uses `setup`, `twoTabs` and response-holding helpers from the tracked `tests/client/conversations.test.mjs`, imported against the pinned source; its only variation is `server.otherTab(equal ? 'Mine' : NOTE_OF_B)`):

```sh
node /Users/makinarocks/smi-h2/outputs/review/4efc00afd26743ec90057c0349cfecd6/dispatches/S15-r4-review/hunt-L3-equal-draft.mjs
```

Literal output:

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

Every reproduced instance of this class: both Load-then-Enter and Enter-then-Load, with CR2 arriving before CC2, lose the equal-text draft. The CC2-first orders and all different-text controls preserve it.

Other focused probes: read the narrow product/test/docs diff and the pre-change `sendAccepted`/caller behavior; searched reducer consumers and S15 stale prose. Ran existing accepted-result controls:

```sh
node --test --test-name-pattern='E89|E90|E93|a leave during a draft save|each leave event during a held CC5|a page leave reaches a thread' tests/client/composer.test.mjs tests/client/conversations.test.mjs
```

```text
ℹ tests 20
ℹ suites 0
ℹ pass 20
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
```

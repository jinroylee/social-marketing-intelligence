# S15-R2-L1-1 — A page leave does not upgrade an inactive thread's deferred draft save to keepalive

- Class: `spec-intent`, `behaviour-change` (partial correction of accepted C1).
- Severity: **MAJOR**. Real input: typing, switching threads, pagehide/hidden/navigation and an outstanding CC5 or CC2 are all screen user/transport paths. The failure shown is the request flag; this probe does not claim that a real browser destroyed a page or establish actual data loss.
- Location: `src/smi_review/static/client/conversations.mjs:173` (`pageLeave` dispatches only to `active`); correction consumers at `:162`, `:189` and `:224`; close at `:781` uses the same active-only function.

**Expected:** Contract AC13 requires page-leave saves with `keepalive: true`. Amended AC14 says a leave during a save or send keeps its intent and saves the newest text once that request ends, with keepalive after a page leave. Accepted C1 correction instruction, layer 3: “The follow-up save after a page leave must use `keepalive: true` (AC13).” These requirements cover the pending draft of thread A after the user has selected B.

**Actual:** The thread switch records `leaving: 'thread'` for A. A later page leave dispatches only to B, so A retains the weaker intent. When A's held save finishes, or its held send fails, the corrected post-response paths do send its newer draft, including after `close()`, but pass `keepalive: false`. That omits the specified transport protection precisely when the screen leaves. The correction tests exercise thread leave and page leave separately and miss their sequential combination.

**New evidence relative to decided C1:** Two threads and two successive leave kinds: leave A for B while A's request is pending, then leave the page before A's result returns. This is outside the earlier single-active-thread reproductions. It is also outside the known limit where the browser destroys the page before any script can run: here script runs, receives the result and sends the follow-up, with the wrong flag.

**Reproduction:** `probe-L1-inactive.mjs` copies only the in-tree `tests/client/conversations.test.mjs` setup/transport harness, imports the pinned real modules, then drives these events. For the save cases: type `older` in A, tick 1000 ms to hold CC5, type `newest 초안`, switch to B, trigger the named page leave, release A's old CC5. For the send cases: type `question` in A, hold CC2, switch to B, trigger the leave, return the documented uncertain command outcome. No DB, provider or browser-storage call.

```sh
node /Users/makinarocks/smi-h2/outputs/review/119ac075ccb14310be2238828b2ab0aa/dispatches/S15-r2-review/probe-L1-inactive.mjs
```

Literal output:

```jsonl
{"leave":"pagehide","saves":[{"text":"older","expected_head":3,"keepalive":false},{"text":"newest 초안","expected_head":4,"keepalive":false}]}
{"leave":"hidden","saves":[{"text":"older","expected_head":3,"keepalive":false},{"text":"newest 초안","expected_head":4,"keepalive":false}]}
{"leave":"link","saves":[{"text":"older","expected_head":3,"keepalive":false},{"text":"newest 초안","expected_head":4,"keepalive":false}]}
{"leave":"close","saves":[{"text":"older","expected_head":3,"keepalive":false},{"text":"newest 초안","expected_head":4,"keepalive":false}]}
{"pending":"send","leave":"pagehide","saves":[{"text":"question","expected_head":3,"keepalive":false}]}
{"pending":"send","leave":"hidden","saves":[{"text":"question","expected_head":3,"keepalive":false}]}
{"pending":"send","leave":"link","saves":[{"text":"question","expected_head":3,"keepalive":false}]}
{"pending":"send","leave":"close","saves":[{"text":"question","expected_head":3,"keepalive":false}]}
```

**Instances checked:** `pagehide`, `visibilitychange` to hidden, link click leaving the screen, and `close()`, each after a thread switch, for both a held draft save and a held uncertain send. All eight fail as shown. All use the same `pageLeave` gate; the send-error unlock path and the `draftSaved` path both retain A's thread-only intent. The same gate is also used by a head-conflicted/refused held send. The direct active-thread cases are covered by the existing correction test and pass.

**Other verification:** `node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs`: 59 passed, 0 failed. C3's counted-byte reservation and no-reclassification correction, C4 marked-time loader/projection changes, and C5/C6 changed documentation were inspected against their binding instructions; no additional candidate found. Source status stayed clean. No DB slot requested or used.

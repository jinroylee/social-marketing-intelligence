# S15 round 3 — L1 spec intent

Pinned identity: `/Users/makinarocks/smi-h2/sources/review/34275e8a0c214b2a94772f05c4576b0d/tree`, HEAD `158498aa2c6cfebb90b416acd2b9688802bb00f5`; `git branch --show-current` printed an empty line. Source remained clean (`git status --short`: empty). No database command, full suite, provider call or source write was made.

## S15-R3-L1-1

- Class: `spec-intent`, `composition-order`, `test-gap`.
- Severity: **MAJOR**.
- Location: `src/smi_review/static/client/composer.mjs:181` and `:219`.
- Expected: contract AC14, Draft saves: “one save 1,000 ms after the last input, at most one save in flight, the newest text wins”; E71 specifically includes input during a save followed by `draftSaved`. The objective preserves each thread’s draft.
- Actual: while CC5 is in flight, returning the input to the previously saved text cancels the timer and clears `due`. The successful older CC5 then changes `saved`, but `draftSaved` neither schedules nor performs a save of the newest text. The box and stored draft differ indefinitely until another input/leave. This happens both when clearing an initially empty draft and when undoing back to a non-empty saved draft.
- Real input: ordinary documented typing, deleting/undoing and an asynchronous successful CC5. The probe uses the actual screen, reducer, API adapter and freshness utility, with a held transport response and AC9-conforming stored text/version. No damaged or impossible server state is needed.
- All instances: the shared `input` equality branch and the `draftSaved` no-intent branch affect every thread, both empty and non-empty old saved text; keyboard input and composition-end input use the same dispatch. A leave happens to repair it, so leave-only tests do not cover this failure.
- New evidence relative to accepted findings: R1-C1 covered *leaving* during a save; here there is no leave, failed/lost response, concurrent tab or draft conflict. The correction’s bounded model always types new `aN` strings and does not try returning to `saved` while a save is in flight.

Reproduction (run from the pinned source cwd):

```sh
node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-review/l1-return-to-saved.mjs
```

Literal output:

```jsonl
{"original":"","box":"","serverText":"temporary","posts":["temporary"],"saving":null,"scheduledTimers":false}
{"original":"saved note","box":"saved note","serverText":"temporary","posts":["temporary"],"saving":null,"scheduledTimers":false}
```

The probe loads the original draft, types `temporary`, advances 1,000 ms to start CC5, types the original text while the response is held, releases its successful receipt, then advances another 5,000 ms. Expected: another CC5 with the original/newest text; actual: only `temporary` was saved. The probe is self-contained under OUT and imports only explicit tracked product/test helper modules.

## S15-R3-L1-2

- Class: `spec-intent`, `behaviour-change`.
- Severity: **MINOR** (a rare deletion/expiry race; a later regular freshness read can clear it).
- Location: `src/smi_review/static/client/conversations.mjs:226`–`:227`.
- Expected: contract AC13/S15-G32: when **a CR2 read** returns `deleted`/`expired`, or a command/read returns `conversation_not_found`, clear the thread’s log, composer and sources and show the state’s catalog text. E106 requires clearing at the read that observes deletion.
- Actual: the new dedicated CR2 draft-decision read accepts only a body with an object `draft`. A valid deleted/expired CR2 has `draft: null`, so it becomes `logFailed`; a `conversation_not_found` error does too. Both conflict actions return to the normal conflict UI while the deleted/expired log and local prose remain visible, despite having just observed removal.
- Real input: tab A has a draft conflict, tab B deletes the conversation (or it expires), then A chooses either conflict action. CR2 returns the exact documented AC8 removed envelope. The not-found control is the documented K1 error. This is a new public-reader call path introduced by the round 2 correction; the ordinary freshness CR2 path already handles these values.
- All instances: `readStoredDraft` is shared by `conflictKeepMine`, `conflictLoadSaved`, and the extra read for a save waiting on an unproved send receipt. Its failure classification ignores all `CLEARING` reasons/states, also for threads retained in memory while inactive. The probe reproduces both conflict actions for deleted, expired and not-found responses.
- This is not R2-C7 (stale rail pagination) and not a repeat of a decided finding; it is the new draft reader’s failure to apply AC13’s removal handling.

Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-review/l1-deleted-draft-read.mjs
```

Literal output:

```jsonl
{"action":"load","kind":"deleted","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
{"action":"load","kind":"expired","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
{"action":"load","kind":"not-found","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
{"action":"keep","kind":"deleted","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
{"action":"keep","kind":"expired","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
{"action":"keep","kind":"not-found","cr2":2,"cleared":false,"text":"my note","logPresent":true,"conflictLoad":true}
```

Expected in every line: `cleared: true`, no composer text, no log turn and no conflict action. The first CR2 opens the thread; the second is the fresh read started by the action, with removal already in its response.

## Other probes and review coverage

- Read every staged neutral input, the spec objective, AC1–AC17, E01–E118, REVIEW.md and the edge-case catalog; inspected correction range first, then owner/API/context/client changes in the whole range.
- `node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs`: **76 passed, 0 failed**, including the checked-in bounded reducer exploration, R1 retry/leave cases, R2 observed draft version cases, inactive-thread page leaves, conflict-choice read order and log/standalone AR3 completion/late response/return cases.
- Pure reducer probe: `input(a)`, `draftDue`, `input("")`, `draftSaved(version=1)` returns no effect on `draftSaved`, with `text=""`, `saved="a"`, no save and `due=false`; the screen reproduction above independently confirms the transport consequence.
- Inspected `Candidate.counted_bytes`, `select_context`, send’s context-window producer and `_fix_context`: the 34-byte answer-ID reservation is counted for every unanswered candidate and only cancellation changes included disposition at preparation.
- Used the staged check record and full-suite log as instructed; their recorded guard outcome/full-suite success is not a finding.

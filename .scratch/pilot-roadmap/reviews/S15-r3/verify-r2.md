# S15 round 3 verification

Activation (run first, exact command `pwd && git rev-parse HEAD && git branch --show-current`):

```text
/Users/makinarocks/smi-h2/sources/review/34275e8a0c214b2a94772f05c4576b0d/tree
158498aa2c6cfebb90b416acd2b9688802bb00f5
```

The branch output is empty (detached). HEAD matches the routing note. No source edits, caches, checkout changes, full-suite run, live provider calls, or secret reads. All new artifacts are here. No other agents' reports/votes were read. This verifier does not vote.

## Per accepted item

| Item | Result | Evidence |
|---|---|---|
| R2 C1 (MAJOR) | FIXED | Observed draft pair is enforced in `command`, `flush`, `prove`, `sendAccepted`; CC2's unknown draft uses null; CC5 waits for proof. E112/E113/E117/E118 tests pass; default model checks 665,482 states with B writes and lost requests/responses, no violations. Conflict choices use their own read token. |
| R2 C2 (MAJOR) | FIXED | `researchView` compares answer/state and increments a per-view generation. Log and standalone invoke it on each CR2/CR4 show. E116 and independent standalone older-response-last plus thread leave/return probes pass. |
| R2 C3 (MAJOR) | PARTIAL (binding-scope distinction below) | Every entry in memory receives pageLeave and E115's held CC5/uncertain CC2 paths pass for all four leave kinds. A pending conflict-choice CR2 is another reachable waiting state: its follow-up CC5 uses keepalive false after every leave, in active and inactive threads. Same broad AC13/G20 leave requirement; the accepted C3 instruction specifically enumerates save/send in flight, so voters should assess whether that narrower wording excludes this instance. Original MAJOR retained for the partial class, not lowered. |
| R2 C6 (MINOR, corrected with C1) | FIXED | E114 and E89 duplicate/lost-send tests pass; CR2 empty clears the conflict; another tab's nonempty B preserves the conflict and stored B. |
| R1 C1 (tally BLOCKER / validator MAJOR) | FIXED | Held save plus newer input plus each thread/page leave emits one follow-up save, using the returned version and page keepalive; unchanged/conflict/oversize controls pass. Completion still dispatches after close. |
| R1 C2 (MAJOR) | FIXED | Exact retry waits for CC5, retains ID/body including old draft_version, and empties its own sent draft. Both held/finished CC5 and no-save control pass, with one turn. B's text is not emptied. |

## Remaining C3 instance: conflict-choice read loses page-leave intent

Class: C6 behaviour-change / C2 composition-order. Proposed retained severity: MAJOR, PARTIAL of accepted R2 C3. Real reachable input: textarea input, a second tab's ordinary draft save, the documented Keep mine button, delayed CR2 network response, and pagehide / hidden / leaving link / close. The in-memory model server follows documented AC4/AC9 behavior; it is a simulated transport, not a live browser or provider. This is not a synthetic-only invalid reducer event.

Locations: `src/smi_review/static/client/composer.mjs:271` excludes resolving choices from the leave-intent branch; `:265` flushes a completed Keep mine choice in timer mode. Adapter sites: `conversations.mjs:176` pageLeave dispatches to every memory entry, `:224` readStoredDraft survives inactive/closed views, and `:238` only adds request keepalive when the effect asked for it.

Expected: AC13's page-leave CC5 uses keepalive true; S15-G20 saves on page leave. Once the chosen CR2 has returned and a CC5 can safely start, that save should carry the page-leave intent. Actual: pageLeave returns only cancelSchedule while resolving, losing the intent; logLoaded invokes flush with timer mode and creates a save with keepalive false. This reproduces in all eight combinations: the thread still active or switched to C2, each of pagehide, hidden, leaving link and close. The explicit Keep mine choice authorizes replacing B; the finding concerns delivery semantics of the follow-up save, not unauthorized overwrite.

Scope distinction: accepted C3's narrower sentence requires keepalive for a thread with a save or send in flight. These eight traces instead have the new conflict-choice read in flight. E115's exact prescribed cases are FIXED. This report treats the broader AC13/G20 sentence and the request to check every place/choice as the class boundary; it supplies the narrower interpretation explicitly for blind voters. No assertion of observed browser data loss is made: the literal incorrect keepalive flag is the reproduction.

Reproduction (executable artifact includes the repository test harness preamble and model server, with imports redirected to absolute source paths; source itself unchanged):

```sh
node OUT/verify-ui-probe.mjs
```

`OUT` here is `/Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-review`. Exact literal output:

```text
{"case":"standalone AR3 older response last","gap":"Knowledge gap: Published information is missing","AR3":2,"links":1}
{"case":"thread leave return with old AR3 held","gap":"Knowledge gap: Published information is missing","AR3":2,"links":1}
{"case":"conflict keep mine read then pagehide","inactive":false,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then hidden","inactive":false,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then link","inactive":false,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then close","inactive":false,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then pagehide","inactive":true,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then hidden","inactive":true,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then link","inactive":true,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
{"case":"conflict keep mine read then close","inactive":true,"saves":[[0,"Mine",false],[1,"Mine",false]],"server":"Mine"}
```

Each `saves` row is [expected_head, text, keepalive]. First CC5 gets the expected conflict at version 0; second is the Keep mine save at B's observed version 1. The latter should have true after the leave.

## Checks and exact commands

Focused client command, exit 0 (full literal output in verify-client-tests.log):

```sh
node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs > OUT/verify-client-tests.log 2>&1
```

```text
✔ AC13: an older AR3 response does not replace a newer one, and a turn that comes back shows its research status (4.815959ms)
ℹ tests 76
ℹ suites 0
ℹ pass 76
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 13543.86075
```

Model command, exit 0:

```sh
node --max-old-space-size=4096 tests/client/composer-check.mjs --inputs 2 --sends 2 --bsaves 1 --lost 1 --leaves 1 --pages 1 --polls 1 --acts 0 > OUT/verify-composer-default.log 2>&1
```

```text
{"budget":{"inputs":2,"sends":2,"bsaves":1,"lost":1,"leaves":1,"pages":1,"polls":1,"acts":0},"states":665482,"violations":{}}
```

Additional model command, exit 0:

```sh
node --max-old-space-size=4096 OUT/verify-composer-close.mjs --inputs 2 --sends 2 --bsaves 1 --lost 1 --leaves 0 --pages 0 --polls 0 --acts 1 > OUT/verify-composer-close.log 2>&1
```

This OUT-only copy of the model adds a terminal close action: dispatch pageLeave, disable subsequent user actions/reentry, cancel the view CR2 but retain own draft reads and command callbacks. It uses the actual source reducer. Its safety predicates are the original model's predicates; they do not check keepalive, explaining why the C3 instance above requires the adapter probe.

```text
{"budget":{"inputs":2,"sends":2,"bsaves":1,"lost":1,"leaves":0,"pages":0,"polls":0,"acts":1,"closes":1},"states":68618,"violations":{}}
```

Managed PostgreSQL command, exit 0; executed alone with the parent's exclusive DB-test authorization, now released:

```sh
PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -m pytest -q tests/test_conversations.py::test_ac5_the_send_bound_reserves_the_answer_id_bytes tests/test_conversations.py::test_ac5_preparation_keeps_an_included_member_when_its_answer_id_appears tests/test_conversations.py::test_ac5_preparation_applies_no_byte_bound_again tests/test_conversations.py::test_ac5_s15_g26_a_full_16384_byte_window_keeps_its_members_and_gets_an_answer tests/test_conversations.py::test_ac5_prepare_refuses_a_stored_context_over_the_port_bound_before_any_write --tb=short > OUT/verify-context-db.log 2>&1
```

Literal test output (full wrapper output in verify-context-db.log; run review-20261216124954-26622):

```text
.....                                                                    [100%]
5 passed in 9.21s
```

## All write/transition instances checked

- CC2 writes: only `command` constructs fresh bodies (`composer.mjs:131`), `trySend` reuses retry bodies or waits for CC5, `release` distinguishes exact and fresh sends; adapter sendTurn binds each reducer request ID to its immutable transport handle. When unproved, fresh CC2 uses null. Exact retry remains byte-identical even with an older draft_version.
- CC5 writes: only `save` constructs effects, only `flush` gates them. Timer, leave, send completion, draft completion, proof and Keep mine all go through it. Adapter `saveDraft` maps expectedVersion to expected_head and text to payload without substituting a CC2 version.
- Conflict choices: both request own CR2 with numbered `read`; unrelated/older view reads cannot answer the choice; failure restores both actions. Keep mine flushes against the chosen read's version; load saved replaces local text and cancels scheduled save. Pending-choice page leave is the remaining C3 instance above.
- Input/draftDue before/after send, accepted/duplicate, sendFailed, draftSaved/draftConflict, logLoaded, threadLeave/pageLeave are exercised in all enabled orders by the finite model. Real callback responses occur only for modeled pending requests; duplicate uses sendAccepted with the retained request ID. The client table also covers failed save, head conflict, overlong and unchanged text, both send-failure outcomes, composition and retry while saving.
- State classes reviewed: clean/dirty, timer pending, saving with same/newer text, waiting-send, sending/locked, uncertain retry, conflict, resolving either choice, unproved with/without due/leave intent, stale proof below floor, inactive thread, and closed screen. In-flight commands are serialized; conflict stops saves; returned versions pair with own saved text; page leave upgrades a retained thread intent to page; only callbacks/own reads continue after close. This review found no further issue in those transition gates.
- The request's “every reachable state” has an unbounded text/version/history space. Automated exhaustive evidence is explicitly bounded by the two printed model budgets, not a universal proof over arbitrary-length traces or every possible literal state. Every named event is covered, and the code transition gates/pair families above were inspected beyond the automated bounds. No direct forged callback or impossible-state pair is presented as a real finding.

## AR3, reservation, docs and contract alignment

AR3 has two registration sites, turnView update and openAnswer show, and one generation-checked renderer. Same answer/state makes no new AR3 read; turn finality stops the CR2 poll; final-first and no-further-read controls pass. The tests cover log older-response-last and remove/readd of a turn. Independent probe adds standalone older-response-last and actual thread navigation away/back while the first AR3 is held. All pass with final gap text and exactly one enrichment link. A stale AR3 belonging to a disposed turn writes only to its detached region, not the new turn's region.

At send, Candidate.counted_bytes adds ANSWER_ID_RESERVE=34 exactly when answer_id is None; the actual `Conversations.send` window builds every Candidate through this method and select_context applies the bound newest-first. Cancelled members do not use the budget; answered members already contain the quoted UUID. Stored item_bytes remains the actual size. Preparation omits only cancelled members, fixes answer IDs/digest, and guards the absolute 16,384-byte port before writes/model calls. The five PostgreSQL tests above exercise exact/one-under reserve, already-answered control, multiple unanswered members, later answers, no second byte classification, full-window omission and damaged stored included total. The last damaged-total fixture uses SQL and is synthetic stored corruption, explicitly a defensive check, not a claimed real input failure.

Read binding inputs, including accepted lists, staged contract/constraints/decided, summaries, check JSON, and full-suite summary. AC13/AC14 and E112–E118 match installed code and tests for their exact rows. Read docs/local-review.md draft/research bullets and the client AGENTS.md composer/research paragraphs: they document observed versions, own reads, receipt-conflict recovery, all-memory page leave and known destruction/read-failure limits. The pending-choice keepalive gap is not described as an accepted exception. Documentation makes the broad page-leave rule, while its concrete E115 tests enumerate only pending save/send.

Full-suite evidence is consumed from the staged log (6596 passed) and guard record (valid true, guard-only exit 1, stages not_run) per request. It was not rerun. No browser quality, browser destruction, live service or provider claim is made. No unrelated known R2 C4/C5/C7 issue is reported.

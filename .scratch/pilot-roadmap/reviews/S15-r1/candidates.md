# S15 round 1 candidates

Read-only review; no votes appear in this file.

Eight hunter findings merge to six candidates; the three draft-leave reports are one class. No decided-list item was retained without distinct evidence. Known guard diagnostics, the earlier fixed literal failure, planned snapshots, and the unexecuted human checklist are excluded.

Baseline: `0c17ac1c4cef7995c941dc4943cdbb42b757868c`; reviewed product head: `0c57794b7de2189861dfd3aaf2c3a28e1443f584`; activation HEAD: `ad5dd2d9168dff3f1cd5dd7cdae7e17542cbc51b`. Baseline git-show output is recorded in `baseline-evidence.md`.

| Candidate | Lenses | Primary tag | Proposed severity | PRE-EXISTING |
|---|---|---|---|---|
| C1 | L1, L2, L3 | spec-intent | BLOCKER | no |
| C2 | L1 | spec-intent | MAJOR | no |
| C3 | L3 | composition-order | MAJOR | no |
| C4 | L2 | hostile-input | MINOR | yes |
| C5 | L4 | doc-drift | MINOR | no |
| C6 | L4 | doc-drift | MINOR | no |

# C1 — Leaving during an older draft save loses the newer draft

- Lenses: L1, L2, L3.
- Primary tag: `spec-intent`.
- Proposed severity: BLOCKER.
- PRE-EXISTING: no. composer.mjs and conversations.mjs do not exist at the baseline; git show exits 128 for both.
- Decided-list check: not a decided finding. The evidence below concerns behavior/document text not permitted by a listed decision.

# S15-R1-L1-1 — Leaving during a draft save drops the newer draft

- Class: `spec-intent`, `composition-order`, `test-gap`.
- Location: `src/smi_review/static/client/composer.mjs:198`–202; completion at lines 163–168.
- Input classification: **real**. Type ordinary text, let the 1,000 ms save start, type a replacement while its response is pending, and switch threads or leave before the next save timer fires. Only the response timing is injected; the values and actions are available in the shipped screen.
- Expected: contract AC13/S15-G20 requires a changed draft to save when leaving. AC14 requires the newest text to win with at most one save in flight. S15-A01 requires the correct draft after navigation/restart. A pending older save must not discard the later unsaved text.
- Actual: `canSave` is false while `state.saving` is set, so `threadLeave`/`pageLeave` emits only `cancelSchedule`, without marking the latest text due. The older save's `draftSaved` consequently emits no save. The latest text survives only in page memory; a fresh CR2 after restart returns the older text. Closing the screen also ignores the outstanding save response (`conversations.mjs:216`), so it cannot recover the later draft.
- All instances found: thread switch (`conversations.mjs:665`), `pagehide` (748), hidden `visibilitychange` (749), navigation link click (750, also `leaveLink` at 242–245), and screen `close()` (773) all reach the same failing reducer rule. The mounted-client probe exercised all five. `tests/client/composer.test.mjs:186`–193 checks that no second save starts during a save, but never changes the text during that save and checks its eventual persistence; it therefore passes this data-loss behavior.

Reproduction, mounted production client with a held CC5 response (element-contract stub, no browser claim):

```sh
node /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L1/mounted-leave.mjs
```

Literal output:

```text
thread: saves=[{"text":"first version"}], persisted="first version"
pagehide: saves=[{"text":"first version"}], persisted="first version"
hidden: saves=[{"text":"first version"}], persisted="first version"
navigation: saves=[{"text":"first version"}], persisted="first version"
close: saves=[{"text":"first version"}], persisted="first version"
```

Real PostgreSQL/K1 confirmation uses the production reducer's emitted CC5, then constructs a fresh app and reads CR2. Both probes run with:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 python -m pytest -c /Users/makinarocks/smi-h2/sources/review/c8712ee104a64f9db92f61ca3461c9fc/tree/pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L1/tmp2 -q -s /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L1/test_draft_recovery.py
```

Literal output from `probes-L1/draft-recovery.log`:

```text
leave-during-save: leave_effects=[{"kind": "cancelSchedule"}], completion_effects=[]
leave-during-save: local="latest version", persisted_after_restart="first version"
```

`test_leave_during_save` fails at line 41: `assert saved == 'latest version'`, with `E AssertionError: assert 'first version' == 'latest version'`. No model or provider call is involved.

## Additional duplicate reproduction: L2

# S15-R1-L2-1 — Leaving during a draft save drops the newest text

- Class: `hostile-input` (input/event composition; also C6.10).
- Input classification: **real**. A user types again while an ordinary draft POST is pending, then changes threads or leaves. The probe runs the actual screen, composer reducer, API client and freshness code with a delayed valid save receipt and the repository DOM/clock test harness; it does not replace the reducer or screen.
- Location: `src/smi_review/static/client/composer.mjs:200`; also `:165–168`, `src/smi_review/static/client/conversations.mjs:216`.
- Expected: contract AC14 says that the newest text wins, at most one save is in flight, and `threadLeave`/`pageLeave` save at once. AC13 / S15-G20 require the leave save for navigation, pagehide and visibility hidden, with `keepalive: true` for page leave. A completed older save must not strand newer changed text.
- Actual: `canSave` is false while `saving` is set. Leave therefore only cancels the newer text's scheduled save, without recording a pending leave save. When the older request completes, `draftSaved` sees `due: false` and emits no save or timer. On `close`, the screen additionally discards the completion. Only `first draft` reaches CC5; `newest 초안` never does. A subsequent page load can recover only the older saved draft.
- All instances found: thread switch (`threadLeave`); pagehide; visibilitychange to hidden; navigation-link click; screen close (`pageLeave`). All five share the reducer branch. The latter four also fail to send a keepalive save for the newest text.

Reproduction (the probe file contains the full setup and sequence):

```sh
node /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L2/draft_leave.mjs
```

Literal output:

```text
{"leave":"thread switch","after":"first save resolved + 5000ms","saves":[{"text":"first draft","keepalive":false}]}
{"leave":"pagehide","after":"first save resolved + 5000ms","saves":[{"text":"first draft","keepalive":false}]}
{"leave":"visibility hidden","after":"first save resolved + 5000ms","saves":[{"text":"first draft","keepalive":false}]}
{"leave":"navigation click","after":"first save resolved + 5000ms","saves":[{"text":"first draft","keepalive":false}]}
{"leave":"close","after":"first save resolved + 5000ms","saves":[{"text":"first draft","keepalive":false}]}
```

## Additional duplicate reproduction: L3

# S15-R1-L3-1 — Leaving during a draft save drops the newer pending draft

- Class: composition-order / behaviour-change.
- Location: `src/smi_review/static/client/composer.mjs:200` (with `:163–168`); page-close consequence at `src/smi_review/static/client/conversations.mjs:216`.
- Input classification: **real**. Ordinary text input, a slow successful CC5 response, and switching threads or leaving the page are documented user paths (AC13–AC14, E71 and E95). The probe uses the installed screen, reducer, API client and freshness utility with the repository's DOM/clock helpers and deferred simulated HTTP; it does not inject an impossible reducer state.
- Expected: Contract AC14 says the newest text wins, thread/page leave saves at once, and there is at most one save in flight. AC13 and S15-G20 require a leave save with `keepalive: true` when local text differs from the last saved/loaded text. A successful older save must not discard the pending newer save.
- Actual: Type `older text`, let the 1,000 ms timer start CC5, then type `newest text` and leave before its own 1,000 ms timer fires. `canSave` is false during the existing save, so the leave handler only cancels the newer timer. It neither sets `due` nor retains a leave-save intent. When the first save succeeds, `draftSaved` sees `due == false` and does nothing. The newer text remains only in memory after a thread switch and disappears on a page load; page close also prevents the first response from dispatching any recovery event. The sole HTTP save contains `older text` and is not keepalive.
- Reproduction:

  ```sh
  node /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L3/probe_draft.mjs
  ```

  Literal output (exit 0):

  ```text
  thread-switch draft saves: [{"text":"older text","keepalive":false}]
  page-close draft saves: [{"text":"older text","keepalive":false}]
  ```

  Both variants release the first successful save and advance the real screen's fake clock another 5,000 ms. No `newest text` save appears.
- All instances: the common reducer branch handles both `threadLeave` and `pageLeave`. The screen reaches it from rail/history thread changes (`leaveThread`), external-link clicks, `pagehide`, `visibilitychange` to hidden and `close()`. The page-close variant additionally hits the early `closed` return in `saveDraft`.
- Decided list: no decided finding covers this race.

# C2 — Exact send retry bypasses a draft save in flight

- Lenses: L1.
- Primary tag: `spec-intent`.
- Proposed severity: MAJOR.
- PRE-EXISTING: no. composer.mjs and conversations.mjs do not exist at the baseline; git show exits 128 for both.
- Decided-list check: not a decided finding. The evidence below concerns behavior/document text not permitted by a listed decision.

# S15-R1-L1-2 — An exact resend bypasses the in-flight draft-save wait

- Class: `spec-intent`, `composition-order`, `test-gap`.
- Location: `src/smi_review/static/client/composer.mjs:98`–103; `sendFailed` at 153–155 and `sendAccepted` at 142–148.
- Input classification: **real**. A CC2 fetch has an unknown outcome without reaching the server, the automatic draft save starts, and the user presses Enter again while the CC5 response is pending. A dropped request and a delayed response are normal transport outcomes; the failure seams do not invent stored rows or unsupported inputs.
- Expected: AC14 explicitly says that a send waits for a draft save in flight and uses the new draft version; it also requires an unknown-outcome retry to preserve its request ID/body. E90 requires the sent text not to return as a draft after restart. The retry/draft composition must satisfy both rules rather than bypass the save wait.
- Actual: `sendFailed` schedules a CC5 for the same text, but the exact-retry branch runs before the `state.saving` check. Enter immediately sends the old CC2 while CC5 is still pending. If CC5 has committed version 1 but its response is held, CC2 still carries `draft_version: 0`; the real owner correctly preserves the now-newer draft under AC4. The client then clears the composer and assumes its draft is empty. A restart restores the already-sent question. The stale draft also occurs when CC5's response arrives before the retry, because the frozen retry body still carries version 0.
- All instances found: Enter (`conversations.mjs:405`–409) and the Send button (411) share `trySend`; both bypass the in-flight check for an exact retry. Timer autosave, thread leave-save and page leave-save can supply the overlapping CC5. The ordinary fresh-send branch at `composer.mjs:103` does wait. Existing E89 tests retry immediately before any save starts; E90 tests fresh sends only, so neither exercises this branch combination.

Mounted-client reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L1/mounted-uncertain.mjs
```

Literal output:

```text
mounted-uncertain: sends_before_save_response=2
mounted-uncertain: requests_equal=true
mounted-uncertain: draft_versions=[0,0], saved_texts=["question to send"]
mounted-uncertain: local="", persisted="question to send"
```

Run the managed PostgreSQL command given above. `test_uncertain_send_then_automatic_save` uses the real CC5 and CC2 routes, holds delivery of `draftSaved`, and reopens CR2 through a fresh app. Literal output:

```text
uncertain-send: local="", persisted_after_restart="question to send", turn_count=1
```

It fails at line 71:

```text
>           assert saved == ''
E           AssertionError: assert 'question to send' == ''
E             
E             + question to send
```

The existing focused client tests still pass (`node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs`: 54 tests, 54 pass, 0 fail; `probes-L1/existing-node.log`). The managed reproduction run has 2 failed tests in 1.46 s. The first collection attempt lacked the source pytest configuration and did not execute any test; the corrected command above did. No full suite or live provider call was rerun. Neither finding is on the staged decided list.

## Managed command referenced by this reproduction

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 python -m pytest -c /Users/makinarocks/smi-h2/sources/review/c8712ee104a64f9db92f61ca3461c9fc/tree/pyproject.toml -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L1/tmp2 -q -s /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L1/test_draft_recovery.py
```

# C3 — Preparation reclassifies already included context after answer IDs appear

- Lenses: L3.
- Primary tag: `composition-order`.
- Proposed severity: MAJOR.
- PRE-EXISTING: no. The conversations owner does not exist at the baseline; git show exits 128 for store.py.
- Decided-list check: not a decided finding. The evidence below concerns behavior/document text not permitted by a listed decision.

# S15-R1-L3-2 — Preparing an earlier turn changes already selected follow-up context

- Class: composition-order / behaviour-change.
- Location: `src/smi_assistant/conversations/store.py:400` (selection and overwrite at `:396–408`).
- Input classification: **real**. `max_context_bytes = 49` is inside the documented 0–16,384 range; two accepted turns may exist before preparation, and CC3 can prepare each accepted turn through the public route. The probe uses public CC1–CC3 and CR3, real PostgreSQL and the fixture answer owner; no SQL tampering or source/model stub replaces the owner path.
- Expected: Contract AC5 and S15-Q2 select and record included/omitted context at acceptance using the stored bounds. At preparation, AC5 prescribes changing included members to `cancelled` when cancellation occurred, fixing answer IDs and digesting the remaining included items. It does not prescribe rerunning omission selection because another answer finished. An accepted member's disposition must follow that recorded rule.
- Actual: Acceptance measures a prior unprepared question using `answer_id: null`. `_fix_context` later finds its newly created UUID answer ID and reruns `select_context` with the same byte budget. The 34-byte metadata growth changes an included, uncancelled prior question to `omitted`, and the follow-up loses that human context. In the probe the selected item grows from 49 to 83 bytes solely because turn 1 is prepared between the acceptance and preparation of turn 2. Both prepares return 200, but turn 2's digest becomes the empty-context digest.
- Reproduction (managed wrapper; no full suite):

  ```sh
  /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L3/uv-cache PYTHONPATH=src:tests uv run --locked --no-sync pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L3/pytest-tmp /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L3/test_context_race.py
  ```

  Literal output, wrapper run `review-20261215165700-58279`:

  ```text
  acceptance: {"digest": null, "max_bytes": 49, "max_turns": 10, "members": [{"answer_id": null, "disposition": "included", "input": "Aster", "item_bytes": 49, "ordinal": 1, "position": 1, "reason": null, "turn_id": "c1cee430-3ec2-475e-8e59-451655842b62"}], "older_omitted_count": 0}
  prepare first: 200
  prepare second: 200
  preparation: {"digest": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945", "max_bytes": 49, "max_turns": 10, "members": [{"answer_id": "8f45c1ce-73c2-41b4-8c83-1e33fbbdc820", "disposition": "omitted", "input": "Aster", "item_bytes": 83, "ordinal": 1, "position": 1, "reason": "context_byte_limit", "turn_id": "c1cee430-3ec2-475e-8e59-451655842b62"}], "older_omitted_count": 0}
  E       AssertionError: assert 'omitted' == 'included'
  1 failed, 2 warnings in 7.85s
  ```
- All instances: `_fix_context` is the single preparation path and reclassifies every non-omitted member after looking up current answer IDs. The same change can affect any accepted member or combination whose newly fixed answer IDs consume the remaining recorded byte allowance.
- Decided list: no decided finding permits recomputing omission at preparation.

# C4 — Malformed stored times abort K1 reads and context commands

- Lenses: L2.
- Primary tag: `hostile-input`.
- Proposed severity: MINOR.
- PRE-EXISTING: yes. PARTLY PRE-EXISTING: git show of baseline src/smi_assistant/store.py shows the same unguarded SELECT * fetch in KnowledgeAssistant.read and direct recorded_at/finished_at decoding. Those two answer-time instances predate S15. The question_removed_at column and the K1 consumers/context loaders are new in S15; do not treat those instances as pre-existing. This candidate retains all instances of the class.
- Decided-list check: not a decided finding. The evidence below concerns behavior/document text not permitted by a listed decision.

# S15-R1-L2-2 — Unguarded stored times still abort the new K1 read paths

- Class: `hostile-input` (C3.7).
- Input classification: **synthetic**. Conversations, turns and answers are first created through the real public operations with the simulated model; SQL then changes one stored timestamp. PostgreSQL accepts these timestamps, but no normal documented writer produces them.
- Location: `src/smi_assistant/store.py:208` (`SELECT *` decodes every answer timestamp); new consumers `src/smi_assistant/conversations/store.py:493` and `:656`.
- Expected: contract definition “K1 unreadable value” explicitly covers stored `infinity` / year 10000 times with `{state: "unreadable", code: "k1_value_unreadable"}`. AC8 requires CR3 200 for each turn state; the turn-state definition maps an unreadable answer to `unavailable`. A damaged answer should not make the whole log and both answer reads unavailable at the driver boundary.
- Actual: `marked_loads` protects JSON only. A damaged timestamp raises `psycopg.DataError` while fetching the answer, before projection can return an unreadable value. CR2, CR3 and CR4 all return HTTP 503. This includes the **new S15 `question_removed_at` column**, although readers need only its null/non-null state. `_answer` catches only `EvidenceError`.
- All instances found: `knowledge_answers.recorded_at`, `finished_at`, and `question_removed_at`, each with `infinity` and `10000-01-01 00:00+00`, through CR2, CR3 and CR4. The same raw-time decoding class also remains in the new context loaders: `src/smi_assistant/conversations/store.py:329` and `:392` select a prior turn's `cancelled_at` without the guard used by the turn reader. With SQL `cancelled_at = 'infinity'`, that turn's CR3 returns the unreadable marker, while a subsequent send and a dependent prepare return generic 503.

Reproduction commands actually run (one managed command at a time):

```sh
OUT=/Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -s -q -p no:cacheprovider --basetemp "$OUT/probes-L2/tmp" "$OUT/probes-L2/test_l2_hostile.py"
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -s -q -p no:cacheprovider --basetemp "$OUT/probes-L2/tmp-final" "$OUT/probes-L2/test_l2_hostile.py::test_answer_all_stored_times" "$OUT/probes-L2/test_l2_hostile.py::test_real_filesystem_failure_at_preparation_boundary"
```

The first command ran before the final two tests were added (2 passed). The second ran those two added tests (2 passed). These are observational probes; their exit status does not mean the printed behavior meets the contract. Full literal logs are `probes-L2/hostile.log` and `probes-L2/stored_times_and_fs.log`.

Literal output from the real read paths:

```text
all-answer-time recorded_at infinity CR2/CR3/CR4 [503, 503, 503]
owner exception recorded_at DataError timestamp too large (after year 10K): 'infinity'
all-answer-time recorded_at 10000-01-01 00:00+00 CR2/CR3/CR4 [503, 503, 503]
owner exception recorded_at DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
all-answer-time finished_at infinity CR2/CR3/CR4 [503, 503, 503]
owner exception finished_at DataError timestamp too large (after year 10K): 'infinity'
all-answer-time finished_at 10000-01-01 00:00+00 CR2/CR3/CR4 [503, 503, 503]
owner exception finished_at DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
all-answer-time question_removed_at infinity CR2/CR3/CR4 [503, 503, 503]
owner exception question_removed_at DataError timestamp too large (after year 10K): 'infinity'
all-answer-time question_removed_at 10000-01-01 00:00+00 CR2/CR3/CR4 [503, 503, 503]
owner exception question_removed_at DataError timestamp too large (after year 10K): '10000-01-01 00:00:00+00'
turn time cancelled_at CR3 200 {'state': 'unreadable', 'code': 'k1_value_unreadable'}
send with prior cancelled_at=infinity: {"status": 503, "result": {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}}
prepare with member cancelled_at=infinity: {"status": 503, "result": {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}}
```

No finding above repeats a decided finding.

# C5 — Expiry documentation falsely bounds every returned count by the limit

- Lenses: L4.
- Primary tag: `doc-drift`.
- Proposed severity: MINOR.
- PRE-EXISTING: no. Baseline docs/development.md has no expire-conversations command; the conversation owner/docstring is new. git show of both paths is recorded.
- Decided-list check: not a decided finding. The evidence below concerns behavior/document text not permitted by a listed decision.

## S15-R1-L4-1

- Class: `doc-drift` (C4.1, C4.2, C4.5).
- Locations and all instances: `docs/development.md:448`; `src/smi_assistant/conversations/store.py:219` (public `expire` docstring). Both claim the limit bounds each returned count. Implementation: `src/smi_assistant/conversations/store.py:236`, `:255`, `:260`, `:268`.
- Expected: contract AC10 distinguishes at most N conversations, N remaining drafts and N **orphan** answers. Its `answers` return value includes the answers of removed conversations as well as orphan answers. AC17 and catalog C4 require the operational documentation to agree with that behavior.
- Actual: the operator guide says “`--limit N` (1–10,000) bounds each of the three counts,” and the owner docstring says “bounds each count.” One expired conversation with two answered turns yields `answers: 2` at `limit=1`. The implementation correctly removes both questions atomically with their conversation; the documented bound is false. An operator cannot use the advertised answer-count bound to constrain this work.
- Input classification: real. A user can create and answer two ordinary turns in one thread. SQL only moves the stored expiry date into the past, representing elapsed retention; there is no forged stored shape or unsupported caller.
- Reproduction: `probes-L4/test_contract_drift.py::test_expiry_answer_count` creates and prepares two turns through K1, moves expiry, then calls the public owner `expire(limit=1)`. The managed command below ran both probes. Literal output:

```text
EXPIRY limit=1 result={'conversations': 1, 'drafts': 0, 'answers': 2}
```

- Baseline/decision status: the method and the quoted operator-guide sentence are new in this range. This mismatch is not on `S15-decided.md`; it does not challenge the decided deletion/expiry behavior.

## Probe command and verification limits

After the lead allocated the DB slot, this command ran with the required managed wrapper (run ID `review-20261215170515-71997`):

```bash
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L4/pytest-tmp-2 /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L4/test_contract_drift.py
```

```text
2 passed, 2 warnings in 1.53s
```

The warnings were the disabled cache plugin's unknown `cache_dir` option and an unregistered `clock_sensitive` mark from the imported fixture module. No live provider calls or full-suite rerun occurred.

# C6 — Accepted retrieval ADR omits the query-scope removal exception

- Lenses: L4.
- Primary tag: `doc-drift`.
- Proposed severity: MINOR.
- PRE-EXISTING: no. The ADR sentence exists at the baseline, but the baseline query owner has no remove_question_words operation. The baseline sentence was consistent with the earlier behavior; S15 introduced the contradiction. git show of the ADR and query owner is recorded.
- Decided-list check: not a decided finding. The evidence below concerns behavior/document text not permitted by a listed decision.

## S15-R1-L4-2

- Class: `doc-drift` (C4.1, C4.3).
- Locations and all direct instances: `docs/adr/0024-governed-literal-retrieval.md:35` with its `logical runs` item at `:37`. The new conflicting behavior is implemented at `src/smi_knowledge/queries/store.py:186`–`:187`, called by `src/smi_assistant/store.py:171`.
- Expected: S15-G2 and contract AC10 require deletion and expiry to blank the question words of the saved query. Catalog C4 requires durable docs to state current behavior; repository `AGENTS.md` also requires documentation aligned with changes to persistence and module interfaces. The accepted retrieval ADR needs the S15 exception to its immutability statement, as `docs/knowledge.md:334` and `src/smi_knowledge/queries/AGENTS.md:3` now have.
- Actual: the accepted ADR still says “The immutable query scope pins these items” and lists logical runs without an exception. S15 intentionally changes the saved query's `logical_terms` after CC6. The unchanged query membership/reference does not make the scope's logical runs immutable.
- Input classification: real. A normal question and confirmed deletion through K1, with public `KnowledgeAssistant.read` before and after; no stored-value tamper and no model/provider call are needed.
- Reproduction: `probes-L4/test_contract_drift.py::test_saved_scope_immutability`. Literal output:

```text
SCOPE before={'text': '', 'logical_terms': ['after', 'cushion', 'jiyeon', 'rash']}
DELETE status='deleted'
SCOPE after={'text': '', 'logical_terms': []}
```

- Baseline/decision status: the ADR sentence is also present at the base commit. It became inaccurate when this range introduced question-word removal. `S15-decided.md` decides removal, but does not decide leaving this ADR inconsistent. This finding requests the documented exception, not a change to removal.

## Probe command and verification limits

After the lead allocated the DB slot, this command ran with the required managed wrapper (run ID `review-20261215170515-71997`):

```bash
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L4/pytest-tmp-2 /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L4/test_contract_drift.py
```

```text
2 passed, 2 warnings in 1.53s
```

The warnings were the disabled cache plugin's unknown `cache_dir` option and an unregistered `clock_sensitive` mark from the imported fixture module. No live provider calls or full-suite rerun occurred.

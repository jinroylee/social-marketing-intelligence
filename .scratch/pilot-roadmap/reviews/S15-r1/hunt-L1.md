# S15-R1-L1-1 — Leaving during a draft save drops the newer draft

- Class: `spec-intent`, `composition-order`, `test-gap`.
- Severity: **BLOCKER** (draft data loss after a page load).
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

# S15-R1-L1-2 — An exact resend bypasses the in-flight draft-save wait

- Class: `spec-intent`, `composition-order`, `test-gap`.
- Severity: **MAJOR**.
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

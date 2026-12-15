# S15-R1-L3-1 — Leaving during a draft save drops the newer pending draft

- Class: composition-order / behaviour-change.
- Severity: MAJOR.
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

# S15-R1-L3-2 — Preparing an earlier turn changes already selected follow-up context

- Class: composition-order / behaviour-change.
- Severity: MAJOR.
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

## Other verification and limits

- Read the staged check record: valid, exit 1 at the expected guard; Python and Node stages not run. Read the staged full-suite failure summary: 6,545 passed / 1 failed at the earlier head, the known client-literal issue. No full-suite rerun and no live provider calls.
- Compared all modified pre-existing test hunks against the base and the contract Risk flags. Read changed public callers and the pre-change `answers.request_document`. A pure comparison using the review environment interpreter printed `no-context model request byte-identical: True`.
- Searched tracked docs and planning files for the old table/control counts, retired-form phrases and S15 future/pending wording. Remaining planning-snapshot prose is on the decided list, so it is not reported.
- A direct non-database `uv run --no-sync` pure probe could not select an existing environment and refused to create `.venv` in the read-only source. It was then run successfully with the already provisioned review interpreter. Final `git status --short` was empty.

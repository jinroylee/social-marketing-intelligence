# S22 sign-off preparation report

Goal: prepare the human sign-off of the protected-path changes and of the edits to existing tests of S22 (alert investigation and promotion). I installed no approval. Only the human product owner decides. I did not open, create or write the real trust store.

- Guard base: `1ca76ac785fa34728de4768471ac0b3a241f5586` (the S22 ticket base).
- Code head of the review: `65f60f369d5c0f57555bc8f68e8e3cf04aedcea4`. Product code is unchanged after it.
- Sign-off head: `4daf748fb05e375a93d1c20d00dddacedb2e85ce` on `integration/pilot-roadmap-b`, not pushed. It holds coord at no point (decision S22-D5: no merge, fast-forward or rebase).
- Commits after `65f60f36`: `83ea2d2f` (S23 gap merge, scratch only), `19fcb66f` (the new lost-check tests, step 5), `4daf748f` (sign-off scripts and mutation proof, scratch only). This report is committed after the sign-off head, and it is scratch only.
- `<git-common-dir>`: `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git`. The trust store is `<git-common-dir>/h1-trust/context.json`.

## Read this first

1. **The guard reports 93 diagnostics on 21 paths:** 55 ASSERTION_CHANGE, 32 TEST_CHANGE, 5 PROTECTED_CHANGE and 1 EXCEPTION_GUARD_CHANGE. These are the same counts as the S22-r1corr record. No other rule or path appears. The new tests of step 5 add no finding.
2. **The guard does not report the CLAUDE.md links or any tool file.** It reports 5 AGENTS.md files and 16 test files. The manifest covers exactly these 21 paths. The new `CLAUDE.md` symlinks of `src/smi_monitoring/context` and `src/smi_monitoring/promotion` are not in the guard output, so they are not in the manifest.
3. **Three display facts of the old pages had no test in the new views.** They are a native ID with markup characters shown as text, a capture text with markup characters shown as text, and the uncertainty sentence that denies a cause. Three new tests in `tests/test_s22_lost_checks.py` now prove them. A mutation makes each one fail. See "Lost checks".
4. **Six old facts are dropped by a decision of the contract.** No equal fact exists in the new screen for them. See "Dropped facts". The coordinator shows them to the owner.
5. **The wording of the uncertainty sentence changed more than the old test checked.** The old page said: "Co-occurrence establishes neither causation nor entity equivalence. No complete market coverage, verified controversy, semantic relevance or change explanation …". The new text (`investigation.uncertainty.literal_context_only`) says: "It does not prove a cause of the alert, a sentiment or a change over time." The old test checked only the word "causation". Parity row P45 maps the old sentence to the new text. I did not change it. It is an observation for the owner.
6. **Known issues V1 to V4 stay open** (`reviews/S22-known-issues.md`). I did not fix them.

## Approval request

- Approval commit: `1c48f078c1267496a7c35547417f8aaa49bc3214` on the local branch `approval/S22-signoff-2026-12-26`. Its parent is the sign-off head `4daf748f`. It is not pushed. It adds only `tools/check_approvals.json`. I made it with Git plumbing and a temporary index (`S22-signoff-prep-evidence/make_approval.sh`). The branch of my worktree did not change.
- Manifest path: `tools/check_approvals.json` in the approval commit. Evidence copy: `S22-signoff-prep-evidence/check_approvals.json`.
- Manifest SHA-256: `313f68cd4970f5fcc0c54341df547b192dc5f7c3b3590d8c85610fa93dd22d13` (the same as the hash of the blob in the approval commit).
- Schema: `schema_version` 1, one approvals entry, `ticket` `S22`, `base_sha` `1ca76ac785fa34728de4768471ac0b3a241f5586`. Hashes and modes come from the Git objects of the base and the sign-off head (`build_manifest.py`). There are no wildcards.

| Path | Rules (diagnostic counts) |
|---|---|
| `src/smi_knowledge/queries/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_monitoring/context/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_monitoring/promotion/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_review/AGENTS.md` | PROTECTED_CHANGE (1) |
| `src/smi_review/static/client/AGENTS.md` | PROTECTED_CHANGE (1) |
| `tests/client/monitoring.test.mjs` | ASSERTION_CHANGE (2), TEST_CHANGE (1) |
| `tests/test_alert_investigations.py` | ASSERTION_CHANGE (7), TEST_CHANGE (1) |
| `tests/test_decisions_commands.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) |
| `tests/test_graph_screen.py` | TEST_CHANGE (1) |
| `tests/test_live_recent.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_monitoring_promotion.py` | ASSERTION_CHANGE (14), TEST_CHANGE (2) |
| `tests/test_quantitative_alerts.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) |
| `tests/test_recent_monitoring.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) |
| `tests/test_s19_live_semantic.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_s20_docs.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_s20_monitoring_limits.py` | ASSERTION_CHANGE (1), TEST_CHANGE (1) |
| `tests/test_s20_recent_owner.py` | ASSERTION_CHANGE (4), TEST_CHANGE (6) |
| `tests/test_s20_retirement.py` | ASSERTION_CHANGE (12), EXCEPTION_GUARD_CHANGE (1), TEST_CHANGE (9) |
| `tests/test_s21_history_routes.py` | ASSERTION_CHANGE (2), TEST_CHANGE (2) |
| `tests/test_semantic_alerts.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) |
| `tests/test_task_reads_http.py` | ASSERTION_CHANGE (2), TEST_CHANGE (1) |

Totals: 21 paths, 93 diagnostics.

### The JSON object for the trust store

The human adds this object to `approvals` in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json`. The existing entries stay.

```json
{"approval_commit": "1c48f078c1267496a7c35547417f8aaa49bc3214", "manifest_sha256": "313f68cd4970f5fcc0c54341df547b192dc5f7c3b3590d8c85610fa93dd22d13", "decision_id": "S22-signoff-2026-12-26"}
```

## Synthetic verification

`S22-signoff-prep-evidence/synthetic_verify.sh` clones the worktree into the session scratchpad. The clone has its own git-common-dir, and the script refuses to run if that directory is the real one. The guard runs with `--repo <clone> --base 1ca76ac7… --head 4daf748f…`. Output (`synthetic-verification.log`):

```
== case 1: synthetic context absent (no S22 approval)
diagnostics: 93   (55 ASSERTION_CHANGE, 1 EXCEPTION_GUARD_CHANGE, 5 PROTECTED_CHANGE, 32 TEST_CHANGE)
exit=1
== case 2: synthetic context with the S22 approval
{"schema_version": 1, "approvals": [{"approval_commit": "1c48f078c1267496a7c35547417f8aaa49bc3214", "manifest_sha256": "313f68cd4970f5fcc0c54341df547b192dc5f7c3b3590d8c85610fa93dd22d13", "decision_id": "S22-signoff-2026-12-26"}], "revoked": []}
diagnostics: 0
exit=0
== case 3: synthetic context with the S22 decision_id revoked
diagnostics: 93   (55 ASSERTION_CHANGE, 1 EXCEPTION_GUARD_CHANGE, 5 PROTECTED_CHANGE, 32 TEST_CHANGE)
exit=1
case 3 PROTECTED_CHANGE paths:
src/smi_knowledge/queries/AGENTS.md
src/smi_monitoring/context/AGENTS.md
src/smi_monitoring/promotion/AGENTS.md
src/smi_review/AGENTS.md
src/smi_review/static/client/AGENTS.md
```

The PROTECTED_CHANGE paths of case 3 are exactly the five protected paths of the manifest. The guard logs of case 1 and case 3 are `guard-head.log` and `guard-revoked.log`.

## The test changes, by entry of the S22 contract table

Source: `git diff 1ca76ac785fa34728de4768471ac0b3a241f5586 HEAD -- tests`, existing files only. Line numbers are at the sign-off head. Kinds: R = route-call change, X = text-source change, S = expected status or code change, C = count or set edit, O = something else.

| Entry | File and head lines | Kinds | What changed |
|---|---|---|---|
| 1 | `test_decisions_commands.py:416-419, 435-436` | C | A new set `S22_ROUTES` of the six M2 routes joins the route count and the route union. |
| 2 | `test_graph_screen.py:479` | C | `STATIC_FILES` gets the three new client modules. |
| 3 | `test_task_reads_http.py:485, 489` | C | The count of `compose_governed` calls goes from 9 to 10, and the path set gets `smi_review/investigation_reads.py`. |
| 4 | `test_alert_investigations.py:94-99, 106-136` | R, X, S, O | The form POST becomes IC1 (JSON), and the saved page becomes IR2. Forged keys give 400 in place of 422. The save gives 200 `recorded` in place of 303, and the resend gives `duplicate` in place of the same `Location`. The page texts become IR2 data (alert, dependencies, knowledge members, native ID, dates, uncertainty code). New checks: no row is written by a refused request, and the shell page holds no source value. |
| 5 | `test_monitoring_promotion.py:162-240` | R, X, S, O | The form POST `/promote` becomes IC2 `/promotions`. The result page becomes IR3 and IR4, and the window page becomes MR5. Forged keys give 400 in place of 422, and a bad CSRF token gives 403 in place of 422. A new check: a missing token gives 403. Origin 403 stays. The save gives 200 `recorded`, and the resend gives `duplicate`. The restarted server without the operator flag gives 503 `monitoring_operator_required` in place of 422. New checks: no row is written by a refused request, and IR3 offers no promotion without the flag. |
| 6 | `test_monitoring_promotion.py:333-356` | R, S | The form POST becomes IC2. 303 becomes 200 `recorded`. The zero-call assertion stays. |
| 7 | `test_quantitative_alerts.py:104, 132-138` | R, X | The alert page becomes IR1 (`current_support` `unavailable`, no source text, no counts). The window page becomes MR5 (body text `A cushion <sample>`). The context tables are migrated for IR1. |
| 8 | `test_quantitative_alerts.py:145, 178-184` | R, X | The alert page `unavailable` check moves to the inbox page. IR1 gives `current_support` `unavailable` and the assessment ID. The MR8 page check stays. |
| 9 | `test_semantic_alerts.py:280, 330-340` | R, X | The loop over the inbox and the alert page is split. The inbox keeps both checks. The alert page keeps `quality_concern` not in page. `unavailable` comes from IR1. |
| 10 | `test_live_recent.py:296-300` | R, X | The window page becomes the shell. The capture text comes from MR5. A new check: no secret in MR5. |
| 11 | `test_recent_monitoring.py:243-245, 263-266` | R, X | The window page becomes the shell, with no source text. The existing MR5 lines above it already check the text and `market_coverage` `unknown`. After the restart, `source_retention_unavailable` comes from the MR5 member state, with a null body. |
| 12 | `test_s19_live_semantic.py:366, 372-375` | R | `semantic_views.detail(...)` becomes the `limitations` of MR8. |
| 13 | `test_s20_retirement.py:73-75` | O | The test checked that five kept view functions exist. It now checks that the four view modules do not exist (AC15). |
| 14 | `test_s20_retirement.py:92-99` | X | The two page sentences become the MR8 `comparison` objects, with `count_bound` `exact` and `lower_bound`. The inbox lines stay. |
| 15 | `test_s20_retirement.py:105-111` | R, X | "Capture detail" twice and the button text become the two MR5 texts and the IR3 offer `promote_captures`. |
| 16 | `test_s20_docs.py:75-76` | C | The table of English pages goes from 11 routes to 3. |
| 17 | `tests/client/monitoring.test.mjs:488-510` | X, O | The test name changes. `/in English/` becomes the exact new link texts. New checks: a Ctrl-click keeps the browser default; a plain click adds one history entry, loads no page and moves the focus to the view heading. |
| 18 | `test_s20_monitoring_limits.py:203` | C | 16 routes become 22. |
| 19 | `test_s20_recent_owner.py:9, 14, 16, 324-334, 351-354, 363-366` | R, X, S | The import of `recent_views` goes. The 5,000-digit integer: the page check becomes MR5 with the unreadable marker, `requests` 1 and two members. The `infinity` times: `<dd>infinity</dd>` twice becomes two unreadable markers in MR5. The damaged capture documents: "Capture detail" twice becomes two MR5 members with their observation IDs, with no `DAMAGED`. |
| 20 | `test_s20_retirement.py:3-6, 14-16, 116-145, 150-161, 168-197` | R, X, S | The fixture also returns the receipts. A new helper reads MR5, MR8, IR1 and IR2. C3: the count of "Assess volume" links becomes the topic key of each shown window (1, 2, 1) and the investigation alert. C4: the digits on the pages become the unreadable marker in the reads; the `infinity` texts become unreadable markers of `recorded_at`, `limitations` and `captured_at`. The inbox checks stay. |
| 21 | `test_s20_retirement.py:206-214` | S, O | The `infinity` write moves after the first promotion. The second promotion raises `StateUnreadable` in place of `EvidenceError('invalid_recent_x_time')`. The digest check stays. This is the EXCEPTION_GUARD_CHANGE. |
| 22 | `test_s21_history_routes.py:2, 19, 26-28` | C, R, X | `import re` goes. 16 routes become 22. `'<form' in page` becomes the shell marker. The topic link becomes the MR5 `topic_key` `cushion`. |
| docstring | `test_s20_retirement.py:1-4` | O | The module docstring gets one sentence about S22 AC15. It changes no assertion. |

### Expected results that changed (old value to new value)

| Entry | Old | New |
|---|---|---|
| 1 | route union without S22 | route union with `S22_ROUTES` (+6) |
| 2 | `STATIC_FILES` without the M2 modules | with `investigation-form.mjs`, `investigation.mjs`, `investigation-display.mjs` |
| 3 | 9 `compose_governed` calls | 10 |
| 4, 5 | forged key: 422 `invalid_form` | 400, reason null for `actor_id`, else `invalid_monitoring_request` |
| 4, 5 | save: 303; resend: the same `Location` | 200 `recorded`; resend 200 `duplicate` with the same data |
| 5 | bad CSRF token: 422 | 403 |
| 5 | restarted server without the operator flag: 422 | 503 `monitoring_operator_required` |
| 6 | 303 | 200 `recorded` |
| 13 | five kept view functions are callable | the four view modules do not exist |
| 14 | page sentences "Scoped sample: 2 → 8 …" and "2 → at least 10 …" | MR8 `comparison` objects with `count_bound` `exact` and `lower_bound` |
| 16 | 11 English page routes | 3 |
| 17 | link texts match `/in English/` | `Select captures for promotion`; `Investigate with existing knowledge` |
| 18, 22 | 16 `/monitoring` routes | 22 |
| 19, 20 | the 5,000 digits show on the page | the unreadable marker `{"state":"unreadable","code":"monitoring_value_unreadable"}` |
| 19, 20 | `infinity` shows on the page | the unreadable marker |
| 20 | link "Assess volume" to `/monitoring/topics/cushion` | topic key `cushion` of each shown window (the view link is `monitoring.window.topicLink`, parity P04 and P98) |
| 21 | `EvidenceError` `invalid_recent_x_time` | `StateUnreadable` (IC2: 409 `monitoring_state_unreadable`) |
| 22 | `'<form' in page` | `'<section data-monitoring ' in page` |

### Base assertions that are removed, weakened or made empty

I checked each changed line of the 22 entries. No assertion is made empty. The old page assertions are replaced by assertions on the reads, and most of these are stronger (exact values in place of a text match). These base checks have no equal assertion in the edited test:

| Old assertion (entry) | Where the fact is now |
|---|---|
| `'Recent monitoring evidence' in page and 'Existing KB context' in page and 'Derived explanation' in page` (4) | parity rows P47, P49 and P41, with place checks in `tests/client/investigation-parity.test.mjs` |
| `'cushion-&lt;unsafe&gt;' in page and 'cushion-<unsafe>' not in page` (4) | **new test** `test_the_investigation_view_shows_a_native_id_with_markup_as_text` |
| `'2026-10-01' in page and '2026-10-28' in page and 'causation' in page` (4) | the dates: IR2 data in the edited test; "causation": **new test** `test_the_uncertainty_text_denies_a_cause_in_both_languages` (and P45) |
| `'invalid_form' in page and 'browser-context' in page` (4) | partly carried: the refused requests leave the request ID free (the edited test, lines 121-127), and the selection stays (P37). The echo of the request ID is dropped (D4) |
| `'Promote selected' in html` (5) | P16 place check |
| `fields.get('selected', []) == []` (5) | P15 place check (no checkbox is checked at first; empty selection) |
| `'Knowledge publication' in html` (5) | P78 place check; IR4 `publication_id` in the edited test |
| `'A cushion &lt;sample&gt;' in …` (7, 11) | **new test** `test_the_window_view_shows_a_capture_text_with_markup_as_text` |
| `'Market coverage: unknown' in html` (11) | MR5 `market_coverage` in the same test; P06 place check |
| `'source_retention_unavailable' in html` (11) | MR5 member state in the edited test; P14 place check |
| `'<p>Scoped sample: … </p>'` sentences and `'at least' not in pages['exact']` (14) | MR8 `count_bound` in the edited test; P88 place check |
| `page.count('Capture detail') == 2` (15, 19) | MR5 members with their IDs; P20 place check |
| `<a href="…">Assess volume</a>` counts (20) | topic keys in the edited test; P04 and P98 place checks |
| `'href="/monitoring/topics/cushion"'` (22) | MR5 `topic_key` (S22-Q1) and entry 20 |
| the digits, `infinity`, the kept functions, the English link texts, the promotion beside a damaged capture | dropped (D1 to D6) |

## Lost checks

New file `tests/test_s22_lost_checks.py` (3 tests) runs the new script `tests/client/investigation-lost-checks.mjs`. The script mounts the M2 views over the recorded M2 answers (`tests/fixtures/s22/m2.json`) in the element stub, which has no markup parser. The expected values are literals.

| Test | Old fact (entry) | Proof |
|---|---|---|
| `test_the_investigation_view_shows_a_native_id_with_markup_as_text` | the saved page showed `cushion-&lt;unsafe&gt;` (4) | IR2 with the native ID `cushion-<unsafe>`: exactly one text node is `cushion-<unsafe>`, and there is no `UNSAFE` element |
| `test_the_window_view_shows_a_capture_text_with_markup_as_text` | the window page showed `A cushion &lt;sample&gt;` (7, 11) | the four capture texts of the window view are `A cushion <sample>`, equal to MR5; there is no `SAMPLE` element |
| `test_the_uncertainty_text_denies_a_cause_in_both_languages` | the saved page said "causation" (4) | EN holds "It does not prove a cause of the alert"; KO holds "알림의 원인" and ends with "증명하지 않습니다." |

Mutation proof (`S22-signoff-prep-evidence/mutation-proof.log`; each mutation was reverted with `git checkout`):

- Mutation 1: the text sinks of `monitoring.mjs` and `investigation.mjs` escape `<` and `>` a second time. Result: the two markup tests fail, 1 passed.
- Mutation 2: the EN uncertainty text says "a link to the alert" in place of "a cause of the alert". Result: the uncertainty test fails, 2 passed.
- After the revert: 3 passed.

No new test showed a product defect.

## Dropped facts

No equal fact exists in the new screen. Each row gives the exact old words and the contract row or decision.

| # | Old assertion (exact words) | File (entry) | Contract row or decision |
|---|---|---|---|
| D1 | `assert '9' * 5000 in recent_views.window(window)`; `assert status == 200 and '9' * 5000 in page`; `assert status == 200 and ('9' * 5000 in page) is (path != '/inbox'), path` | `test_s20_recent_owner.py` (19), `test_s20_retirement.py` (20) | AC8: "A damaged stored value never gives 500 or 503. The field shows the unreadable marker, and the other fields stay." The view shows `monitoring.value.unreadable` (`investigation-display.test.mjs` E46). The digits are not shown. |
| D2 | `assert recent_views.window(window).count('<dd>infinity</dd>') == 2`; `assert ('infinity' if path != '/inbox' else '&lt;unreadable stored json&gt;') in page, path` (the part for the pages; the inbox part stays) | `test_s20_recent_owner.py` (19), `test_s20_retirement.py` (20) | AC8, as D1. The text `infinity` is not shown. |
| D3 | `kept = (recent_views.observation, recent_views.window, recent_views.promotion_result, alert_views.detail, semantic_views.detail)` and `assert len(kept) == 5 and all(callable(function) for function in kept)` | `test_s20_retirement.py` (13) | AC15 and S22-Q1: the five English pages are retired, so their view functions are gone. |
| D4 | `assert status == 422 and 'invalid_form' in page and 'browser-context' in page` (the echo of the request ID) | `test_alert_investigations.py` (4) | Parity P37 and P83: the hidden request ID becomes the client command envelope. The reason and the selection stay (P37). A new command has a new request ID, and a resend keeps it (P18). |
| D5 | `assert.match(EN.t('monitoring.window.promoteLink'), /in English/)` and `assert.match(EN.t('monitoring.alert.investigateLink'), /in English/)` | `tests/client/monitoring.test.mjs` (17) | Parity P82: the English notice is dropped, because M2 has EN and KO text. |
| D6 | `promotion.promote(window['window_id'], (first,), OPERATOR, request_id='digits')` gives `published` after the other capture got `captured_at` `infinity`; `assert str(refused.value) == 'invalid_recent_x_time' and digest(recent.db) == before` | `test_s20_retirement.py` (21) | S22-G6 (AC6): IC2 refuses with 409 `monitoring_state_unreadable` when any capture of the window is damaged, also when it is not selected. The digest check stays. |

## Checks at the sign-off head

All checks ran at `4daf748f`. Python 3.13.9. Each database command ran through `dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB`.

| Check | Result |
|---|---|
| ruff (`ruff check`, changed files) | passed |
| mypy (the 9 changed files under `src/` and `tools/`, as the types stage does) | passed. Note: mypy on all changed Python files also reports 2 errors in `tests/fixtures/s22/make_legacy.py:86` (return type `str \| None`). That file is outside the types stage. |
| lint-imports | 11 contracts kept, 0 broken |
| `tools/check_docs.py` | passed |
| `tools/check_client.py` | passed (4367 keys, 1666 references) |
| Node stage (`node --test` over all `tests/client/*.test.mjs`) | exit 0: 973 tests, 973 pass, 0 fail, 0 cancelled, 0 skipped (2505 s) |
| Recorder `check_record.py --base 1ca76ac7… --label S22-signoff` | exit 1, `CHECK_FAILED` at the guard stage with the 93 expected diagnostics (no approval is installed). Record: `.scratch/pilot-roadmap/harness/check-records/4daf748fb05e-1798239223960133000-6060b0795f1148939a4dc90231e720e5.json`. The recorder must run again after the human installs the approval. |
| Full serial pytest (one run, 07:54 to 09:57 KST) | 2 failed, 8809 passed, 32 errors (7398 s) |

### The failures of the full run

All 34 problems are lost database connections: `psycopg.OperationalError: … port 6543 failed: server closed the connection unexpectedly`. They are in 3 files: `test_decisions_regeneration.py` (1 failed, 1 error at teardown), `test_discovery_rows.py` (1 failed, 6 errors) and `test_workspace_inspector.py` (25 errors). The 503 of `test_b3_r15…` comes from the same lost connection. S22 changes none of these files and nothing under `src/smi_tasks` (`git diff --stat 1ca76ac7 HEAD` is empty for them). The two known S12 failures at the base did not occur in this run.

Reruns:

| Run | Result |
|---|---|
| The 3 files together | `test_decisions_regeneration.py` passed. 1 failed, 96 passed, 94 errors: all lost connections, after `test_discovery_rows.py:172` |
| `test_discovery_rows.py` alone | 1 failed, 22 passed, 6 errors: lost connection at line 172 (`test_e12_e19…`), then at the next tests |
| `test_workspace_inspector.py` alone | 1 failed, 149 passed, 1 error: lost connection in `test_index_order_ties_union_metamorphic_and_cap` |
| `test_index_order_ties_union_metamorphic_and_cap` alone | 1 passed (3 s) |
| `test_e12_e19_the_owner_maximum_document_with_full_history_fits_and_every_listed_version_reads` alone | 1 passed (529 s) |

Every test of the 3 files passed in at least one run. `test_e12_e19…` calls `configure` 198 times, and each call opens many short connections. The S21-S26 record lost the connection at the same line (`S21-S26-final-record-report.md`). I infer that this load makes the Docker forwarder on port 6543 close connections. I did not prove it.

## Files

- New test files: `tests/test_s22_lost_checks.py`, `tests/client/investigation-lost-checks.mjs`.
- Evidence: `.scratch/pilot-roadmap/implementor/S22-signoff-prep-evidence/` (`build_manifest.py`, `make_approval.sh`, `synthetic_verify.sh`, `check_approvals.json`, `guard-head.log`, `guard-revoked.log`, `synthetic-verification.log`, `mutation-proof.log`, `pytest-summary.log`).
- No product code, existing test, tool or protected file changed.

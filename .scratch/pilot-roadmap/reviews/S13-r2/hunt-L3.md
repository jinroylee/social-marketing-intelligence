FINAL
# S13 round 2 — hunter L3 (composition and regression)

Review head 002bceb (product code = 4f79402). Probes and logs: hunt-L3-work/.

## S13-R2-L3-1 — TR2 answers 503 for a completed campaign-discovery task whose stored scope has a wrong type
- Class tag: composition-order (TR2 composes `CompletionInbox.read_task`, which still raises for the value that the shared reader now tolerates); catalog C3.7 / S13-G20.
- Severity: MINOR (synthetic input: SQL tamper only).
- Input: synthetic (SQL tamper of `acquisition_tasks.scope`).
- PRE-EXISTING: no. TR2 is new in S13. At the ticket base `AcquisitionTasks.read` itself raised for a scalar scope; the round-1 fix (C5) made `read` return `scope={}`, and TR2 then reaches `CompletionInbox._view`, which indexes `task['scope']['campaign_id']` (unchanged line, present at base as line 89).
- file:line: src/smi_tasks/status.py:285 (TR2 calls `CompletionInbox.read_task` for every task with an outcome); src/smi_tasks/notifications/store.py:89 (`task['scope']['campaign_id']`, `task['scope']['shortlist_id']` for `scope_version == 'campaign-coverage-discovery-v1'`).
- Expected: AC4 last bullet and S13-G20 / S13-R1-C56: "A stored JSON value of a wrong type ... reads as ... the unreadable value ... TR2 answers HTTP 200." The round-1 fix test `test_e71_wrong_type_task_row_values_keep_the_reads_at_200` covers only the F13 supplied-reference task (`campaign-offline-v1`), not the S12 R5 campaign-discovery origin that AC1/E09 list as one of the four admission origins.
- Actual: TR2 gives HTTP 503 `unavailable` (KeyError `campaign_id` inside the owner `status`), while TR1, TR3 and TR4 of the same task give 200 and `AcquisitionTasks.read` returns.
- Reproduction: probe hunt-L3-work/probes/test_probe_l3_discovery.py (F12-tiktok `completed_offer`, then `UPDATE acquisition_tasks SET scope=<value>::jsonb`), run under the managed DB lock (run review-20261210073031-16995), log hunt-L3-work/probe1.log:
  ```
  BEFORE TR2 200 {'event_id': '8a3e23c3-...', 'regeneration_offered': True}
  VALUE "text" PATH /tasks/85891486-... STATUS 503 {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
  VALUE "text" PATH /tasks/85891486-.../lineage?synthetic=true STATUS 200 null
  VALUE "text" PATH /tasks/85891486-.../events STATUS 200 null
  VALUE "text" owner read OK
  VALUE "text" owner status RAISED KeyError KeyError('campaign_id')
  VALUE 12 ... /tasks/<id> STATUS 503 ... owner status RAISED KeyError KeyError('campaign_id')
  VALUE [] ... /tasks/<id> STATUS 503 ... owner status RAISED KeyError KeyError('campaign_id')
  VALUE None (control, no tamper) ... /tasks/<id> STATUS 200 ... owner status OK
  ```
- All instances of the class: the same KeyError is reached for an object scope that lacks `campaign_id` or `shortlist_id`. `CompletionInbox.read_task` is called by TR2 only for a task with a stored outcome, so only finished discovery tasks are affected. T1 then shows the error text instead of the task (`withhold`). No other S13 read composes `CompletionInbox`.

## S13-R2-L3-2 — TR2 `supplementation.status` reads a key that the producer never writes, so the supplementation choice is null for every real task
- Class tag: behaviour-change (AC12 parity: a fact of the retired task page is lost) and composition (projection key vs producer key); doc-drift instances below.
- Severity: MAJOR (real input; AC12 names `supplementation` as a fact of the old `/tasks/{id}` page that TR2 and T1 must carry "with an equal value (or its closed projection)"). If the lead judges a live profile-supplementation task a rare input, MINOR.
- Input: real (the producer `ProfileSupplementation._save`/`_stop` through `OfflineTaskWorker.run_one`, the path of tests/test_supplementation.py).
- PRE-EXISTING: no (TR2 and `status._supplementation` are new in S13; the retired page showed the whole stored object).
- New evidence versus the decided list: S13-decided.md says the TR2 `supplementation.status` and `reason` projections "keep their earlier shape" (a hostile-value shape note). This finding is not about shape: on untampered real data the key `status` does not exist, so the value is always null.
- file:line: src/smi_tasks/status.py:243-251 (`'status': value.get('status') if isinstance(value.get('status'), str) else None`). The producer writes `state` (`selected`, `returned`, `completed`, `stopped`) and `decision` (`retrieve`, `stop`), never `status`: src/smi_tasks/supplementation/__init__.py:65, 143-145, 207, 226. T1 renders it at src/smi_review/static/client/tasks.mjs:462 (`task.supplementation.status`).
- Expected: AC12 parity list "the old `/tasks/{id}` page (... supplementation)"; docs/local-review.md:406 "Task detail shows the durable selection or stop reason, the known source outcome and the current health of supplementary support"; src/smi_review/AGENTS.md:47 "Render the persisted choice, source outcome and current support health". The retired page (base src/smi_review/task_views.py `detail`) printed the whole stored object, including `state`, `decision` and `source_outcome`.
- Actual: TR2 gives `status: None` for every real supplementation; `decision`, `state` and `source_outcome` are in no S13 read (TR2 keeps only `status`, `reason`, `current_support_count`, `available_count`; TR4 has no supplementation). T1 shows "Status: <empty value>". The Node stub test tests/client/tasks.test.mjs:309 feeds `status: 'not_requested'`, a value that no producer writes, so it passes on the wrong projection; the migrated HTTP test tests/test_supplementation.py:139 asserts only `field_observed` (the reason).
- Reproduction: probe hunt-L3-work/probes/test_probe_l3_supplementation.py (helpers of tests/test_supplementation.py; fake HTTP boundary only, no live call), managed DB lock, log hunt-L3-work/probe2.log:
  ```
  COMPLETED STORED state= completed decision= retrieve reason= field_observed has status key: False
  COMPLETED TR2 supplementation = {'status': None, 'reason': 'field_observed', 'current_support_count': 1, 'available_count': 1}
  STOPPED STORED state= stopped decision= retrieve reason= source_failure has status key: False
  STOPPED TR2 supplementation = {'status': None, 'reason': 'source_failure', 'current_support_count': 0, 'available_count': 0}
  2 passed
  ```
- All instances: TR2 `supplementation.status` (always null); the lost facts `state`, `decision`, `source_outcome`; doc sentences that the change makes stale: docs/local-review.md:406 ("durable selection ... known source outcome") and src/smi_review/AGENTS.md:47 ("Render the persisted choice, source outcome ..."); both unchanged from the base.

## S13-R2-L3-3 — Stale prose: the task details no longer show the discovery freshness, policy, query/processing context or capture metadata (MINOR, doc-drift)
- Class tag: doc-drift (stale prose; catalog C4.1/C4.4).
- Severity: MINOR (doc drift that misstates behaviour).
- Input: real (any discovery task; the statement is about the screen).
- PRE-EXISTING: no. The sentence is unchanged from the base (base docs/local-review.md:407) and was true for the retired page, which printed the whole `discovery_history` object (`freshness`, `policy`, `query_scope`, `retrieval_context`, `captures`). S13 retired that page, so the change makes the sentence false.
- file:line: docs/local-review.md:401.
- Expected (AC14, E54/E56 class; v2.1 section 4.1): docs state the shipped behaviour. After S13, TR2 `discovery_history` keeps only `HISTORY_KEYS` (src/smi_tasks/status.py:34: `decision, reason, decided_at, prior_task_id, prior_publication_id, publication_id, processing_complete, outcome`), and T1 (src/smi_review/static/client/tasks.mjs:408-429) renders only these. TR4 and the inspector show no discovery history.
- Actual: docs/local-review.md:401 still says "Task details show the retrieval history of discovery, the freshness and policy at decision time, the exact query and processing context, and the governed identity and time metadata of captures."
- Reproduction: `git grep -n "Task details show the retrieval history" -- docs` gives the line above; `grep -n "^HISTORY_KEYS" src/smi_tasks/status.py` gives `34:HISTORY_KEYS = ('decision', 'reason', 'decided_at', 'prior_task_id', 'prior_publication_id', 'publication_id', 'processing_complete', 'outcome')`; `grep -n "freshness\|policy\|query_scope\|retrieval_context\|captures" src/smi_review/static/client/tasks.mjs` finds only the freshness-utility parameter (line 131), no history field.
- All instances: docs/local-review.md:401 (discovery history). The supplementation twin is in S13-R2-L3-2 (docs/local-review.md:406, src/smi_review/AGENTS.md:47). The closed projection itself is allowed by AC12; only the prose is stale.

## S13-R2-L3-4 — TR2 `waiting.resumable` is true for a wait that `runnable()` excludes as unreadable and never resumes
- Class tag: composition-order (two rules for one fact: TR2 `_waiting` drops the `retry_not_before` condition that `runnable.classify` applies); catalog C5.5 / E27.
- Severity: MINOR (synthetic input: SQL tamper of `progress.retry_not_before`).
- Input: synthetic (the E21 tamper values).
- PRE-EXISTING: no (TR2 is new in S13; `runnable` is unchanged).
- file:line: src/smi_tasks/status.py:219-221 (`resumable` uses code, `progress.resumable` and `running` only; `due` is computed after it and only for display). Compare src/smi_tasks/runnable.py `classify`: a present `retry_not_before` that `_instant` cannot read gives `_Decision(None, RUNTIME_WAIT_UNREADABLE)`, so the task is never listed.
- Expected: E27 "`resumable` true exactly when `runnable` lists the task as `resume_wait` at a due time"; AC4 "`resumable` is true only when ..." (necessary conditions, not sufficient); the runnable.py comment added by S13 says "one rule, S13-G12". docs/tasks.md (TR2 `waiting`) gives the same three conditions.
- Actual: with a stored `retry_not_before` that is present but unreadable (`"9999-12-31T23:59:59-05:00"`, `true`, a naive time), TR2 says `resumable: true` and `retry_not_before: null`, while `runnable()` excludes the task as `runtime_wait_unreadable` now and at 9999-12-30. T1 thus tells the marketer the wait is resumable, but no runtime ever resumes it. The E21 test (tests/test_task_status.py:352) asserts only `retry_not_before`, so it passes on this result.
- Reproduction: probe hunt-L3-work/probes/test_probe_l3_resumable.py, managed DB lock, log hunt-L3-work/probe3.log:
  ```
  STORED "9999-12-31T23:59:59-05:00" TR2 {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} | runnable(now) [] | runnable(9999-12-30) [] {'cursor': None, 'next_not_before': None, 'excluded': {'runtime_wait_unreadable': 1}}
  STORED true TR2 {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} | runnable(now) [] | runnable(9999-12-30) [] {... 'excluded': {'runtime_wait_unreadable': 1}}
  STORED "2026-10-04T00:00:00" TR2 {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None} | runnable(now) [] | runnable(9999-12-30) [] {... 'excluded': {'runtime_wait_unreadable': 1}}
  control "2026-10-04T09:00:00+09:00" TR2 {... 'resumable': True, 'retry_not_before': '2026-10-04T00:00:00+00:00'} | runnable(now) [{'task_id': ..., 'disposition': 'resume_wait'}]
  ```
- All instances: only TR2 `waiting.resumable` (T1 shows it through the `waiting` fact). TR1 has no `resumable`.

## S13-R2-L3-5 — For a G1 recoverable task, TR2 `historical_coverage` says 0 published / N unpublished while the same TR2 shows the committed publication and the owner reads say N / 0
- Class tag: composition-order / behaviour-change (TR2 projects the raw stored row instead of the installed owner value that the retired pages showed; AC12 parity).
- Severity: MINOR (rare reachable input: a fault between the publication commit and completion; the value is wrong until a successor completes the task). The lead may raise it to MAJOR: S13-G1/E44 cover exactly this input.
- Input: real (the E44 fault path: `before_commit` raises in the completion transaction).
- PRE-EXISTING: no (TR2 is new; the retired page and `TaskLineage.read` show the owner value).
- file:line: src/smi_tasks/status.py:294 (`'historical_coverage': _coverage(row['coverage'])`, the raw column). The owner value is built in src/smi_tasks/store.py:572-583 (`coverage.update(published_members=committed['coverage']['members'], unpublished_members=0)` for a committed but not completed publication). TR2 uses that owner view for `progress` (status.py:302) but not for `historical_coverage`.
- Expected: AC12 "TR2 and TR4 carry the parity keys ..., each a closed projection of the installed owner value" and the AC12 fact lists ("coverage" of the old `/tasks/{id}` page, "historical coverage" of the old lineage page); S13-G1 "the read still shows the committed publication"; AC10 "Historical counts remain separate from current usable publication" (historical, not stale). The retired page printed `AcquisitionTasks.read()['coverage']`; the retired lineage page printed `TaskLineage.read()['historical_coverage']`.
- Actual: TR2 in one body: `progress {'phase': 'publication_committed'}`, `state recoverable`, 1 `publication_ids`, but `historical_coverage` `published_members 0`, `unpublished_members 1`. The owner read and `TaskLineage.read` give 1 / 0. AC4 says "`historical_coverage` holds the stored counts"; if the owner means the raw column, this is a contract conflict with AC12 that needs a decision; the T1 screen shows the contradiction to the marketer either way.
- Reproduction: probe hunt-L3-work/probes/test_probe_l3_recoverable_coverage.py (the E44 setup of tests/test_task_recovery.py:210), managed DB lock, log hunt-L3-work/probe4.log:
  ```
  OWNER read coverage    {'published_members': 1, 'unpublished_members': 0} progress publication_committed
  TR2 historical_coverage {'published_members': 0, 'unpublished_members': 1} progress {'phase': 'publication_committed'} state recoverable publication_ids 1
  TaskLineage.read coverage {'published_members': 1, 'unpublished_members': 0} ...
  1 passed
  ```
- All instances: TR2 `historical_coverage` (`published_members`, `unpublished_members`) and the T1 `coverage` fact that renders it; also TR2 `interpretation.published_claims` (src/smi_tasks/status.py:198-201, 303: `published = bool(_count(stored.get('published_members')))` on the same raw column), which gives 0 for the same recoverable task where the retired page (`interpretation_panel(..., published=bool(coverage.get('published_members')))` over the owner coverage) gave the claim count (code reading; the F13 probe task has no catalogs, so its claim count is 0 either way). TR4 has no coverage key. The E44 test (tests/test_task_recovery.py:210) asserts only `state` and `publication_ids`, so it passes on this result.

## Probes and checks run (no finding unless listed above)
- Correction range 1e76572..4f79402 and ticket range 4499aa6..4f79402 diffs read for src, docs, tests (L3 lens).
- DB probes (managed lock, role review): probe1 (L3-1), probe2 (L3-2), probe3 (L3-4), probe4 (L3-5); logs in hunt-L3-work/.
- Python EVENT_CODES / PHASES / STATES against the `task.code.*`, `task.phase.*`, `task.state.*` keys of catalogs.mjs: no missing key.
- Callers of the removed views (`task_views.detail/index`, `interpretation_panel`, `lineage_views`): none left in src, tests or tools.
- `/tasks/{id}/costs` additions (`cost_views.task_operations`) match the retired lineage page rendering; no other `/tasks/...` GET route is shadowed by the new shell regex.
- `tolerant_loads` equals `json.loads` for valid data (the attempt-column decode change of `AcquisitionTasks.read` keeps valid results).
- Closed scope shapes against the installed producers (route set, `offline-fixture-v1`, 64-hex catalog digest, ISO accounting day, schedule keyword key regex): valid producer values pass; non-identifier subject/route_version/platform values are the decided known limit.
- TR1 filter-before-limit, TR4 restrict-before-100-cap and the >10,000 first-100 rule read in code; consistent with E03, E75, E77.
- Stale prose grep (`92 installed`, future-tense S13, selection kind, retired lineage page links): only L3-2 and L3-3 instances.

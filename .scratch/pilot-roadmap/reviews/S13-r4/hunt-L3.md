# S13 round 4 hunt, lens L3 (composition and regression)

Head: code `2ba4b0059850616e0e8b584f715f64e0e4fed311` (tree HEAD 70dbdec). Ranges read: correction `ab2c07e..2ba4b00` first, then the full range `4499aa6..2ba4b00` (src, tests, tools, docs, implementation-roadmap).
Probes: `work/L3/test_l3_probe.py` (managed review database, run `review-20261210171016-59824`), `work/L3/probe_display.mjs`, `work/L3/probe_old.mjs` (with the `ab2c07e` client modules copied to `work/L3/old/` by `git show`).

Summary: 1 MAJOR, 1 MINOR.

---

## S13-R4-L3-1: TR4 checks its governed freshness against the review-process clock, not the owner transaction time, so a database clock that leads withholds every TR4 read. This is the probable cause of the unreproduced `KeyError: 'stages'`.

- Class tag: composition-order (the TR4 composition with the shared governed envelope); behaviour-change (the inspector freshness differs from the S10/S12 governed reads). A test that depends on timing is also affected.
- Severity: MAJOR. The input is real: a completed F13 campaign task and a normal `GET /api/v1/tasks/{id}/lineage`. The trigger is an environment fact, not a synthetic value. The PostgreSQL clock leads the clock of the review process. The documented setup runs PostgreSQL in Docker or on "a different PostgreSQL instance" (`docs/development.md:23`), so the two clocks are different clocks. The KeyError of the full suite run in `S13-decided.md` is evidence that this happens in the real development environment.
- Location: `src/smi_review/task_reads.py:120` (`return compose_governed(view['data'], view['owners'], metadata=metadata)`, with no `request_time`). The same class is at `src/smi_review/task_reads.py:117` (the owner-withheld `ApiRead` has no `request_time`; this changes only the envelope `checked_at` of a withheld reply).
- Expected:
  - Contract AC6: "`checked_at`, `frontier` keyed by owner and `display_valid_until` follow the S10 rules", and TR4 answers with the governed data.
  - The S10 rule, `src/smi_review/api/AGENTS.md:13`: "A governed read gets checked time, frontier and expiries only from owner validity reads; request time (`ApiRead.request_time`) comes from the owner transaction".
  - Each other governed read follows this rule: `src/smi_review/workspace.py:230-237` (`request_time=checked_at`), `src/smi_review/decisions/governed.py:111`, `src/smi_review/graph_routes.py:97-100`.
- Actual:
  - The owner `checked_at` is the database `now()` of the validity transaction (`src/smi_ingestion/support/reader.py`, `validity`; `src/smi_knowledge/queries/store.py:233`).
  - TR4 gives no `request_time`, so `ApiRouter` uses the process clock (`src/smi_review/api/router.py:137`, `now = result.request_time or self.clock()`).
  - `envelope` withholds when `checked > utc(now)` (`src/smi_review/api/contracts.py:192-194`). So a TR4 read is `withheld` with reason `unavailable` when the database clock leads the process clock by more than the time from the validity statement to the router.
  - `data` then holds only `{selection, reason}`. The inspector clears the lineage view (`docs/local-review.md`, "A withheld response clears the view"). Each test that reads `data['stages']` gets `KeyError: 'stages'`.
  - With a lead larger than the read latency (a few ms in P1), every TR4 read is withheld, and the T1 "Open lineage" inspector never shows the lineage.
- Reproduction (managed review database; `work/L3/test_l3_probe.py`; the router clock is set 50 ms behind the real clock, as when the database host clock leads by 50 ms):

  ```
  P1 samples=200 db_now_after_process_now=0 max_lead_s=-0.001144 min_lead_s=-0.002344
  P2 TR4 x200 unpatched: {(200, 'governed'): 200}
  P3 TR4 status=200 content_state=withheld data={'selection': {'kind': 'task_lineage', 'task_id': 'fdb2cbd2-18ea-4c39-87b9-74c3d51f0da3'}, 'reason': 'unavailable'}
  P3 data["stages"] -> KeyError: 'stages'
  P3 TR2 status=200 content_state=source_free has_state=True
  P4 TR4 status=200 content_state=governed stages={'queue': 'accepted', 'source': 'completed', 'ingestion': 'completed', 'publication': 'published', 'completion': 'usable_update'}
  4 passed
  ```

  - P1 shows that on this host the database `now()` is only 1.1 to 2.3 ms before the process time read after it. A database clock lead of a few milliseconds is therefore enough to cross the check. This explains why one run of the 1 h 44 min full suite failed and 5 focused reruns passed.
  - P3 is the same F13 task with a 50 ms database lead: TR4 is withheld and `data['stages']` raises `KeyError: 'stages'`.
  - P4 is the control: the same clock, with TR4 giving the owner `checked_at` as `request_time` (the S10/S12 rule). It is `governed` with the stages.
- Every instance of the class:
  - Product: `task_reads.py:120` (governed), and `task_reads.py:117` (withheld, envelope time only). TR1 to TR3 are `source_free`, so they are not affected.
  - Tests that read TR4 `data` with no `content_state` check, so they fail with `KeyError` or a wrong assertion when the read is withheld:
    - `tests/test_task_parity.py:225,229` (`client.get(...)[1]['data']`, then `lineage['stages']`). This is the observed `KeyError: 'stages'`.
    - `tests/test_task_lineage_support.py:68-71` (the helper `lineage` checks status 200 only; used at lines 86, 102, 115, 120 and 176).
    - `tests/test_task_reads_http.py:199`.
    - The existing tests that open `task_page(url, '/tasks/{id}?lineage={id}&synthetic=true')` (S13-Q3 route-call edits in `tests/test_task_lineage.py`) read the inspector region, which is empty after a withhold.

---

## S13-R4-L3-2 (MINOR, synthetic input): `docs/local-review.md:650` says that an unknown fact code shows `task.value.unknown`, but since the R3 correction the `progress` fact shows `task.phase.unknown`

- Class tag: doc-drift (stale prose after a behaviour change in the correction range).
- Severity: MINOR. The input is synthetic: TR2 closes `progress.phase` to the owner set or `unknown` (`src/smi_tasks/status.py:207-212`), and no installed writer stores a phase outside that set. The stub value `retrying` and the tampered-row wire value `unknown` are the only ways to reach it.
- Location: `docs/local-review.md:650` ("The values of `status`, `outcome`, `origin`, `execution` and `progress` show ... A code that the client does not know shows `task.value.unknown`, never the code."). The behaviour change is `src/smi_review/static/client/catalogs.mjs` `codeText` (R3; the `progress` leaf is `code(TASK_PHASE_TEXT, TASK_STATUS_TEXT)` and `TASK_PHASE_TEXT` has an `unknown` entry).
- Expected (from the doc): the `progress` fact of an unknown phase shows `task.value.unknown` ("Unknown value"), as it did at `ab2c07e`.
- Actual: it shows `task.phase.unknown` ("Unknown step"). The new table row of the same doc (`docs/local-review.md:660`, "the `unknown` entry of the first map that has one") states the new rule, so lines 650 and 660 now disagree. `status`, `outcome`, `origin` and `execution` still show `task.value.unknown`.
- Reproduction:

  ```
  $ node work/L3/probe_display.mjs <tree>          # code head 2ba4b00
  progress unknown-to-client: text="Unknown step" data-value="retrying"
  progress wire unknown: text="Unknown step" data-value="unknown"
  status unknown-to-client: text="Unknown value" data-value="paused"
  execution unknown-to-client: text="Unknown value" data-value="paused"
  $ node work/L3/probe_old.mjs work/L3/old          # catalogs.mjs at ab2c07e
  ab2c07e progress retrying: "Unknown value"
  ab2c07e progress unknown: "Unknown value"
  ```
- Every instance: only the `progress` fact of the five facts that line 650 names. The other code leaves with an `unknown` map entry (the TR3 `[data-phase]` and `[data-code]`, and the supplementation reason through `TASK_CODE_TEXT`) are not named in line 650. Line 649 already states `task.phase.unknown`/`task.code.unknown` for the timeline.

---

## Probes with no finding (checked)

- TR1 composition (`status.page`): the filters are joined with AND before `ORDER BY submitted_at DESC, id DESC LIMIT limit+1`. The cursor row is read before the page query and is not filtered. `next_cursor` is null on an exactly full last page. The budget-paged `next_cursor` is the last held item. The T1 list key change (`JSON.stringify(query)` to `listQuery(query)`) keeps distinct keys for distinct filters, including `invalid`.
- TR3 (`progress.read_events`): one statement gives head, oldest and page. The reset rule, the cursor when nothing is returned, and `after` above head and below oldest−1 agree with AC2 and E06 to E08. The T1 page loop stops at `cursor >= head` and continues across a reset page.
- TR4 (`lineage/current.py`): deduplication comes before the 10,000 check and the 100 display cap. Restricted items are removed before the cap. `support_visible`/`support_truncated` use one count. The `_calls` split keeps one observation per call and at most 10,000 pairs. `publications` and `attempts` are capped after the full owner read (known limit).
- Existing callers: `AcquisitionTasks.read` (attempts now read on the tolerant cursor; `tolerant_loads` equals `json.loads` for valid JSON), `TaskLineage.read` (the scope guard only), `runnable` (exports only), `_refuse_before_dispatch` (both callers updated), `/tasks/{id}/costs` (`task_summary` input moved from `costs.list(task_id)` to `task_operations`: the same `WHERE task_id` set, newest 100), the removed `lineage_views` and `task_views.index/detail`/`interpretation_panel` (no remaining importer). No other behaviour change was found.
- Correction-range test edits (`tests/test_tasks.py:917`, `tests/client/task-coverage.mjs:12`): they are approved (S13-Q3d, Q3e) and match the new render and the new catalog import.
- Docs: no stale count (catalog key counts, `MAX_EVENT_PAGES`) and no S13 future-tense sentence. The links to the retired lineage page are gone (the only hits are the retired-route table and the 404 route).

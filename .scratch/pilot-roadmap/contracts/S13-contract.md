# S13 contract

Lane: full — new table (DDL), public /api/v1 reads, legacy route retirement.

Status: the plan-gate decisions S13-L, S13-Q1, S13-Q2 and S13-Q4 to S13-Q8 are merged. The binding rules are in `.scratch/pilot-roadmap/reviews/S13-constraints.md`. One item is open: [S13-Q3] (the product owner decides it). Written against `57bd3a6` while S12 is in review. Before the implementation starts, this contract is checked again against the code at the close of S12. Source spec: `implementation-roadmap/specs/13-task-events-lineage.md`, cited as "S13 §<section>". Shared contract: `implementation-roadmap/architecture-target.md#shared-contract`, cited as "AT §Shared contract".

## Objective

A marketer can follow an admitted task through retrieval, publication and completion and understand a safe wait or partial failure. S13 adds bounded task-list filters and resumable progress reads, and displays pipeline stages and independent owner read frontiers. It adds no operational action on GET and no global atomic pipeline claim. `smi_tasks` owns source-free progress events and task reads; `smi_tasks.lineage` composes public owners; `smi_review` renders T1. S13 adds and owns the task-lineage selection kind of the shared inspector. (S13 §User outcome, §Scope and non-goals, header)

## Definitions used by this contract

- **S13 read**: each route of the table in AC5. All are GET routes under `/api/v1`, served by the installed `ApiRouter` with the S04/S10 transport rules. No S13 read changes a row, starts a dispatch or creates a cost operation.
- **Progress event**: one row of the new task-owned table `task_progress_events`. Wire item: `{sequence, phase, status, outcome, attempt_id, attempt_number, execution_id, code, publication_id, recorded_at}`.
  - `sequence`: integer, 1 for the first event of a task, plus 1 for each later event of that task.
  - `phase`: one value of the closed **phase list**: `accepted`, `snapshot`, `collecting`, `resumed`, `evidence_committed`, `canonical_committed`, `waiting`, `publication_prepared`, `interpretation_prepared`, `publication_committed`, `completed`.
  - `status`: the stored task status (`queued`, `collecting`, `ingesting`, `publishing`, `waiting`, `completed`, `failed`) that the transaction of the event wrote.
  - `outcome`: the stored task outcome (`usable_update`, `partial_update`, `no_usable_update`, `failure`) on a `completed` or `snapshot` event of a finished task; else null.
  - `attempt_id`, `attempt_number`: the attempt of the event; null for `accepted`, for `snapshot` and for a `completed` event with no attempt.
  - `execution_id`: the execution session that wrote the event; null for `accepted` and `snapshot`.
  - `code`: null, or one value of the **event code list**: `lineage.TASK_FAILURE_CODES`, `runnable.RETRYABLE_WAIT_CODES`, `provider_operation_ambiguous`, `cost_operation_already_executed`, `cost_operation_in_flight_or_uncertain`, `unclassified_failure`, `unclassified_wait`. A stored failure code outside the list reads as `unclassified_failure`. A stored wait code outside the list reads as `unclassified_wait`.
  - `publication_id`: the publication ID on a `publication_committed` event; else null.
  - `recorded_at`: the commit time of the event (UTC, ISO 8601); null for `snapshot`.
- **Retained events**: the newest 1,000 events of a task (sequence > head − 1,000). The transaction that writes an event removes the older events of that task.
- **Removed through**: the highest removed `sequence` of a task (oldest retained `sequence` − 1); 0 when no event of the task was removed.
- **Head**: the highest `sequence` of a task.
- **T1 state**: one value of the closed **state list**, from the first rule that applies:
  1. stored status `failed`: `failed`;
  2. stored status `completed`: `completed_usable` (outcome `usable_update`), `completed_partial` (`partial_update`), `completed_no_update` (`no_usable_update`);
  3. stored status `waiting`: `waiting`;
  4. stored status `queued`: `queued`;
  5. execution state `recoverable`: `recoverable`;
  6. a task publication receipt exists: `published`;
  7. an evidence commit is recorded for the task: `retrieved_not_usable`;
  8. else: `running`.
  One shared predicate computes the state for TR1 and TR2.
- **Fixture F13** (real producers only): a workspace with `TaskAuthority` campaign automation; a campaign and current human brief through `CampaignStore`; tasks through `AcquisitionTasks.submit_campaign` and, for discovery rows, the approved-proposal path; execution through `OfflineTaskWorker.run_one` on real PostgreSQL with the simulated `fixture-json` route and the synthetic cost binding; publication through the worker (`KnowledgePublications.publish`); policy changes through the ingestion policy owner. No row of an owner table is written by hand, except the tamper rows that name SQL.
- **Wire locations** (S10 conventions: one `error` object; `allowed_actions` is `[]` on every S13 read):

  | Read | Keys of `data` |
  |---|---|
  | TR1 | `tasks` (each `{task_id, origin, campaign_id, state, status, outcome, submitted_at, finished_at}`), `next_cursor` (string or null) |
  | TR2 | `task_id`, `origin`, `campaign_id`, `state`, `status`, `outcome`, `submitted_at`, `finished_at`, `execution` `{state, owner}`, `failure` `{phase, code}` or null, `waiting` `{code, resumable, retry_not_before}` or null, `historical_coverage`, `attempts`, `attempt_count`, `attempts_truncated`, `publication_ids`, `publication_count`, `publications_truncated`, `completion` `{event_id, regeneration_offered}` or null, `head` |
  | TR3 | `events`, `cursor`, `head`, `removed_through`, `reset` (null or `{oldest_sequence}`) |
  | TR4 | `task_id`, `stages`, `attempts`, `publications`, `support`, `support_count`, `support_truncated`, `support_restricted`, `costs_href`, `include_synthetic` |

## Acceptance criteria

1. **AC1 — Progress event store.** (S13 §Owners, §Data migration) `AcquisitionTasks.migrate` installs `task_progress_events` with UNIQUE (task, sequence) and UNIQUE (task, effect identity).
   - The admission transaction of each origin (campaign, approved assistant proposal, schedule tick, campaign discovery) writes `accepted` (sequence 1) with the task row. Each of these four admission transactions writes it.
   - The worker writes each other event on the `TaskExecution.transaction` connection, in the transaction that commits the phase: `collecting` (attempt insert), `resumed` (recovery claim), `evidence_committed` and `canonical_committed` (each run commit), `waiting`, `publication_prepared`, `interpretation_prepared` (each checkpoint), `publication_committed` (the publication transaction, with `publication_id`), `completed` (the completion transaction, and the refusal before dispatch).
   - One event for each committed phase, in the order of the stored `phases` list. `evidence_committed` and `canonical_committed` give one event for each observation, as the stored list does. `accepted`, `resumed` and `publication_committed` are events with no `phases` entry.
   - A rolled-back transaction leaves no event. `accepted`, `completed` and each `publication_committed` occur at most once per task; `collecting` once per attempt.
   - The same transaction deletes the events older than the retained events.
   - The migration writes one `snapshot` event (sequence 1, `recorded_at` null, the stored status and outcome) for each task that has no event. A second migration writes nothing. No other historical phase is backfilled.
   - `acquisition_attempts.phases` stays as installed.
2. **AC2 — Owner event read.** (S13 §Owners, §Failure and recovery) `AcquisitionTasks.events(task_id, actor, after_sequence=0, limit=50)` returns `{events, cursor, head, removed_through, reset}`.
   - It needs the actor workspace. An unknown or malformed task ID raises `acquisition_task_not_found`.
   - `after_sequence` is an integer from 0 to 2,147,483,647; `limit` is an integer from 1 to 100. Another value (a bool, a float, a string, out of range) raises `invalid_task_event_cursor` or `invalid_task_event_limit` before any SQL.
   - `events`: the retained events with `sequence` > `after_sequence`, ascending, at most `limit`.
   - `cursor`: the `sequence` of the last returned event; `after_sequence` when no event is returned.
   - `removed_through`: as defined above, on each result.
   - `reset`: `{oldest_sequence}` when `after_sequence` < oldest retained − 1 or `after_sequence` > head; then `events` start at the oldest retained event. Else null.
   - The read writes no row.
3. **AC3 — Task-list filters.** (S13 §Scope) `AcquisitionTasks.list(actor, *, status=None, outcome=None, origin=None, campaign_id=None, cursor=None, limit=100)`.
   - Order: `submitted_at` descending, then task ID descending. `cursor` is the task ID of the last item of the previous page; the page holds the tasks after it in that order.
   - Each filter restricts the result; filters combine with AND. `status` takes a stored status, `outcome` a stored outcome, `origin` `campaign`, `assistant` or `schedule`, `campaign_id` a UUID.
   - `limit` is 1–100. A value outside a closed list, a malformed UUID, a cursor that is not a task of the workspace, or a bad `limit` raises `invalid_task_list_query` before any task row is read.
   - Called with no argument except `actor`, it returns the installed result (the 100 newest tasks, the same keys).
4. **AC4 — T1 state and status read.** (S13 §UI reads) `AcquisitionTasks.status(task_id, actor)` returns the TR2 `data`. TR1 and TR2 compute `state` with one predicate (Definitions). `historical_coverage` holds the stored counts; current usability is only in TR4. `waiting.resumable` is true only for a code in `RETRYABLE_WAIT_CODES`. `completion.regeneration_offered` is true only when the completion owner gives a non-null `regeneration_href`. `attempts` and `publication_ids` hold at most 20 items each, newest first, with their counts and truncated flags. A connected paused worker stays `execution.owner`. (S13 §Invariants)
5. **AC5 — S13 reads.** (S13 §UI reads; AT §Shared contract)

   | Route | Method and path | Owner call | Content state |
   |---|---|---|---|
   | TR1 | `GET /tasks?status=&outcome=&origin=&campaign_id=&cursor=&limit=` | `AcquisitionTasks.list` | `source_free` |
   | TR2 | `GET /tasks/{task_id}` | `AcquisitionTasks.status` | `source_free` |
   | TR3 | `GET /tasks/{task_id}/events?after=&limit=` | `AcquisitionTasks.events` | `source_free` |
   | TR4 | `GET /tasks/{task_id}/lineage?synthetic=` | `TaskLineage.read` | `governed` |

   - TR1 `limit` default 25; TR3 `limit` default 50, `after` default 0; TR4 `synthetic` is `true` or `false`, default `false`.
   - Each query key occurs at most once. A decimal integer has no sign, no leading zero (except `0`) and at most 10 digits. An unknown key, a repeated key, or a value that the owner refuses gives 400 `invalid_request` before the owner call.
   - An unknown or malformed task ID gives 404 `not_found`, `same-read`.
   - Each response is HTTP 200 and at most 1,048,576 bytes at each admitted bound. Each capped list reports its count and a truncated flag.
   - TR3 is a poll read. An event stream is not added. (S13 §Owners)
6. **AC6 — Lineage read and inspector selection kind.** (S13 §Scope, §UI reads; S10 decision 003 C5)
   - TR4 composes `TaskLineage.read` and the owner validity ports (`IngestedEvidence.validity`, `KnowledgeQueries.validity`) over every support row of the task's prepared support and publications. `checked_at`, `frontier` keyed by owner and `display_valid_until` follow the S10 rules.
   - `stages`: `{queue, source, ingestion, publication, completion}` with the installed lineage stage values. Each owner value keeps its own frontier; the read claims no atomic pipeline snapshot.
   - `support`: the first 100 support items in stored order, each `{observation_id, run_id, state}` with `state` `usable`; an item whose current policy denies process, display or retention, or whose support is revoked, is left out and counted in `support_restricted`. `support_count` counts all items. The other keys of TR4 stay in the read; the envelope stays `governed`.
   - `publications`: at most 20, each `{publication_id, available_members, unavailable_members}` (current availability). `attempts`: at most 20, each `{attempt_id, number, run_id, recovery_count, started_at, finished_at}`. No `phases` list.
   - A withheld TR4 envelope carries `selection: {kind: "task_lineage", task_id}`.
   - The shared inspector opens `selection` kind `task_lineage` from T1. It reads TR4 through the S04 freshness utility (`freshness.open`, key `task-lineage:<task_id>`).
7. **AC7 — Sanitized metadata.** (S13 §Invariants; S13-A04) No S13 read holds source prose, a caption, a provider handle or operation ID, a file or manifest path, a URL other than an in-app link, a credential, or arbitrary error text. Codes come only from the event code list or the installed lineage allowlists.
8. **AC8 — Reads have no effect.** (S13 §Scope, §Failure and recovery; S13-A04) Each S13 read, at each status, leaves every task, attempt, event, run, cost, publication and completion row unchanged and makes no source or provider call. A read failure never submits or resumes a task.
9. **AC9 — Recovery and reconnect.** (S13-A01, S13-A02) While a worker runs on real PostgreSQL with simulated I/O, TR3 pages from `after=0`, then from each `cursor`, hold each sequence once, in order. A process that is killed before publication acknowledgment, and one killed after the publication commit, is resumed by a successor: the same attempt, run and publication receipt; one `publication_committed` event; a `resumed` event with the successor `execution_id`; sequences continue with no gap and no repeat.
10. **AC10 — Waiting, partial and no-update.** (S13-A03, S13 §Failure and recovery) Partial processing gives `completed_partial`; no-update gives `completed_no_update`; denied support gives TR4 `support_restricted` > 0 while TR2 `historical_coverage` stays unchanged; meter waiting (`cost_allowance_exhausted`) gives `waiting` with that code and `resumable` true; an unknown external response (`provider_operation_ambiguous`) gives `waiting` with `resumable` false and keeps its cost commitment; a publication committed before completion shows `published` and its `publication_committed` event before `completed`.
11. **AC11 — T1 screen.** (S13 §UI reads; S13-A05)
    - The client mounts T1 at `/tasks` (list with the AC3 filters) and `/tasks/{task_id}` (timeline). The `pipeline` destination of `navigation.json`, the `CompletionInbox` task link `/tasks/{id}` and the 303 `Location` of `POST /campaigns/{id}/tasks` and `POST /proposals/{id}/approve` do not change.
    - The timeline shows the `accepted` event and the current T1 state separately, and one row per event with its phase, time, code and publication.
    - It reads TR2 and TR3 through the S04 freshness utility. Each revalidation reads TR3 from the last `cursor`. On `reset`, it drops its rows, shows `task.timeline.reset` and rebuilds from the returned events.
    - Links: governed evidence opens the inspector (`task_lineage`); cost operations go to `/tasks/{task_id}/costs`; completion goes to `/inbox/{event_id}`; the regeneration offer goes to `/?view=offer&offer=<event_id>`, only when `regeneration_offered` is true. T1 does not accept or change the offer.
    - Every text uses `task.*` catalog keys with EN and KO values. The `client_catalog` check of `tools/check.py` passes.
12. **AC12 — Legacy retirement.** (S13 §UI reads; AT §Shared contract) After parity tests pass, `smi_review` removes the legacy English HTML views of `GET /tasks`, `GET /tasks/{id}` and `GET /tasks/{id}/lineage`. `GET /tasks` and `GET /tasks/{id}` serve the client shell. `GET /tasks/{id}/lineage` gives 404 `record_not_found` and writes nothing. `GET /tasks/{id}/costs`, `GET /campaigns/{id}/tasks/new`, `POST /campaigns/{id}/tasks`, the inbox and proposal pages stay. One parity test per retired view shows each fact of the old page in TR1, TR2 or TR4. [S13-Q3]
13. **AC13 — Existing callers.** `AcquisitionTasks.read`, `TaskLineage.read`, `runnable()`, `CompletionInbox`, the CLI `inspect-task` and the S12 reads that compose task reads give the same result as before S13, except the TR4 composition. Agent tools `task.status` and `task.events` are not added; S14 registers read-only tools over TR2 and TR3.
14. **AC14 — Docs.** (S13 §Data migration and documentation) `docs/tasks.md`, `docs/data-model.md` (ERD and table dictionary), `docs/local-review.md` (routes, T1, retired routes table), `docs/architecture.md`, and the `AGENTS.md` files of `src/smi_tasks`, `src/smi_tasks/lineage`, `src/smi_review`, `src/smi_review/api` and `src/smi_review/static/client` state AC1–AC12. A browser checklist for T1 is written for S25/S35; it is not a completion gate.

## Edge-case table

| Row | Catalog class | Input (concrete) | Expected output | AC |
|---|---|---|---|---|
| E01 | C2.1 | 6 F13 tasks: 2 campaign `completed`, 1 campaign `failed`, 1 schedule `completed`, 2 for another campaign. TR1 `campaign_id=<C1>&status=completed` | exactly the 2 campaign tasks of C1 with status `completed`, newest first | AC3, AC5 |
| E02 | C2.3 | The E01 tasks. TR1 with no filter, `origin=campaign`, `origin=campaign&status=completed`, `origin=campaign&status=completed&outcome=usable_update` | each result is a subset of the one before it | AC3 |
| E03 | C2.2 | 30 tasks of one campaign, 5 of them `failed`; TR1 `status=failed&limit=2`, then each `next_cursor` | pages of 2, 2, 1 failed tasks; `next_cursor` null on the last page; the filter applies before the limit | AC3, AC5 |
| E04 | C2.4, C2.8 | 130 tasks; TR1 with no query, then `next_cursor` until null; owner `list(actor)` with no argument | TR1 pages of 25, union = 130 distinct tasks in order; owner call returns the 100 newest, same keys as installed | AC3, AC13 |
| E05 | C2.7 | TR1 `limit` 1, 25, 100; `limit` 0, 101 | 1, 25, 100 items; 400 `invalid_request` | AC5 |
| E06 | C2.8 | One task with 1,250 events (simulated route, `max_records` set so commits exceed 1,000); TR3 `after=0` | `reset` `{oldest_sequence: 251}`, `removed_through` 250, events 251–350 at `limit=100`; then `after=350` gives 351–450, `reset` null, `removed_through` 250 | AC1, AC2 |
| E07 | C2.8 | The E06 task; owner `events(after_sequence=1250)` and `after_sequence=1251` | `events` [], `cursor` 1250, `reset` null; `after_sequence=1251` gives `reset` `{oldest_sequence: 251}` | AC2 |
| E08 | C2.8 | TR3 `after=250` and `after=249` on the E06 task | `after=250`: events from 251, `reset` null, `removed_through` 250; `after=249`: `reset` `{oldest_sequence: 251}`, `removed_through` 250 | AC2 |
| E09 | C2.9 | Feature pairs, one task each: discovery skip (history hit); refusal before dispatch (`source_capability_changed`); supplementary profile operation; admission by campaign (`submit_campaign`), approved assistant proposal (`submit_approved`), schedule tick (`submit_scheduled`) and campaign discovery (S12 R5) | events: `accepted`, `completed` (skip and refusal: `code` null and `source_capability_changed`); supplementation adds no phase outside the list; each of the four origins has `accepted` at sequence 1 with a non-null `recorded_at`; an admission that rolls back leaves no event | AC1 |
| E10 | C2.10 | Worst TR2: a task with 25 attempts and 25 publication receipts (the worker writes one attempt and one receipt; SQL adds 24 attempt rows, each on a run that `IngestedEvidence.start_run` opened, and 24 receipts that name real publications); TR2 | 200, at most 1,048,576 bytes, 20 attempts and 20 publication IDs, `attempt_count` 25, `publication_count` 25, both truncated true | AC4, AC5 |
| E11 | C2.10 | Worst TR4: 3,000 prepared support items; `synthetic=true` | 200, at most 1,048,576 bytes, 100 support items, `support_count` 3000, `support_truncated` true | AC6 |
| E12 | C2.10 | Worst TR3: 100 events, each with a `code` of the longest event code and a `publication_id`; worst TR1 page of 100 tasks | each 200 and at most 1,048,576 bytes | AC5 |
| E13 | C3.11 | TR3 `after`: 2147483647; 2147483648; 4,300 nines; `-1`; `01`; `+1`; `abc`; `after=1&after=2` | 2147483647: 200, `reset` `{oldest_sequence}`; each other: 400 `invalid_request`, no row changed | AC2, AC5 |
| E14 | C3.11 | TR3 `limit` 1, 100; 0, 101, `050`, 4,300 nines | 200; each bad value 400 `invalid_request` | AC5 |
| E15 | C3.11 | Owner `events` with `after_sequence` True, 1.0, "1", -1, 2**31; `limit` True, 0, 101 | `invalid_task_event_cursor` / `invalid_task_event_limit`; no SQL statement sent | AC2 |
| E16 | C3.5 | TR1 `status=running`, `origin=api`, `outcome=`, `campaign_id=xyz`, `cursor=<random UUID>`, `cursor=<task of another workspace>`, `page=1` | 400 `invalid_request` each; no row changed | AC3, AC5 |
| E17 | C3.5 | TR2, TR3, TR4 with task ID `not-a-uuid`, a random UUID, the ID of another workspace's task | 404 `not_found` `same-read` | AC5 |
| E18 | C3.5 | TR4 `synthetic=yes`, `synthetic=True`, `synthetic=`, repeated `synthetic` | 400 `invalid_request` | AC5 |
| E19 | C3.7 | SQL tamper of the stored `progress` of a waiting task: `code` an integer of 5,000 digits (both signs), control 4,300 digits; `10**400`; `1e400`; nesting depth 10,000, control 5,000; `progress` a string | TR2 200; `waiting.code` `unclassified_wait`, `resumable` false; TR1 200; no exception at the driver decode or loader | AC4, AC7 |
| E20 | C3.7 | SQL tamper of stored `coverage` counts: a string, -1, 2**53, 5,000 digits, nesting 10,000; and `failure_code` `secret /tmp/x.json` | TR2 200 with each bad count null; `failure.code` `unclassified_failure`; TR4 200 | AC4, AC7 |
| E21 | C3.7 | SQL tamper of `retry_not_before`: `9999-12-31T23:59:59-05:00`, `0001-01-01T00:00:00+05:00`, `true` | TR2 200, `retry_not_before` null | AC4 |
| E22 | C3.6 | One task with 1,000,000 events inserted by SQL (control 1,000 real events) | TR3 `after=0` gives 200 with `reset` and 50 events; the next worker commit of that task deletes all except the newest 1,000 | AC1, AC2 |
| E23 | C5.1 | Each phase of the phase list | written by the AC1 transaction; rendered by T1 with a `task.phase.*` key in EN and KO | AC1, AC11 |
| E24 | C5.1 | Each value of the state list and each event code | a `task.state.*` / `task.code.*` key in EN and KO; T1 renders it | AC11 |
| E25 | C5.2 | A TR3 event with a phase or code unknown to the client (stub API) | T1 shows `task.phase.unknown` / `task.code.unknown`, no thrown error | AC11 |
| E26 | C5.4, C5.5 | Each value of `TASK_FAILURE_CODES` and `RETRYABLE_WAIT_CODES` stored as a task code | the event `code` equals the stored code; TR2 and the lineage read give the same failure code | AC2, AC4 |
| E27 | C5.5 | The F13 waiting task; TR2 `waiting.resumable` and `runnable()` disposition | `resumable` true exactly when `runnable` lists the task as `resume_wait` at a due time | AC4 |
| E28 | C5.1 | New owner codes `invalid_task_event_cursor`, `invalid_task_event_limit`, `invalid_task_list_query`, `unclassified_wait` | each in its owner registry; the API maps each of the first three to 400 `invalid_request`; the H3 code checks pass | AC2, AC3 |
| E29 | C6.1 | Callers of `AcquisitionTasks.list`, `read`, `TaskLineage.read`, `runnable`, `CompletionInbox.list/read_task`, CLI `inspect-task`, S12 R14 and R15, before and after S13 on the same F13 tasks | identical results (S12 reads byte-equal `data`) | AC13 |
| E30 | C6.2 | TR1–TR4 at each T1 state, each with a DB snapshot before and after; counted fake collector | snapshots equal; 0 collector, provider and cost calls | AC8 |
| E31 | C6.4 | Worker fault at each phase commit: before the attempt insert, after `evidence_committed`, in the publication transaction (`psycopg.OperationalError`, `OSError`, `RuntimeError`) | the failed transaction leaves no event; the committed events stay; the successor continues the sequence | AC1, AC9 |
| E32 | C6.5 | Legacy era: tasks created before migration (queued, waiting, completed, failed), then migrate twice; resume the waiting legacy task | one `snapshot` event each (sequence 1, `recorded_at` null, status and outcome as stored); the second migration adds none; the resumed task adds `resumed` at sequence 2; a new task gets `accepted`, never `snapshot` | AC1 |
| E33 | C6.6 | TR3 status paths: no new event (`after=head`); new events; `reset`; a task with only `snapshot` | the same `data` keys on each; `cursor`, `head` and `removed_through` integers; `events` [] where none | AC2, AC5 |
| E34 | C6.6 | TR1 status paths: filters with no match; first page; last page; `cursor` with no later task | the same keys; `tasks` []; `next_cursor` null | AC5 |
| E35 | C8.1 | A01: worker on real PostgreSQL in a separate process with the simulated route; the test polls TR3 during the run and reconnects with a new client from the saved `cursor` | union of all pages = 1…head once, in order; events in commit order; each `recorded_at` non-null and not before the `recorded_at` of the event before it; 1 completion event row | AC9 |
| E36 | C8.1 | A02 (a): kill the worker process after the publication commit and before acknowledgment; successor `run_one` | same attempt, run and `publication_id`; one `publication_committed` event; `resumed` with a new `execution_id`; one completion event | AC9 |
| E37 | C8.1 | A02 (b): kill before the publication transaction commits | no `publication_committed` event before the kill; the successor publishes once; one receipt | AC9 |
| E38 | C8.1 | Paused worker: an observer blocks the worker after `evidence_committed` with its session connected; TR2; a second worker `run_one` | TR2 `execution.owner` = the first worker, state `retrieved_not_usable`; the second worker does not claim the task | AC4 |
| E39 | C8.1 | A03: partial processing (one input fails normalization) | `completed_partial`; `historical_coverage` counts the failed remainder; one `publication_committed` | AC10 |
| E40 | C8.1 | A03: no-update (all support unchanged) | `completed_no_update`; no `publication_committed` event | AC10 |
| E41 | C8.1 | A03: denied support: publish, then the policy owner sets `can_display` false for 1 of 3 members | TR4 `support_restricted` 1, `support` 2 items; TR2 `historical_coverage` unchanged | AC10, AC6 |
| E42 | C8.1 | A03: meter waiting: cost allowance exhausted before dispatch | TR2 `waiting` `{code: "cost_allowance_exhausted", resumable: true}`; event `waiting` with that code; 0 provider calls | AC10 |
| E43 | C8.1 | Unknown external response: simulated `provider_operation_ambiguous` | `waiting`, `resumable` false; the cost commitment stays; a TR2 read does not resume it | AC10, AC8 |
| E44 | C8.1 | Publication committed, then a fault before completion; TR2 and TR3 | state `published`; `publication_committed` with the ID; no `completed` event | AC10 |
| E45 | C8.4 | A04: grep every TR1–TR4 body of E35–E44 for the fixture caption text, manifest path, provider operation ID and credential name | 0 hits | AC7 |
| E46 | C8.2, C8.3 | Expected sequences and states in E35–E44 | literals in the test; each every-item assertion asserts a non-empty set | AC9, AC10 |
| E47 | — | A05 (Node, stub API): inspector open on `task_lineage`; the next TR4 response leaves out one support item; a `withheld` response | the item is removed on the next successful revalidation; withheld clears the view | AC6, AC11 |
| E48 | — | A05 (Python): TR4 before and after a policy revoke | `frontier` changes; the revoked item is not in `support` | AC6 |
| E49 | — | T1 links: completed task with a regeneration offer; without one; a failed task | offer link only in the first; inbox and costs links in each; no accept control | AC11 |
| E50 | — | T1 reset handling (stub API): TR3 gives `reset` | rows rebuilt from the returned events; `task.timeline.reset` shown | AC11 |
| E51 | — | Retired: `GET /tasks/{id}/lineage` and `?include_synthetic=yes` | 404 `record_not_found`; DB snapshot unchanged | AC12 |
| E52 | — | `GET /tasks`, `GET /tasks/{id}` | 200 client shell, no legacy `lang="en"` task markup; `POST /campaigns/{id}/tasks` still 303 to `/tasks/{id}` | AC12 |
| E53 | — | Parity: each fact of the old `/tasks`, `/tasks/{id}` and `/tasks/{id}/lineage` pages for an F13 task | each fact is in TR1, TR2 or TR4 | AC12 |
| E54 | C4.1 | Each changed behaviour (AC1–AC12) | the AC14 docs state it; `docs/tasks.md` "adds no stage and no timeline" and "100 newest" sentences are changed | AC14 |
| E55 | C4.2, C4.6 | Numbers: 1,000 retained events, TR1 1–100 default 25, TR3 1–100 default 50, 20 attempts and publications, 100 support items, cursor 0 to 2,147,483,647 | `git grep` shows each in the docs; no doc states another value for these bounds | AC14 |
| E56 | C4.4 | Absence phrases: `gap-analysis.md:18`, `traceability.md:36`, `implementation-sequence.md:125`, `docs/tasks.md:729`, `docs/local-review.md:314` | each hit has the new text or a stated reason to keep it | AC14 |
| E57 | C4.1 | Retired routes | `docs/local-review.md` retired-route table lists `/tasks/{id}/lineage`; no doc links the retired page | AC12, AC14 |
| E58 | C4.5 | Documented commands for S13 (migration, `inspect-task`) | run once as written; outcome holds; `git status` clean | AC14 |
| E59 | C8.4 | One F13 task with 3 observations, no recovery; compare TR3 events with the stored `phases` list of its attempt | the events with a phase other than `accepted`, `resumed` and `publication_committed` equal the `phases` entries, one for one and in order (3 `evidence_committed` and 3 `canonical_committed` among them); exactly one `accepted` and one `publication_committed` event are added; a near-miss control that drops one `evidence_committed` event fails | AC1 |
| E60 | C2.8 | One task with 999, 1,000 and 1,001 events (three tasks) | `removed_through` 0, 0 and 1; the third has 1,000 retained events, oldest `sequence` 2 | AC1, AC2 |
| E61 | C6.1 | Q4 addresses: `navigation.json` `pipeline` destination; `CompletionInbox.read_task` `task_href`; `POST /campaigns/{id}/tasks` and `POST /proposals/{id}/approve` | unchanged: href `/tasks`, prefixes `["/tasks"]`; `task_href` `/tasks/<id>`; 303 `Location: /tasks/<id>`; the T1 shell answers that location with 200 | AC11 |
| E62 | C5.1 | `git grep -n "task\.status\|task\.events" -- src` | 0 hits in `src/`; no tool registry module is added | AC13 |

- C1 not applicable: no human-text matching; filters take closed codes and UUIDs.
- C2.5 not applicable: S13 adds no configuration table.
- C2.6 not applicable: no graph or seed input.
- C3.1–C3.4, C3.8–C3.10: C3.1 is covered by E19–E20; no new CLI flag, path, parsed language or recognition predicate; S13 reads echo no request value.
- C7 not applicable: no new tool or launcher; process tests use the installed harness.

## Interfaces touched

- `smi_tasks`: `schema.sql` (new table `task_progress_events`, backfill); `store.py` (`events`, `status`, `list` filters, `accepted` writes on each admission path); `worker.py` (event writes in each phase transaction and the refusal); `runnable.py` (no change); `lineage/__init__.py` (support items and availability for TR4); owner codes `invalid_task_event_cursor`, `invalid_task_event_limit`, `invalid_task_list_query`, `unclassified_wait`.
- `smi_tasks.schedules`, `smi_tasks.campaigns`, `smi_tasks.assistant`: admission paths write `accepted` through the task store.
- `smi_review`: new S13 read module and `ApiRouter` routes TR1–TR4; `app.py` serves the shell at `/tasks` and `/tasks/{id}` and removes `/tasks/{id}/lineage`; `task_views.py` and `lineage_views.py` lose the retired views.
- `smi_review/static/client`: T1 screen module, `entry.mjs` mount, inspector kind `task_lineage` in `workspace.mjs`, `catalogs.mjs` `task.*` keys, `navigation.json` unchanged.
- Tables: `task_progress_events` (new). Code lists: phase list, state list, event code list.
- Docs: AC14.

## Out of scope

- Agent tools `task.status` and `task.events` (S14 registers read-only tools over these reads).
- An event stream (server push); polling only.
- Task submission forms, `/tasks/{id}/costs` (S26), the inbox pages (S29), proposals (S14).
- Changes to the S12 regeneration offer or its routes.
- Execution of the human browser checklist (S25/S35); live provider calls.

## Risk flags

- Migration/DDL: yes — new table `task_progress_events` (S13-Q1), with a backfill of `snapshot` events and the 1,000-event retention (S13-Q2).
- Auth/secrets/credentials/live provider: no; actors stay trusted local construction; simulated I/O only.
- Public /api/v1 change: yes — 4 new GET reads (TR1–TR4); no new error code in `codes.py`.
- tools/check.py, CI, agent config, protected files: five `AGENTS.md` files (AC14); `tools/check.py` and CI unchanged.
- Existing tests: retirement (AC12) edits tests that exist at the ticket base (12 files, and `tests/test_source_capabilities.py` if `task_views.py` is deleted; the list is in `.scratch/pilot-roadmap/implementor/S13-plan-notes.md`); this needs the product owner's approval. [S13-Q3]
- Lane: full (S13-L).
- Expected product diff: M — about 1,500–2,500 lines of product code, client and tests.

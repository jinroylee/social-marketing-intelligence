# S13 plan notes

Written against `57bd3a6` (S12 still in review). Contract: `.scratch/pilot-roadmap/contracts/S13-contract.md`.

## Goal

A marketer follows one admitted task through retrieval, publication and completion, and understands a safe wait or a partial failure. The smallest change that meets the spec:

- a task-owned event table, written in each phase transaction;
- four source-free or governed GET reads;
- one client screen (T1) that polls by cursor;
- the inspector kind `task_lineage`;
- the retirement of three legacy English pages.

## Findings from the code (inspected, not executed)

- `acquisition_attempts.phases` is a JSON array of plain strings (`schema.sql:52-63`). An entry has no time, code, attempt, execution or receipt ID.
- `worker._checkpoint` and `_finish` keep only the last 100 entries (`worker.py:179`, `:209`). After a trim, an array index names another entry. No total count is stored. So a cursor over `phases` cannot be stable. That is why the spec condition "adds a table only where cursor or timestamp requirements are unmet" applies (S13 §Owners).
- `publication_committed` is not stored. It is only an observer notification (`worker.py:461`), and `read()` derives it (`store.py:517`). The receipt row `acquisition_task_publications` has no time.
- Each attempt is number 1 (`worker.py:288`). Recovery reuses the attempt and appends to `resumed_by` (last 20 entries). So "same attempt" in S13-A02 is the installed behaviour.
- `AcquisitionTasks.list` is the newest 100 tasks with no filter or cursor (`store.py:415-420`). `CompletionInbox.list` is the same.
- No task JSON read exists under `/api/v1`. All task pages are legacy English HTML (`app.py:289-318`). No agent tool exists (`answers.py:47` uses `tools: []`).
- The inspector knows one kind (campaign candidate), hard-coded in `workspace.mjs:75-79,327-342`. Decision 003 C5 makes each ticket own its new kind.
- `freshness.mjs` shows a `source_free` response with no lease and removes a governed view on `withheld`, on expiry or on an error after expiry.
- The `client_catalog` stage of `tools/check.py` (`tools/check_client.mjs`) needs identical EN and KO key sets and no dynamic `t(` call.

## Design choices (each in the contract)

1. **Event table, not derivation.** Table `task_progress_events`: UNIQUE (task, sequence) and UNIQUE (task, effect identity). Each event is written on the `TaskExecution.transaction` connection in the transaction that commits the phase. A rolled-back phase therefore leaves no event. Session fencing gives one writer per task, so `sequence = head + 1` needs no other lock. `phases` stays as it is, so S13 changes no existing reader.
   - Rejected: a counter column beside `phases`. It still has no per-entry time and no receipt ID, and it is DDL all the same.
2. **Retention 1,000 events per task, trimmed in the writing transaction.** The spec asks for a reset marker for "a cursor behind retained history", so history is bounded. 1,000 is ten times the `phases` bound. `max_records` defaults to 100, which gives at most about 200 evidence and canonical events per attempt.
3. **Reset rule.** A cursor below oldest − 1, or above head, gives `reset: {oldest_sequence}` and events from the oldest retained one. A cursor above head cannot come from this history.
4. **`accepted` in the admission transaction** for each origin. The spec separates "accepted" and "queued". Only the admission transaction knows the acceptance time.
5. **Backfill: one `snapshot` marker per legacy task.** It has `recorded_at` null, and it records the stored status and outcome. No historical phase is invented (S13 §Data migration).
6. **The T1 state is one predicate** for list and detail (IMPLEM-023). Its precedence is in the contract Definitions.
7. **Historical and current are separate.** TR2 is source-free and holds stored historical counts. TR4 is governed: it holds current support usability and publication availability, behind the S10 owner validity ports. This makes S13-A03 ("historical counts remain separate from current usable publication") and S13-A05 (revoke, then removal on the next revalidation) observable on different reads.
8. **Byte bounds** (IMPLEM-020).
   - Fields that grow with stored data: TR2 `attempts` and `publication_ids` (cap 20 each, with count and flag), TR4 `support` (cap 100), `publications` and `attempts` (cap 20), TR3 `events` (limit ≤ 100) and TR1 `tasks` (limit ≤ 100).
   - No S13 read echoes a request value. No item holds free text: codes come from closed lists, and the rest is IDs and times.
   - The worst pages are E10, E11 and E12.
9. **Capped owner reads that S13 calls** (IMPLEM-020):
   - `AcquisitionTasks.list` (LIMIT 100 today; paged by S13);
   - `CompletionInbox.list` (LIMIT 100, not used by S13 reads);
   - `UsageAccounting.task_operations` (newest 100; TR4 links to costs and does not copy them);
   - `TaskLineage` support and publications (S13 adds the caps);
   - `runnable()` (batches of 500; unchanged).

## Lessons and catalog rows applied

- **IMPLEM-015:** C3.11 rows for `after`, `limit` and `cursor`, with the value one above each bound, a 4,300-digit value and a negative value (E13–E16). Stored JSON tampers cover `progress`, `coverage` and the retry time (E19–E21).
- **IMPLEM-017:** each row names its AC. The test map is due before handoff.
- **IMPLEM-019:** AC5 bounds apply to each S13 read, not only TR3.
- **IMPLEM-020:** see choices 8 and 9.
- **IMPLEM-021:** the wait-code rule reuses `RETRYABLE_WAIT_CODES` (E27). The failure-code rule reuses `lineage.TASK_FAILURE_CODES` (E26).
- **IMPLEM-022:** the expected sequences and states are literals (E46).
- **IMPLEM-023:** one T1 state predicate for TR1 and TR2. One envelope per TR3 status path (E33).
- **IMPLEM-014:** each bound appears in the `git grep` row E55.
- **Catalog:**
  - C2.1–C2.4 and C2.7–C2.10 apply.
  - C3.5–C3.7 and C3.11 apply.
  - C4.1, C4.2 and C4.4–C4.6 apply.
  - C5.1, C5.2, C5.4 and C5.5 apply.
  - C6.1, C6.2 and C6.4–C6.6 apply.
  - C8.1–C8.4 apply.
  - C1 and C7 do not apply (the reasons are in the contract).

## Size

The spec says size S. The contract needs a table with a backfill, writes on four admission paths and eight worker points, four routes, a client screen, an inspector kind and a retirement. I estimate size M. The lane is full in any case (DDL and a public API).

## Questions for the product owner

1. **[S13-Q1] Event table (DDL).** The installed `phases` array cannot give a stable cursor or per-event times, because of the 100-entry trim, no stored count and no time per entry.
   - A: add `task_progress_events` (the contract). *Recommended.*
   - B: derive events from `phases` and add a total-count column. This is also DDL, it still has no per-event time, and it breaks S13-A01 after a trim.
   - C: derive with no DDL, and treat every trim as a reset. The timeline then has no event times, so T1 cannot show when a phase happened.
2. **[S13-Q2] Retention per task.**
   - A: 1,000 newest events, trimmed in the writing transaction. *Recommended.*
   - B: 100, the same as `phases`.
   - C: no trim. The reset marker is then needed only for a cursor above head.
3. **[S13-Q3] Retirement and existing tests.** Retire the legacy HTML views of `GET /tasks`, `GET /tasks/{id}` and `GET /tasks/{id}/lineage`. Keep `/tasks/{id}/costs`, the submit form, the inbox and the proposals. This edits tests that exist at the base (`tests/test_task_lineage.py:166-406`, `tests/test_tasks.py`, `tests/client/task-coverage.mjs` and others), only for the retired views, with one parity test per retired view.
   - A: approve this. *Recommended.*
   - B: keep the legacy views and defer retirement. This conflicts with the S13 §UI obligation.
4. **[S13-Q4] T1 URLs.**
   - A: the client shell serves T1 at the installed paths `/tasks` and `/tasks/{id}`. *Recommended.* The `pipeline` navigation prefix, the `/tasks/{id}` link of `CompletionInbox` and the 303 of `POST /campaigns/{id}/tasks` then do not change.
   - B: use the S12 pattern `/?view=tasks` and `/?view=task&task=<id>`. Then `navigation.json`, the inbox `task_href`, the redirects and their tests change, and the path-prefix navigation needs a view rule.
5. **[S13-Q5] Agent tools `task.status` and `task.events`.** No tool framework exists. S14 lists these tools in its own tool set.
   - A: S13 delivers the owner reads only, and S14 registers the read-only tools over them. *Recommended.*
   - B: S13 adds a minimal tool registry with the two tools. This creates a registry before S14 decides its shape.
6. **[S13-Q6] Event granularity.**
   - A: one event for each committed phase, the same as `phases` (one `evidence_committed` and one `canonical_committed` per observation). *Recommended:* this needs no new aggregation rule, and retention bounds it.
   - B: one event per stage change, with counts. This is fewer events, but it adds an aggregation rule and its edge cases.
7. **[S13-Q7] `accepted` event.**
   - A: write it in each admission transaction (campaign, approved assistant proposal, schedule tick, campaign discovery). *Recommended.*
   - B: no `accepted` event. T1 then shows acceptance from `submitted_at` only, and the timeline starts at `collecting`.
8. **[S13-Q8] Revoked support in TR4.**
   - A: leave out each revoked or restricted support item, count it in `support_restricted`, and keep the read `governed`. *Recommended:* the other stages and counts stay visible.
   - B: make the whole TR4 envelope `withheld` when any item is restricted. This is the S10 candidate rule, but one revoked item then hides the whole pipeline view.

## Spec check

I found no conflict. The spec allows a table "only where cursor or timestamp requirements are unmet", and the findings above show that they are unmet. S13-Q1 asks the owner to confirm this.

# S14 parity check: Validator report

Role: validator. Generation: 7903cb8a8b654ce788921222d0b21ca6. Dispatch: S14-parity-check.

Step 0:
- `pwd` = /Users/makinarocks/smi-h2/sources/validator/7903cb8a8b654ce788921222d0b21ca6/tree
- `git rev-parse HEAD` = 2b5c6a1b198c074fa4d2113ffdb5cf176073010b
- `git branch --show-current` = empty (detached HEAD)
- The product files equal the code head cf7247f.

Scope: `git diff 7cc96c9 cf7247f -- src tests docs`. I did not report again the known issues S14-R2-C1 to C5, the S12 R5 race, or the decided points.

Own probe: `OUT/probes/test_validator_parity_probe.py`. It ran through `dbtest_lock.sh --managed validator`, in two runs, both with exit 0. Logs: `OUT/probes/probe.log` and `OUT/probes/probe-p4.log`. There was no full-suite run and no live call.

Result: **BLOCKER 0, MAJOR 0, MINOR 5.** None of the five is pre-existing. None needs hand-edited stored data.

---

## 1. Parity with the retired pages and form routes (base 7cc96c9)

I compared every fact of the base views with the new reads, commands, screen and inspector:
- `proposal_views.index` (base lines 9–14);
- `proposal_views.detail` (52–81);
- `enrichment_views.proposal_form` (23–34);
- `enrichment_views.detail` (37–62);
- the base `app.py` routes at lines 193–212, 304–324 and 444–492.

These facts are present:

| Retired fact | Where it is now |
|---|---|
| Index: purpose, created time | AR1 `purpose` and `created_at` (the A1 list also shows intent, route, approval state and a task link) |
| Detail: workspace, proposer, created time, purpose, intent, limits, scope version, digest | AR2 |
| Detail: subjects, queries, window, route and version | AR2 |
| Detail: references, profile supplement, policies, capability | AR2 (the S14-G1 fields) |
| Detail: route description texts for fixture, keyword and live | `research.routeDescription.*`, the same wording |
| Detail: approval (ID, approver, time) | AR2 `approval` (the approval `request_id` is left out on purpose by the contract) |
| Detail: task link; approval checkbox and action | AR2 task link; AC2 behind the confirmation box (separate AC3 by the split) |
| Form: gap, intent default by gap (refresh / fill), the four scope fields | AR3 + `research.mjs` form, `REFRESH_GAPS` |
| Form: the synthetic choice | `data-include-synthetic` + AC1 |
| Journey: answer link, ask-again link, gap, "answer stays unchanged" note | AR4 + `research.journey.answerNote` |
| Journey: task status and link, completion and inbox link, "completion not recorded" note | AR4 `task`, `completion`, `research.journey.noCompletion` |

The S14-G1 decision intentionally leaves out the internal scope keys that the base detail page printed as raw JSON: `manifest_hash`, `execution_digest`, `discovery_context` and the derived `discovery`. I do not count them as a loss.

Four parity facts are missing or wrong. Three are on the retired pages; F2 is on the answer page, which stays.

### F1 (MINOR, not pre-existing): an interrupted journey save cannot be resumed from A1, and the A1 text gives a step that does not work

- **Base:** `enrichment_views.py:47-53`. For a journey whose proposal save stopped, the page showed a retry form. The form was filled with the saved scope **and the original request identity** (`retry = {'request_id': [journey['request_id']], …}`), so one POST reopened the same journey.
- **Head:**
  - AR4 gives only `pending_scope`. It holds no request identity.
  - `openJourney` (`research.mjs:425`) shows only the note `research.journey.pending` (`catalogs.mjs:874`; KO 1963): "The proposal save stopped before its end. Send the same scope again from the original answer to reopen it."
  - The A1 form always makes a fresh request ID. A fresh ID saves a *new* journey, because `AssistantEnrichment.propose` matches on `request_id` only.
- **Reproduction** (`test_p1_interrupted_save_resend_from_the_answer`): I used the existing E52 fault helper (a fault trigger, not edited data) and then did what the note says:
  ```text
  P1 {"journeys": 2, "pending_after": true, "pending_before": true, "resend": [200, "ceb2784c-…"], "same_journey": false, "unlinked": 1}
  ```
  The original journey stays pending forever, and a second journey exists.
- **Scope:** recovery works only in the same browser session (the kept command handle, `exact-local-resume`). After a reload or a restart there is no way back.
- **Test:** the approved Q5c edit (`tests/test_assistant_enrichment.py:253-254`) now asserts that no retry form exists. The test uses its own fixed R, not an ID taken from the screen.
- **Severity: MINOR.** The input is real: a crash between two commits. It is rare, and no data is lost: the user can save a new journey. Recovery is not in the AC14 parity list, but the retired page had this action, and the new text gives a step that does not work.

### F2 (MINOR, not pre-existing; caused by the approve/submit split): the answer page labels an approved journey "Awaiting exact proposal approval"

- **Head:** `src/smi_review/enrichment_views.py:15`, which S14 changed, still renders `journey["task"]["status"] if journey["task"] else "Awaiting exact proposal approval"`.
- Before S14, approval and submission were one action, so "no task" meant "not approved". After AC1/AC2, a journey can be approved with no task. That is the normal approved-but-unsubmitted state (AC6).
- **Reproduction** (`test_p4_answer_page_status_of_an_approved_unsubmitted_journey`):
  ```text
  P4 {"answer_page_line": "Saved enrichment journey</a> · Awaiting exact proposal approval</p>…", "approve": [200, "approved"], "ar2_actions": ["submit"], "ar2_approval": true}
  ```
- **Severity: MINOR.** The page shows a wrong state on a reachable, normal input. The A1 views themselves show the state correctly. This is a different instance from S14-R2-C4, which is the `docs/tasks.md` text.

### F3 (MINOR, not pre-existing): the scope review's answer link drops the saved synthetic choice

- **Head:** `research.mjs:272` builds `/knowledge/answers/${data.answer_id}` with no query. The journey view (`research.mjs:430`) adds `?include_synthetic=yes` for a journey saved with `include_synthetic` true.
- AR2 has no `include_synthetic` field, so the scope review cannot add the query.
- **Base:** the base journey page always used the saved suffix (`enrichment_views.py:39-41`).
- **Reproduction** (`test_p2_ar2_answer_link_of_a_synthetic_journey`):
  ```text
  P2 {"ar4_include_synthetic": true, "plain_status": 422, "plain_excluded": true, "with_query_status": 200, "reads_unchanged": true, ...}
  ```
  The link of the scope review opens an error page ("Action needs attention").
- **Severity: MINOR.** It is a broken navigation link for a synthetic journey, which is a documented development path.

### F4 (MINOR, not pre-existing): the A1 proposal list has no link to `/proposals/new`

- **Base:** `proposal_views.py:11`. The index started with "Supply an enrichment proposal" → `/proposals/new`.
- **Head:**
  - `openList` (`research.mjs:233-262`) has no such link.
  - The navigation registry has only `/proposals` (`static/client/navigation.json:145-150`).
  - The only other link to the form is the keyword hint on the task page (`task_views.py:21`).
- `GET /proposals/new` stays in service (S14-Q3). From the Proposals menu, users can reach it only by typing the URL.
- **Severity: MINOR.** It is a lost link on a retired page. No result is wrong.

The four parity tests (`tests/test_research_parity.py`) cover the index, detail, form and journey facts listed in AC14. They do not cover F1, F3 or F4, and AC14's parity list does not name them.

---

## 2. Secrecy and access of the new reads, screen and tools: no findings

What I checked:
- **No source text:**
  - AR1 projects only the ID, time, purpose, intent, route, approval flag and task ID (`proposals.page`).
  - AR2 and AR4 project only the contract keys. Each receipt holds only IDs, the digest and the status.
  - AR5 is the only governed read. It composes the ingestion and knowledge validity ports, and it withholds with only `selection` and `reason`.
- **No path or credential:**
  - `manifest_path`, `manifest_hash`, `execution_digest` and `discovery_context` are not projected.
  - The tool errors hold no argument value. A name outside `TOOLS`/`HUMAN_ONLY` gives `tool` null.
  - `references` and `capability` are shown as S14-G1 requires.
- **Reply budget:** every AR route goes through `reply.read` with a `ReplyShape`; the capped lists are `references`, `journeys` and `findings`. The tool cap of 1,048,576 bytes is checked after the owner call (`tools/__init__.py`, `call`).
- **Reads write nothing:** P2 compared the snapshot before and after AR1, AR2, AR3, AR4 and AR5 for an approved synthetic journey: `reads_unchanged: true`.
- **Empty and error states:**
  - An empty list shows `research.list.empty`.
  - A null gap shows `research.enrichment.noGap` and disables the save.
  - A supplied proposal gives AR5 `not_applicable`.
  - A not-found or malformed ID shows the not-found text and sends no request.
  - The A1 reason texts cover every code of `A1_REASONS`.
- **No agent action without a saved human approval:**
  - `proposal.approve` is `HUMAN_ONLY`.
  - `enrichment.submit` calls `submit_approved`, which needs a stored approval row.
  - Approval rows come only from `approve_proposal`, and `TaskAuthority.require_approver` requires kind `human` and a configured approver.
  - `ToolContext` refuses an agent that is not kind `automation`.
  - `enrichment.propose` saves only the human `supplied_scope`, as the context requester.
  - `campaign.recommend` never calls `regenerate`.

---

## 3. Edits to existing test files

I checked every changed line in the 12 existing test files:
- `test_assistant_enrichment.py`, `test_tasks.py`, `test_keyword_discovery.py`, `test_live_discovery.py`, `test_supplementation.py`;
- `test_task_retirement.py`, `test_source_capability_docs.py`, `test_source_capabilities.py`;
- `test_decisions_commands.py`, `test_task_callers.py`, `test_task_reads_http.py`, `test_campaign_coverage.py`.

What I found:
- Every changed line is inside a Risk-flags range (S14-Q5, Q5b, Q5c, Q6, Q7, Q8b).
- The owner outcomes stay as AR/AC assertions: 400 for an unconfirmed or forged body, 409 conflicts, `proposal_input_changed` after a manifest change, `duplicate` retries, one task per approval, CSRF/Origin, the approval identity reopened after restart, and the completion outcome and counts.
- `test_source_capabilities.py:211` *adds* two modules to the import check. The Risk flags say "only with approval"; the change strengthens the test, so I record it only as a note.
- Each retired page has a parity test (`tests/test_research_parity.py`, 4 tests). Each retired POST route has a 404/no-row test (`tests/test_research_retirement.py`).

### F5 (MINOR test quality, not pre-existing; inside approved line ranges): some edited assertions now check only the test's own data

- **`tests/test_tasks.py:654-655` and `661-664`:** `retry = {**approval, …}` and then `trusted = retry`. The assertions compare the test's own dicts (`trusted['payload']['scope_digest'] == proposal['scope_digest']`, `trusted['request_id'] == retry['request_id']`, `confirmed is True`).
  - Base lines 648–660 checked that the *server's* re-rendered form kept the request ID and the trusted digest and dropped the forged actor field.
  - The A1 design intentionally uses a fresh request ID for each click, so the base invariant changed on purpose. The client side is covered by `tests/client/research.test.mjs:505` (kept request ID on an unknown result; reason and no retry on a 409).
- **`tests/test_task_retirement.py:85`:** the `re.fullmatch(r'/tasks/…', …)` matches a string that the test itself builds from `fields['task_id']`. The real outcome (T1 shows the new task) is still asserted at lines 86–89.
- **`tests/test_source_capability_docs.py:183-185`:** the test chooses `keywordUnranked`/`keywordRanked` with its own conditional, so the product selection (`routeDescriptionKey`) is not exercised here. It is covered at `tests/client/research.test.mjs:623`.
- **Severity: MINOR.** No owner outcome lost coverage. The lines are within the approved ranges (Q5/Q5b), so I flag them for the sign-off: the owner can accept them or ask for the dead lines to be removed.

---

Votes by severity: BLOCKER 0, MAJOR 0, MINOR 5 (F1–F5).

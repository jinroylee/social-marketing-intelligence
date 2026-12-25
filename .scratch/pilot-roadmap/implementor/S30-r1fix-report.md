# S30 fix F1 report: the ordered lock is opt-in

Goal: the P1 paths and each packet operation take the ordered lock of E179, and no reader of the same rows can deadlock with them (S30-D1, S30-D2).

**State: the packet operations are fixed. 12 other readers can still deadlock with LR3 and need a decision.**

## Measurement of the other readers

One reader stops after its first interpretation lock, and the P1 read then runs into it. At most 20 rounds; the run stops at the first 503. The saved query has several publications.

| Reader | As it is now | When each `read` asks | Shared row locks (prototype) |
|---|---|---|---|
| plain query read (saved search page, agent tool, CLI) | 503 in round 1 | not run | 20 of 20 clean |
| `read_comparison` | 503 in round 1 | not run | 20 of 20 clean |
| `read_shortlist` | 503 in round 1 | not run | 20 of 20 clean |
| comparison page R13 | 503 in round 1 | not run | 20 of 20 clean |
| shortlist view R14 | 503 in round 1 | not run | 20 of 20 clean |
| `CampaignPlanning.read` | 503 in round 1 | not run | 20 of 20 clean |
| `KnowledgeAssistant.read` | 503 in round 1 | not run | 20 of 20 clean |
| `KnowledgeGraph.read` | 503 in round 1 | not run | 20 of 20 clean |
| graph seed page | 503 in round 1 | not possible: `test_e25` permits one `validity` call | 20 of 20 clean |
| alert investigation | 503 in round 1 | 20 of 20 clean | 20 of 20 clean |
| conversation log, answers over different posts | 503 in round 1 | **503 in round 1** | 20 of 20 clean |
| graph branch over 19 pinned results | 503 in round 1 | **503 in round 1** | 20 of 20 clean |
| `KnowledgeQueries.search`, `recommend`, one publication read | 20 of 20 clean | | 20 of 20 clean |

- The first nine and the last row ran beside LR3 and LR5. The graph branch also ran beside LR5 as it is now. All other cells ran beside LR3 only.
- Runs: `implementor-20261226024832-92606`, `implementor-20261226025244-94662`, `implementor-20261226025345-94923`, prototype `implementor-20261226025423-95165`. The tables are in `S30-r1fix-evidence/measure-*.txt`.
- The conversation log and the graph branch open several saved results in one transaction. Each result is in ID order then, but the results are not in one order. Thus the ask cannot fix them.
- Not measured: the dispatch check of an answer (`_inputs_permitted`), the ranking reads and `save_shortlist`. They use the same reads.

The cause is the lock mode. `read_interpretations` locks the rows `FOR UPDATE`, so two readers exclude each other. The readers only need to keep a purge out. `FOR SHARE` does that, and two readers do not wait for each other.

The prototype changes two words: `FOR UPDATE OF a` to `FOR SHARE OF a` in `KnowledgeStore.read_interpretations` and in `KnowledgeQueries._lock_support` (`S30-r1fix-evidence/prototype-shared-locks.diff`). It is not in the tree. With it, 15 test files for knowledge, publications, packets, revocation, purge, graph pages, conversations and the E179 barrier gave 471 passed and 2 failed (run `implementor-20261226031010-97519`). The two failures are the known Python 3.14 ones.

Options:

| Option | Change | Result |
|---|---|---|
| S (recommended) | shared row locks, the two words above | each measured pair is clean; no more reads; `test_e25` stays. The lock mode changes for each reader of the knowledge owner. The ask is then not necessary against another reader and can go in the same step. The "Lock order" item of the contract (line 611) needs new words, because a plain read does not lock in ID order |
| K | the readers of one saved result ask; the graph and the conversation log first lock all their results through a new lock method without `validity` | the contract words stay; more code in the ingestion, knowledge, graph and assistant owners. I did not try it |
| N | nothing more | a 503 stays possible for the 12 readers beside a P1 path. A retry can succeed |

I did not add the ask to the readers of one result. With option S that code would go again.

## Inputs

- The request of S30-r1fix2, S30-D1 in `reviews/S30-constraints.md` and F1 in `reviews/S30-r1fix/accepted.md`, read from `coord/pilot-roadmap` without a merge.
- Start head: `d4fc8d782f879369419f585978827b0d6e024c34`, clean.

## Commits

| Commit | Content |
|---|---|
| `de591786` | failing tests: `tests/test_s30_lock_ask.py` |
| `ecf819fc` | the fix, the documents, and one more test row (LR5 of an answer packet) |
| `e6134fa4` | failing tests: each packet operation beside LR3 and LR5 (S30-D2) |
| `bc73360e` | the fix: `_view` always asks |
| `275f0fb8` | the documents of S30-D2 |

Interface: one keyword, `ordered_locks=False`, on `KnowledgeQueries.read`. `KnowledgeAssistant.read`, `CampaignStore.read_comparison`, and `CampaignStore.read_shortlist` pass it on. `OperationalReviews._view` always asks. Without the keyword, `read` runs the statements of the base.

Documents: `docs/planning.md`, `docs/evaluation.md`, and one sentence each in `src/smi_campaigns/planning/AGENTS.md` and `src/smi_review/quality/AGENTS.md`. Both files are in the S30-Q6 list and in the old manifest. No existing test changed, and no client file changed.

## Callers of `KnowledgeQueries.read`

| Caller | Asks |
|---|---|
| `CampaignPlanning._shortlist_read`, for LC2 `add_note` and LR3 `note_page` (through `read_shortlist`, `read_comparison`) | **yes** |
| `OperationalReviews.preview` (LR5), `export_with_disposition` (LC3), `export`, `read`, `record` (through `_view`, then `read_shortlist` or `KnowledgeAssistant.read`) | **yes** |
| `OperationalReviews._view`, its second read `read_comparison` | no; the first read of the same transaction holds the locks |
| `KnowledgeQueries.search`, the read at its end | no |
| `KnowledgeGraph._usable_support` (two reads) and the graph page `_display` | no |
| `KnowledgeAssistant._inputs_permitted`, and `KnowledgeAssistant.read` for `ask`, the conversations (two calls) and `smi_tasks/assistant` | no |
| `CampaignStore.read_comparison` for ranking (`store.py:503`, `:639`), `save_shortlist` (`:763`), the CLI and two tools | no |
| `CampaignStore.read_shortlist` for `CampaignPlanning.read`, the CLI, `smi_tasks/campaigns`, `smi_tasks/store.py:144` and `tools/pilot_evaluation.py` | no |
| `smi_campaigns/reads.py:959` (comparison and shortlist pages) | no |
| `smi_monitoring/context/store.py` (alert investigations) | no |
| `smi_review/app.py` (saved knowledge search), `smi_review/tools` (agent tool), `smi_ingestion/cli.py` | no |

`tools/benchmark_retrieval.py:190` only names `read` for a profile. `KnowledgeStore.read` is another method and did not change.

## Tests

`tests/test_s30_lock_ask.py`, 14 tests:

- LR3, LC2, LR5 of a recommendation and LR5 of an answer: while the path waits for one claim, a claim with a higher ID that is earlier in member order is free.
- `export`, LC3, `read` and `record`, each beside LR3 and LR5: 20 rounds, no 503. Before the fix all 8 gave 503 in round 1 (run `implementor-20261226024148-90930`).
- A plain knowledge query read and a shortlist read make no `validity` call. The row of the CLI packet read is removed from this S30 test, because S30-D2 says the opposite.

| Mutation | Tests that fail |
|---|---|
| none (at `ecf819fc`) | none, 8 passed with `test_e25` |
| LR3 and LC2 do not ask | the LR3 row and the LC2 row |
| LR5 does not ask | both LR5 rows |
| the assistant does not pass the ask on | the LR5 answer row |
| `read` asks by default | the plain read row and `test_e25` |

Before the fix (run `implementor-20261226013507-70150`): the three rows of the plain reads and `test_e25` failed.

## Checks at `275f0fb8` (S30-r1fix3)

The Python default is 3.14.9. The 72 files are the same as in S30-r1fix2, in four consecutive runs. No connection drop occurred.

| Check | Run | Result |
|---|---|---|
| part 1 of 4 | `implementor-20261226032809-473` | exit 0: 424 passed |
| part 2 of 4 | `implementor-20261226033452-2904` | **exit 1**: 1014 passed, 2 failed |
| part 3 of 4 | `implementor-20261226035532-17338` | exit 0: 455 passed |
| part 4 of 4 | `implementor-20261226040550-22351` | **exit 1**: 644 passed, 4 failed |
| total | | 2537 passed, 6 failed, 0 errors |
| ruff on `src tests tools`; mypy on the 6 changed Python files | | passed |
| lint-imports; `tools/check_docs.py` | | 11 kept, 0 broken; passed |

The 6 failures are the known ones of Python 3.14: `tests/test_graph_pages.py` 2 and `tests/test_task_status.py` 4, the same tests as below. No new failure appears. `test_e25` and all barrier tests passed.

## Checks at `ecf819fc` (S30-r1fix2)

All at `ecf819fc`. The Python default is 3.14.9.

| Check | Run | Result |
|---|---|---|
| 72 test files: each file that names `KnowledgeQueries`, `KnowledgeAssistant`, `CampaignStore`, `CampaignPlanning` or `OperationalReviews`, `tests/test_graph_pages.py` and all `tests/test_s30_*.py` | `implementor-20261226014947-74743` | **exit 1**: 2034 passed, 9 failed, 501 errors |
| The 20 files with a failure or an error, alone | `implementor-20261226021806-85124` | **exit 1**: 931 passed, 6 failed, 37 errors |
| The 3 files with an error in that rerun, alone | `implementor-20261226023747-89369` | exit 0: 96 passed |
| `tests/test_s30_lock_ask.py`, 4 mutations | `implementor-20261226014325-72988` | each mutation fails its rows |
| ruff on `src tests tools`; mypy on the 6 changed Python files | | passed |
| lint-imports; `tools/check_docs.py` | | 11 kept, 0 broken; passed |

- The 501 and the 37 errors are database connection drops on port 6543. Each of these tests passed in a rerun.
- 3 of the 9 failures passed in the rerun. Two were connection drops. The third, `test_cli_export_record_reopen_uses_named_actor_and_does_not_fill_human_fields`, failed in a subprocess, and the log does not show the reason.
- The other 6 failures are in the old Python 3.14 list, in both runs: `test_graph_pages.py` 2 (`test_e16...[depth_10000]`, `test_e53_e57...[depth_10000-knowledge_query_results-coverage]`) and `test_task_status.py` 4 (`test_e71...` with depth 10000). No new failure appears.
- `test_e25` and the E179 barrier tests passed.

No full suite, recorder or Node run, as the ticket says. The approval commit `f442d632` is out of date: the head and two protected files changed.

## Lessons applied

- IMPLEM-001: each caller of the shared owner is listed, and each kind of reader is measured.
- IMPLEM-014: each document sentence about the lock order is corrected, except the contract.
- IMPLEM-011: after the second correction of one class I looked for the cause that all readers share, the lock mode.
- IMPLEM-017: each ask has a mutation that fails its row.

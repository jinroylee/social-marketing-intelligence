# S30 fix F1 report: shared interpretation locks, and an ordered lock on request

Goal: no read of saved knowledge gives a P1 read a 503 through a lock cycle (F1, S30-D1, S30-D2, S30-D3).

**State: fixed. Each measured reader runs beside LR3 and LR5, and the P1 read does not wait for it.** One old deadlock between two other paths stays open, see "Open finding".

## The fix of S30-D3

- `KnowledgeStore.read_interpretations` and `KnowledgeQueries._lock_support` lock the interpretation rows `FOR SHARE OF a`, not `FOR UPDATE OF a`. Two reads do not wait for each other for these rows.
- A purge still waits for a read, and a read still waits for a purge.
- The ordered lock of the P1 paths and the packet operations stays (S30-D2). It has a purpose beside a search and a purge, which lock the rows for update in ID order.
- **Contract edit** (`contracts/S30-contract.md`, line 611, "Lock order"): the item now gives the shared lock, the callers that ask for the ordered lock, and the order without the request. No other line names the ask rule. Row E179 did not change.
- **Extra commit `bbf0a5c9`, not in the ticket:** the types stage of `tools/check.py` checks each changed file. `src/smi_knowledge/store.py` had 6 old mypy errors and was not a changed file before. The commit adds three type annotations and renames one local variable. The behaviour is the same.

## Open finding: a plain read beside a search

`KnowledgeQueries.search` locks its nominated rows for update, in ID order. A plain read of a saved query locks one publication after the other. In the barrier probe the search got `DeadlockDetected` in 5 of 5 rounds.

- It is not new: 5 of 5 rounds with the code before S30-D3 too (runs `implementor-20261226043518-32180` before, `implementor-20261226043506-32051` after; probe `S30-r1fix-evidence/measure_search.py.txt`).
- No P1 path is in this pair. LR3 and LR5 ask for the ordered lock, and their rows beside a search pass.
- I did not change it, because S30-D3 names two places only. I did not measure the other plain readers beside a search.

## Measurement before S30-D3 (S30-r1fix3)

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

Option S of that report, the shared row locks, is the decision S30-D3.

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
| `0d11f987` | failing tests: each reader beside LR3 and LR5, and the purge tests (S30-D3) |
| `bf7c4ed7` | the fix: the shared lock at the two places |
| `bbf0a5c9` | type annotations in `src/smi_knowledge/store.py` |
| `2153b693` | the contract item, the documents and the two AGENTS.md sentences |

Interface: one keyword, `ordered_locks=False`, on `KnowledgeQueries.read`. `KnowledgeAssistant.read`, `CampaignStore.read_comparison`, and `CampaignStore.read_shortlist` pass it on. `OperationalReviews._view` always asks. Without the keyword, `read` runs the statements of the base, with the shared lock mode.

Documents: `docs/planning.md`, `docs/evaluation.md`, `docs/knowledge.md`, the contract item, and one sentence each in `src/smi_campaigns/planning/AGENTS.md` and `src/smi_review/quality/AGENTS.md`. Both files are in the S30-Q6 list and in the old manifest. No existing test changed, and no client file changed.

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

`tests/test_s30_lock_ask.py`, 47 tests:

- LR3, LC2, LR5 of a recommendation and LR5 of an answer: while the path waits for one claim, a claim with a higher ID that is earlier in member order is free.
- `export`, LC3, `read` and `record`, each beside LR3 and LR5: 20 rounds, no 503. Before the fix all 8 gave 503 in round 1 (run `implementor-20261226024148-90930`).
- 13 readers, each beside LR3 and LR5, 5 rounds: the reader holds its first interpretation lock, and the P1 read ends with 200 before the reader continues. The 13 are the 12 readers of the table and one publication read.
- `search` and `recommend` beside LR3 and LR5, 5 rounds: 200. The P1 read can wait for them, because they lock for update.
- A purge waits for a read of the same row, the read keeps its text, and then the purge removes the copy.
- A read waits for a running purge and shows no purged text.
- A retention loss waits for a read of a saved query. The source locks alone also give this result.
- A plain knowledge query read and a shortlist read make no `validity` call. The row of the CLI packet read is removed from this S30 test, because S30-D2 says the opposite.

Before the fix of S30-D3 (run `implementor-20261226041834-26999`): 34 failed, 13 passed. 24 reader rows gave 503 in round 1. The 2 rows of the publication read waited. The 8 packet rows failed, because they now also demand that the P1 read does not wait. The 3 purge tests passed before the fix: they guard behaviour that must stay. After the fix with `test_e25` (run `implementor-20261226042324-28286`): 48 passed.

| Mutation | Tests that fail |
|---|---|
| `read_interpretations` takes no row lock | the first two purge tests (run `implementor-20261226043342-31159`) |
| the ordered step locks for update again | the rows of the plain query and of `export` (run `implementor-20261226043416-31515`) |
| none (at `ecf819fc`) | none, 8 passed with `test_e25` |
| LR3 and LC2 do not ask | the LR3 row and the LC2 row |
| LR5 does not ask | both LR5 rows |
| the assistant does not pass the ask on | the LR5 answer row |
| `read` asks by default | the plain read row and `test_e25` |

Before the fix (run `implementor-20261226013507-70150`): the three rows of the plain reads and `test_e25` failed.

## Checks at `2153b693` (S30-r1fix4)

The Python default is 3.14.9. The 79 files are the 72 of S30-r1fix3, each file that names `KnowledgeStore`, `KnowledgeQueries` or `read_interpretations`, the 15 files of the prototype run and all `tests/test_s30_*.py`. No connection drop occurred.

| Check | Run | Result |
|---|---|---|
| part 1 of 4 | `implementor-20261226043605-32626` | exit 0: 439 passed |
| part 2 of 4 | `implementor-20261226044246-34068` | **exit 1**: 1046 passed, 2 failed |
| part 3 of 4 | `implementor-20261226050202-40905` | exit 0: 481 passed |
| part 4 of 4 | `implementor-20261226051342-52313` | **exit 1**: 691 passed, 4 failed |
| total | | 2657 passed, 6 failed, 0 errors |
| ruff on `src tests tools`; mypy on the 3 changed Python files | | passed |
| lint-imports; `tools/check_docs.py` | | 11 kept, 0 broken; passed |

The 6 failures are the known ones of Python 3.14: `tests/test_graph_pages.py` 2 and `tests/test_task_status.py` 4, the same tests as below. No new failure appears.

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
- IMPLEM-014: each document sentence about the lock order is corrected, now also the contract item.
- IMPLEM-011: after the second correction of one class I looked for the cause that all readers share, the lock mode.
- IMPLEM-017: each ask and the shared lock have a mutation that fails its test.

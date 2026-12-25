# S30 fix F1 report: the ordered lock is opt-in

Goal: `KnowledgeQueries.read` takes the ordered lock of E179 only when the caller asks. LR3, LR5 and LC2 ask (S30-D1).

**State: F1 is fixed as decided. The decision conflicts with contract row E179.** See the next section.

## Conflict: S30-D1 and contract row E179

E179 asks for no deadlock and no 503 for "LR5 and CLI `record`". S30-D1 says that only LR3, LR5 and LC2 ask. `record` and LC3 then lock the interpretations in member order, and LR3 and LR5 lock them in ID order. Over a result of several publications they deadlock.

I measured each pair with a barrier after the first lock, 20 rounds at most, stop at the first 503:

| Pair | As decided | When each packet path asks |
|---|---|---|
| CLI `record` and LR5 (the E179 pair) | 503 of LR5 in round 1 | 20 of 20 without a 503 |
| CLI `record` and LR3 | 503 of LR3 in round 1 | 20 of 20 without a 503 |
| LC3 and LR5 | 503 of LR5 in round 1 | 20 of 20 without a 503 |
| LC3 and LR3 | 503 of LR3 in round 1 | 20 of 20 without a 503 |

- Runs: `implementor-20261226014654-73875` (as decided), `implementor-20261226014718-74057` (a temporary change of one default, `_view(..., ordered_locks=True)`, restored). `test_e25` and `tests/test_operational_reviews.py` also passed with that change.
- An earlier probe with LC2, two LR3 and LC3 (or the CLI `read`) at the same time: LC2 and both LR3 gave 503 in round 1 (run `implementor-20261226014550-73571`).
- PostgreSQL stops one side. No data was wrong in the probes. A retry can succeed.
- Before this fix each reader took the ordered lock, so these pairs did not have this conflict. This fix opens it. My text of option A did not name it.
- The same conflict is possible between a P1 path and each other reader that does not ask. I did not measure those readers.

The probe is `S30-r1fix-evidence/probe_e179_pairs.py.txt`. It is not a test of the tree, because it would fail as decided.

Options:

| Option | Change | Result |
|---|---|---|
| A2 (recommended) | the packet owner always asks: `export`, LC3, CLI `read` and `record`, as LR5 does | E179 holds for its pairs; `test_e25` stays; the packet owner makes one more validity read for each `_view`. The row "review packet" of my new test changes |
| A1 | keep S30-D1 as it is | E179 and the lock order text of the contract change; a 503 stays possible for these pairs |

I did not change the contract. Its "Lock order" item (line 611) still says that every `read` over several publications takes the ordered locks.

## Inputs

- The request of S30-r1fix2, S30-D1 in `reviews/S30-constraints.md` and F1 in `reviews/S30-r1fix/accepted.md`, read from `coord/pilot-roadmap` without a merge.
- Start head: `d4fc8d782f879369419f585978827b0d6e024c34`, clean.

## Commits

| Commit | Content |
|---|---|
| `de591786` | failing tests: `tests/test_s30_lock_ask.py` |
| `ecf819fc` | the fix, the documents, and one more test row (LR5 of an answer packet) |

Interface: one keyword, `ordered_locks=False`, on `KnowledgeQueries.read`. `KnowledgeAssistant.read`, `CampaignStore.read_comparison`, `CampaignStore.read_shortlist` and `OperationalReviews._view` pass it on. Without the keyword, `read` runs the statements of the base.

Documents: `docs/planning.md`, `docs/evaluation.md`, and one sentence each in `src/smi_campaigns/planning/AGENTS.md` and `src/smi_review/quality/AGENTS.md`. Both files are in the S30-Q6 list and in the old manifest. No existing test changed, and no client file changed.

## Callers of `KnowledgeQueries.read`

| Caller | Asks |
|---|---|
| `CampaignPlanning._shortlist_read`, for LC2 `add_note` and LR3 `note_page` (through `read_shortlist`, `read_comparison`) | **yes** |
| `OperationalReviews.preview`, LR5 (through `_view`, then `read_shortlist` or `KnowledgeAssistant.read`) | **yes** |
| `OperationalReviews.export_with_disposition` (LC3), `export`, `read`, `record` | no |
| `OperationalReviews._view`, its second read `read_comparison` | no; for LR5 the first read of the same transaction holds the locks |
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

`tests/test_s30_lock_ask.py`, 7 tests:

- LR3, LC2, LR5 of a recommendation and LR5 of an answer: while the path waits for one claim, a claim with a higher ID that is earlier in member order is free.
- A plain knowledge query read, a shortlist read and a CLI packet read make no `validity` call.

| Mutation | Tests that fail |
|---|---|
| none | none, 8 passed with `test_e25` |
| LR3 and LC2 do not ask | the LR3 row and the LC2 row |
| LR5 does not ask | both LR5 rows |
| the assistant does not pass the ask on | the LR5 answer row |
| `read` asks by default | the plain read row and `test_e25` |

Before the fix (run `implementor-20261226013507-70150`): the three rows of the plain reads and `test_e25` failed.

## Checks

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

- IMPLEM-001: each caller of the shared owner is listed. This list found the conflict.
- IMPLEM-014: each document sentence about the lock order is corrected, except the contract.
- IMPLEM-017: each ask has a mutation that fails its row.

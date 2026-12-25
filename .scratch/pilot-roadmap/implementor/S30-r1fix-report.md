# S30 fix F1 report: shared interpretation locks, and an ordered lock on request

Goal: no read of saved knowledge gives a P1 read a 503 through a lock cycle (F1, F2, S30-D1, S30-D2, S30-D3).

**State: F1 and F2 are fixed. Two narrow cases after a retention loss can still give one 503 and need a decision, see "Fix 5".** One old deadlock between two paths outside P1 also stays open, see "Open finding".

## Fix 5 (S30-r1fix5, finding F2)

**The defect.** After one source of a saved query lost retention, two P1 reads at the same time gave a 503 in each round. `_lock_support` shared all interpretation rows, and `_purge_withdrawn` then locked the same rows for update in the same transaction. S30-D3 introduced this. My tests of S30-r1fix4 ran on healthy support only.

**The fix** (`a3082734`):

- `_lock_support` purges the copies of each source that lost retention before it shares the rows. It uses the `can_retain` of the `validity` call, so there is no new read.
- An unreadable policy also gives `can_retain` false, but it must purge nothing. The fix checks `readable` first, and a test guards this.
- `_purge_withdrawn` locks only copies that are not yet `withdrawn`. `reconcile(limit=...)` selects the same rows as before.
- The shared lock and the callers of `ordered_locks` did not change.
- **Contract edit** (`contracts/S30-contract.md`, "Lock order", line 611): the item now gives the purge before the shared lock, and says that a read waits for the first purge of another read. `docs/planning.md` and the sentence in `src/smi_campaigns/planning/AGENTS.md` say the same.

**Tests** (`a889ccf7`, in `tests/test_s30_lock_ask.py`): 13 rows. Before the fix 12 failed and the unreadable-policy row passed (run `implementor-20261226063946-901`).

| Row | Before | After |
|---|---|---|
| LR3+LR3, LR3+LR5, LR5+LR5, and LC2, LC3, `export`, `read`, `record` beside LR3; source and copies already purged; 20 rounds | 503 in round 1 | each operation gives its answer without concurrency (LC2 and LC3 409; `export`, `read`, `record` `support_unavailable`), LR3 200 without a wait |
| first purge: source purged, copies active; the three pairs of P1 reads; 1 round, because the purge occurs one time | 200, 503 | 200, 200 |
| two lost sources in crossed order, copies purged; plain read beside LR3; 20 rounds | 503 in round 1 | 200 without a wait |
| unreadable policy | no purge | no purge |

| Mutation | Tests that fail |
|---|---|
| the purge also locks `withdrawn` copies | the 8 pairs and the row of two lost sources (run `implementor-20261226065111-11407`) |
| no purge before the shared lock | the 3 rows of the first purge (run `implementor-20261226065237-12237`) |
| an unreadable policy purges | its row (run `implementor-20261226065704-14792`) |

### Class check: a shared lock and then an update lock on one row in one transaction

Only two statements lock these rows for update: `_purge_withdrawn` and the search (`retrieval_candidates`).

| Path | Shared lock | Later update lock on the same row |
|---|---|---|
| LR3, LR5, LC2 (its read), LC3, `export`, `read`, `record` | `_lock_support` | was the purge; fixed |
| plain readers, graph, conversation log, publication read, alert investigation read | `read_interpretations`, one publication after the other | none: the purge of a source comes before the shared lock of its copies |
| `add_note` (LC2), `publish`, comparisons, insights | key check of a foreign key | none: no purge and no search after the insert |
| `search`, `recommend`, graph search, alert investigation | after the update lock of the search | none: the update lock comes first |
| `save_shortlist` | its read uses its own transaction | none |
| `reconcile` (CLI, runtime), a policy change (`revoke`) | none | does not apply |
| **each path above, when a source expires while its transaction runs** | yes | **yes: the purge. Not fixed, see case 1** |

A policy change cannot come between the two locks, because the read holds the source lock. Only the clock can.

I also used a lock watcher (`S30-r1fix-evidence/lockwatch.py.txt`, a pytest plugin). It reports each transaction that shares a row and then locks it for update. Control: 3 reports on the code before the fix (run `implementor-20261226065722-15083`), 0 on the fixed code with the same tests (run `implementor-20261226065743-15242`). Over 48 test files it reports 0. The first run (`implementor-20261226075953-61352`) lost database connections in 5 files, so its result is not complete for them: 1487 passed, 9 failed, 90 errors. The 9 failures are the 6 of Python 3.14 and 3 in those 5 files. The second run had those 5 files only (`implementor-20261226084309-71196`): 111 passed, 0 reports, no connection drop. The watcher sees only the paths that these tests run.

### Two open cases that need a decision

The probes are in `S30-r1fix-evidence/probe_loss_first_purge_expiry.py.txt`. Both cases also occur with the update locks from before S30-D3.

1. **A source expires while two P1 reads run.** `validity` judges retention at the start of the transaction, and `IngestedEvidence.read` judges it with the current clock. If the expiry falls between the two, both reads hold the shared source lock, and both then want the update lock. One gets `DeadlockDetected` on `source_observations` (runs `implementor-20261226065001-10866` fixed code, `implementor-20261226065021-10991` update locks). The lock belongs to the ingestion owner, outside the scope limits of F2. After it, the same transaction also updates copies that it shares.
2. **The first purge of the copies of two lost sources, by a plain read beside LR3.** The source rows are already purged, and the copies are active. The plain read purges one source after the other in member order, and LR3 purges both in ID order. LR3 gave 503 in the first round and 200 in the second (run `implementor-20261226064600-5236`). This is a crossed order of two update locks, not a shared lock that becomes an update lock.

Each case needs a loss or an expiry and two reads at the same moment, and one read fails. In case 2 the next round was clean (measured). In case 1 the probe calls `KnowledgeQueries.read` directly, so a 503 of LR3 is inferred. The copies are `withdrawn` after it, so a clean next read is also inferred.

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
| `a889ccf7` | failing tests: P1 reads after a retention loss (S30-F2) |
| `a3082734` | the fix of F2 with the contract item and the documents |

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

`tests/test_s30_lock_ask.py`, 60 tests; 13 of them are in "Fix 5". The other 47:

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

## Checks at `a3082734` (S30-r1fix5)

The Python default is 3.14.9. The 79 files are the same as in S30-r1fix4, in four consecutive runs. No connection drop occurred in them.

| Check | Run | Result |
|---|---|---|
| part 1 of 4 | `implementor-20261226065808-15578` | **exit 1**: 438 passed, 1 failed |
| part 2 of 4 | `implementor-20261226070347-17950` | **exit 1**: 1046 passed, 2 failed |
| part 3 of 4 | `implementor-20261226072218-29912` | exit 0: 481 passed |
| part 4 of 4 | `implementor-20261226073345-41135` | **exit 1**: 704 passed, 4 failed |
| total | | 2669 passed, 7 failed, 0 errors |
| `tests/test_conversation_parity.py` alone | `implementor-20261226083900-70379` | exit 0: 5 passed |
| ruff on `src tests tools`; mypy on the 3 changed Python files | | passed |
| lint-imports; `tools/check_docs.py` | | 11 kept, 0 broken; passed |

- 6 failures are the known ones of Python 3.14: `tests/test_graph_pages.py` 2 and `tests/test_task_status.py` 4, the same tests as below.
- **1 failure is not in that list**: `tests/test_conversation_parity.py::test_e54_each_finding_has_the_label_of_the_owner_read_in_both_answer_views`. The test takes the text of the first interpretation as its question, and that interpretation differs between runs. If the text is one CJK character, the question compiler rejects it (`insufficient_single_character_cjk`) and the answer has no finding. I repeated the test 240 times: 1 failure, with the text `お` and this diagnostic (run `implementor-20261226083919-70560`). The log of part 1 shows the same assertion, but not the text, so the same cause there is inferred. The compiler and the test did not change in this ticket. I did not edit the test, because it is an existing test.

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
- IMPLEM-011 (Fix 5): after an accepted MAJOR I listed each path of the class and wrote a watcher that finds the class in any test.
- IMPLEM-011: after the second correction of one class I looked for the cause that all readers share, the lock mode.
- IMPLEM-017: each ask and the shared lock have a mutation that fails its test.

# S30-r1-check3 — Validator focused check of fix 5 (S30-V3 / F2)

role: validator · generation: 8bfabbcb769d4356a3e83a820adfffa6 · dispatch_id: S30-r1-check3

Step 0: `pwd` = /Users/makinarocks/smi-h2/sources/validator/8bfabbcb769d4356a3e83a820adfffa6/tree; `git rev-parse HEAD` = d88cb56564a9c4d88da6ded654f0e070e54d1e22; `git branch --show-current` = (empty: detached HEAD).

Scope: `git diff f02bac27..e030a736 -- src tests docs`: `src/smi_knowledge/queries/store.py` (`_lock_support` early purge), `src/smi_knowledge/store.py` (`_purge_withdrawn` skips `withdrawn` copies), `docs/planning.md`, `src/smi_campaigns/planning/AGENTS.md`, `tests/test_s30_lock_ask.py` (new rows; the `beside` helper gained a `stop` keyword whose default is the old pattern).

## Result: NO FINDINGS

BLOCKER 0 · MAJOR 0 · MINOR 0. The F2 correction instruction is met: no transaction in the reproduced paths takes a shared lock on a `knowledge_assertions` row and then an update lock on the same row. A purge or writer still waits for a reader, and a reader shows no purged text. Known issues 4 and 5 were not re-reported. Nothing I ran showed that the fix makes either of them worse.

## Evidence

Every database command ran through `dbtest_lock.sh --managed validator` (one at a time, no xdist). My probes are independent of the product tests and are saved at `OUT/probes/test_probe_s30v.py`. They ran with `env PYTHONPATH=tests:src uv run --locked pytest -p conftest --rootdir=. -c pyproject.toml <probe>`.

| Check | Run ID | Outcome |
|---|---|---|
| The 14 new F2 rows of `tests/test_s30_lock_ask.py` (-k retention_loss/first_purge/two_lost/unreadable_policy) | validator-20261226085449-11623 | 14 passed |
| V3: one lost source, copies purged. Two calls start together at a thread barrier, no pause, 30 rounds each: LR3+LR3, LR3+LR5, LR5+LR5, LC2+LR3, LC3+LR3, export+LR3, read+LR3, record+LR3, LC2+LR5, LC3+LR5. Each round must give the answer of the call alone (LR3/LR5 200; LC2/LC3 409; export/read/record `support_unavailable`) | validator-20261226090301-15422 | 10 passed (300 rounds, no 503, no DeadlockDetected) |
| V3 with the product `beside` pause, 30 rounds, stop at `FOR SHARE OF a`, at `FOR (UPDATE\|SHARE) OF a` (the empty early-purge statement) and at `FOR SHARE OF o,d`; pairs LR3+LR3, LC2+LR3, record+LR3, LC3+LR3 | validator-20261226090650-27776 | 12 passed (360 rounds; each read ended while the other held its locks) |
| First purge of ONE lost source (source purged, copies active again before each round), 30 rounds: LR3+LR3, LR3+LR5, LR5+LR5, LC2+LR3, LC3+LR3, record+LR3, export+LR3; copies end `withdrawn`, no value or excerpt left | validator-20261226091204-52447 | passed |
| True first loss (source not yet purged), 4 repeats each: LR3+LR3, LC2+LR3, LR3+LR5 | validator-20261226090144-14711 | passed, no 503 |
| Two lost sources, member order not ID order (cases outside item 5): copies already purged, two P1 calls (LR3+LR3, LC2+LR3, LR3+LR5, record+LR3), 30 rounds; first purge with two ordered P1 calls (LR3+LR3, LC2+LR3, LR3+LR5), 30 rounds | validator-20261226091204-52447 | passed (14 tests in that run) |
| One lost source, plain readers (plain `KnowledgeQueries.read`, `read_shortlist`, `CampaignPlanning.read`) beside LR3, first purge and already purged, 30 rounds | validator-20261226091727-76924 | 6 passed |
| Writer waits: after a loss, a reader holds `read(..., ordered_locks=True)` and `_purge_withdrawn` of another source that still has retention waits (`pg_locks` wait). A re-read in the reader gives the same interpretations | 090029-14068 | passed |
| No half-purged view: a P1 reader (LR3) waits for the uncommitted early purge of a first reader. After the commit it shows none of the lost excerpts | 090029-14068 | passed |
| Lost source never supported: ordered read gives `unavailable` with no `span` for every claim of the lost observation. LR3 holds no excerpt of it. In LR5 the source item has `available: false` and no texts or spans, and no lost claim is supported | 090144-14711 | passed |
| Same answer as before: an ordered read (early purge, rolled back) and a plain read (base path, no `_lock_support`) give equal `interpretations`, `members` (except `freshness`) and `current_coverage` | 090029-14068 | passed |
| The purge changes only copies of the lost observation; every copy of a source that has retention keeps its state, value and excerpt | 090029-14068 | passed |
| Unreadable policy (`can_retain` key removed, `"x"`, `{}`, `expires_at` `"soon"`, `can_retain` `"no"`): `validity` gives `readable: false` and `_lock_support` changes no copy, also inside its own transaction | 090029-14068 | 5 passed, 0 skipped |
| Rollback: inside the reader transaction `_lock_support` withdraws the copies (≥1). After `rollback()` every copy and `retrieval_purged` are as before | 090029-14068 | passed |
| `_purge_withdrawn(limit=...)` (the `reconcile(limit=...)` path): with one copy already withdrawn, `limit=1` purges exactly the next active copy in ID order and returns 1. A large limit purges the rest. A second call returns 0 | 090144-14711 | passed |
| Owner tests: `test_knowledge.py`, `test_knowledge_queries.py`, `test_monitoring_planning.py`, `test_operational_reviews.py`, `test_operational_reviews_isolation.py`, `test_s30_owners.py`, the whole `test_s30_lock_ask.py`, `test_graph_pages.py::test_e25_frontier_comes_from_both_owner_validity_reads` | validator-20261226091921-84357 | 184 passed |
| `ruff check` (changed src files and the test file); `mypy` (the two changed src files), managed validator environment | — | all checks passed; no issues |

Note on run validator-20261226090029-14068: 2 of its 12 probes failed because of bugs in my probes, not in the product. My limit value was too small (100 for 339 copies). My first LR5 check searched for short excerpts such as `tirtir` that also occur in the captions of other, permitted posts. I corrected both probes and they pass in validator-20261226090144-14711.

## Static review

- `_lock_support` (`src/smi_knowledge/queries/store.py:194-214`): `lost` = readable members without `can_retain` at the `validity` time. The purge runs on the caller connection before the `FOR SHARE OF a` statement, so it commits or rolls back with the reader. An unreadable policy is never in `lost`. The later `read_interpretations` purge (`src/smi_knowledge/store.py:444`) finds those copies already `withdrawn` and takes no lock.
- `_purge_withdrawn` (`src/smi_knowledge/store.py:267-287`): the added `support_state<>'withdrawn'` filter matches the filter of both UPDATE statements, so the rows it changes are the same as before. `support_state` has only `active` and `withdrawn` (`schema.sql:85`). Under READ COMMITTED a row that another transaction purges while this one waits is re-checked and skipped.
- Read-only paths: no `REPEATABLE READ, READ ONLY` transaction (`CampaignPlanning.context`, `plan_page`, `OperationalReviews.packet_page`, costs, schedules) reaches `KnowledgeQueries.read`. Only the S30 P1 paths and the packet paths pass `ordered_locks`. `statuses`, `member_support` and the graph reads are unchanged. Every P1 read that purges already ran the installed retention purge before this fix (`validity` and `read_interpretations`), so no read writes where the contract says it does not.
- Docs: the contract item "Lock order", `docs/planning.md` and `src/smi_campaigns/planning/AGENTS.md` match the code. `docs/knowledge.md:147` (publication reads) stays true.
- No existing test changed. The only removed lines in tests are the old `beside` signature and pattern, and the new default `stop` is that same pattern.

## Known issues (not re-reported)

Items 4 (expiry between `validity` and `IngestedEvidence.read`) and 5 (first purge of two lost sources by a plain read beside LR3) were not targeted. I saw nothing that shows the fix made them worse.

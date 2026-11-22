# H3 implementation report, round 1

Ticket: H3, docs freshness check plus one registry for each covered code set. Branch `integration/pilot-roadmap`, writer worktree of generation `1a05a042635841a6b68b635b5f453d4c`. Baseline `fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6`; contract-final commit `cd4f902`. Not pushed.

## Heads

- Recorded heads: `ec4ccb73352fa2db4e3d9aca4a99fffce838217f` and, after the R148/R149 tests, `49ce4fab22bcd5664f90866612107467f59fd875` (both records `H3-r1`, below).
- Full managed pytest run: at `ec4ccb7` (below).
- Final head: `49ce4fab22bcd5664f90866612107467f59fd875` before the commit of this report and the summary. The commits after `ec4ccb7` are listed in "Changes after the record".

## Commits since `cd4f902`

| Commit | Subject |
|---|---|
| `422f65e` | test(H3): registry golden, agreement and one-spelling tests (failing first) |
| `43845b1` | test(H3): docs freshness classification, allowlist, bounds and entry-point tests (failing first) |
| `a3f162a` | feat(H3): docs freshness check in the docs stage and four new protected paths |
| `7665137` | test(H3): stored-value, consumer fallback and client registry rows |
| `9fa29c2` | docs(H3): describe docs freshness, allowlist real-tree mentions and correct stale spans |
| `a4133f9` | feat(H3): one registry for each covered code set |
| `26b4dc3` | test(H3): use a human reader actor and short ids in stored-value rows |
| `10f8a48` | docs(H3): marked code lists, owner registry notes and contract appendix |
| `6a67c9b` | docs(H3): registries in the development guide and repository-root spans |
| `7cdbd1c` | test(H3): R55 polling occurrence reasons written by SQL and read back |
| `9d1ed57` | test(H3): client API codes come only from registry.mjs (R75, R141 real tree) |
| `ec4ccb7` | feat(H3): client api and i18n read API codes from registry.mjs |
| `491977d` | test(H3): R148 recent topic codes and R149 allowlist outside the corpus |
| `bd9751a` | docs(H3): merge decisions K1 and K2; the allowlist is not source text |
| `61efa6c` | chore(H3): R89 real-run outputs of check_docs, docs_freshness and the generator |
| `49ce4fa` | chore(H3): R85 static check with a clean and a foreign virtual environment |

The test-first commits (`422f65e`, `43845b1`, `9d1ed57`) fail at their own head and pass after the next feature commit.

## Files

New:

- Freshness check: `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml` (48 entries).
- Registries: `src/smi_review/api/codes.py`, `src/smi_ingestion/codes.py`, `src/smi_costs/codes.py`, `src/smi_monitoring/recent/codes.py`, `src/smi_monitoring/polling/codes.py`.
- Client registry: `src/smi_review/static/client/registry.mjs` (generated), `tools/generate_client_registry.py`, `tools/registry_literal_exceptions.toml` (2 entries).
- Tests: `tests/test_h3_docs_freshness.py`, `tests/test_h3_registries.py`, `tests/test_h3_registry_golden.py`, `tests/test_h3_registries_db.py`, `tests/h3_registry_scan.py` (support), `tests/client/h3-registry.test.mjs`.
- Scratch: `.scratch/pilot-roadmap/implementor/H3-client-registry-pending.patch` (the client patch held during the QUESTION; now applied), `.scratch/pilot-roadmap/implementor/H3-registries-development-text.md`, `.scratch/pilot-roadmap/implementor/H3-r1-evidence/` (R89 outputs).

Changed:

- Protected, contract-listed: `tools/check_docs.py` (runs the freshness check after the installed checks), `tools/h1/git_inputs.py` (`protected()` adds the four AC17 paths), `tools/AGENTS.md` and 10 owner or corrected `AGENTS.md` files (their `CLAUDE.md` symlinks are unchanged).
- Approved helper edits (product owner, Option 1 of the QUESTION): `tests/client/http-integration.mjs:11` and `tests/client/task-coverage.mjs:11`, each adds `'registry'` to the module download list. Nothing else in those files changed.
- Product sites that now import registry constants: `src/smi_assistant/store.py`, `src/smi_campaigns/store.py`, `src/smi_costs/{admission,contracts,reconciliation,store}.py`, `src/smi_ingestion/{contracts,evidence}.py`, `src/smi_ingestion/support/reader.py`, `src/smi_ingestion/adapters/tiktok_keyword/__init__.py`, `src/smi_monitoring/polling/{route,store}.py`, `src/smi_monitoring/recent/{route,store}.py`, `src/smi_monitoring/semantic/store.py`, `src/smi_review/api/{contracts,router}.py`, `src/smi_review/configuration/operator.py`, `src/smi_tasks/store.py`, `src/smi_review/static/client/{api,i18n}.mjs`, `src/smi_review/http.py` (`BUNDLED_ASSETS` serves `/static/client/registry.mjs`).
- Docs: `docs/development.md`, `docs/architecture.md`, `docs/costs.md`, `docs/local-review.md`, `docs/monitoring.md`, `docs/tasks.md`.
- Contract and constraints: `.scratch/pilot-roadmap/contracts/H3-contract.md` (Appendix and the three consumer paths filled before the first review round; K1/K2 text merged), `.scratch/pilot-roadmap/reviews/H3-constraints.md` (43, 44).
- Not changed: `tools/check.py`, `tests/conftest.py`, CI, `schema.sql` (no diff from the baseline), and every other existing test file.

## Check record

Command (from the worktree root, through the managed wrapper): `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6 --label H3-r1`.

| Head | Record | Exit | Result |
|---|---|---|---|
| `ec4ccb7` | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/ec4ccb73352f-1795349832805412000-5ae808bc58ec43c7b9c92129b0362fa9.json` (managed run `implementor-20261122211711-16530`) | 1 | `CHECK_FAILED`, `valid: true`, `source_unchanged: true`; stages `python: not_run`, `node: not_run` |
| `49ce4fa` | `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/harness/check-records/49ce4fab22bc-1795352299204598000-cb42c60ae81f45c5843ccb4dbad93b87.json` (managed run `implementor-20261122215817-33210`) | 1 | `CHECK_FAILED`, `valid: true`, `source_unchanged: true`; stages `python: not_run`, `node: not_run`; the same 19 diagnostics |

Guard diagnostics in each record: 19, all expected, the same in both.

- 17 `PROTECTED_CHANGE`: `src/smi_campaigns/interpretation/AGENTS.md`, `src/smi_costs/AGENTS.md`, `src/smi_ingestion/AGENTS.md`, `src/smi_knowledge/queries/AGENTS.md`, `src/smi_monitoring/polling/AGENTS.md`, `src/smi_monitoring/recent/AGENTS.md`, `src/smi_monitoring/semantic/AGENTS.md`, `src/smi_review/api/AGENTS.md`, `src/smi_review/configuration/AGENTS.md`, `src/smi_review/static/client/AGENTS.md`, `tools/AGENTS.md`, `tools/check_docs.py`, `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/generate_client_registry.py`, `tools/h1/git_inputs.py`, `tools/registry_literal_exceptions.toml`.
- 2 `TEST_CHANGE`: `tests/client/http-integration.mjs:10` and `tests/client/task-coverage.mjs:10`, the two helper edits the product owner approved (Option 1). They stay diagnostics until sign-off, like the protected paths.

## Full-suite run

`dbtest_lock.sh --managed implementor -- uv run --locked pytest -q --tb=short` at `ec4ccb7`: managed run `implementor-20261122211739-17292`, exit 0, **3769 passed**, 0 failed, 0 errors, 0 skipped, in 2258.40 s (37:38). No test was deselected.

Other runs at `ec4ccb7`:

- `uv run --locked ruff check src tests tools` (the `check.py` lint paths): all checks passed.
- `uv run --locked python tools/check_docs.py`: exit 0, both passed lines.
- `node --test tests/client/*.test.mjs`: 53 tests, 53 pass. `node tools/check_client.mjs`: passed (51 keys in EN/KO, 54 references).
- Managed run `implementor-20261122211508-15000`: `tests/test_client_foundation.py`, `tests/test_automated_interpretation.py` (the two suites that use the edited helpers), `tests/test_h3_registries.py`, `tests/test_h3_registry_golden.py`: 254 passed.
- R52 repeated while the full suite ran: `test_r52_run_time_is_linear_in_document_size`, 5 of 5 cases passed (ratio ≤ 3).

## Real-launch evidence (R89, R85, R90)

- R89: one non-stub run of each command at `ec4ccb7`; outputs in `.scratch/pilot-roadmap/implementor/H3-r1-evidence/`. `tools/check_docs.py`: exit 0, `Documentation links, physical ERD coverage and instruction symlinks passed.` then `Documentation freshness passed.`. `tools/docs_freshness.py`: exit 0, `Documentation freshness passed.`. `tools/generate_client_registry.py`: exit 0, empty stderr, stdout byte-identical to `src/smi_review/static/client/registry.mjs` (`cmp`).
- R85 at `61efa6c` (code identical to `49ce4fa`): `uv run --locked python tools/check.py --static --base HEAD --events-file <file>`, once with `VIRTUAL_ENV` unset and once with `VIRTUAL_ENV` set to a fresh `python3 -m venv` in the session scratchpad and its `bin` first on `PATH`. Both: guard, lint, docs, client_catalog and node stages exit 0; `docs` stage exit 0 in both; overall exit 0. uv printed that the foreign `VIRTUAL_ENV` is ignored. Events in `.scratch/pilot-roadmap/implementor/H3-r1-evidence/r85-static.txt`. `--base HEAD` was used so that the guard has no diff and the later stages run; with the ticket base the guard stops the run with the expected diagnostics.
- R90: `tools/check_docs.py` exits 0 in the full writer checkout (R89 above) and inside the managed wrapper at `bd9751a` (run `implementor-20261122215727-32545`, both passed lines). The pre-allowlist failures, the allowlist and the corrected mentions are listed under AC8 below.

## Changes after the record and the full suite

The full managed suite ran at `ec4ccb7`. After it, at the coordinator's direction (`answers/H3-r1-decisions.md`, K1 and K2 confirmed):

- `491977d` (tests): `tests/test_h3_registries.py` adds the R148 tests (20 cases); `tests/test_h3_docs_freshness.py` adds the R149 tests (4) and the AC16 test that `docs/development.md` states the K2 rule. No `src/` or `tools/` file changed.
- `bd9751a` (docs): `.scratch/pilot-roadmap/contracts/H3-contract.md` (status line, Resolution corpus block, AC10 block, AC16 sentence, R146 changed, R148 and R149 added), `.scratch/pilot-roadmap/reviews/H3-constraints.md` (43, 44 and the header), `docs/development.md` (the allowlist file is never part of the source text; it stays in the repository listing; no other file leaves the source text).
- Evidence commits (R89, R85) under `.scratch/pilot-roadmap/implementor/H3-r1-evidence/`.

Because test files changed, the recorder ran again at `49ce4fa` (second record row above). Runs at the new heads, through the managed wrapper: `tests/test_h3_docs_freshness.py`, `tests/test_h3_registries.py`, `tests/test_h3_registry_golden.py`, `tests/test_h3_registries_db.py`, `tests/test_repository_checks.py`: 459 passed (run `implementor-20261122215641-31083`); `tools/check_docs.py`: exit 0 (run `implementor-20261122215727-32545`); `ruff check src tests tools`: all checks passed (run `implementor-20261122215729-32618`). The real-tree freshness check passes after the docs edit.

## AC11: excluded crossing sets (follow-up issues)

H3 changes none of these sets, and adds no registry and no fallback for them. Each one is a follow-up issue. The baseline behaviour for an unknown value:

| Set | Consumers | Unknown value at the baseline |
|---|---|---|
| Task failure codes (`acquisition_tasks.failure_code`, lineage `_FAILURE_CODES`, `src/smi_tasks/lineage/__init__.py:17`) | lineage projection (`:109`) | shown as `unclassified_failure` (documented fallback) |
| HTML error map `src/smi_review/views.py` `ERRORS` (`:15`) | `views.py:105` `ERRORS.get(code)` | the documented generic message |
| Interpretation statuses (`coverage.interpretation.status`) | lineage (`_INTERPRETATION_STATUSES`, `lineage/__init__.py:30`); `src/smi_review/task_views.py` `interpretation_panel` | lineage drops the status; `interpretation_panel` raises `KeyError` (`statuses[interpretation["status"]]`). Not a documented fallback. |
| Campaign coverage reasons (`insufficient_*`) | `src/smi_review/views.py:456-458` label map | `KeyError`. Not a documented fallback. |
| `ConfigurationError` codes, readiness `missing_prerequisites`, `smi-ingest` generic codes, schedule and campaign-discovery refusal reasons, task progress waiting reasons, cost `dispatch_guard` reasons | pass-through consumers | passed through unchanged; no second list exists |
| Status and outcome columns with SQL `CHECK` constraints | SQL | refused by the `CHECK` (single definition) |
| Module-private sets (lineage stage labels, adapter coverage outcomes, promotion item states, alert and semantic outcomes and limitations, client freshness withhold reasons, quality labels, ingestion member reasons) | their owner only | owner behaviour; no crossing |

Drift items of the plan notes' Appendix B, recorded and not changed by H3 (follow-up issues):

1. `provider_snapshot_pending_limit` is in the lineage allowlist, but no code raises it.
2. Emitted task failure codes that are missing from the lineage allowlist and show as `unclassified_failure` (`task_configuration_changed`, `live_schedule_authority_required`, `invalid_collection_wait`, `response_too_large` and others; plan notes Appendix B item 2).
3. Readiness `cost_period_inactive` and costs `cost_accounting_period_inactive` name the same condition.
4. Polling codes that reach the operator but are missing from operator `REASONS` and print as `operator_command_failed` (plan notes Appendix B item 4; the four `invalid_monitoring_topic_<field>` codes are in this group, R148).
5. `docs/costs.md` refusal list: corrected by H3 (AC16, docs only); it now lists `cost_coverage_unavailable`.
6. `response_too_large` is both an API code and an adapter `EvidenceError` code (an exception-file entry would be needed if the adapter were covered).
7. A stored `ingestion_runs.waiting` that is not an object, or whose `code` is a list or an object, keeps its baseline behaviour at `IngestedEvidence.run_lineage` (constraint 40).
8. Bright Data `unavailable_or_private` is not in the runner's `source_failures`.

## AC8 and R90: the real tree

- Failures on the real tree before allowlisting: 70. 50 of them are covered by the 48 allowlist entries (some entries cover more than one line). 16 were stale mentions, corrected in the documents. 4 named the new H3 files before those files existed (`tools/docs_freshness_allowlist.toml` in `docs/development.md:290` and `:434` and in `tools/AGENTS.md:3`, and `smi_review/api/codes.py` in `src/smi_review/static/client/AGENTS.md:13`, now written from the repository root).
- Allowlist: 48 entries (limit 100); 25 `example`, 14 `runtime_path`, 6 `external_name`, 2 `history`, 1 `planned`. No entry covers a mention that the document presents as an existing repository item.

### Failures before allowlisting (70)

```text
Missing name in docs/adr/0024-governed-literal-retrieval.md:100: "pg_trgm"
Missing name in docs/agents/triage-labels.md:9: "wontfix"
Missing path in docs/architecture.md:45: "static/client/*.mjs"
Missing path in docs/architecture.md:47: "api/"
Missing path in docs/campaigns.md:324: "selections.json"
Missing name in docs/data-model.md:1622: "A1"
Missing name in docs/data-model.md:1622: "D1"
Missing name in docs/data-model.md:1622: "O1"
Missing name in docs/data-model.md:1622: "P1"
Missing name in docs/development.md:216: "VARIABLE_NAME"
Missing path in docs/development.md:290: "tools/docs_freshness_allowlist.toml"
Missing path in docs/development.md:416: "tools/check_approvals.json"
Missing path in docs/development.md:429: ".codex/"
Missing path in docs/development.md:429: ".cursor/"
Missing path in docs/development.md:434: "tools/docs_freshness_allowlist.toml"
Missing path in docs/development.md:436: ".scratch/pilot-roadmap/holdout/"
Missing path in docs/development.md:474: "layout.json"
Missing path in docs/development.md:534: "tests/test_x.py::test[password=1]"
Missing path in docs/development.md:547: "outputs/<role>/<generation>/dispatches/<dispatch_id>/request.txt"
Missing path in docs/development.md:547: "outputs/<role>/<generation>/runs/<run_id>/stdout.log"
Missing path in docs/development.md:547: "result.json"
Missing path in docs/development.md:547: "result.md"
Missing path in docs/development.md:583: "environments/<role>/<generation>"
Missing path in docs/development.md:583: "leases/<role>.active.json"
Missing path in docs/development.md:583: "sources/<role>/<generation>/tree"
Missing path in docs/development.md:583: "state/<role>.json"
Missing path in docs/development.md:591: "leases/<role>.active.json"
Missing name in docs/knowledge.md:99: "CATALOG_ID"
Missing name in docs/knowledge.md:99: "RUN_ID"
Missing name in docs/knowledge.md:101: "SMI_INCLUDE_SYNTHETIC"
Missing name in docs/knowledge.md:448: "asterisk"
Missing name in docs/knowledge.md:448: "isk"
Missing path in docs/local-review.md:516: "static/client/*.mjs"
Missing name in docs/monitoring.md:392: "x_public_like_count"
Missing name in docs/monitoring.md:392: "x_public_reply_count"
Missing name in docs/monitoring.md:392: "x_public_repost_count"
Missing name in docs/monitoring.md:392: "x_public_view_count"
Missing name in docs/roadmap.md:83: "pgvector"
Missing symbol in docs/source-integrations.md:158: "tweet.fields"
Missing name in docs/source-integrations.md:164: "impression_count"
Missing name in docs/source-integrations.md:164: "retweet_count"
Missing path in docs/source-integrations.md:206: ".scratch/operational-implementation/"
Missing name in docs/tasks.md:77: "TASK_ID"
Missing name in docs/tasks.md:100: "TASK_ID"
Missing name in docs/tasks.md:339: "not_installed"
Missing path in docs/tasks.md:439: "proposal.json"
Missing name in docs/user-guide.md:11: "CAMPAIGN_ID"
Missing name in docs/user-guide.md:164: "KNOWLEDGE_RUN_ID"
Missing path in docs/user-guide.md:340: "YOUR_SUCCESSOR_BRIEF.json"
Missing path in docs/user-guide.md:421: "selections.json"
Missing name in docs/user-guide.md:856: "current_recent"
Missing name in docs/user-guide.md:856: "current_window"
Missing option in docs/user-guide.md:892: "--live-x"
Missing path in docs/user-guide.md:1139: "HUMAN_REVIEW.json"
Missing name in docs/user-guide.md:1165: "OPENAI_API_KEY"
Missing name in docs/user-guide.md:1165: "SMTP_PASSWORD"
Missing name in docs/user-guide.md:1165: "X_BEARER_TOKEN"
Missing name in docs/user-guide.md:1301: "MANIFEST"
Missing path in docs/user-guide.md:1374: "dist/"
Missing path in src/smi_campaigns/interpretation/AGENTS.md:7: "refused/model_refusal"
Missing path in src/smi_knowledge/queries/AGENTS.md:36: "but/not/exclude/excluded/excluding"
Missing path in src/smi_monitoring/recent/AGENTS.md:11: "alerts/"
Missing path in src/smi_monitoring/recent/AGENTS.md:11: "polling/"
Missing path in src/smi_monitoring/recent/AGENTS.md:11: "promotion/"
Missing path in src/smi_monitoring/recent/AGENTS.md:11: "semantic/"
Missing path in src/smi_monitoring/recent/AGENTS.md:13: "alerts/"
Missing path in src/smi_monitoring/recent/AGENTS.md:13: "semantic/"
Missing path in src/smi_monitoring/semantic/AGENTS.md:7: "alerts/"
Missing path in src/smi_review/static/client/AGENTS.md:13: "smi_review/api/codes.py"
Missing path in tools/AGENTS.md:3: "docs_freshness_allowlist.toml"
```

### Corrected mentions (16 failure lines)

| Document | Before | After |
|---|---|---|
| `docs/architecture.md:45` | `static/client/*.mjs` | `src/smi_review/static/client/*.mjs` |
| `docs/architecture.md:47` | `api/` | `src/smi_review/api/` |
| `docs/local-review.md:516` | `static/client/*.mjs` | `src/smi_review/static/client/*.mjs` |
| `docs/monitoring.md:392` (4 lines) | `x_public_like_count`, `x_public_repost_count`, `x_public_reply_count`, `x_public_view_count` | `x_public_` followed by the native names `like_count`, `repost_count`, `reply_count`, `view_count` |
| `src/smi_campaigns/interpretation/AGENTS.md:7` | `refused/model_refusal` | `refused`/`model_refusal` |
| `src/smi_knowledge/queries/AGENTS.md:36` | `but/not/exclude/excluded/excluding` | one span per word |
| `src/smi_monitoring/recent/AGENTS.md:11` (4 lines) | `alerts/`, `polling/`, `promotion/`, `semantic/` | `../alerts/`, `../polling/`, `../promotion/`, `../semantic/` |
| `src/smi_monitoring/recent/AGENTS.md:13` (2 lines) | `alerts/`, `semantic/` | `../alerts/`, `../semantic/` |
| `src/smi_monitoring/semantic/AGENTS.md:7` | `alerts/` | `../alerts/` |

### Allowlist entries (48)

| # | Document | Kind | Item | Category | Reason |
|---|---|---|---|---|---|
| 1 | `docs/adr/0024-governed-literal-retrieval.md` | name | `pg_trgm` | external_name | PostgreSQL extension name; the ADR compares it with the installed index. |
| 2 | `docs/agents/triage-labels.md` | name | `wontfix` | external_name | Label name in the external issue tracker. |
| 3 | `docs/campaigns.md` | path | `selections.json` | example | File that the human operator writes for the command; not a repository file. |
| 4 | `docs/data-model.md` | name | `A1` | example | Shortcut label for a database UUID in the sample. |
| 5 | `docs/data-model.md` | name | `D1` | example | Shortcut label for a database UUID in the sample. |
| 6 | `docs/data-model.md` | name | `O1` | example | Shortcut label for a database UUID in the sample. |
| 7 | `docs/data-model.md` | name | `P1` | example | Shortcut label for a database UUID in the sample. |
| 8 | `docs/development.md` | name | `VARIABLE_NAME` | example | Placeholder for an operator-chosen environment variable name. |
| 9 | `docs/development.md` | path | `.codex/` | runtime_path | Agent configuration directory that the protected-path policy reserves. |
| 10 | `docs/development.md` | path | `.cursor/` | runtime_path | Agent configuration directory that the protected-path policy reserves. |
| 11 | `docs/development.md` | path | `.scratch/pilot-roadmap/holdout/` | runtime_path | Holdout root that the protected-path policy reserves before it exists. |
| 12 | `docs/development.md` | path | `environments/<role>/<generation>` | runtime_path | Path in the external H2 layout directory. |
| 13 | `docs/development.md` | path | `layout.json` | runtime_path | File in the external H2 layout directory outside the repository. |
| 14 | `docs/development.md` | path | `leases/<role>.active.json` | runtime_path | Lease file in the external H2 layout directory. |
| 15 | `docs/development.md` | path | `outputs/<role>/<generation>/dispatches/<dispatch_id>/request.txt` | runtime_path | Path in the external H2 layout directory. |
| 16 | `docs/development.md` | path | `outputs/<role>/<generation>/runs/<run_id>/stdout.log` | runtime_path | Path in the external H2 layout directory. |
| 17 | `docs/development.md` | path | `result.json` | runtime_path | Run result file in the external H2 layout directory. |
| 18 | `docs/development.md` | path | `result.md` | runtime_path | Dispatch result file in the external H2 layout directory. |
| 19 | `docs/development.md` | path | `sources/<role>/<generation>/tree` | runtime_path | Path in the external H2 layout directory. |
| 20 | `docs/development.md` | path | `state/<role>.json` | runtime_path | State file in the external H2 layout directory. |
| 21 | `docs/development.md` | path | `tests/test_x.py::test[password=1]` | example | Invented pytest node ID that shows credential-like text in a test ID. |
| 22 | `docs/development.md` | path | `tools/check_approvals.json` | runtime_path | Protected approval manifest that the policy reserves; it is not committed on this branch. |
| 23 | `docs/knowledge.md` | name | `CATALOG_ID` | example | Shell variable that the reader sets before the recipe. |
| 24 | `docs/knowledge.md` | name | `RUN_ID` | example | Shell variable that the reader sets before the recipe. |
| 25 | `docs/knowledge.md` | name | `SMI_INCLUDE_SYNTHETIC` | example | Shell variable that the documented recipe reads; the recipe is in the document. |
| 26 | `docs/knowledge.md` | name | `asterisk` | example | Invented query word that shows alias masking. |
| 27 | `docs/knowledge.md` | name | `isk` | example | Invented fragment that alias masking must not create. |
| 28 | `docs/roadmap.md` | name | `pgvector` | external_name | PostgreSQL extension name. |
| 29 | `docs/source-integrations.md` | name | `impression_count` | external_name | X API field name. |
| 30 | `docs/source-integrations.md` | name | `retweet_count` | external_name | X API field name. |
| 31 | `docs/source-integrations.md` | path | `.scratch/operational-implementation/` | history | Directory that the document says was removed on 2026-11-05. |
| 32 | `docs/source-integrations.md` | symbol | `tweet.fields` | external_name | X API request parameter name. |
| 33 | `docs/tasks.md` | name | `TASK_ID` | example | Placeholder for the ID of a submitted task. |
| 34 | `docs/tasks.md` | name | `not_installed` | history | Historical allowance marker of older task authority, as the document states. |
| 35 | `docs/tasks.md` | path | `proposal.json` | example | File that the operator writes for the CLI; not a repository file. |
| 36 | `docs/user-guide.md` | name | `CAMPAIGN_ID` | example | Uppercase placeholder that the guide tells the reader to replace. |
| 37 | `docs/user-guide.md` | name | `KNOWLEDGE_RUN_ID` | example | Uppercase placeholder that the guide tells the reader to replace. |
| 38 | `docs/user-guide.md` | name | `MANIFEST` | example | Uppercase placeholder for the manifest path in the table row. |
| 39 | `docs/user-guide.md` | name | `OPENAI_API_KEY` | example | Example name of an operator-chosen secret variable. |
| 40 | `docs/user-guide.md` | name | `SMTP_PASSWORD` | example | Example name of an operator-chosen secret variable. |
| 41 | `docs/user-guide.md` | name | `X_BEARER_TOKEN` | example | Example name of an operator-chosen secret variable. |
| 42 | `docs/user-guide.md` | name | `current_recent` | example | Variable of the recipe in the guide. |
| 43 | `docs/user-guide.md` | name | `current_window` | example | Variable of the recipe in the guide. |
| 44 | `docs/user-guide.md` | option | `--live-x` | planned | The guide states that no such flag is installed. |
| 45 | `docs/user-guide.md` | path | `HUMAN_REVIEW.json` | example | File that the reviewer writes from the template. |
| 46 | `docs/user-guide.md` | path | `YOUR_SUCCESSOR_BRIEF.json` | example | JSON document that the operator supplies. |
| 47 | `docs/user-guide.md` | path | `dist/` | runtime_path | Build output directory that uv build creates. |
| 48 | `docs/user-guide.md` | path | `selections.json` | example | File that the human operator writes for the command; not a repository file. |

## Readings applied

- K1 (confirmed by the Answerer, `answers/H3-r1-decisions.md`): the four `invalid_monitoring_topic_<field>` codes that the baseline built by concatenation at `src/smi_monitoring/recent/store.py:124` are constants of the recent registry. The site loop binds each constant to a target named `code` and builds no code text; the fields keep the baseline order and limits; operator `REASONS` does not gain them. The contract AC10 block, the changed R146 and the new R148 are merged; constraint 43 is added. Tests: the R148 rows below.
- K2 (confirmed): `tools/docs_freshness_allowlist.toml` is never part of the resolution corpus; it stays in the repository listing. No other file leaves the corpus. The definition block, the AC16 sentence and R149 are merged; constraint 44 is added; `docs/development.md` states the rule. Tests: `test_r12_removed_name_fails_and_an_allowlist_entry_exempts_it` and the R149 rows below.

## Lessons applied

- IMPLEM-002: the replaced emission sites keep every baseline code and the generic fallbacks (golden and consumer-fallback rows: R70, R135, R148).
- IMPLEM-003: the new tests ran through the managed wrapper and the recorder entry point; the recorder stopped at the guard as expected.
- IMPLEM-004: the span parser and the shell tokenizer are linear (R52, at 1 MiB and 2 MiB, also repeated during a parallel full suite).
- IMPLEM-005 and IMPLEM-006: one row per literal mechanism and slot form (R73/R74 per mechanism, R76/R137 per slot form, R141 per client spelling).
- IMPLEM-007: R89 real runs of the three commands, outputs kept.
- IMPLEM-008: the freshness check and the agreement test run on the real tree at the baseline (R146 baseline result) and at the head (R90, the 70 pre-allowlist failures listed above).
- IMPLEM-009: the new tests pass with the variables the tools export (R86) and in CI-style detached checkouts (R99); the Git child runs with the inherited `GIT_*` variables removed.
- IMPLEM-013: listed paths are compared byte for byte, so an NFD or case variant of a listed path does not resolve (R4, R8).
- IMPLEM-010: an invalid allowlist and any generator argument are refused before any check output (R51, R145).
- IMPLEM-014: `docs/development.md` and the owner `AGENTS.md` files changed in the same commit set as the behaviour; the K2 sentence changed with its contract text.
- IMPLEM-015: one row per untrusted stored boundary (stored wait JSON R53, stored polling reasons R55 written by SQL).
- IMPLEM-017: the row map below lists the test for each row; the rows without a test give the reason.

## Known limits

- R85 was run in the writer worktree, not in the control checkout (the control checkout is read-only for this role). The managed wrapper runs in the implementor generation, not in a reader projection of another role; R90's "managed reader run" is that wrapper run.
- The full managed pytest run is at `ec4ccb7`. The commits after it add the K1/K2 contract text, constraints 43 and 44, the `docs/development.md` sentence and the R148/R149 tests; those tests and the docs checks ran separately through the managed wrapper (see "Changes after the record").
- The two helper edits and the protected paths stay `TEST_CHANGE`/`PROTECTED_CHANGE` diagnostics until sign-off, so the record's test stages are `not_run`.
- R61 is not applicable (H3 adds no second version or mode).
- The AC11 sets and the Appendix B drift items are unchanged and are follow-up issues.

## Counts

- ACs with tests: 17 of 17.
- Contract rows: 149 (R1–R149). Rows with test evidence: 148. 146 have a named test; R81 is proved by the full suite and the unchanged `schema.sql`; R89 by the kept real-run outputs. R61 is not applicable (no second version or mode).
- New pytest tests (collected): `tests/test_h3_docs_freshness.py` 269, `tests/test_h3_registries.py` 141, `tests/test_h3_registry_golden.py` 31, `tests/test_h3_registries_db.py` 16 (457). `tests/client/h3-registry.test.mjs` is part of the 53 Node tests.

## Per-AC evidence

### AC1

Rows: R84, R85, R88, R89, R99, R132, R134

Tests (9): `test_h3_docs_freshness::test_r84_shared_check_stages_are_unchanged_and_docs_failure_stops`; `test_h3_docs_freshness::test_r85_foreign_virtual_environment`; `test_h3_docs_freshness::test_r88_success_writes_nothing_to_stderr`; `real runs: .scratch/pilot-roadmap/implementor/H3-r1-evidence/`; `test_h3_docs_freshness::test_r99_ci_style_detached_checkouts`; `test_h3_docs_freshness::test_r132_both_checks_always_run_in_order`; `test_h3_docs_freshness::test_r132_line_numbers_sort_as_numbers`; `test_h3_docs_freshness::test_r134_check_docs_loads_from_its_file_location`; `test_h3_docs_freshness::test_r134_scripts_from_another_working_directory`

### AC2

Rows: R1, R6, R13, R14, R15, R16, R17, R18, R45, R100, R107, R108, R109, R110, R121, R122, R123, R124, R125, R126

Tests (22): `test_h3_docs_freshness::test_r1_cjk_attached_to_a_resolving_path`; `test_h3_docs_freshness::test_r6_full_width_backticks_open_no_span`; `test_h3_docs_freshness::test_r13_double_backtick_span_with_padding`; `test_h3_docs_freshness::test_r14_escaped_backticks_open_no_span`; `test_h3_docs_freshness::test_r15_span_continued_on_the_next_line_uses_the_opening_line`; `test_h3_docs_freshness::test_r16_spans_inside_html_comments_are_examined`; `test_h3_docs_freshness::test_r17_spans_in_other_fences_are_not_examined`; `test_h3_docs_freshness::test_r18_bash_fence_continuation_line`; `test_h3_docs_freshness::test_r45_nested_agents_link_target`; `test_h3_docs_freshness::test_r100_examples_readme_is_checked_and_the_proposal_is_not`; `test_h3_docs_freshness::test_r107_assignment_lines_and_name_prefixes`; `test_h3_docs_freshness::test_r107_name_prefix_in_a_span`; and 10 more (see the row map)

### AC3

Rows: R7, R9, R10, R11, R38, R92, R101, R102, R105, R107, R112, R117, R119

Tests (18): `test_h3_docs_freshness::test_r7_full_width_slash_is_a_path_that_does_not_resolve`; `test_h3_docs_freshness::test_r9_r10_non_ascii_names_are_not_examined`; `test_h3_docs_freshness::test_r11_empty_whitespace_punctuation_and_emoji_spans`; `test_h3_docs_freshness::test_r33_r34_r36_r37_r38_failing_command_and_option_forms`; `test_h3_docs_freshness::test_r35_r36_r37_r38_resolving_command_and_option_forms`; `test_h3_docs_freshness::test_r92_real_names`; `test_h3_docs_freshness::test_r92_slash_alternatives_after_a_dotted_name`; `test_h3_docs_freshness::test_r101_hexadecimal_only_spans`; `test_h3_docs_freshness::test_r102_bare_extension_spans_are_paths`; `test_h3_docs_freshness::test_r105_module_qualified_names`; `test_h3_docs_freshness::test_r105_real_names`; `test_h3_docs_freshness::test_r107_assignment_lines_and_name_prefixes`; and 6 more (see the row map)

### AC4

Rows: R1, R2, R3, R4, R5, R7, R8, R12, R18, R24, R28, R29, R30, R31, R33, R34, R35, R36, R37, R38, R40, R41, R42, R43, R44, R45, R91, R92, R93, R94, R102, R103, R104, R105, R106, R111, R112, R113, R114, R115, R116, R117, R118, R119, R120, R125, R127, R128, R147, R149

Tests (57): `test_h3_docs_freshness::test_r1_cjk_attached_to_a_resolving_path`; `test_h3_docs_freshness::test_r2_cjk_attached_to_a_missing_path_gives_one_line`; `test_h3_docs_freshness::test_r3_prefix_and_extension_of_a_name_do_not_resolve`; `test_h3_docs_freshness::test_r4_nfd_spelling_of_an_nfc_path`; `test_h3_docs_freshness::test_r5_unaccented_name_does_not_match_an_accented_token`; `test_h3_docs_freshness::test_r7_full_width_slash_is_a_path_that_does_not_resolve`; `test_h3_docs_freshness::test_r8_case_variant_of_a_listed_path`; `test_h3_docs_freshness::test_r12_removed_name_fails_and_an_allowlist_entry_exempts_it`; `test_h3_docs_freshness::test_r18_bash_fence_continuation_line`; `test_h3_docs_freshness::test_r24_very_long_path_span`; `test_h3_docs_freshness::test_r28_placeholder_segment_matches_one_segment`; `test_h3_docs_freshness::test_r29_runtime_placeholder_path_needs_an_allowlist_entry`; and 45 more (see the row map)

### AC5

Rows: R2, R15, R21, R24, R80, R110, R123, R124, R128, R131, R132

Tests (12): `test_h3_docs_freshness::test_r2_cjk_attached_to_a_missing_path_gives_one_line`; `test_h3_docs_freshness::test_r15_span_continued_on_the_next_line_uses_the_opening_line`; `test_h3_docs_freshness::test_r21_adding_a_mention_never_removes_a_failure`; `test_h3_docs_freshness::test_r24_very_long_path_span`; `test_h3_docs_freshness::test_r80_installed_check_docs_result_is_unchanged`; `test_h3_docs_freshness::test_r110_unsplittable_line_and_trailing_backslash`; `test_h3_docs_freshness::test_r123_span_continued_inside_a_block_quote`; `test_h3_docs_freshness::test_r124_line_ends_and_byte_order_mark`; `test_h3_docs_freshness::test_r128_unreadable_corpus_files_are_skipped`; `test_h3_docs_freshness::test_r131_unencodable_output_and_nonprintable_names`; `test_h3_docs_freshness::test_r132_both_checks_always_run_in_order`; `test_h3_docs_freshness::test_r132_line_numbers_sort_as_numbers`

### AC6

Rows: R12, R19, R20, R22, R23, R26, R29, R32, R39, R46, R47, R48, R49, R51, R83, R90, R95, R116, R133, R149

Tests (25): `test_h3_docs_freshness::test_r12_removed_name_fails_and_an_allowlist_entry_exempts_it`; `test_h3_docs_freshness::test_r19_entry_covers_only_its_document`; `test_h3_docs_freshness::test_r20_entry_of_another_kind_is_unused`; `test_h3_docs_freshness::test_r22_adding_a_matching_entry_removes_exactly_that_failure`; `test_h3_docs_freshness::test_r23_entry_whose_item_now_resolves_is_unused`; `test_h3_docs_freshness::test_r26_missing_allowlist_gives_no_exemptions`; `test_h3_docs_freshness::test_r29_runtime_placeholder_path_needs_an_allowlist_entry`; `test_h3_docs_freshness::test_r32_deeply_nested_inline_tables`; `test_h3_docs_freshness::test_r39_very_large_integer`; `test_h3_docs_freshness::test_r46_empty_allowlist_is_valid`; `test_h3_docs_freshness::test_r47_invalid_entries`; `test_h3_docs_freshness::test_r47_reason_of_exactly_500_characters_is_valid`; and 13 more (see the row map)

### AC7

Rows: R25, R50, R52

Tests (3): `test_h3_docs_freshness::test_r25_document_larger_than_eight_mebibytes`; `test_h3_docs_freshness::test_r50_document_that_is_not_utf8`; `test_h3_docs_freshness::test_r52_run_time_is_linear_in_document_size`

### AC8

Rows: R90

Tests (1): `test_h3_docs_freshness::test_r90_real_tree_passes_with_a_bounded_categorized_allowlist`

### AC9

Rows: R82, R83, R87, R129, R130

Tests (5): `test_h3_docs_freshness::test_r82_clean_run_writes_nothing_and_connects_nowhere`; `test_h3_docs_freshness::test_r83_refusal_leaves_the_tree_byte_identical`; `test_h3_docs_freshness::test_r87_git_missing_from_path`; `test_h3_docs_freshness::test_r129_absent_special_and_directory_documents`; `test_h3_docs_freshness::test_r130_work_tree_root_and_inherited_git_variables`

### AC10

Rows: R27, R72, R78, R138, R139, R148

Tests (14): `test_h3_registries::test_a_new_cost_registry_code_does_not_enter_operator_reasons`; `test_h3_registries::test_safe_reason_keeps_every_installed_reason_and_reasons_are_named_constants`; `test_h3_registries::test_safe_reason_unknown_values_give_operator_command_failed`; `test_h3_registries::test_shared_recent_codes_are_defined_once_and_imported_by_polling`; `test_h3_registry_golden::test_every_member_is_exactly_str_and_serializes_unchanged`; `test_h3_registries::test_built_cost_codes_and_unmapped_text_fields_fail_clause_a`; `test_h3_registries::test_cost_text_helper_keeps_each_baseline_code`; `test_h3_registries::test_api_defaults_and_wait_literal_alias_are_unchanged`; `test_h3_registries::test_wait_literals_and_literal_types_in_ingestion_fail_ac12`; `test_h3_registries::test_r148_built_or_unregistered_topic_code_in_a_recent_slot_fails_clause_a`; `test_h3_registries::test_r148_each_topic_field_gives_its_baseline_code_from_a_registry_constant`; `test_h3_registries::test_r148_four_wrong_fields_give_the_first_field_in_baseline_order`; and 2 more (see the row map)

### AC11

Rows: none in the edge-case table.

Tests (3): `test_h3_registries::test_clause_a_passes_on_the_real_tree_and_ignores_excluded_vocabularies`; `test_h3_registries::test_ingestion_evidence_errors_and_field_name_tuples_do_not_fail_clause_a`; `test_h3_registries::test_safe_reason_unknown_values_give_operator_command_failed`. The excluded sets and their unknown-value behaviour are listed in the AC11 section above.

### AC12

Rows: R64, R68, R72, R73, R74, R75, R77, R79, R89, R97, R135, R139, R141, R143, R145

Tests (19): `h3-registry.test.mjs::each retry kind and next action is accepted; unknown values `; `test_h3_registries::test_api_fault_keeps_each_registered_code_and_retry_kind`; `test_h3_registries::test_meter_failure_consumers_import_the_registry_subset`; `test_h3_registries::test_shared_recent_codes_are_defined_once_and_imported_by_polling`; `test_h3_registries::test_registered_literal_fails_once_per_mechanism`; `test_h3_registries::test_client_literal_scanner_finds_every_spelling`; `test_h3_registries::test_csrf_literal_added_to_a_copy_of_api_mjs_fails`; `test_h3_registries::test_no_client_literal_equals_an_api_code_outside_the_registry_module`; `test_h3_registries::test_exception_entry_exempts_its_literal_from_clause_a_and_ac12`; `test_h3_registries::test_exception_file_is_valid_and_every_entry_is_used`; `test_h3_registries::test_hand_edited_registry_module_differs_from_generator_output`; `real runs: .scratch/pilot-roadmap/implementor/H3-r1-evidence/`; and 7 more (see the row map)

### AC13

Rows: R53, R55, R57, R58, R59, R60, R62, R63, R64, R65, R66, R67, R69, R70, R71, R73, R74, R76, R96, R136, R137, R138, R140, R142, R144, R146, R148

Tests (33): `test_h3_registries_db::test_tampered_stored_wait_code_gives_unclassified_wait`; `test_h3_registries::test_recent_view_shows_an_unknown_occurrence_reason_as_escaped_text`; `test_h3_registries_db::test_stored_polling_occurrence_reasons_read_back_escaped_and_operator_fallback`; `test_h3_registries::test_marked_documented_lists_equal_their_registries`; `test_h3_registries::test_documented_list_with_extra_or_missing_code_fails`; `h3-registry.test.mjs::each registered error code keeps its translation (R62)`; `test_h3_registries::test_api_fault_keeps_each_registered_code_and_retry_kind`; `h3-registry.test.mjs::an unknown error code or retry kind shows the error.unavaila`; `test_h3_registries::test_api_fault_unknown_values_give_the_documented_generic_fallbacks`; `h3-registry.test.mjs::each retry kind and next action is accepted; unknown values `; `test_h3_registries_db::test_each_wait_code_is_saved_and_shown_unchanged`; `test_h3_registries::test_evidence_store_refuses_an_unknown_wait_before_any_write`; and 21 more (see the row map)

### AC14

Rows: R27, R53, R54, R55, R62, R68, R69, R70, R71, R78, R80, R81, R135, R138, R139, R142, R148

Tests (26): `test_h3_registries::test_a_new_cost_registry_code_does_not_enter_operator_reasons`; `test_h3_registries::test_safe_reason_keeps_every_installed_reason_and_reasons_are_named_constants`; `test_h3_registries::test_safe_reason_unknown_values_give_operator_command_failed`; `test_h3_registries_db::test_tampered_stored_wait_code_gives_unclassified_wait`; `test_h3_registries_db::test_tampered_admission_reason_is_shown_as_stored_text_escaped`; `test_h3_registries::test_recent_view_shows_an_unknown_occurrence_reason_as_escaped_text`; `test_h3_registries_db::test_stored_polling_occurrence_reasons_read_back_escaped_and_operator_fallback`; `h3-registry.test.mjs::each registered error code keeps its translation (R62)`; `test_h3_registries::test_api_fault_keeps_each_registered_code_and_retry_kind`; `test_h3_registries::test_meter_failure_consumers_import_the_registry_subset`; `test_h3_registries_db::test_each_refusal_reason_of_a_paused_scope_and_a_repeat`; `test_h3_registries::test_operator_status_projection_uses_statuses_with_failed_fallback`; and 14 more (see the row map)

### AC15

Rows: R86

Tests (1): `test_h3_docs_freshness::test_r86_tool_exported_variables`. The new test files are the six files listed under Files; they run through `tools/check.py` (full suite 3769 passed) and write only under `tmp_path`.

### AC16

Rows: R56, R57, R58, R59

Tests (2): `test_h3_docs_freshness::test_r56_development_guide_describes_the_freshness_check`; `test_h3_registries::test_marked_documented_lists_equal_their_registries`

### AC17

Rows: R98

Tests (2): `test_h3_docs_freshness::test_r98_guard_reports_protected_change`; `test_h3_docs_freshness::test_r98_protected_path_list`

## Row map (R1–R149)

| Row | Tests |
|---|---|
| R1 | `test_h3_docs_freshness::test_r1_cjk_attached_to_a_resolving_path` |
| R2 | `test_h3_docs_freshness::test_r2_cjk_attached_to_a_missing_path_gives_one_line` |
| R3 | `test_h3_docs_freshness::test_r3_prefix_and_extension_of_a_name_do_not_resolve` |
| R4 | `test_h3_docs_freshness::test_r4_nfd_spelling_of_an_nfc_path` |
| R5 | `test_h3_docs_freshness::test_r5_unaccented_name_does_not_match_an_accented_token` |
| R6 | `test_h3_docs_freshness::test_r6_full_width_backticks_open_no_span` |
| R7 | `test_h3_docs_freshness::test_r7_full_width_slash_is_a_path_that_does_not_resolve` |
| R8 | `test_h3_docs_freshness::test_r8_case_variant_of_a_listed_path` |
| R9 | `test_h3_docs_freshness::test_r9_r10_non_ascii_names_are_not_examined` |
| R10 | `test_h3_docs_freshness::test_r9_r10_non_ascii_names_are_not_examined` |
| R11 | `test_h3_docs_freshness::test_r11_empty_whitespace_punctuation_and_emoji_spans` |
| R12 | `test_h3_docs_freshness::test_r12_removed_name_fails_and_an_allowlist_entry_exempts_it` |
| R13 | `test_h3_docs_freshness::test_r13_double_backtick_span_with_padding` |
| R14 | `test_h3_docs_freshness::test_r14_escaped_backticks_open_no_span` |
| R15 | `test_h3_docs_freshness::test_r15_span_continued_on_the_next_line_uses_the_opening_line` |
| R16 | `test_h3_docs_freshness::test_r16_spans_inside_html_comments_are_examined` |
| R17 | `test_h3_docs_freshness::test_r17_spans_in_other_fences_are_not_examined` |
| R18 | `test_h3_docs_freshness::test_r18_bash_fence_continuation_line` |
| R19 | `test_h3_docs_freshness::test_r19_entry_covers_only_its_document` |
| R20 | `test_h3_docs_freshness::test_r20_entry_of_another_kind_is_unused` |
| R21 | `test_h3_docs_freshness::test_r21_adding_a_mention_never_removes_a_failure` |
| R22 | `test_h3_docs_freshness::test_r22_adding_a_matching_entry_removes_exactly_that_failure` |
| R23 | `test_h3_docs_freshness::test_r23_entry_whose_item_now_resolves_is_unused` |
| R24 | `test_h3_docs_freshness::test_r24_very_long_path_span` |
| R25 | `test_h3_docs_freshness::test_r25_document_larger_than_eight_mebibytes` |
| R26 | `test_h3_docs_freshness::test_r26_missing_allowlist_gives_no_exemptions` |
| R27 | `test_h3_registries::test_a_new_cost_registry_code_does_not_enter_operator_reasons`; `test_h3_registries::test_safe_reason_keeps_every_installed_reason_and_reasons_are_named_constants`; `test_h3_registries::test_safe_reason_unknown_values_give_operator_command_failed` |
| R28 | `test_h3_docs_freshness::test_r28_placeholder_segment_matches_one_segment` |
| R29 | `test_h3_docs_freshness::test_r29_runtime_placeholder_path_needs_an_allowlist_entry` |
| R30 | `test_h3_docs_freshness::test_r30_glob_needs_one_match` |
| R31 | `test_h3_docs_freshness::test_r31_bare_file_names_resolve_by_basename` |
| R32 | `test_h3_docs_freshness::test_r32_deeply_nested_inline_tables` |
| R33 | `test_h3_docs_freshness::test_r33_r34_r36_r37_r38_failing_command_and_option_forms` |
| R34 | `test_h3_docs_freshness::test_r33_r34_r36_r37_r38_failing_command_and_option_forms` |
| R35 | `test_h3_docs_freshness::test_r35_r36_r37_r38_resolving_command_and_option_forms` |
| R36 | `test_h3_docs_freshness::test_r33_r34_r36_r37_r38_failing_command_and_option_forms`; `test_h3_docs_freshness::test_r35_r36_r37_r38_resolving_command_and_option_forms` |
| R37 | `test_h3_docs_freshness::test_r33_r34_r36_r37_r38_failing_command_and_option_forms`; `test_h3_docs_freshness::test_r35_r36_r37_r38_resolving_command_and_option_forms` |
| R38 | `test_h3_docs_freshness::test_r33_r34_r36_r37_r38_failing_command_and_option_forms`; `test_h3_docs_freshness::test_r35_r36_r37_r38_resolving_command_and_option_forms` |
| R39 | `test_h3_docs_freshness::test_r39_very_large_integer` |
| R40 | `test_h3_docs_freshness::test_r40_path_that_leaves_the_root` |
| R41 | `test_h3_docs_freshness::test_r41_lexical_dot_dot_after_a_tracked_directory_symlink` |
| R42 | `test_h3_docs_freshness::test_r42_path_below_an_untracked_symlink` |
| R43 | `test_h3_docs_freshness::test_r43_tracked_instruction_symlink_resolves` |
| R44 | `test_h3_docs_freshness::test_r44_paths_relative_to_a_nested_agents_file` |
| R45 | `test_h3_docs_freshness::test_r45_nested_agents_link_target` |
| R46 | `test_h3_docs_freshness::test_r46_empty_allowlist_is_valid` |
| R47 | `test_h3_docs_freshness::test_r47_invalid_entries`; `test_h3_docs_freshness::test_r47_reason_of_exactly_500_characters_is_valid` |
| R48 | `test_h3_docs_freshness::test_r48_duplicate_key_and_identical_entries` |
| R49 | `test_h3_docs_freshness::test_r49_byte_order_mark_and_invalid_utf8` |
| R50 | `test_h3_docs_freshness::test_r50_document_that_is_not_utf8` |
| R51 | `test_h3_docs_freshness::test_r51_allowlist_larger_than_one_mebibyte` |
| R52 | `test_h3_docs_freshness::test_r52_run_time_is_linear_in_document_size` |
| R53 | `test_h3_registries_db::test_tampered_stored_wait_code_gives_unclassified_wait` |
| R54 | `test_h3_registries_db::test_tampered_admission_reason_is_shown_as_stored_text_escaped` |
| R55 | `test_h3_registries::test_recent_view_shows_an_unknown_occurrence_reason_as_escaped_text`; `test_h3_registries_db::test_stored_polling_occurrence_reasons_read_back_escaped_and_operator_fallback` |
| R56 | `test_h3_docs_freshness::test_r56_development_guide_describes_the_freshness_check` |
| R57 | `test_h3_registries::test_marked_documented_lists_equal_their_registries` |
| R58 | `test_h3_registries::test_marked_documented_lists_equal_their_registries` |
| R59 | `test_h3_registries::test_marked_documented_lists_equal_their_registries` |
| R60 | `test_h3_registries::test_documented_list_with_extra_or_missing_code_fails` |
| R61 | `not applicable: H3 adds no second version or mode` |
| R62 | `h3-registry.test.mjs::each registered error code keeps its translation (R62)`; `test_h3_registries::test_api_fault_keeps_each_registered_code_and_retry_kind` |
| R63 | `h3-registry.test.mjs::an unknown error code or retry kind shows the error.unavaila`; `test_h3_registries::test_api_fault_unknown_values_give_the_documented_generic_fallbacks` |
| R64 | `h3-registry.test.mjs::each retry kind and next action is accepted; unknown values `; `test_h3_registries::test_api_fault_keeps_each_registered_code_and_retry_kind` |
| R65 | `h3-registry.test.mjs::each retry kind and next action is accepted; unknown values `; `test_h3_registries::test_api_fault_unknown_values_give_the_documented_generic_fallbacks` |
| R66 | `test_h3_registries_db::test_each_wait_code_is_saved_and_shown_unchanged` |
| R67 | `test_h3_registries::test_evidence_store_refuses_an_unknown_wait_before_any_write` |
| R68 | `test_h3_registries::test_meter_failure_consumers_import_the_registry_subset` |
| R69 | `test_h3_registries_db::test_each_refusal_reason_of_a_paused_scope_and_a_repeat`; `test_h3_registries_db::test_tampered_admission_reason_is_shown_as_stored_text_escaped` |
| R70 | `test_h3_registries::test_safe_reason_unknown_values_give_operator_command_failed` |
| R71 | `test_h3_registries::test_operator_status_projection_uses_statuses_with_failed_fallback` |
| R72 | `test_h3_registries::test_shared_recent_codes_are_defined_once_and_imported_by_polling` |
| R73 | `test_h3_registries::test_registered_literal_fails_once_per_mechanism` |
| R74 | `test_h3_registries::test_registered_literal_fails_once_per_mechanism` |
| R75 | `test_h3_registries::test_client_literal_scanner_finds_every_spelling`; `test_h3_registries::test_csrf_literal_added_to_a_copy_of_api_mjs_fails`; `test_h3_registries::test_no_client_literal_equals_an_api_code_outside_the_registry_module` |
| R76 | `test_h3_registries::test_unregistered_code_in_each_cost_slot_fails_clause_a` |
| R77 | `test_h3_registries::test_exception_entry_exempts_its_literal_from_clause_a_and_ac12`; `test_h3_registries::test_exception_file_is_valid_and_every_entry_is_used` |
| R78 | `test_h3_registry_golden::test_every_member_is_exactly_str_and_serializes_unchanged` |
| R79 | `test_h3_registries::test_hand_edited_registry_module_differs_from_generator_output` |
| R80 | `test_h3_docs_freshness::test_r80_installed_check_docs_result_is_unchanged` |
| R81 | `full managed suite at ec4ccb7: 3769 passed; schema.sql unchanged (git diff fb3552c)` |
| R82 | `test_h3_docs_freshness::test_r82_clean_run_writes_nothing_and_connects_nowhere` |
| R83 | `test_h3_docs_freshness::test_r83_refusal_leaves_the_tree_byte_identical` |
| R84 | `test_h3_docs_freshness::test_r84_shared_check_stages_are_unchanged_and_docs_failure_stops` |
| R85 | `test_h3_docs_freshness::test_r85_foreign_virtual_environment` |
| R86 | `test_h3_docs_freshness::test_r86_tool_exported_variables` |
| R87 | `test_h3_docs_freshness::test_r87_git_missing_from_path` |
| R88 | `test_h3_docs_freshness::test_r88_success_writes_nothing_to_stderr` |
| R89 | `real runs: .scratch/pilot-roadmap/implementor/H3-r1-evidence/` |
| R90 | `test_h3_docs_freshness::test_r90_real_tree_passes_with_a_bounded_categorized_allowlist` |
| R91 | `test_h3_docs_freshness::test_r91_sparse_projection_equals_full_checkout` |
| R92 | `test_h3_docs_freshness::test_r92_real_names`; `test_h3_docs_freshness::test_r92_slash_alternatives_after_a_dotted_name` |
| R93 | `test_h3_docs_freshness::test_r93_fixed_words_and_imported_names` |
| R94 | `test_h3_docs_freshness::test_r94_keyword_parameters`; `test_h3_docs_freshness::test_r94_real_names` |
| R95 | `test_h3_docs_freshness::test_r95_categories` |
| R96 | `test_h3_registries::test_malformed_markers_fail_naming_document_and_line` |
| R97 | `test_h3_registries::test_generator_runs_in_a_read_only_tree_and_writes_nothing` |
| R98 | `test_h3_docs_freshness::test_r98_guard_reports_protected_change`; `test_h3_docs_freshness::test_r98_protected_path_list` |
| R99 | `test_h3_docs_freshness::test_r99_ci_style_detached_checkouts` |
| R100 | `test_h3_docs_freshness::test_r100_examples_readme_is_checked_and_the_proposal_is_not` |
| R101 | `test_h3_docs_freshness::test_r101_hexadecimal_only_spans` |
| R102 | `test_h3_docs_freshness::test_r102_bare_extension_spans_are_paths` |
| R103 | `test_h3_docs_freshness::test_r103_real_names`; `test_h3_docs_freshness::test_r103_table_columns_and_dotted_names` |
| R104 | `test_h3_docs_freshness::test_r104_dotted_names_resolve_by_their_parts` |
| R105 | `test_h3_docs_freshness::test_r105_module_qualified_names`; `test_h3_docs_freshness::test_r105_real_names` |
| R106 | `test_h3_docs_freshness::test_r106_real_names`; `test_h3_docs_freshness::test_r106_test_support_files_are_corpus_and_test_modules_are_not` |
| R107 | `test_h3_docs_freshness::test_r107_assignment_lines_and_name_prefixes`; `test_h3_docs_freshness::test_r107_name_prefix_in_a_span` |
| R108 | `test_h3_docs_freshness::test_r108_pipes_lists_comments_and_redirections` |
| R109 | `test_h3_docs_freshness::test_r109_here_document_body_and_console_output`; `test_h3_docs_freshness::test_r109_tab_stripped_here_document` |
| R110 | `test_h3_docs_freshness::test_r110_unsplittable_line_and_trailing_backslash` |
| R111 | `test_h3_docs_freshness::test_r111_r113_console_scripts` |
| R112 | `test_h3_docs_freshness::test_r112_usage_brackets_and_option_spans` |
| R113 | `test_h3_docs_freshness::test_r111_r113_console_scripts`; `test_h3_docs_freshness::test_r113_static_parser_forms_of_the_real_tree` |
| R114 | `test_h3_docs_freshness::test_r114_imported_parsers_and_positional_choices` |
| R115 | `test_h3_docs_freshness::test_r115_words_after_double_dash_and_option_placement` |
| R116 | `test_h3_docs_freshness::test_r116_external_module_needs_an_external_name_entry` |
| R117 | `test_h3_docs_freshness::test_r117_real_names`; `test_h3_docs_freshness::test_r117_uv_run_prefix` |
| R118 | `test_h3_docs_freshness::test_r118_keyword_against_several_definitions` |
| R119 | `test_h3_docs_freshness::test_r119_placeholder_without_a_matching_file`; `test_h3_docs_freshness::test_r119_placeholders_and_double_star` |
| R120 | `test_h3_docs_freshness::test_r120_root_directories_and_suffix_spans` |
| R121 | `test_h3_docs_freshness::test_r121_unmatched_backtick_stays_inside_its_block` |
| R122 | `test_h3_docs_freshness::test_r122_fences_in_lists_quotes_and_info_strings` |
| R123 | `test_h3_docs_freshness::test_r123_span_continued_inside_a_block_quote` |
| R124 | `test_h3_docs_freshness::test_r124_line_ends_and_byte_order_mark` |
| R125 | `test_h3_docs_freshness::test_r125_link_targets_in_nested_agents_files` |
| R126 | `test_h3_docs_freshness::test_r126_prose_without_a_code_span_is_not_examined` |
| R127 | `test_h3_docs_freshness::test_r127_a_name_only_in_a_comment_resolves_and_markdown_does_not` |
| R128 | `test_h3_docs_freshness::test_r128_unreadable_corpus_files_are_skipped` |
| R129 | `test_h3_docs_freshness::test_r129_absent_special_and_directory_documents` |
| R130 | `test_h3_docs_freshness::test_r130_work_tree_root_and_inherited_git_variables` |
| R131 | `test_h3_docs_freshness::test_r131_unencodable_output_and_nonprintable_names` |
| R132 | `test_h3_docs_freshness::test_r132_both_checks_always_run_in_order`; `test_h3_docs_freshness::test_r132_line_numbers_sort_as_numbers` |
| R133 | `test_h3_docs_freshness::test_r133_entry_exempts_every_line_and_reason_and_path_rules` |
| R134 | `test_h3_docs_freshness::test_r134_check_docs_loads_from_its_file_location`; `test_h3_docs_freshness::test_r134_scripts_from_another_working_directory` |
| R135 | `test_h3_registries::test_safe_reason_keeps_every_installed_reason_and_reasons_are_named_constants` |
| R136 | `test_h3_registries::test_unregistered_polling_status_fails_clause_a` |
| R137 | `test_h3_registries::test_forms_outside_the_slot_boundary_do_not_fail_clause_a`; `test_h3_registries::test_unregistered_code_in_each_cost_slot_fails_clause_a` |
| R138 | `test_h3_registries::test_built_cost_codes_and_unmapped_text_fields_fail_clause_a`; `test_h3_registries::test_cost_text_helper_keeps_each_baseline_code` |
| R139 | `test_h3_registries::test_api_defaults_and_wait_literal_alias_are_unchanged`; `test_h3_registries::test_wait_literals_and_literal_types_in_ingestion_fail_ac12` |
| R140 | `test_h3_registries::test_unregistered_api_slot_value_fails_clause_a` |
| R141 | `test_h3_registries::test_client_literal_scanner_finds_every_spelling`; `test_h3_registries::test_no_client_literal_equals_an_api_code_outside_the_registry_module`; `test_h3_registries::test_registry_mjs_and_excepted_freshness_literal_are_outside_the_client_scan` |
| R142 | `h3-registry.test.mjs::an unknown error code or retry kind shows the error.unavaila`; `h3-registry.test.mjs::each retry kind and next action is accepted; unknown values ` |
| R143 | `test_h3_registries::test_wait_literals_and_literal_types_in_ingestion_fail_ac12` |
| R144 | `test_h3_registries::test_marker_text_in_code_span_or_fence_is_not_a_marker_and_repeats_pass` |
| R145 | `test_h3_registries::test_registry_mjs_equals_generator_output_and_generation_is_deterministic`; `test_h3_registries::test_generator_refuses_any_argument_with_usage_error`; `test_h3_registries::test_generator_runs_in_a_read_only_tree_and_writes_nothing` |
| R146 | `test_h3_registries::test_baseline_clause_a_result_is_the_two_built_codes`; `test_h3_registries::test_clause_a_passes_on_the_real_tree_and_ignores_excluded_vocabularies`; `test_h3_registries::test_ingestion_evidence_errors_and_field_name_tuples_do_not_fail_clause_a` |
| R147 | `test_h3_docs_freshness::test_r147_call_shaped_tokens` |
| R148 | `test_h3_registries::test_r148_built_or_unregistered_topic_code_in_a_recent_slot_fails_clause_a`; `test_h3_registries::test_r148_each_topic_field_gives_its_baseline_code_from_a_registry_constant`; `test_h3_registries::test_r148_four_wrong_fields_give_the_first_field_in_baseline_order`; `test_h3_registries::test_r148_operator_reasons_do_not_gain_the_topic_codes`; `test_h3_registries::test_r148_site_keeps_the_baseline_fields_limits_and_order` |
| R149 | `test_h3_docs_freshness::test_r149_a_copy_of_the_allowlist_text_at_another_path_is_corpus_text`; `test_h3_docs_freshness::test_r149_allowlist_path_span_resolves_because_the_file_stays_listed`; `test_h3_docs_freshness::test_r149_allowlist_text_does_not_resolve_its_own_items`; `test_h3_docs_freshness::test_r149_development_guide_states_that_the_allowlist_is_not_source_text`; `test_h3_docs_freshness::test_r149_words_of_a_reason_resolve_nothing` |

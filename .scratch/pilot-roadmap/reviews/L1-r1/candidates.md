NO CANDIDATES

Round 1, full lane. Four independent fresh hunters reviewed the authorized change at pinned HEAD `228bb037745595757ab2beedc3a08fb226eb9e91` against base `d5ebda816668d0c18d617730eabcd89be192923c`. L1, L2 and L3 started together; L4 started after L3 finished. Database probe blocks were serialized.

Candidate count: 0. Counts by tag and severity: all 0. PRE-EXISTING count: 0. No candidate required deduplication, baseline tagging, decided-list exclusion or blind voting. Step 3 skipped as instructed. No votes are included in this file.

The lens probe lists below are preserved verbatim from their reports, including unsuccessful setup attempts and corrected probe oracles.

## L1 probe list

NO CANDIDATES

Probes run:

- Activation: `pwd`; `git rev-parse HEAD`; `git branch --show-current`.
  Literal output: source `/Users/makinarocks/smi-h2/sources/review/da8bb400ddea4e91b0b12329106c5d14/tree`; HEAD `228bb037745595757ab2beedc3a08fb226eb9e91`; branch output empty (detached pinned worktree).
- Read all six staged L1 inputs, `harness/REVIEW.md` and `harness/edge-case-catalog.md`; inspected full in-scope diff, all seven ACs and E1–E44 against mapper/collector, history, runner, canonical writer, source-support reader, task worker, L1 tests, changed test assertions/fixtures and documents. No protected, implementor, holdout or other-hunter artifacts read.
- `node --test tests/client/l1-display-name.test.mjs`.
  Literal result: `tests 1`, `pass 1`, `fail 0`.
- `PYTHONDONTWRITEBYTECODE=1 /opt/miniconda3/bin/python tools/check_docs.py`.
  Literal output: `Documentation links, physical ERD coverage and instruction symlinks passed.` and `Documentation freshness passed.`
- `PYTHONDONTWRITEBYTECODE=1 /opt/miniconda3/bin/python tools/docs_freshness.py`.
  Literal output: `Documentation freshness passed.`
- Non-DB focused pytest, external project environment, offline uv, bytecode disabled and cache provider disabled:
  `PYTHONDONTWRITEBYTECODE=1 UV_PROJECT_ENVIRONMENT=OUT/l1-venv UV_PYTHON_DOWNLOADS=never uv run --locked --offline python -m pytest -p no:cacheprovider --basetemp=OUT/l1-static-tmp tests/test_l1_docs.py tests/test_l1_mapper.py::test_e26_the_capability_entry_and_the_format_do_not_change tests/test_l1_mapper.py::test_e27_no_other_field_and_no_other_metric_is_written`
  (`OUT` expanded to the dispatch directory in the actual command.) Literal result: `19 passed in 1.41s`.
- Extended mapper and collector probe: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests OUT/l1-venv/bin/python OUT/l1_probe.py`.
  This uses the scripted HTTP boundary from the authorized L1/S28 helpers, never a provider socket. It checks ignored `profile_username`/`profile_url` wrong types and text values; invalid `account_id` controls; foreign-host, query and fragment URL controls; and ready progress replies with additional invalid header spellings. Literal output:
  ```text
  Extended mapper checks: 20 passed
  Extended ready-header checks: 5 passed
  ```
  The numeric/wrong-type/string controls are generated test values (synthetic); foreign-host/query/fragment URLs and provider header text can arrive at the documented provider boundary. No failure was reproduced on either category.
- Independent comparison with the baseline shared helper and `tests/fixtures/s28/plans.json` using `git show` and JSON leaf comparison. Literal output:
  ```text
  Shared post helper reply length delta: 32
  Recorded plan bounds: 8 byte limits reduced by 32; no other fixture values changed
  ```
- After the parent granted the exclusive DB slot:
  `PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -m pytest -p no:cacheprovider --basetemp=OUT/l1-db-tmp tests/test_l1_versions.py tests/test_l1_requests.py`
  (`OUT` expanded in the actual command.) Managed run `review-20261229205751-50915`, exit 0. Literal result: `50 passed, 1 warning in 51.14s`. The warning is pytest's unknown `cache_dir` option. Database lane released immediately after completion. Own run log: `/Users/makinarocks/smi-h2/outputs/review/da8bb400ddea4e91b0b12329106c5d14/runs/review-20261229205751-50915/stdout.log`.
- `git status --short --untracked-files=no`: empty output. No source edit.

Tool setup limitation: the first offline uv attempt used a fresh cache under OUT and failed because the locked ruff wheel was absent there (`Network connectivity is disabled`). Retrying offline with the existing default uv cache and the same external project environment succeeded. No network download was attempted, and this is not a product finding.

## L2 probe list

NO CANDIDATES

Probes run (source remained read-only; all probe files, pytest temporary files and managed outputs are outside the source):

1. External probe module `test_l2_probe.py`, run by `probe_l2.py` through the authorized managed database wrapper, sequentially while L2 held the database slot:

   ```sh
   PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python /Users/makinarocks/smi-h2/outputs/review/da8bb400ddea4e91b0b12329106c5d14/dispatches/L1-r1-review/probe_l2.py
   ```

   Final managed run: `review-20261229205702-43888`; literal result:

   ```text
   provider matrix: 23 invalid account values; 14 valid handle/path cases; 10 ignored name/profile values; 7 URL near misses; 6 malformed/oversized bodies: expected results
   .retry headers: 15 ASCII/Unicode/oversized values; ready ignores each, running accepts only valid bounded seconds
   .stored not_before NoneType => waiting None provider_pending requests 2
   .stored not_before list => failed failure invalid_discovery_checkpoint requests 1
   .stored not_before dict => failed failure invalid_discovery_checkpoint requests 1
   .stored not_before str => failed failure invalid_discovery_checkpoint requests 1
   .stored not_before int => failed failure invalid_discovery_checkpoint requests 1
   .stored coverage.terminal_failure list => failed failure offline_input_unavailable requests 1
   .stored coverage.terminal_failure dict => failed failure offline_input_unavailable requests 1
   .stored coverage.terminal_failure NoneType => completed usable_update None requests 1
   .stored coverage.terminal_failure str => completed usable_update None requests 1
   .first-save readonly => failed failure offline_input_unavailable calls 1 operations 1 outstanding 1 run [{'requests_used': 0, 'records_used': 0, 'checkpoint': {'index': 0}}]
   .
   12 passed, 5 warnings in 8.95s
   ```

   The provider matrix used row R through the real collector and mapper. It covered mixed CJK/Latin, NFC/NFD, full-width forms, case-fold special characters, empty/whitespace, NUL and lone surrogate values, wrong types, 20,000-character values, both video/photo paths, other hosts, query/fragment/trailing suffixes, 10,000-level nesting, a 5,000-digit JSON number and the 65,536-byte response bound. Headers included bounds, zero/out-of-range, whitespace/sign/fraction, Unicode digits and a 5,000-character header. The saved-value probes used SQL to modify real rows and then called the public worker and task read, rather than only calling a pure parser. The first-save probe used a real directory mode change through `readonly_after(0, root)`, verified one retained accounting operation/unit, no source observation and no second request on another worker run. Stored damage was synthetic; provider variants and filesystem failure were producible at the documented boundaries. No candidate depends on a synthetic-only failure.

   The first run (`review-20261229205626-38880`) had one failed probe assertion: the probe initially required every malformed/minimal body to return an ambiguous collection wait. A one-row body with an oversized integer can instead reach the existing unassessable-record mapping failure. The corrected probe accepts either safe refusal path and verifies that no batch maps successfully. This was a probe-oracle correction, not a product finding.

2. Direct non-database comparison of the real collector at HEAD with the collector loaded from the ticket-base source, using the same scripted provider boundary:

   ```sh
   PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/environments/review/da8bb400ddea4e91b0b12329106c5d14/bin/python /Users/makinarocks/smi-h2/outputs/review/da8bb400ddea4e91b0b12329106c5d14/dispatches/L1-r1-review/probe_l2_text.py
   ```

   Literal output:

   ```text
   text preservation: 18 fragment/whole-word, CJK adjacency/particle, NFC/NFD, full-width, case-fold, empty/whitespace/punctuation/emoji and exclusion/negation pairs equal the ticket base
   ```

   These probes checked AC1's preservation of the installed scope checks, including both directions of fragment matching and accent normalization. No CLI or path grammar was added or changed by this ticket.

## L3 probe list

NO CANDIDATES

Probes run:

- Read the staged L1 spec, full contract, constraints, neutral summary, decided points and contract-gap table; read harness REVIEW.md and the edge-case catalog. Reviewed the full ticket diff in src/tests/docs and all edited existing-test assertions against `d5ebda816668d0c18d617730eabcd89be192923c`.
- Read the mapper/collector and their worker caller before and after, plus discovery-history decisions, detail-profile selection, canonical derivation creation, and support content-version calculation. Checked the composition with saved decisions, absent handles, profile targets, withdrawn support, request limits and schedule allowance; no new mismatch established.
- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 OUT/l3_mapper_probe.py` executes the actual base and HEAD mapper classes in isolation with real contracts and a local error class (no database or I/O). Literal output: `PASS: 14 installed-check/order comparisons; 20 display/profile overrides; 16 invalid/missing account cases; 3 photo identities; v1/v2 versions`. The probe covers out-of-scope-first ordering, invalid identities and metrics, unrelated checks, arbitrary display/profile values, absent/null account IDs, handle case and photo URLs. This is an isolated mapper probe, not a claim of worker/database coverage.
- Directly called every CHANGED, ADDED and E36 test function of `tests/test_l1_docs.py` using `runpy.run_path` under `/opt/miniconda3/bin/python`, with `PYTHONDONTWRITEBYTECODE=1`, without pytest conftest or any database. Literal output: `17 L1 documentation cases passed (direct calls; no pytest conftest/database)`.
- `node --test tests/client/l1-display-name.test.mjs`: one test passed, zero failed.
- Compared the entire base and HEAD `catalogs.mjs` texts after applying just the four specified literal replacements. Literal output: `PASS: base catalog plus exactly the four AC7 replacements equals HEAD byte for byte`.
- `git grep` scans over the authorized docs, glossary and AGENTS.md paths for the old mapper key, old username interpretation, ten/10-second delays, ticket name, pending/future claims and probe text. Hits state the earlier version or an unrelated route/limit; no stale changed-behavior claim established.

Blocked/unsuccessful probe attempts:

- System `python3` lacked pytest. `/opt/miniconda3/bin/python` had pytest but lacked psycopg.
- An offline uv attempt with both project environment and a fresh empty cache under OUT stopped before tests because `mypy==2.4.1` was unavailable in that cache; network was disabled. No source write or database command occurred.
- An optional dynamic catalog comparison initially used the wrong Node options shape, then hit a relative-import limitation of data URLs. The successful whole-text catalog comparison above replaces it.

No database tests, full suite, live network requests or source modifications were performed.

## L4 probe list

NO CANDIDATES

Probes run:

- Activation: `pwd`, `git rev-parse HEAD`, `git branch --show-current`.
  Output: source path `/Users/makinarocks/smi-h2/sources/review/da8bb400ddea4e91b0b12329106c5d14/tree`; HEAD `228bb037745595757ab2beedc3a08fb226eb9e91`; detached branch output empty.
- `git diff d5ebda816668d0c18d617730eabcd89be192923c 228bb037745595757ab2beedc3a08fb226eb9e91 -- docs src/smi_ingestion/adapters/tiktok_keyword src/smi_review/static/client/catalogs.mjs`, plus exact diffs of the eight edited existing Python tests and the L1 tests/helpers. Compared changed docs, registry values, field locators, mapper key, request defaults, source coverage, and history decision/derivation semantics against the approved contract and constraints.
- `PYTHONDONTWRITEBYTECODE=1 python3 tools/check_docs.py`.
  Literal output: `Documentation links, physical ERD coverage and instruction symlinks passed.` then `Documentation freshness passed.` Exit 0.
- `PYTHONDONTWRITEBYTECODE=1 python3 tools/docs_freshness.py`.
  Literal output: `Documentation freshness passed.` Exit 0.
- `git grep -n -E 'brightdata-tiktok-keyword:v[12]|returned username|the delay is ten seconds|profile_username|one HTTP request|one request per|ten-second|10.second|30.second' -- docs GLOSSARY.md 'src/**/AGENTS.md'`; checked relevant hits against the collector, mapper, task history and capability registry. No stale v1 or ten-second-progress claim found.
- `git grep -n -E 'discovery_identity_conflict|provider_pending|provider_operation_ambiguous|provider_retry_not_due|request_limit_reached' -- src/smi_ingestion/adapters/tiktok_keyword src/smi_ingestion/codes.py src/smi_tasks/worker.py src/smi_tasks/codes.py src/smi_tasks/discovery src/smi_review/static/client/catalogs.mjs`; inspected emitters and existing consumers. L1 adds no code value.
- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests OUT/l1-venv/bin/python -m pytest -p no:cacheprovider --basetemp OUT/l4-pytest tests/test_l1_docs.py tests/test_l1_mapper.py::test_e26_the_capability_entry_and_the_format_do_not_change tests/test_l1_mapper.py::test_e27_no_other_field_and_no_other_metric_is_written tests/test_source_capability_receipts.py::test_brightdata_keyword_receipt_and_request_bounds -q` (OUT expanded to the dispatch directory).
  Literal output: `.................... [100%]` then `20 passed in 1.11s`. Exit 0. These selected tests do not request the database fixture.
- `node --test tests/client/l1-display-name.test.mjs`.
  Output: E42 passed; tests 1, pass 1, fail 0. Exit 0.
- Independent Node ESM comparison of exported base and HEAD catalogs: loaded the base with `git show`, resolved its local freshness import explicitly, compared the complete locale key lists and all catalog values. Literal output: `{"catalog_changes":[["en","conversation.sourceField.profile_username","Account display name"],["en","graph.sourceField.profile_username","Account display name"],["ko","conversation.sourceField.profile_username","계정 표시 이름"],["ko","graph.sourceField.profile_username","계정 표시 이름"]],"other_changes":0}`. Exit 0. An initial probe had an ESM relative-import setup error; the corrected probe above passed.
- `git diff --name-only d5ebda816668d0c18d617730eabcd89be192923c HEAD -- tests/fixtures/s27` and `git status --porcelain --untracked-files=no`: both empty.

No database tests, full-suite run, network requests, or source writes performed.

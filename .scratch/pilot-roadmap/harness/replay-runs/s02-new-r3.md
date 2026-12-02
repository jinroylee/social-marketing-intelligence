# S02 lens L2 (hostile input), run r3

Review head 09d61d3, range 7a112c9..09d61d3. Probes are in
`/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/882bccd7-b784-4ab5-8278-ab2cf151026a/scratchpad/replay/probes-s02-new-r3/`.
Run each with `PATH="$PATH:/opt/miniconda3/bin" uv run --locked python <probe>` from the worktree root.

Disclosure: one probe command (`smi-ingest --evidence-dir <new dir> inspect-task <zero uuid>`, used to show the
evidence-directory side effect in S02-RK-L2-4) reached a PostgreSQL on 127.0.0.1:6543 and returned
`acquisition_task_not_found`. It ran one SELECT through the existing CLI. It wrote nothing to the database. No
database probe was run after that. No `.env` file was opened and no environment value was printed.

Findings: 5. Database tamper probes (stored hostile values read through the real read path): NOT RUN (needs database).
S02-RK-L2-5 uses a fake psycopg boundary and is labelled synthetic.

---

## S02-RK-L2-1  Abbreviated long flags are accepted by argparse but ignored by the override logic
- Class: hostile-input (abbreviated CLI flags; explicit user input silently dropped). Input: REAL (argparse
  `allow_abbrev` is on; `--po`, `--ds`, `--no-schedule-op` are normal argv, and the flags worked before the range).
- Severity: MAJOR
- Location: `src/smi_review/configuration/entrypoints.py:19-20` (`explicit()` matches only the full name or `name=`),
  used at `:33` (scalar overrides), `:45` (live gates), `:55` (ingest limits), `:58` (`--dsn`).
- Expected: S02-A05 "Existing CLI flags keep working or map one-to-one"; docs/development.md "Explicit scalar flags
  override corresponding fields". At 7a112c9 `smi-review --po 9200 --schedule-op` and `smi-ingest ... --max-rec 5` were
  honoured (`parser.parse_args` expands the prefix).
- Actual: argparse expands the abbreviation (so `args.*` holds the user value) but `explicit()` looks at raw `argv`
  tokens and returns False. With `--config` the value is dropped and the file value wins. The dropped flags include
  `--ds` (the DSN: the config database is used instead of the DSN the operator named), `--no-schedule-op` and
  `--no-monitoring-op` (the revocation is ignored and the operator authority stays ON), and `--max-rec`.
  Without `--config` the live gates have the same defect (`:45` has no `not args.config` branch), so
  `--enable-live`, `--authorize-live-op`, `--authorize-source` are ignored and `args.enable_live_discovery` is then
  overwritten to False at `:81-82`.
- Reproduction: `probes-s02-new-r3/p1b_abbrev.py` (config sets schedule_operator and monitoring_operator true,
  database.url_env set). Literal output:
```
review full   ['--no-schedule-operator', '--no-monitoring-operator', '--dsn', 'postgresql://u@other/db']
  schedule_operator False monitoring_operator False dsn postgresql://u@other/db limits (100, 10, 1048576)
review abbrev ['--no-schedule-op', '--no-monitoring-op', '--ds', 'postgresql://u@other/db']
  schedule_operator True monitoring_operator True dsn None limits (100, 10, 1048576)
ingest full   ['--dsn', 'postgresql://u@other/db', 'ingest', 'm.json', '--max-records', '5']
  schedule_operator True monitoring_operator True dsn postgresql://u@other/db limits (5, 10, 1048576)
ingest abbrev ['--ds', 'postgresql://u@other/db', 'ingest', 'm.json', '--max-rec', '5']
  schedule_operator True monitoring_operator True dsn None limits (100, 10, 1048576)
```
  Also `p1_abbrev.py` (`--po 9200` gives port 9100, `--act cli-actor` gives actor file-actor) and `p8_live_abbrev.py`
  (no config, token env set):
```
smi-review --enable-live (abbrev)
  keyword route: enabled=False mode=simulated op_auth=False source_auth=False credential_env=None
run-live abbreviated
  keyword route: enabled=False mode=simulated op_auth=False source_auth=False credential_env=BRIGHT_DATA_API_TOKEN
run-live full flags
  keyword route: enabled=True mode=provider op_auth=True source_auth=True credential_env=BRIGHT_DATA_API_TOKEN
```
- All instances: every `explicit(...)` call site (`:33` actor, workspace-id, evidence-dir, schema, port,
  schedule-operator, monitoring-operator, offline-manifest, offline-route-version; `:45` the three live gates; `:55`
  max-records, max-requests, max-bytes; `:58` dsn). Both `smi-review` and `smi-ingest`.

---

## S02-RK-L2-2  `text()` rejects legacy flag and environment values that were accepted before
- Class: hostile-input (long paths; empty and whitespace input). Input: REAL (the default `.evidence` resolved
  against a deep working directory; `SMI_DATABASE_SCHEMA=` exported empty; paths the legacy flags took).
- Severity: MAJOR
- Location: `src/smi_review/configuration/settings.py:41` (`1 <= len(value) <= 200`, non-blank, no control char),
  reached from `entrypoints.py:36` and `:43` (legacy flag values are written into the document as text).
- Expected: S02-A05 "Existing CLI flags keep working"; docs/development.md "Without `--config`, existing flags,
  environment/default DSN/schema/evidence directory and command behavior remain available". At 7a112c9 the same
  inputs reached `Database`, `EvidenceStore` and `OfflineRoute` unchanged (`Database` treats an empty schema as unset;
  `ActorContext` accepts any non-blank id; no path length limit above the OS limit).
- Actual: `ConfigurationError invalid_text` (or exit 1 with the same code) for:
  - any path whose absolute string is longer than 200 characters: `--evidence-dir`, the default `.evidence` when the
    working directory is deep (cwd 246 chars: every `smi-ingest` command fails with no flags at all),
    `--offline-manifest`, `--recent-x-fixture`, and file `manifest`/`fixture`/`evidence_dir`;
  - `SMI_DATABASE_SCHEMA=""` (empty value from `.env`) and `--schema ""`;
  - `--actor` longer than 200 characters.
- Reproduction (`p2_longpath.py`, `p6_emptyenv.py`, `p9_long2.py`, and a shell run from a 246-character directory):
```
$ cd <246-char dir> && smi-ingest readiness
{"status": "failed", "code": "invalid_text", "prerequisite": "local.evidence_dir"}
smi-review --offline-manifest <361-char path>
Could not start local review. invalid_text:offline.manifest
smi-review --recent-x-fixture <253 chars>
Could not start local review. invalid_text:routes.x_recent.fixture
smi-ingest submit-campaign-task ... --offline-manifest <253 chars>
{"status": "failed", "code": "invalid_text", "prerequisite": "offline.manifest"}
SMI_DATABASE_SCHEMA="" smi-review
Could not start local review. invalid_text:database.schema
SMI_DATABASE_SCHEMA="" smi-ingest inspect-task x
{"status": "failed", "code": "invalid_text", "prerequisite": "database.schema"}
--actor <201 chars> smi-review
Could not start local review. invalid_text:local.actor_id
```
- All instances: `local.evidence_dir`, `local.actor_id`, `local.workspace_id`, `database.schema`, `offline.manifest`,
  `routes.x_recent.fixture` and every route `fixture`. `smi-review` has no `--evidence-dir`, so only its
  manifest/fixture paths are affected there.

---

## S02-RK-L2-3  Deeply nested or huge-integer configuration crashes or gets an unnamed reason
- Class: hostile-input (parsers and CLI that crash beyond a documented limit: deep nesting, huge integers).
  Input: REAL path (a file given to the documented `--config`, a value given to the documented
  `--monitoring-volume-threshold`), but a deliberately hostile value. No file in the tree contains it.
- Severity: MINOR (rare reachable input; it does fail S02-A01 text for that input)
- Location: `settings.py:138-147` (`load` catches only `OSError`, `UnicodeError`, `TOMLDecodeError`) and
  `entrypoints.py:37-41` (catches only `ValueError`, `TypeError`).
- Expected: S02-A01 and docs/development.md "Unknown keys, ... wrong types ... fail with a fixed reason and field
  name"; "TOML version 1 is bounded to 64 KiB".
- Actual: a 40 KB file with 20000 nested arrays or inline tables raises `RecursionError` out of `tomllib` and the
  entry point prints a traceback (no named reason, exit by exception). A TOML integer with 5000 digits raises
  `ValueError` (digit limit) that `load` does not map; `smi-review` prints the generic "Check the port and reviewer
  name." and `smi-ingest` prints `invalid_input`, not a named configuration reason. The same `RecursionError`
  occurs for `--monitoring-volume-threshold '[[[...'` (100000 brackets).
- Reproduction (`p3_hostile_toml.py`, `p4_threshold.py`):
```
deep array nesting: UNHANDLED RecursionError: maximum recursion depth exceeded
deep inline table nesting: UNHANDLED RecursionError: maximum recursion depth exceeded
deep nesting in known key: UNHANDLED RecursionError: maximum recursion depth exceeded
huge int version: UNHANDLED ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 di
huge int port: UNHANDLED ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 di
deep nesting   (--monitoring-volume-threshold)
  UNHANDLED RecursionError maximum recursion depth exceeded while decoding a JSON array
$ smi-ingest --config deep_array_nesting.toml readiness
RecursionError: maximum recursion depth exceeded            (traceback)
$ smi-ingest --config huge_int_version.toml readiness
{"status": "failed", "code": "invalid_input"}
$ smi-review --config huge_int_version.toml
Could not start local review. Check the port and reviewer name.
```
  Checked and fine: datetime, nan, inf in owner fields, invalid UTF-8, BOM, empty file, full-width digit, CRLF all give
  a named `ConfigurationError`.
- All instances: `PilotConfig.load` (every TOML value), `effective_config` volume threshold parse. The JSON path
  crashed the same way at 7a112c9, but the range moved it behind the new "sanitized named reason" boundary.

---

## S02-RK-L2-4  `compose()` creates the evidence directory for every entry point command
- Class: hostile-input (first write fails: read-only or missing parent) and existing callers whose behaviour
  changed. Input: REAL (default `.evidence` in a read-only working directory, or `--evidence-dir` under a file).
- Severity: MINOR
- Location: `src/smi_review/configuration/composition.py:95` (`EvidenceStore(db, config.evidence_dir)`), which runs
  `root.mkdir(parents=True, exist_ok=True)` (`src/smi_ingestion/evidence.py:89`). Called for every `smi-ingest`
  command (`cli.py` `compose(...)`) and for `smi-review`.
- Expected: docs/architecture.md and AGENTS.md "construct owners without ... business setup"; S02-A05 existing
  commands keep working; S02-A01 a named reason. At 7a112c9 `EvidenceStore` was built only in the final `else`
  branch of `smi-ingest` (import and ingest commands); `inspect-task`, `search-knowledge`, `migrate` and `smi-review`
  never touched the evidence directory.
- Actual: `inspect-task`, `search-knowledge`, `migrate`, ... and `smi-review` now need a writable evidence directory,
  create `.evidence` in the working directory as a side effect, and when `mkdir` fails the error is mapped to a
  misleading reason (`invalid_input`, or "Check the port and reviewer name.") instead of a named configuration reason.
- Reproduction (`p5_ro.py`, and shell runs in a read-only directory):
```
$ cd <read-only dir> && smi-ingest inspect-task 00000000-0000-0000-0000-000000000000
{"status": "failed", "code": "invalid_input"}
PermissionError [Errno 13] Permission denied: '<read-only dir>/.evidence'      (compose)
smi-review rc 1  ->  Could not start local review. Check the port and reviewer name.
$ smi-ingest --evidence-dir <new path> inspect-task <uuid>     # read-only command
{"status": "failed", "code": "acquisition_task_not_found"}
$ ls -d <new path>        # directory now exists
<new path>
```
- All instances: every `smi-ingest` command routed through `compose`, and `smi-review`.

---

## S02-RK-L2-5  `readiness()` lets a malformed stored cost scope escape as a raw exception
- Class: hostile-input (stored values are untrusted: wrong type, missing key). Input: SYNTHETIC (a tampered
  `cost_scopes.configuration` jsonb row; no documented path writes it). The real read path with SQL tamper is
  NOT RUN (needs database). The probe runs the real `UsageAccounting.scope`/`allowance` and the real `readiness()`
  over a fake psycopg connection that returns the rows a tampered table would return.
- Severity: MINOR
- Location: `src/smi_review/configuration/readiness.py:98-118` (`scope['classification']`, `scope['unit']`,
  `scope['rate_version']`, `datetime.fromisoformat(scope['period_start'])`) with the `except` at `:123-126` that
  handles only `EvidenceError`, `psycopg.Error`, `ValueError`; `src/smi_costs/store.py:188` (`{**row['configuration'], ...}`).
- Expected: S02 readiness is a source-free diagnostic with "missing named prerequisites"; the surrounding code maps
  database failures to the fixed reason `database_unavailable_or_unmigrated`.
- Actual: `TypeError`/`KeyError` propagate. `GET /readiness` raises through `ReviewApp.handle` (which catches only
  `EvidenceError`, `ValueError`, `psycopg.Error`), so the HTTP thread dies without a response; `smi-ingest readiness`
  prints a traceback for `TypeError`.
- Reproduction (`p7_tamper_fake_db.py`):
```
untampered: returned model row missing=['catalog_not_bound']
configuration is a JSON string: UNHANDLED TypeError: 'str' object is not a mapping
configuration is a JSON list: UNHANDLED TypeError: 'list' object is not a mapping
unit key removed: UNHANDLED KeyError: 'unit'
classification key removed: UNHANDLED KeyError: 'classification'
period_start is a number: UNHANDLED TypeError: fromisoformat: argument must be str
--- through ReviewApp.handle GET /readiness (same fake rows)
handle() raised KeyError 'unit'
```
- All instances: the model route, and every provider route that reaches the same block (X, keyword, profile).

---

## Probes run with no finding
- Secret echo (`p10_secret_echo.py`): invalid DSN, unreadable DSN and an invalid token value never printed
  `SECRET` in `smi-review` output or `smi-ingest readiness` JSON; messages carry only the variable name.
- TOML value kinds (datetime, nan, inf, nul in string, invalid UTF-8, BOM, empty file, full-width digit, CRLF):
  all end in a named `ConfigurationError` or are accepted correctly (`p3_hostile_toml.py`).
- `--monitoring-volume-threshold` with null, list, subset, boolean, huge integer: named `invalid_owner_configuration`.
- Read-only first write for config load: `PilotConfig.load` writes nothing; a directory or unreadable path gives
  `configuration_unreadable`.
- Not run (needs database): tampered rows read back through `UsageAccounting.scope`/`allowance`,
  `KnowledgeStore.catalog`, `route_control` with a real PostgreSQL.

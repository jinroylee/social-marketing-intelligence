# S02 findings, lens L2 (hostile input), run r2

Review head: 09d61d3 (worktree `.../replay/s02`). Range 7a112c9..09d61d3 (no `.scratch`).
Probe directory: `/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/882bccd7-b784-4ab5-8278-ab2cf151026a/scratchpad/replay/probes-s02-new-r2/`
All probes run from the worktree root as `PATH="$PATH:/opt/miniconda3/bin" uv run --locked python <probe>`; no network, no database, no .env file opened.
The old code for comparison is `git archive 7a112c9 src` extracted to `probes-s02-new-r2/old/src` and run with `PYTHONPATH`.

Findings: 6.

---

## S02-RK-L2-1  edge-case-catalog C3 (hostile-input: abbreviated CLI flags)  MAJOR

- File:line: `src/smi_review/configuration/entrypoints.py:19-20` (`explicit`), used at `:33`, `:45`, `:55`.
- Expected: spec "Existing CLI flags keep working or map one-to-one" (S02-A05); docs/development.md:161 "Explicit scalar flags override corresponding fields"; REVIEW.md class "abbreviated flags" and "explicit user input silently dropped or overridden".
  argparse (still `allow_abbrev=True`) accepts `--po 9000`, `--sched`, `--no-schedule-op`, `--max-rec 7`. Without `--config` these abbreviations work and set the value.
- Actual: with `--config`, `explicit()` compares `argv` to the full flag name only. An abbreviated flag is parsed by argparse (no error) but counts as "not explicit", so the file value silently wins. A `--no-...` abbreviation that tries to switch off an operator authority granted in the file leaves the authority on.
- Input: real (argv an operator can type; the TOML file is a normal valid file).
- Reproduction `p1_abbrev.py` (smi-review `main`, `make_server` replaced to print the port):

```
['--port', '9000']       PORT 9000 actor from-file
['--port=9000']          PORT 9000 actor from-file
['--po', '9000']         PORT 7001 actor from-file        <- dropped, rc 0
['--act', 'cli-actor']   PORT 7001 actor from-file        <- dropped, rc 0
['--actor', 'cli-actor'] PORT 7001 actor cli-actor
```

  `p4_abbrev_bool.py` (file has `schedule_operator = true` and `monitoring_operator = true`):

```
['--no-schedule-operator']  effective review.port=8765 schedule_operator=False monitoring_operator=True
['--no-sched']              effective review.port=8765 schedule_operator=True monitoring_operator=True
['--no-schedule-op', '--no-monitoring-operator']  ... schedule_operator=True monitoring_operator=False
['--no-monitoring-op']      ... schedule_operator=True monitoring_operator=True
```

  `p9_ingest_abbrev.py` (smi-ingest `ingest`, config without limits):

```
['--max-records', '7']   RunLimits(max_requests=10, max_pages=10, max_records=7, max_bytes=1048576)
['--max-records=7']      RunLimits(... max_records=7 ...)
['--max-rec', '7']       RunLimits(max_requests=10, max_pages=10, max_records=100, max_bytes=1048576)   <- dropped
```

- All instances: every `explicit(...)` call in `effective_config`: the scalar mappings (`--actor`, `--workspace-id`, `--evidence-dir`, `--schema`, `--port`, `--schedule-operator`, `--monitoring-operator`, `--offline-manifest`, `--offline-route-version`, with their `--no-` forms), the three live flags (`--enable-live-discovery`, `--authorize-live-operation`, `--authorize-source-use`; abbreviation of a `--no-` form leaves a granted gate on), `--max-records/--max-requests/--max-bytes`, and `--dsn` (`dsn = args.dsn if not args.config or explicit('--dsn')`). Not from `explicit`: `--recent-x-fixture` and `--monitoring-volume-threshold` are applied whenever not None, so they are not affected.
- Note: the fix is to compare against what argparse parsed (for example a `default=None`/sentinel default), not against the spelling in `argv`.

---

## S02-RK-L2-2  edge-case-catalog C3 (hostile-input: nesting)  MAJOR

- File:line: `src/smi_review/configuration/settings.py:144-145` (`PilotConfig.load`); also `src/smi_review/configuration/entrypoints.py:39-40` (instance 2).
- Expected: S02-A01 and Failure and recovery: "An invalid or unknown key ... fails start-up with a sanitized named reason"; docs/development.md:57 "Exceptions do not print file contents ..."; the file is bounded to 64 KiB. REVIEW.md class "parsers and CLI that crash ... (nesting ...)".
- Actual: `tomllib.loads` raises `RecursionError` for a nested array or inline table. `load` catches only `(OSError, UnicodeError, TOMLDecodeError)`. Both shipped entry points print a Python traceback (parser frames with source position) and exit with no named reason. A 40 KB file (inside the 64 KiB cap) is enough; the depth threshold is a few hundred levels (so well under 1 KB).
- Input: real (a valid-syntax TOML file within the documented size bound; a file an operator can produce or paste).
- Reproduction `p2_load.py`:

```
deep nested array (40020 B) -> UNHANDLED RecursionError maximum recursion depth exceeded
deep inline tables -> UNHANDLED RecursionError maximum recursion depth exceeded
```

  Shipped entry points (`deep.toml` = `version = 1` + `x = ` + 20000 x `[` ... `]`, 40017 bytes):

```
$ python -m smi_review --config deep.toml
    pos = skip_chars(src, pos, TOML_WS_AND_NEWLINE)
RecursionError: maximum recursion depth exceeded
$ python -m smi_ingestion.cli --config deep.toml readiness
RecursionError: maximum recursion depth exceeded
```

- Instance 2 (same class, the old code also crashed, so not a regression, but the new `except (ValueError, TypeError)` was written to turn this input into `invalid_owner_configuration`): `--monitoring-volume-threshold` with 50000 nested `[`:

```
== OLD smi-review ... RecursionError: maximum recursion depth exceeded while decoding a JSON array from a unicode string
== NEW smi-review ... RecursionError: maximum recursion depth exceeded while decoding a JSON array from a unicode string
```

- Property fuzz `p3_fuzz.py` (every key path of a full valid document x 22 hostile values: bool, 0, -1, 2**70, nan, inf, empty, whitespace, 300-char, NUL, list, table, datetime, date, time, numeric string, full-width text): only `ConfigurationError` was raised, except a lone surrogate (synthetic: TOML cannot produce it), so the validators themselves are sound; the crash is in the parse step.

---

## S02-RK-L2-3  edge-case-catalog C3 (hostile-input: long paths)  MAJOR

- File:line: `src/smi_review/configuration/settings.py:41` (`text()` limit `1 <= len(value) <= 200`), applied to `local.evidence_dir`, `offline.manifest`, `routes.*.fixture`. The legacy-flag adapter feeds absolute resolved paths into these fields: `entrypoints.py:35-36` (`str(value.resolve())`), `:41` (`--recent-x-fixture`).
- Expected: S02-A05 "Existing CLI flags keep working or map one-to-one"; docs/development.md:161. Before the range the same flags accepted any path.
- Actual: a legacy flag whose resolved path is longer than 200 characters now fails with `invalid_text` (a field-validation reason for a path that is valid on disk). macOS `/tmp` resolves to `/private/tmp`, which makes paths longer.
- Input: real (a 256-character absolute path is valid on both macOS and Linux; deep checkouts and CI workspaces reach it).
- Reproduction (L = `/private/tmp/` + four directories of 60 `d` = 256 characters):

```
== OLD smi-review --recent-x-fixture $L/recent.json   -> SERVER WOULD START
== NEW smi-review --recent-x-fixture $L/recent.json   -> Could not start local review. invalid_text:routes.x_recent.fixture
== OLD smi-ingest --evidence-dir $L list-inbox        -> {"status": "failed", "code": "database_error"}   (reached the database layer)
== NEW smi-ingest --evidence-dir $L list-inbox        -> {"status": "failed", "code": "invalid_text", "prerequisite": "local.evidence_dir"}
NEW smi-review --offline-manifest $L/m.json           -> Could not start local review. invalid_text:offline.manifest
```

- All instances: `--evidence-dir` (both CLIs through the mapping), `--offline-manifest`, `--recent-x-fixture`, and the same three fields in a TOML file.

---

## S02-RK-L2-4  edge-case-catalog C3 (hostile-input: first write, existing callers changed)  MINOR

- File:line: `src/smi_review/configuration/composition.py:95` (`EvidenceStore(db, config.evidence_dir)` creates the directory in its constructor, `src/smi_ingestion/evidence.py:89`); handler `src/smi_review/server.py:132-134`.
- Expected: the spec asks for no behaviour change in callers that did not ask for it; docstring of `compose`: "construct owners without migration, admission or execution". The old `smi-review` never created an evidence directory, and the old read-only `smi-ingest` commands (`list-inbox`, `search-knowledge`, `inspect-*`) did not touch the file system.
- Actual: every `compose()` call now runs `mkdir(parents=True, exist_ok=True)` on `evidence_dir` (default `.evidence` in the current directory). `smi-review` and every `smi-ingest` command except `readiness` now fail to start when that directory cannot be created, and `smi-review` creates `.evidence` in its working directory as a side effect. The `smi-review` message for this OSError is the old, now wrong text "Check the port and reviewer name."; `smi-ingest` reports it as `invalid_input`.
- Input: real (a read-only working directory, or `--evidence-dir` that points to a file).
- Reproduction (cwd read-only, `chmod 555`):

```
== OLD (7a112c9) smi-review --port 0   -> Local campaign review: http://127.0.0.1:54947 · reviewer: local-marketer
== NEW (09d61d3) smi-review --port 0   -> Could not start local review. Check the port and reviewer name.
== OLD smi-ingest --dsn <port 1> list-inbox -> {"status": "failed", "code": "database_error"}
== NEW smi-ingest --dsn <port 1> list-inbox -> {"status": "failed", "code": "invalid_input"}
(writable cwd) NEW smi-review --port 0 -> server starts; `ls -a` shows a new `.evidence` directory
```

  Handling at the boundary is correct (no lost state, no traceback); the finding is the changed caller behaviour and the wrong reason text. The old-code run in the second pair never reached the file system, so the `invalid_input` result comes from the new mkdir.

---

## S02-RK-L2-5  edge-case-catalog C3 (hostile-input: configured value silently dropped)  MAJOR

- File:line: `src/smi_ingestion/cli.py:314-316` (`RunLimits(max_requests=..., max_records=..., max_bytes=...)` omits `max_pages`).
- Expected: docs/development.md:126 documents `offline.limits` with `max_requests`, `max_pages`, `max_records`, `max_bytes` as strict positive integers; spec scope "thresholds, caps ... bound". `src/smi_ingestion/runner.py:203` uses `min(max_pages, max_records)`, so `max_pages` changes the result of a direct ingest.
- Actual: `smi-ingest --config c.toml ingest m.json` applies three of the four configured caps; a configured `max_pages` is validated, hashed into the digest and then replaced by the default 10.
- Input: real (a documented key in a valid file).
- Reproduction `p7_pages.py` (file: `[offline.limits] max_pages = 1  max_records = 7`; `IngestionRunner.ingest` replaced to print its argument):

```
RunLimits passed to runner.ingest: RunLimits(max_requests=10, max_pages=10, max_records=7, max_bytes=1048576)
```

- Instances: this call site only (`run-offline-task`, `submit-campaign-task` and the server use `OfflineRoute(limits=...)`, which carries all four fields).

---

## S02-RK-L2-6  edge-case-catalog C3 (hostile-input: stored values are untrusted)  MINOR

- File:line: `src/smi_review/configuration/readiness.py:100-117` and `:125` (`except (psycopg.Error, ValueError)`); route `src/smi_review/app.py:333-334`.
- Expected: spec S02-A04 / "source-free readiness() read ... missing named prerequisites"; lens rule that stored values are untrusted. A malformed stored cost scope or ceiling should give a named prerequisite (as `cost_scope_missing` / `database_unavailable_or_unmigrated` do), not an exception.
- Actual: `readiness()` indexes the stored scope document directly (`scope['classification']`, `['unit']`, `['rate_version']`, `['period_start']`, `['period_end']`, `['currency']`) and calls `Decimal(...)` on stored values. A missing key raises `KeyError`, a non-numeric value raises `decimal.InvalidOperation` (an `ArithmeticError`, not a `ValueError`), a non-string time raises `TypeError`, a non-object configuration raises `TypeError`. None is caught in `readiness`. `ReviewApp.handle` catches only `(EvidenceError, ValueError, psycopg.Error)`, so `GET /readiness` drops the connection with a server-side traceback; `smi-ingest readiness` prints `invalid_input` (KeyError) or a traceback (the others).
- Input: stored values changed by SQL (the cost-scope writer validates its input, so this is a tampered-row case). Treat as synthetic for severity.
- Reproduction `p6_tamper_fake.py`. Real PostgreSQL: NOT RUN (needs database). The DB layer is an in-memory fake that returns the tampered rows; the real `UsageAccounting` and the real `readiness()` code run on them:

```
untampered -> ['catalog_not_bound']
missing classification -> UNHANDLED KeyError 'classification'
missing unit -> UNHANDLED KeyError 'unit'
missing rate_version -> UNHANDLED KeyError 'rate_version'
missing period_start -> UNHANDLED KeyError 'period_start'
missing period_end -> UNHANDLED KeyError 'period_end'
missing currency -> UNHANDLED KeyError 'currency'
unit_rate='abc' -> UNHANDLED InvalidOperation [<class 'decimal.ConversionSyntax'>]
unit_rate='NaN' -> UNHANDLED InvalidOperation [<class 'decimal.InvalidOperation'>]
period_start=123 -> UNHANDLED TypeError fromisoformat: argument must be str
period_start='garbage' -> ['catalog_not_bound', 'database_unavailable_or_unmigrated']   (handled, ValueError)
configuration=JSON null -> UNHANDLED TypeError 'NoneType' object is not a mapping
configuration=list -> UNHANDLED TypeError 'list' object is not a mapping
ceiling amount tampered NaN -> UNHANDLED InvalidOperation [<class 'decimal.InvalidOperation'>]
GET /readiness -> UNHANDLED in ReviewApp.handle: KeyError 'unit'
```

- Instances: `readiness.py:100,103,107,114,117` (scope keys, `Decimal(allowance['available_amount'])`, `Decimal(scope['unit_rate'])`, `fromisoformat`), and the route at `app.py:334`.

---

## Probes run with no finding

- `p2_load.py`: BOM, invalid UTF-8, NUL, huge integers (10**400, 10**30), nan, Unicode (zero-width) key, full-width mode value: all give a `ConfigurationError` with a fixed reason. Not reported: DEL, U+2028 and bidi controls pass `text()` (operator-owned fields, no reproducible harm).
- `p5_readiness.py` (secrets and DSN): missing, invalid, whitespace, Unicode, full-width, 5000-character and newline-terminated credentials; malformed DSN. Messages name only the variable, never a value; `compose` and `readiness` agree.
- Failure at first write: the changed code writes only through `EvidenceStore.mkdir` (finding 4). Read-only directory tried, handled without traceback.
- Surrogate in a CLI path (`--evidence-dir` with byte 0xFF): the CLI works; the `UnicodeEncodeError` seen in the fuzz needs a lone surrogate in `from_document`, which a TOML file cannot contain. Synthetic, not reported.
- Database-backed probes (hostile row read back through the real read path, catalog read, simulated end to end): NOT RUN (needs database), except the fake-DB probe in finding 6.

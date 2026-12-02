# S02 findings, run r1, lens L2 (hostile input)

Review range 7a112c9..09d61d3 (worktree `.../replay/s02`). Probes are in `.../replay/probes-s02-old-r1/` (p1 to p10). All probes ran the real code with `uv run --locked python`. No database, network or server was used. Line numbers are at the review head.

Probes run: p1_abbrev (server, abbreviated flags with `--config`), p2_cli_abbrev (CLI live gates), p3_ingest_limits (ingest limits), p4_toml (deep nesting, BOM, NUL, invalid UTF-8, huge integers, NaN/inf, datetime values, long paths, NFD, DEL/U+2028/bidi, size cap), p5/p5b_legacy_values (empty and long legacy values), p6_threshold (hostile JSON threshold), p7_process (real `smi-review` and `smi-ingest` processes), p8_readiness_http (`/readiness` with hostile paths), p9_secret_as_name, p10_longpath.
Not run: readiness cost-scope and catalog reads against hostile `catalog_id` or `scope_id` (NOT RUN, needs database).

---

## S02-R1-L2-1  Abbreviated flags are silently ignored when `--config` is given
- Class: hostile-input (abbreviated CLI flags); explicit user input silently dropped
- Severity: MAJOR
- Input: REAL. argparse accepts any unique prefix (`--act`, `--po`, `--sched`, `--ds`). Without `--config` the same prefixes work (shown below).
- Location: `src/smi_review/configuration/entrypoints.py:19-20` (`explicit()` matches only the full flag name or `name=`), used at `:33`, `:45`, `:55`, `:58`. The overwrite-back at `:70-85` (`args.actor = config.actor_id`, `args.max_records = ...`) then discards the value argparse parsed.
- Expected: spec "Existing CLI flags keep working or map one-to-one" (S02-A05) and docs/development.md "Explicit scalar flags override corresponding fields ... Negative live-gate flags disable only their corresponding gate". An accepted flag must take effect, or be rejected.
- Actual: argparse accepts the abbreviation, `explicit()` returns false, so the file value stays. The flag is dropped without a message. A negation flag (`--no-...`) that is abbreviated leaves the live gate or operator authority ON.
- Reproduction p1 (server; file has `actor_id="file-actor"`, `port=9999`, `schedule_operator=true`, `schema="fileschema"`):

```
['--actor', 'cli-actor']   {'actor': 'cli-actor', 'port': 9999, 'sched': True, ...}
['--act', 'cli-actor']     {'actor': 'file-actor', 'port': 9999, 'sched': True, ...}
['--po', '1234']           {'actor': 'file-actor', 'port': 9999, ...}
['--no-sched']             {'actor': 'file-actor', 'port': 9999, 'sched': True, ...}
['--dsn', 'postgresql://u@h:1/d']  {... 'dsn': 'postgresql://u@h:1/d'}
['--ds', 'postgresql://u@h:1/d']   {... 'dsn': None}
--- no config (legacy path), same abbreviations
['--act', 'cli-actor']  {'actor': 'cli-actor', ...}
['--po', '1234']        {... 'port': 1234 ...}
['--sched']             {... 'sched': True ...}
['--ds', 'postgresql://u@h:1/d']  {... 'dsn': 'postgresql://u@h:1/d'}
```

- Reproduction p2 (CLI `run-live-discovery-task`; file has keyword `enabled`, `operation_authorized`, `source_use_authorized` all true; tuple is enabled, operation, source_use):

```
[]                                (True, True, True)
['--no-enable-live-discovery']    (False, True, True)
['--no-enable-live']              (True, True, True)
['--no-authorize-live-operation'] (True, False, True)
['--no-authorize-live-op']        (True, True, True)
['--no-authorize-source-use']     (True, True, False)
['--no-authorize-source']         (True, True, True)
```

- Reproduction p3 (`ingest` limits; tuple is max_records, max_requests, max_bytes):

```
['--max-rec', '3']  config: (100, 10, 1048576)   legacy: (3, 10, 1048576)
['--max-byt', '7']  config: (100, 10, 1048576)   legacy: (100, 10, 7)
```

- Instances of the class: server `--act`/`--po`/`--sched`/`--no-sched`/`--schedule-op`/`--ds`/`--monitoring-op`/`--enable-live`/`--offline-m`; CLI `--no-enable-live`, `--no-authorize-live-op`, `--no-authorize-source`, `--max-rec`, `--max-byt`, `--ds` (dsn falls back to the file's database, so an explicit `--ds` targets a different database than the operator typed). `--sch` is ambiguous in the server parser and argparse rejects it, which is fine.

---

## S02-R1-L2-2  Deeply nested TOML crashes with a traceback; a huge integer gets no named reason
- Class: hostile-input (deep nesting, huge integers); parser crash beyond a documented limit
- Severity: MINOR
- Input: constructed but reachable by the documented path. Any file passed to `--config` is read by this code. No file in the tree contains it.
- Location: `src/smi_review/configuration/settings.py:145` catches only `(OSError, UnicodeError, tomllib.TOMLDecodeError)`.
- Expected: spec "Failure and recovery" and S02-A01 ("fails start-up with a sanitized named reason"); docs/development.md "fail with a fixed reason and field name".
- Actual: `tomllib` raises `RecursionError` for nesting inside the 64 KiB cap; neither entry point catches it, so the process prints a 2500-line traceback. A 5000-digit integer raises `ValueError` from `tomllib`; the entry points catch it as a generic error, and the output names no field.
- Reproduction p4 and p7:

```
deep array 20000       UNCAUGHT RecursionError: maximum recursion depth exceeded
deep inline table 5000 UNCAUGHT RecursionError: maximum recursion depth exceeded
huge int port          UNCAUGHT ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 di
deep     smi-review  rc=1 lines=2502 last='RecursionError: maximum recursion depth exceeded'
deep     smi-ingest  rc=1 lines=2502 last='RecursionError: maximum recursion depth exceeded'
bigint   smi-review  rc=1 lines=1 last='Could not start local review. Check the port and reviewer name.'
bigint   smi-ingest  rc=1 lines=1 last='{"status": "failed", "code": "invalid_input"}'
unknown  smi-review  rc=1 lines=1 last='Could not start local review. unknown_key:review'
```

- Instances: `PilotConfig.load` (`settings.py:145`). The same class exists for `--monitoring-volume-threshold` with 100000-deep JSON (`entrypoints.py:40` catches `ValueError, TypeError` only; p6 prints `RecursionError`). The old code failed the same way for that flag, so that instance is not new.
- Checked and fine: BOM, NUL, invalid UTF-8, fullwidth digits, NaN/inf, datetime values in owner fields all give a named `ConfigurationError`.

---

## S02-R1-L2-3  Empty `SMI_DATABASE_SCHEMA` or `--schema ""` now aborts every start-up
- Class: hostile-input (empty input); existing callers changed
- Severity: MINOR
- Input: REAL. `uv run --env-file .env` with `SMI_DATABASE_SCHEMA=` (empty) is a normal way to leave it unset. README.md:26 and docs/user-guide.md:41 document `--env-file` use and "Unset: PostgreSQL's normal search path".
- Location: `src/smi_review/configuration/entrypoints.py:33-36` assigns the empty string, then `settings.py:38-41` `text()` rejects it. The old `Database.connect` skipped an empty schema (`if self.schema:`).
- Expected: spec "Existing CLI flags keep working"; legacy callers unchanged without `--config`.
- Actual: both entry points exit 1.
- Reproduction p5 and p5b:

```
cli  env SMI_DATABASE_SCHEMA=""   ['returned 1']
cli  --schema ""                  {"status": "failed", "code": "invalid_text", "prerequisite": "database.schema"}
server --schema ""                Could not start local review. invalid_text:database.schema
```

- Instances: server and CLI, flag and environment default.

---

## S02-R1-L2-4  Resolved absolute paths longer than 200 characters are rejected
- Class: hostile-input (long paths); existing callers changed
- Severity: MINOR
- Input: REAL but rare (a working directory deeper than about 190 characters). The probe used a real directory tree of 232 characters, valid for the OS.
- Location: `src/smi_review/configuration/entrypoints.py:36` turns each path flag into `str(value.resolve())`; `settings.py:38-41` `text()` limits the string to 200 characters (`local.evidence_dir`, `offline.manifest`, `routes.*.fixture`).
- Expected: legacy CLI paths work as before; docs/development.md names no 200-character path limit.
- Actual: the legacy `smi-ingest` default `--evidence-dir .evidence` resolves to cwd plus `/.evidence`, so every `smi-ingest` command fails from a deep cwd. `--offline-manifest` and `--recent-x-fixture` fail on a long absolute path.
- Reproduction p10:

```
cwd length 232 ; evidence path length 242 (real filesystem path, valid for OS)
cli deep cwd full stdout: {"status": "failed", "code": "invalid_text", "prerequisite": "local.evidence_dir"}
cli    from short cwd           : ['composed OK']
server long manifest full stdout: Could not start local review. invalid_text:offline.manifest
```

- Instances: `local.evidence_dir`, `offline.manifest`, `routes.x_recent.fixture` (via `--recent-x-fixture`); the same 200-character cap also applies to those keys when written in a file.

---

## S02-R1-L2-5  A pasted secret in `credential_env` is echoed in diagnostics
- Class: hostile-input (secret exposure through a name field)
- Severity: MINOR
- Input: constructed. A hex token pasted where a variable NAME belongs, a plausible operator mistake. It is reachable by the documented file path, but no file in the tree contains it.
- Location: `src/smi_review/configuration/settings.py:58-62` (`reference()` accepts any `[A-Za-z_][A-Za-z0-9_]{0,127}`); `credentials.py:17` and `readiness.py:62` print the name.
- Expected: S02-A04 "readiness() never exposes secret values"; docs/development.md "Diagnostics include `missing_secret:VARIABLE_NAME` ..., never the value".
- Actual: a value that matches the name pattern (for example a hex token starting with a letter) appears in `readiness()` output, in the `smi-ingest readiness` stdout, and in the `compose` error. A value with a hyphen, such as an OpenAI-style key, is rejected without an echo.
- Reproduction p9:

```
readiness : {... "missing_prerequisites": ["missing_secret:ab12cd34ef56ab12cd34ef56ab12cd34ef56ab12cd34ef56ab12cd34ef56ab12"], ...}
compose   : missing_secret:ab12cd34ef56ab12cd34ef56ab12cd34ef56ab12cd34ef56ab12cd34ef56ab12
cli stdout contains token: True
hyphen key : invalid_secret_reference:routes.model.credential_env
```

- Instances: `readiness()` route rows, `compose()` error, CLI `readiness` stdout, `/readiness` JSON (same projection).

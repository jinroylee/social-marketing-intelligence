# S02 findings, lens L2 (hostile input), run old-r3

Worktree: .../replay/s02 (detached at 09d61d3). Range 7a112c9..09d61d3. Probes: .../replay/probes-s02-old-r3/ (p1 to p13). All probes ran against the real code with no database, no network and no server. Probes that would need a database are listed at the end as NOT RUN.
Run form: `cd <worktree> && PATH="$PATH:/opt/miniconda3/bin" uv run --locked python <probe>`.

5 findings.

---

## S02-R3-L2-1 | class: hostile-input (abbreviated CLI flags), explicit input silently dropped | MAJOR | input: REAL

File:line: src/smi_review/configuration/entrypoints.py:20 (`explicit`), :33, :45, :55, :58 (every use of `explicit`).

Expected: S02-A05 "Existing CLI flags keep working or map one-to-one". docs/development.md: "Without `--config`, existing flags ... remain available ... Explicit scalar flags override corresponding fields". argparse `allow_abbrev` is on in `smi-review` and `smi-ingest` (the parsers are unchanged), so `--por 9002` and `--enable-live` were accepted legacy spellings.

Actual: `explicit(name)` compares the raw argv token to the full flag name, so an abbreviation parses (argparse accepts it) but is not seen as explicit. Two outcomes:
1. With `--config`: the abbreviated flag is silently dropped and the file/default value is used. `--ds <dsn>` is dropped, so the process connects to the built-in default database (`postgresql://smi:local_only_change_me@127.0.0.1:6543/smi`) instead of the one the user named.
2. Without `--config`: the three live gates (`--enable-live-discovery`, `--authorize-live-operation`, `--authorize-source-use`) are read only through `explicit` (line 45), so their abbreviations stop working. Legacy code read `args.*` directly, so `--enable-live` worked before. (Fail-closed, but a behaviour change of an existing flag.)

Reproduction (p1_abbrev.py, smi-review, file has port 7001 and actor "file-actor"; output shortened to the arguments and the result):
```
--config c.toml --port 9001      -> port= 9001 actor= file-actor dsn= None
--config c.toml --por 9002       -> port= 7001 actor= file-actor dsn= None
--config c.toml --po 9003        -> port= 7001 actor= file-actor dsn= None
--config c.toml --act cli-actor  -> port= 7001 actor= file-actor dsn= None
--config c.toml --actor=cli-actor2 -> port= 7001 actor= cli-actor2 dsn= None
--config c.toml --dsn postgresql://u@h:1/x -> dsn= postgresql://u@h:1/x
--config c.toml --ds  postgresql://u@h:1/x -> dsn= None
--config c.toml --monitoring-op  -> (monitoring operator not applied; dsn= None)
```
p12_dsn_drop.py (smi-ingest, the Database the composition opens):
```
--dsn postgresql://intended@dbhost:5555/intended -> {'url': 'postgresql://intended@dbhost:5555/intended', 'schema': None}
--ds  postgresql://intended@dbhost:5555/intended -> {'url': 'postgresql://smi:local_only_change_me@127.0.0.1:6543/smi', 'schema': None}
--sch myschema   -> {'url': 'postgresql://smi:local_only_change_me@127.0.0.1:6543/smi', 'schema': None}
--schema myschema -> {'url': 'postgresql://smi:local_only_change_me@127.0.0.1:6543/smi', 'schema': 'myschema'}
```
p13_limits.py (file has `max_records = 7`):
```
ingest m.json --max-records 3 -> args.max_records = 3
ingest m.json --max-rec 3     -> args.max_records = 7
```
p2_legacy_abbrev.py (no `--config`, `BRIGHT_DATA_API_TOKEN` set) and p2b.py:
```
smi-review ['--enable-live-discovery'] -> keyword enabled= True mode= provider
smi-review ['--enable-live']           -> keyword enabled= False mode= simulated
smi-ingest run-live-discovery-task T --enable-live-discovery --authorize-live-operation --authorize-source-use
   -> keyword enabled=True op=True src=True cred=BRIGHT_DATA_API_TOKEN | args.enable_live_discovery=True
smi-ingest run-live-discovery-task T --enable-live --authorize-live-op --authorize-source
   -> keyword enabled=False op=False src=False cred=BRIGHT_DATA_API_TOKEN | args.enable_live_discovery=False
```
All instances: every flag read through `explicit` in smi-review (`--actor`, `--port`, `--dsn`, `--schema`, `--offline-manifest`, `--offline-route-version`, `--schedule-operator`, `--monitoring-operator`, `--enable-live-discovery`) and in smi-ingest (`--actor`, `--workspace-id`, `--evidence-dir`, `--dsn`, `--schema`, `--offline-manifest`, `--offline-route-version`, `--max-records`, `--max-requests`, `--max-bytes`, `--enable-live-discovery`, `--authorize-live-operation`, `--authorize-source-use`), with and without the `--no-` forms. `--recent-x-fixture` and `--monitoring-volume-threshold` are read from `args` directly and are not affected.

---

## S02-R3-L2-2 | class: hostile-input (long paths), existing caller changed | MAJOR (MINOR if the tally judges a 190-character working directory rare) | input: REAL

File:line: src/smi_review/configuration/settings.py:41 (`text` limit 200) used at :160 (`local.evidence_dir`), :219 (`offline.manifest`), :93 (route `fixture`); fed by src/smi_review/configuration/entrypoints.py:36 (`str(value.resolve())`).

Expected: S02-A05, "Existing CLI flags keep working". Legacy `smi-ingest` passed `args.evidence_dir` (default relative `.evidence`) and `--offline-manifest` to their owners with no length limit (src/smi_ingestion/cli.py at 7a112c9, lines 216, 219, 300).

Actual: the entry point resolves every path flag to an absolute path and runs it through `text()`, which rejects more than 200 characters. In `smi-ingest`, `--evidence-dir` always has a default, so the default `.evidence` is resolved to `<cwd>/.evidence` on every invocation, with no flag given. From a working directory whose path is longer than about 190 characters, every smi-ingest command fails before it reaches the database.

Reproduction (p7_longpath.py, cwd length 265, `smi-ingest`):
```
['readiness']                       -> effective_config raised ConfigurationError invalid_text:local.evidence_dir
['--evidence-dir','ev','readiness'] -> effective_config raised ConfigurationError invalid_text:local.evidence_dir
['submit-campaign-task', ..., '--offline-manifest', 'm.json'] -> effective_config raised ConfigurationError invalid_text:local.evidence_dir
```
p8_longpath_review.py (smi-review, cwd length 265; the same flags from a short directory reach compose, rc 0):
```
[]                                 -> rc 0 reached compose: True      (smi-review has no evidence flag)
['--offline-manifest', 'm.json']   -> "Could not start local review. invalid_text:offline.manifest"   rc 1
['--recent-x-fixture', 'x.json']   -> "Could not start local review. invalid_text:routes.x_recent.fixture"   rc 1
short cwd --offline-manifest m.json -> rc 0 reached compose: True
```
Instances: `local.evidence_dir` (all smi-ingest commands), `offline.manifest` (smi-review, smi-ingest), `routes.x_recent.fixture` (`--recent-x-fixture`). The same limit rejects an absolute `evidence_dir`, `manifest` or `fixture` of more than 200 characters in a file. The spec lists no 200-character limit for paths.

---

## S02-R3-L2-3 | class: hostile-input (empty text), existing caller changed | MINOR | input: REAL

File:line: src/smi_review/configuration/settings.py:163 (`schema = text(database.get('schema'), ..., optional=True)`; `optional` only accepts `None`), fed by src/smi_review/configuration/entrypoints.py:33-36 (assigns any non-`None` value) and the unchanged parser defaults `os.environ.get("SMI_DATABASE_SCHEMA")` (src/smi_review/server.py:112, src/smi_ingestion/cli.py:28).

Expected: docs/user-guide.md:41 "Unset: PostgreSQL's normal search path". Legacy `Database(dsn, "")` treated an empty schema as unset (`if self.schema:` in src/smi_ingestion/db.py). README.md:26 tells the operator to load a `.env` with `uv run --env-file`, and an empty `SMI_DATABASE_SCHEMA=` line is a normal way to leave it unset.

Actual: an empty `SMI_DATABASE_SCHEMA` (or `--schema ""`) makes every smi-review and smi-ingest start fail.

Reproduction (p9_empty_schema.py, run with `SMI_DATABASE_SCHEMA=` in the environment):
```
Could not start local review. invalid_text:database.schema
smi-review, SMI_DATABASE_SCHEMA='': rc 1
smi-ingest effective_config raised ConfigurationError invalid_text:database.schema      (no flag)
smi-ingest effective_config raised ConfigurationError invalid_text:database.schema      (--schema "")
```
Instances: `--schema` in smi-review and smi-ingest. Same class for other parser defaults that the legacy code accepted as-is and `text()` now rejects: `--actor ""`, `--actor` of more than 200 characters, or a control character (`text()` line 41). Not probed with a database.

---

## S02-R3-L2-4 | class: hostile-input (configuration accepted, owner rejects at run time) | MINOR | input: REAL (a config file can contain it)

File:line: src/smi_review/configuration/settings.py:194 and :200 (criteria checked only with `Criterion.validate()` and for non-empty), src/smi_review/configuration/simulation.py:22 and :46.

Expected: docs/development.md says `routes.model.criteria` is "1-20 fully specified valid criteria for enabled fixture simulation" and S02-A02 requires the shipped server to run criteria interpretation end to end with the configured simulation. The owner `_interpret` (src/smi_campaigns/interpretation/__init__.py:46) rejects any string field longer than 500 characters; the fixture transport raises when the response is larger than the contract's `max_response_bytes`.

Actual: `PilotConfig` accepts a criterion whose `id`, `label` or `value` is longer than 500 characters, and a `max_response_bytes` smaller than the fixture response. Start-up and readiness succeed, and criteria interpretation then fails at run time.

Reproduction (p6_criteria_runtime.py: config -> `FixtureResponsesTransport.create` -> owner `_interpret`):
```
ok 10 chars                  -> config accepted; interpretation: {'status': 'succeeded', 'reason': None}
501 chars                    -> config accepted; interpretation: {'status': 'invalid', 'reason': 'model_output_invalid_or_unsupported'}
value 500 CJK chars          -> config accepted; interpretation: {'status': 'succeeded', 'reason': None}
small max_response_bytes=300 -> config accepted; transport raised ResponseBoundExceeded
```
Instances: criterion `id`, `label`, `value` (length over 500); `routes.model.contract.max_response_bytes` below the fixture response size. Note: a criterion value with a NUL character (`"a\u0000b"`) is also accepted and passes `_interpret` (output "succeeded"); whether the database then rejects it is NOT RUN (needs database).

---

## S02-R3-L2-5 | class: hostile-input (deep nesting), parser crash | MINOR | input: SYNTHETIC (no file in the tree or documented path produces 500-level nesting)

File:line: src/smi_review/configuration/settings.py:144-146 (`except (OSError, UnicodeError, tomllib.TOMLDecodeError)`), settings.py:66-70 (`owner_validation`), src/smi_review/configuration/entrypoints.py:38-41 (`except (ValueError, TypeError)`).

Expected: the module docstring and docs/development.md promise a sanitized named `ConfigurationError` for an invalid file ("An invalid or unknown key ... fails start-up with a sanitized named reason", S02-A01), and REVIEW.md lists parser crashes on nesting.

Actual: a deeply nested TOML array or inline table raises `RecursionError`, which none of these handlers catch, so `PilotConfig.load` and `smi-review --config` end with a Python traceback and no named reason. The same happens for a deeply nested JSON in `--monitoring-volume-threshold` (pre-existing in legacy code at 7a112c9 server.py:`json.loads`, but the new code adds a handler for the same call that does not cover it).

Reproduction (p3_nesting.py, 30000 levels, via `PilotConfig.load`):
```
nested array in unknown key        CRASH RecursionError maximum recursion depth exceeded
nested array in known key (local.actor_id) CRASH RecursionError ...
nested inline tables               CRASH RecursionError ...
nested in model contract           CRASH RecursionError ...
nested in criteria                 CRASH RecursionError ...
nested offline.supplementation     CRASH RecursionError ...
nested monitoring.volume           CRASH RecursionError ...
```
p4_cli_crash.py (`smi-review --config`): depth 100 -> rc 1 with a named reason; depth 300 -> rc 1 (`unknown_key:configuration`); depth 500 -> `CRASH RecursionError`. `--monitoring-volume-threshold` with 100000 nested `[` -> `CRASH RecursionError`. The crash starts at about 500 levels, well inside the 64 KiB limit.

---

## Probes that found nothing (kept for the record)

- p5_types.py, p10_battery.py, p11_weights.py: wrong TOML types (bool, float, datetime, nan, inf, array, table) for validated fields -> all give a named `ConfigurationError`; version 1.0/true/2**70, BOM and invalid UTF-8 -> named error; 65536 bytes OK and 65537 bytes `configuration_too_large`; port 65536 and 10**40 -> `invalid_bound`; secret reference with full-width letters, trailing newline or 129 characters -> `invalid_secret_reference`; `limits` 2**63 rejected, 2**63-1 accepted; NFC and NFD actor IDs are accepted as two distinct values (no normalization, not a spec point).
- Unicode in criteria (CJK, full-width, NFD, accents) is accepted and round-trips through the fixture transport; no text matching exists in the changed code.
- Weight strings: the owner `decimal()` (not in the range) accepts `"１"`, `"١"`, `" 1 "` and `"1_0"` as weights; nothing in the range changes that, so not reported.

## NOT RUN (needs database)

- Readiness cost-scope and catalog reads with a hostile database value, the `/readiness` route against a live database, and storage of a NUL character in a criterion value (see S02-R3-L2-4).

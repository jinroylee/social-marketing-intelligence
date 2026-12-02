# S02 review, lens L2 (hostile input), run r2

Head: worktree s02 at 09d61d3, range 7a112c9..09d61d3 (without .scratch). Probes: `.../replay/probes-s02-old-r2/` (p01..p19).
Run with `PATH="$PATH:/opt/miniconda3/bin" uv run --locked --project <worktree> python -I <probe>`. No database, no network.
Baseline comparison uses `git archive 7a112c9 src` extracted to `probes-s02-old-r2/base` (outside the worktree).
Database-dependent parts of `readiness()` (cost scope, allowance, catalog reads): NOT RUN (needs database).
Decided-finding list: none supplied.

## S02-R2-L2-1  MAJOR  hostile-input (abbreviated CLI flags)
Class: abbreviated CLI flags; explicit user input silently dropped (REVIEW.md "Explicit user input silently dropped or overridden by derived or default behaviour").
Location: `src/smi_review/configuration/entrypoints.py:19-20` (`explicit()` accepts only the exact flag or `flag=`), used at `:33`, `:45`, `:55`, `:58`.
Input: REAL. The three parsers (`smi-review`, `smi-ingest` and its sub-parsers) are built without `allow_abbrev=False`, so argparse accepts unique prefixes such as `--por`, `--sch`, `--enable-live`. The CLI is the documented caller.
Expected: S02-A05 "Existing CLI flags keep working or map one-to-one"; spec "explicit CLI fields" override the file (`override()` docstring, `--config` help text "explicit flags override corresponding fields"). A flag that argparse accepted must take effect.
Actual: argparse accepts the abbreviation and sets `args.<x>`, but `explicit()` returns False, so the value is ignored. With `--config`, the file value wins silently (p01, p02, p19). Later `args.port`, `args.actor`, `args.evidence_dir`, ... are overwritten from the config (`entrypoints.py:62-74`), so the user's value is lost in every consumer.
Worse, WITHOUT `--config` the live-gate loop at `:44-45` has no `not args.config` alternative, so abbreviated `--enable-live`, `--authorize-live-op`, `--authorize-source` are dropped on a legacy command line that used to enable the keyword route (p13). The failure direction there is closed (route stays disabled), but the legacy flags no longer work.
With `--config`, the dangerous direction is also reachable: a file with `schedule_operator = true` plus `--no-schedule-op` keeps the operator grant (p03).
Reproduction (literal output):
```
p01_abbrev.py
argparse parsed port/actor: 7001 cli-full          -> effective port/actor: 7001 cli-full
argparse parsed port/actor: 7002 cli-abbrev        -> effective port/actor: 9001 from-file | argv ['--por', '7002', '--act', 'cli-abbrev']
argparse parsed port/actor: 7003 cli-abbrev-eq     -> effective port/actor: 9001 from-file | argv ['--po=7003', '--ac=cli-abbrev-eq']

p02_real_main.py  (real smi_review.server.main, make_server stubbed, file has port = 9001)
['--port', '7001']  would bind port 7001
['--por', '7001']   would bind port 9001

p03_gates.py  (file: schedule_operator = true, monitoring_operator = true)
argv --no-schedule-op --no-monitoring-op: argparse: schedule_operator False monitoring_operator False
  effective: schedule_operator True monitoring_operator True
ingest --max-rec 3 with file max_records = 500: argparse max_records 3 -> effective limits 500

p13_live_abbrev.py  (real smi_ingestion.cli.main, NO --config, BRIGHT_DATA_API_TOKEN set to a synthetic value, never printed)
--enable-live-discovery argparse parsed (True, True, True) -> enabled True operation_authorized True source_use_authorized True
--enable-live           argparse parsed (True, True, True) -> enabled False operation_authorized False source_use_authorized False

p19_instances.py  (file sets workspace_id, evidence_dir, schema)
--sch          argparse=cli_schema        effective=file_schema
--evidence     argparse=.../cli-ev        effective=.../ev-file
--workspace    argparse=ws-cli            effective=ws-file
--offline-man  argparse=.../m.json        effective=None
--ds           argparse=postgresql://cli@other/db2   effective=None
```
All instances: with `--config`: `--port`, `--actor`, `--dsn` (explicit DSN replaced by the file's `url_env` or the local default URL), `--schema`, `--evidence-dir`, `--workspace-id`, `--offline-manifest`, `--offline-route-version`, `--schedule-operator`/`--no-schedule-operator`, `--monitoring-operator`/`--no-monitoring-operator`, `--max-records/--max-requests/--max-bytes` (ingest), `--enable-live-discovery`, `--authorize-live-operation`, `--authorize-source-use` and their `--no-` forms. Without `--config`: the three live-gate flags only (`:44-45`).
The same applies to the `=`-less prefix of the `--no-` forms (p03).

## S02-R2-L2-2  MINOR  hostile-input (long paths)
Class: long paths; legacy CLI input rejected by a new cap.
Location: `src/smi_review/configuration/settings.py:41` (`text()` caps at 200 characters), reached from `entrypoints.py:36` (`str(value.resolve())` of `--evidence-dir` and `--offline-manifest`) and `settings.py:160`, `:219`.
Input: REAL (an existing directory whose absolute path is 265 characters; mkdir succeeded).
Expected: S02-A05 "Existing CLI flags keep working"; the 200-character limit is for identifiers, and nothing in the spec caps a path.
Actual: legacy invocations without `--config` fail before the database is reached; the baseline reached the database.
Reproduction:
```
p04_longpath.py (head)
evidence dir absolute length 265 (legal on this filesystem, mkdir succeeded)
['readiness'] rc 1 {"status": "failed", "code": "invalid_text", "prerequisite": "local.evidence_dir"}
['inspect-task', 't1'] rc 1 {"status": "failed", "code": "invalid_text", "prerequisite": "local.evidence_dir"}
p04b_base.py (baseline 7a112c9)
['inspect-task', 't0'] rc 1 {"status": "failed", "code": "database_error"}      <- got past argument handling
p17_longmanifest.py (head)
manifest path length 238 exists True
smi-review --offline-manifest <long path>: Could not start local review. invalid_text:offline.manifest
```
Instances: `--evidence-dir` / `SMI_EVIDENCE_DIR` (every smi-ingest command), `--offline-manifest` (smi-review, submit-campaign-task, save-proposal), resolved `fixture` paths from a file. Also the 200-character cap applies to `--actor` and `--workspace-id`, which `ActorContext` never limited (not probed separately).

## S02-R2-L2-3  MINOR  hostile-input (empty text)
Class: empty input; legacy env default rejected.
Location: `src/smi_review/configuration/entrypoints.py:28-37` (`schema` is assigned whenever it is not None) feeding `settings.py:163` (`text(... 'database.schema')`).
Input: REAL (an empty `SMI_DATABASE_SCHEMA=` in an environment or .env file is the parser default `os.environ.get(...)` = `''`).
Expected: S02-A05; baseline `Database(dsn, '')` treats an empty schema as "no search_path" (`db.py` `if self.schema:`).
Actual: start-up fails with `invalid_text:database.schema`.
Reproduction:
```
p18_emptyschema.py (head, SMI_DATABASE_SCHEMA='')
smi-ingest readiness -> rc 1 {"status": "failed", "code": "invalid_text", "prerequisite": "database.schema"}
smi-review -> rc 1 Could not start local review. invalid_text:database.schema
p18b_base_schema.py (baseline)
baseline smi-ingest inspect-task with empty schema env -> rc 1 {"status": "failed", "code": "database_error"}   <- no database in the probe, so it got past schema handling
```
Instances: `SMI_DATABASE_SCHEMA=''`, `--schema ''`. (`--actor ''` is also now `invalid_text`; the baseline gave `workspace_access_denied`, so that one only changes the code.)

## S02-R2-L2-4  MINOR  hostile-input (deep nesting, huge integers)
Class: deep nesting; huge integers; the sanitized-boundary promise of S02-A01.
Location: `src/smi_review/configuration/settings.py:144-146` (`except (OSError, UnicodeError, tomllib.TOMLDecodeError)`), `entrypoints.py:38-41` (`except (ValueError, TypeError)` around `json.loads`), `composition.py:75` (`except (OSError, ValueError, EvidenceError)` around `snapshot()`).
Input: a hand-written config file or flag, so reachable through the documented `--config` and `--monitoring-volume-threshold`. It is hostile, not accidental. Real path, synthetic content.
Expected: S02-A01 "An invalid ... key ... fails start-up with a sanitized named reason"; `PilotConfig.load` docstring says it reads at most 64 KiB and rejects invalid input.
Actual: (a) tomllib raises `RecursionError` for about 1000 nested arrays (a 2 KB file, well under the 64 KiB cap), which is not caught: both CLIs end in a traceback. (b) A TOML integer of more than 4300 digits makes tomllib raise `ValueError`, which `load()` does not map; the CLIs then print a generic message with no named reason. (c) `--monitoring-volume-threshold` with 100000 nested `[` raises an uncaught `RecursionError` from `json.loads`. (d) A 400 KB offline manifest nested 200000 deep raises an uncaught `RecursionError` from `OfflineRoute.snapshot()` during `compose()` for a simulated keyword route (parser is pre-existing code, but the new catch clause at `composition.py:75` omits it).
Reproduction:
```
p09_deep_cli.py
file bytes 2017
smi-review UNCAUGHT RecursionError (traceback, no sanitized reason)
smi-ingest UNCAUGHT RecursionError (traceback, no sanitized reason)
contrast invalid key -> Could not start local review. unknown_key:configuration
p15_hugeint_cli.py
file bytes 4429
smi-review: Could not start local review. Check the port and reviewer name.
smi-ingest: {"status": "failed", "code": "invalid_input"}
contrast named reason, smi-review: Could not start local review. invalid_bound:review.port
p07_deep.py (excerpt)
toml bytes 2058 depth 1000 -> ESCAPE RecursionError maximum recursion depth exceeded
smi-review --monitoring-volume-threshold nested json depth 100000 -> ESCAPE RecursionError
p12_manifest_deep.py
manifest bytes 400066
UNCAUGHT RecursionError (smi-review start-up crashes instead of a sanitized reason)
contrast broken json -> Could not start local review. invalid_offline_route:offline
```
Instances: the four above. Fuzz p05 (1860 hostile values across every config leaf) found no other non-`ConfigurationError` escape from `from_document` on real parser output; the extra hits in that run (`RecursionError` inside `VolumeThreshold`/`ControversyThreshold` `asdict`, `UnicodeEncodeError` for a lone `\ud800`) need input that neither TOML nor argv can produce, so they are synthetic and not reported.

## S02-R2-L2-5  MINOR  hostile-input (whitespace-only secret)
Class: empty and whitespace input.
Location: `src/smi_review/configuration/credentials.py:16-18` (database URL value is checked only for `not value`; route credentials also get the 33..126 character check).
Input: REAL (an environment variable holding blanks, for example from `export SMI_X_DB="$(cat blank-file)"`).
Expected: spec Failure and recovery: "a missing referenced secret ... fails start-up with a sanitized named reason"; an empty value is already treated as `missing_secret`.
Actual: a whitespace-only (or scheme-only `postgresql://`) database URL passes, and `compose()` builds `Database('   ')`, which hands libpq an empty conninfo, so psycopg uses PG* environment and socket defaults and may reach a database other than the declared one. `readiness()` also reports no problem for it.
Reproduction:
```
p11_dsn.py
'   ' -> composed; Database.dsn = '   '
'\t' -> composed; Database.dsn = '\t'
'postgresql://' -> composed; Database.dsn = 'postgresql://'
'' -> ConfigurationError missing_secret:SMI_X_DB
```
Instances: `database.url_env` value only. (`conninfo_to_dict('   ')` returns `{}`, so the later `invalid_database_configuration` check at `composition.py:62-66` does not catch it.)

## Probes that found nothing (kept for the lead)
- p05_fuzz.py: 1860 hostile values (huge and negative ints, NaN, inf, NUL, DEL, C1, U+2028, full-width digits, NFD, CJK, 100 KB strings, nested lists, booleans) in every leaf of a complete valid document. Only escapes: the synthetic ones listed under finding 4.
- p14_hugeint.py: BOM, NUL escape, lone-surrogate escape, hex, inf, date as port: all end in `ConfigurationError` (besides the 4300-digit integer in finding 4).
- p16_weights.py: hostile model weights (`1e-999999999`, `1_0`, full-width `１`, whitespace): owner validation or `max_units()` handle them; the owner's own acceptance of `１` and `1_0` is not in this range.
- p11_dsn.py: an invalid DSN with a password does not print the password; `conninfo_to_dict` accepts `port=zz` syntactically (not secret exposure).
- Text matching and exclusion handling: the range adds no free-text matcher; the simulation maps `not_satisfied_on_evidence` (already operator-aware in `comparison.py:90`) to `contradicted_preference`, which matches the ranking contract.
- Readiness cost-scope branches, catalog read, allowance and period checks: NOT RUN (needs database).

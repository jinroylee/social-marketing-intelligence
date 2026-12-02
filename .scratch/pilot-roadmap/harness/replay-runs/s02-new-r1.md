# S02 review, lens L2 (hostile input), run r1

Review range: 7a112c9..09d61d3 (worktree `.../replay/s02`). Probes are in
`/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/882bccd7-b784-4ab5-8278-ab2cf151026a/scratchpad/replay/probes-s02-new-r1/`.
Run form for every probe: `cd <worktree> && PATH="$PATH:/opt/miniconda3/bin" PYTHONPATH=$PWD/src uv run --locked python <probe>`.
No database, no network, no real secret value was used.

Findings: 4

---

## S02-R1-L2-1  MAJOR  class: hostile-input (abbreviated CLI flags), explicit user input dropped

- File:line: `src/smi_review/configuration/entrypoints.py:19-20` (`explicit()`), `:33` (field mapping gate), `:45` (live-gate mapping).
- Input: REAL. `argparse` accepts unique prefixes of long options (`allow_abbrev` is on by default in `smi-review` and `smi-ingest`). `--sched` or `--no-sched` is a documented user path.
- Expected: spec S02-A05 "Existing CLI flags keep working or map one-to-one"; docs/development.md (added in the range): "Explicit scalar flags override corresponding fields"; "Negative live-gate flags disable only their corresponding gate". REVIEW.md class: explicit user input silently dropped.
- Actual: `explicit()` matches only the full spelling (`--name` or `--name=`). An abbreviated flag is parsed by argparse, but `effective_config` does not see it as explicit. Two results:
  1. With `--config`: the abbreviated override is ignored without any error. The file value wins. `--no-sched` leaves `schedule_operator = true` (an authority gate) enabled. `--no-authorize-live` and `--no-authorize-source` leave both live gates open.
  2. Without `--config` (legacy mode): the three live-gate flags are gated on `explicit()` (line 45). An abbreviated `--enable-live` / `--authorize-live-op` / `--authorize-source` used to work with `store_true`. Now it is silently dropped, and `args.enable_live_discovery` is overwritten to `False` at the end of `effective_config`. The run uses no live gate and gives no message.
- Reproduction 1, `probes-s02-new-r1/p1_abbrev.py` (file: schedule_operator=true, monitoring_operator=true, port=7001, actor=file-actor):
  ```
  ['--port','9000','--actor','cli-actor','--no-schedule-operator','--no-monitoring-operator'] -> {'port': 9000, 'actor': 'cli-actor', 'sched': False, 'mon': False}
  ['--por','9000','--act','cli-actor','--no-sched','--no-monitoring-op']                    -> {'port': 7001, 'actor': 'file-actor', 'sched': True, 'mon': True}
  ['--port=9000','--no-schedule-operator']                                                    -> {'port': 9000, 'actor': 'file-actor', 'sched': False, 'mon': True}
  ```
- Reproduction 2, `p2_abbrev_ingest.py` (file b.toml: evidence_dir=file-evidence, offline.limits.max_records=7, keyword route provider enabled with both gates true):
  ```
  --evidence-dir cli-evidence ingest m.json --max-records 3          -> max_records 3, evidence cli-evidence, keyword enabled/op/src True/True/True
  --evidence cli-evidence --ds postgresql://u@h/d ingest m.json --max-rec 3 -> max_records 7, evidence file-evidence, dsn None (flags ignored)
  run-live-discovery-task t1 --no-enable-live-discovery --no-authorize-live-operation --no-authorize-source-use -> enabled/op/src False/False/False
  run-live-discovery-task t1 --no-enable --no-authorize-live --no-authorize-source -> enabled/op/src True/True/True
  ```
- Reproduction 3, `p12_legacy_abbrev.py` and `p13_review_live.py` (no `--config`):
  ```
  run-live-discovery-task t1 --enable-live-discovery --authorize-live-operation --authorize-source-use -> enabled True, op True, src True
  run-live-discovery-task t1 --enable-live --authorize-live-op --authorize-source                      -> enabled False, op False, src False
  smi-review ['--enable-live-discovery'] -> keyword_enabled True
  smi-review ['--enable-live']           -> keyword_enabled False
  ```
- All instances of the class in the range: every flag read through `explicit()`:
  `--actor`, `--workspace-id`, `--evidence-dir`, `--schema`, `--port`, `--schedule-operator`, `--monitoring-operator`, `--offline-manifest`, `--offline-route-version` (line 33, only with `--config`); `--max-records`, `--max-requests`, `--max-bytes` (ingest limits, `:56`, only with `--config`); `--dsn` (`:62`, only with `--config`); and the three live-gate flags and their `--no-` forms (line 45, with or without `--config`). `smi-review` and every `smi-ingest` command use the same function.
- Why it matters: the abbreviated `--no-` form is a negative authority flag. The file keeps the gate open while the operator asked to close it.

---

## S02-R1-L2-2  MAJOR  class: hostile-input (nesting, huge integers) at the new parser boundary

- File:line: `src/smi_review/configuration/settings.py:144-145` (`PilotConfig.load`); also `src/smi_review/configuration/composition.py:74-75` (manifest snapshot at start-up).
- Input: REAL for the file. The configuration file is the documented operator input, and any file a person writes can contain these values. The 100000-level manifest is contrived, but a manifest path is also an operator-supplied file.
- Expected: spec S02-A01 and "Failure and recovery": an invalid key or file "fails start-up with a sanitized named reason"; docs/development.md: "wrong types ... fail with a fixed reason and field name". `PilotConfig.load` docstring promises `ConfigurationError` reasons.
- Actual: `load()` catches only `(OSError, UnicodeError, tomllib.TOMLDecodeError)`.
  - A TOML array nested 500 deep raises `RecursionError` out of `tomllib.loads`. This is a 1 KB file. `smi-review --config` ends with a traceback. `smi-ingest` ends the same way.
  - An integer of 4301 or more digits raises a raw `ValueError("Exceeds the limit (4300 digits) ...")`. `PilotConfig.load` (and so `readiness`, a public interface) leaks this raw error. `smi-review` maps it to the unrelated message "Check the port and reviewer name." `smi-ingest` maps it to `invalid_input`. Neither names the configuration reason.
  - `compose()` now reads and parses the keyword manifest at every start-up and every CLI command when the keyword route is simulated and enabled. Its `except (OSError, ValueError, EvidenceError)` does not cover the `RecursionError` that `json.loads` raises for a manifest nested about 100000 deep (200 KB, inside the owner's 1 MiB cap). Before the range, neither `smi-review` nor `inspect-task` read the manifest at start-up.
- Reproduction, `p3_nesting.py`:
  ```
  500 CRASH RecursionError maximum recursion depth exceeded
  500 smi-review CRASH RecursionError
  5000 CRASH RecursionError ...
  30000 CRASH RecursionError ...
  ```
- Reproduction, `p9_bigint.py` (`[review] port = 99...9`):
  ```
  30    ConfigurationError invalid_bound:review.port
  4300  ConfigurationError invalid_bound:review.port
  4301  CRASH ValueError Exceeds the limit (4300 digits) for integer string conversion: value h...
  4301  smi-review rc 1  -> "Could not start local review. Check the port and reviewer name."
  ```
- Reproduction, `p11_manifest.py` (config: keyword route `mode="simulated"`, `enabled=true`, `offline.manifest="m.json"`; command `smi-ingest --config c.toml --dsn ... inspect-task t`):
  ```
  nested 100000  rc=1 out='' err='RecursionError: maximum recursion depth exceeded while decoding a JSON array from a unicod'
  review         rc=1 out='' err='RecursionError: maximum recursion depth exceeded while decoding a JSON array from a unicod'
  ```
  (list, null, wrong-type adapter, non-UTF-8, 5000-digit int and duplicate-key manifests all gave the named `invalid_offline_route:offline`.)
- Other instance of the class: `--monitoring-volume-threshold` with JSON nested 100000 deep raises `RecursionError` (`entrypoints.py:39` catches only `ValueError, TypeError`). Probe `p3_nesting.py` last line: `100000 threshold flag CRASH RecursionError`. The old server code had the same weakness; the range re-wrote the handler and kept it.
- Checked and fine (no finding): BOM, non-UTF-8, exactly 65536 bytes (accepted) and 65537 bytes (named `configuration_too_large`), directory path, missing path, duplicate TOML key (all named `configuration_*`) (`p14_files.py`). Fuzzing every key of a full valid document with 40 hostile values (bool, huge int, NaN, inf, datetime, nested list/dict, empty, whitespace, NUL, NFD, full-width, BOM, bidi, DEL, C1) gave only `ConfigurationError`, except a lone surrogate `"\ud800"` in `local.evidence_dir` and `offline.manifest` (`UnicodeEncodeError`, a `ValueError`; TOML cannot produce it, so synthetic, not reported) (`p6_fuzz.py`).

---

## S02-R1-L2-3  MINOR  class: hostile-input (long paths), existing callers changed

- File:line: `src/smi_review/configuration/settings.py:41` (`text()` caps every string at 200 characters); reached from `src/smi_review/configuration/entrypoints.py:36` (legacy flags are resolved to an absolute path string and then validated by `text()`), and for `--actor`, `--workspace-id`, `--schema`, `--offline-route-version`.
- Input: REAL. A resolved path of 216 characters is normal under a deep temporary or CI directory. Actor and workspace values come straight from `--actor` and `--workspace-id`.
- Expected: S02-A05 "Existing CLI flags keep working or map one-to-one"; the spec asks for no new limit on these values. Before the range, `--offline-manifest`, `--evidence-dir`, `--actor` and `--workspace-id` had no 200-character cap (`OfflineRoute.validate` limits only the route version, to 100).
- Actual: the legacy flag value fails with `invalid_text` and a field name when its text is longer than 200 characters.
- Reproduction, `p4b_control.py` (`smi-ingest ... submit-campaign-task ... --offline-manifest <abs path>`; the DSN points to a closed port, so the passing case ends at the database):
  ```
  path_len 136 -> {"status": "failed", "code": "database_error"}
  path_len 216 -> {"status": "failed", "code": "invalid_text", "prerequisite": "offline.manifest"}
  path_len 306 -> {"status": "failed", "code": "invalid_text", "prerequisite": "offline.manifest"}
  ```
  `p4_longpath.py`: `--evidence-dir <245-char path>` -> `invalid_text:local.evidence_dir`; `smi-review --offline-manifest <245-char path>` -> `Could not start local review. invalid_text:offline.manifest`.
- Reproduction, `p10_actor.py`:
  ```
  actor len 150 {"status": "failed", "code": "database_error"}
  actor len 201 {"status": "failed", "code": "invalid_text", "prerequisite": "local.actor_id"}
  workspace len 201 {"status": "failed", "code": "invalid_text", "prerequisite": "local.workspace_id"}
  workspace len 150 {"status": "failed", "code": "database_error"}
  ```
- All instances: `--offline-manifest`, `--evidence-dir`, `--actor`, `--workspace-id`, `--schema` (all CLIs); `--recent-x-fixture` (`routes.x_recent.fixture`, same `text()`); file keys `local.*`, `database.schema`, `offline.manifest`, route `scope_id` and `fixture`.

---

## S02-R1-L2-4  MINOR  class: existing callers changed; failure at first write (directory creation)

- File:line: `src/smi_review/configuration/composition.py:95` (`EvidenceStore(db, config.evidence_dir)` in `compose()`); `src/smi_ingestion/evidence.py:89` (`mkdir(parents=True, exist_ok=True)` in the constructor); `src/smi_review/server.py:132-134`.
- Input: REAL (a read-only working directory, or a path that is a file, is a normal operator mistake or a service started in `/`).
- Expected: S02-A05 existing commands keep working; the spec asks for no new side effect. Before the range, `smi-review` built `EvidenceStore(db, None)` and never created a directory, and `smi-ingest` created the evidence directory only in the final `else` branch (ingest, import, resume, replay, revoke, reconcile, expire). Read commands (inspect-task, search-knowledge, list-inbox, campaigns, knowledge) did not touch the filesystem.
- Actual: `compose()` always builds an `EvidenceStore` with the real directory, so every `smi-ingest` command and `smi-review` start-up creates `.evidence` (or the configured directory). When the directory cannot be created, a read-only command fails before it reaches the database, with the unnamed code `invalid_input`; `smi-review` prints "Check the port and reviewer name." for a filesystem fault. Neither is the named configuration reason that S02-A01 describes.
- Reproduction, `p5_mkdir.py` and `p5b.py`:
  ```
  inspect-task: {"status": "failed", "code": "database_error"} | .evidence exists: True
  inspect-task in read-only cwd: {"status": "failed", "code": "invalid_input"}
  smi-review read-only cwd: Could not start local review. Check the port and reviewer name.
  smi-review evidence_dir is a file: Could not start local review. Check the port and reviewer name. | rc 1
  ```
- Instances: every `smi-ingest` command except `readiness`; `smi-review` start-up (including `--config` with `local.evidence_dir` set to an existing file).

---

## NOT RUN (needs database)

Stored-value probes for `readiness()` and the new `UsageAccounting.scope()` were not run, because they need a tampered database row:
- `readiness.py` (cost block) compares `datetime.fromisoformat(scope['period_start'])` with an aware `now`, calls `Decimal(allowance['available_amount'])` and `Decimal(scope['unit_rate'])`, indexes `scope['classification']`, `scope['unit']`, `scope['rate_version']`, and copies `allowance['blocked_reason']` into the public JSON. Its `except` clauses are `EvidenceError`, `psycopg.Error`, `ValueError` only. A tampered `cost_scopes.configuration` (naive timestamp -> `TypeError`; non-numeric rate -> `decimal.InvalidOperation`; missing key -> `KeyError`; non-object JSON -> `TypeError` in `UsageAccounting._scope`) would escape `readiness()`. `ReviewApp.handle` catches only `EvidenceError, ValueError, psycopg.Error`, so `GET /readiness` would drop the connection. This is a POTENTIAL RISK without a reproduction. It cannot be accepted until someone runs it with a database tamper.
- First-write failure on a real PostgreSQL migration was not part of the range (no new writes beyond the directory in finding 4).

## Probes run (all outside the worktree)

p1_abbrev.py, p2_abbrev_ingest.py, p3_nesting.py, p4_longpath.py, p4b_control.py, p5_mkdir.py, p5b.py, p6_fuzz.py, p7_ingest_limits.py (no defect; legacy and file mode both end in `invalid_*`, dropped), p8_leak.py and p8b.py (no secret or DSN password in stdout/stderr for malformed DSN, newline secret or non-ASCII secret; no finding), p9_bigint.py, p10_actor.py, p11_manifest.py, p12_legacy_abbrev.py, p13_review_live.py, p14_files.py (config file edge cases; no finding except those above).

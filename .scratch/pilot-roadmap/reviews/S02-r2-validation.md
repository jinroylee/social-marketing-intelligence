# S02 validation — round 2

## Verdict

**ACCEPTED FINDINGS: S02-R2-F1, S02-R2-F2, S02-R2-F3, S02-R2-F4**

Counts: **4 ACCEPT / 0 PARTIALLY ACCEPT / 0 REJECT**. All four remain minor. Each was independently reproduced; none requires broader provider support, new infrastructure, business setup, or an S03 feature. No additional Validator finding is raised.

Reviewed the specification, neutral round-2 handoff, Reviewer report, cumulative product diff `7a112c9..ec98105`, and relevant callers/tests/docs at HEAD `e3a9954` on `integration/pilot-roadmap`. HEAD has no product changes beyond `ec98105`. Forbidden orchestration/implementor/answers/issues/dispatch artifacts and secret files were not opened. Only this report was edited; probes used temporary directories outside the repository, synthetic inputs, and no live provider calls.

## Per-finding judgments

### S02-R2-F1 — ACCEPT

**Requirement:** S02-A01 and the bounded, named parser-failure contract.

**Evidence:** `settings.py:136` catches TOML decoding and recursion errors, but not the plain `ValueError` raised by Python's integer conversion guard. Independently loaded a 5,029-byte TOML file with `version = 1`, `[review]`, and a 5,000-digit integer `port`. With the runtime's 4,300-digit guard, the loader raised `ValueError`, not `ConfigurationError`. The shipped review entry point returned exit 1 and the generic port/reviewer message; ingestion readiness returned exit 1 and `{"status":"failed","code":"invalid_input"}`. Neither named the configuration prerequisite.

**Reasoning:** This is a small parser-boundary omission within the existing 64 KiB contract. It does not establish secret leakage or provider dispatch, but it does violate the named diagnostic requirement and merits a small fix even for the local MVP.

**Correction qualification:** The Reviewer's narrow catch around `tomllib.loads` is appropriate. Do not simply add `ValueError` to the current enclosing handler: `ConfigurationError` inherits from `ValueError`, and the same `try` currently raises `configuration_too_large`. That diagnostic must survive.

### S02-R2-F2 — ACCEPT

**Requirement:** S02-A05 and preserved configuration-free CLI behavior.

**Evidence:** `entrypoints.py:68` resolves CLI paths before revalidating them with `settings.text`, whose universal length cap is 200 (`settings.py:38`). Independent calls rejected a valid long `--evidence-dir` as `invalid_text:local.evidence_dir`, and a long `--offline-manifest` in both entry points as `invalid_text:offline.manifest`. From a real 309-character temporary working directory, configuration-free `smi-ingest --dsn <unreachable-local-DSN> migrate` failed with `invalid_text:local.evidence_dir` without any evidence flag. Executing the base commit's CLI source with the same arguments/cwd reached the database boundary and returned `database_error` instead. The fixture path uses the same capped validator (`settings.py:93`).

**Reasoning:** This is an introduced label-length restriction on ordinary filesystem paths, including an automatically expanded default. It is not a filesystem/platform limit or an owner requirement. Separating path validation from short identifier validation is a small compatibility correction; retain the existing identifier bounds.

### S02-R2-F3 — ACCEPT

**Requirement:** Preserved owner defaults/caps and explicit configuration overrides; S02-A05's one-to-one mapping.

**Evidence:** `settings.py:212` creates general `RunLimits` (100 records), and line 221 substitutes that object for the task route whenever any bound is supplied. `OfflineRoute`'s own default is 10 records (`smi_tasks/contracts.py:25`). Independent configurations with the same tracked manifest gave:

| Supplied `offline.limits` | Task requests | Task pages | Task records | General-ingestion records |
| --- | --- | --- | --- | --- |
| Omitted | 10 | 10 | 10 | 100 |
| `{}` | 10 | 10 | 10 | 100 |
| `{max_requests = 3}` | 3 | 10 | 100 | 100 |
| `{max_pages = 2}` | 10 | 2 | 100 | 100 |
| `{max_records = 7}` | 10 | 10 | 7 | 7 |

`AcquisitionTasks` snapshots `self.route.limits` into new durable admissions (`store.py:69` and the other admission paths), so this is an effective future task limit, not merely an unused configuration field.

**Reasoning:** The owner's hard maximum remains enforced; the defect is the silent widening of an omitted field while another field is tightened. Preserve each consumer's original default and replace only supplied keys. The Reviewer's primary code correction is accepted. Its alternative of documenting the surprise alone is insufficient: it would preserve the unwanted implicit scope change rather than the existing defaults.

### S02-R2-F4 — ACCEPT

**Requirement:** Preserved configuration-free operation and usability of unrelated operations when an unused prerequisite is unavailable.

**Evidence:** `compose` always calls `EvidenceStore(db, config.evidence_dir)` (`composition.py:95`), whose constructor immediately creates the directory (`evidence.py:85`). In an empty temporary cwd, a real configuration-free `inspect-task` invocation against an unreachable local database created `.evidence` before returning `database_error`; the base commit's CLI returned the same database error without creating it. With `.evidence` occupied by a regular file, the current review entry point failed with the generic startup message before reaching `make_server`. The base commit's server source reached that boundary (a public boundary probe stopped it with `KeyboardInterrupt`); both used the same current public owners and no database/provider operation. Direct `compose` also created its configured root with every route disabled.

**Reasoning:** Directory creation alone would be too weak a reason for a redesign, and “no migration/admission/execution” does not by itself prohibit all filesystem effects. The accepted defect is the demonstrated new dependency of read-only server/inspection paths on writable payload storage. Deferring that construction within the configuration/CLI seam restores legacy behavior with a bounded change. Do not redesign evidence persistence or require all constructors to be globally pure.

## Implementor instructions

1. **F1 — parser boundary:** In `src/smi_review/configuration/settings.py`, normalize integer-conversion `ValueError` from decoding/parsing to `ConfigurationError('configuration_unreadable')` without swallowing a preexisting `ConfigurationError`. Keep `configuration_too_large`, the 64 KiB read bound, recursion handling and sanitized output. Beside the existing recursion test in `tests/test_pilot_configuration.py`, exercise a sub-64-KiB oversized integer through the loader and both shipped entry points. Prove the fixed reason/prerequisite and no traceback/path/input echo; retain the existing oversized-file assertion. Do not disable the Python guard or catch errors across owner validation.

2. **F2 — paths:** In `settings.py`, use path-specific validation for `local.evidence_dir`, `offline.manifest` and route `fixture` instead of the 200-character label cap. Preserve nonblank/type/control-character checks, relative-base resolution, canonical effective paths/digest, and short identifier/reference bounds. Do not impose another arbitrary label-sized limit on CLI-resolved paths. Add a deep-cwd default regression and representative long explicit evidence/manifest/fixture paths through the shipped parsers (including file overrides). Prove they reach composition with the intended resolved paths, while actual invalid settings remain rejected. Update `docs/development.md` if needed to state the distinction.

3. **F3 — consumer defaults:** In `settings.py:211`–221, validate the supplied bounds once, but construct general ingestion limits from `RunLimits()` defaults and task route limits from the existing `OfflineRoute` defaults, replacing only supplied keys in each. Keep existing owner validation and hard caps, and allow an explicit valid `max_records` to take effect. Add assertions for omitted/empty/partial limits and explicit record override; a table with only `max_requests = 3` must yield task `max_records == 10` and ingestion `max_records == 100`. Existing admitted scopes must remain unchanged. Clarify partial-field behavior in the existing `docs/development.md` table; no generated roadmap edit and no default change in the domain owners.

4. **F4 — storage construction:** In `src/smi_review/configuration/composition.py` and the ingestion CLI, avoid materializing a rooted `EvidenceStore`/runner just to construct the app, obtain its database, inspect tasks, migrate, or read readiness. Delayed construction at the actual ingestion/worker seam, or the existing null-root read construction where applicable, is sufficient. If evidence becomes lazy, also remove the eager accesses in CLI line 187 and `PilotComposition.readiness`/`task_worker` that currently obtain the database via `self.evidence.db`; otherwise startup or the first readiness request will recreate the bug. Keep actual ingestion and workers on the configured evidence root, and preserve exact profile credential routing and offline gates. Add a regression with an unavailable/occupied evidence root showing that the configuration-free server reaches its serving boundary and a non-evidence CLI path reaches its own operation, plus coverage that an actual ingestion/worker still uses configured storage. Missing roots should not be created by those read-only paths. Keep this within the composition seam; no generalized lazy-service framework or broad evidence-owner rewrite. Align composition docs/instructions with any changed public interface.

Run focused configuration tests, then the required shared check, sequentially. No live calls or real provider secrets are needed for any fix. Do not directly edit generated files under `implementation-roadmap/`.

## Commands run

| Command / probe | Independent result |
| --- | --- |
| `orca skills get orchestration` and dispatched `orca orchestration check --terminal … --json` checkpoints | Worker protocol loaded; no follow-ups at the recorded checkpoints. |
| `git branch --show-current`, `git rev-parse --short HEAD` | `integration/pilot-roadmap`, `e3a9954`. |
| `git diff --stat 7a112c9..ec98105 -- . ':!.scratch'`, followed by path-grouped full diff reads | 29 files, 1,621 insertions, 91 deletions; inspected the cumulative implementation. |
| `git diff --name-only ec98105 HEAD -- . ':!.scratch'` | Empty; the validated working product matches the requested endpoint. |
| `git diff --check 7a112c9..ec98105 -- . ':!.scratch'` | Exit 0. |
| Explicit tracked-path `cat`/`sed`/`nl`/`git grep` reads of the spec, permitted handoff/review, changed modules, callers, owner instructions and tests | Confirmed the locations and contracts cited above; no secret or forbidden artifact reads. |
| `uv run --locked python - <<'PY' … PY` — temporary-directory parser/entry-point/default probes | Reproduced F1–F4 with the results above. The script loaded base CLI/server source with `git show 7a112c9:<tracked-path>` into temporary in-memory modules for the F2/F4 comparisons; it made no checkout or repository edits. Database-bound comparisons used only unreachable loopback port 1 with a 1-second timeout. The server comparison intercepted only the public `make_server` boundary. |
| `uv run --locked python tools/check.py` | Exit 0: Ruff clean; documentation links, physical ERD coverage and instruction symlinks passed; real PostgreSQL preflight passed; **960 passed in 661.41 seconds**. |

The shared check was the only test-suite process started by this Validator. All probes and source reads ran independently of that suite and created no shared test schemas or advisory-lock activity. The suite includes the shipped three-journey PostgreSQL test, activation/no-call checks, readiness redaction/accounting checks, credential seams, saved-scope preservation and round-1 parser/abbreviation regressions. These passing tests do not exercise the four reproduced edge cases.

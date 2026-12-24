# S20 round 2 — L2

Pinned source: `78a2896298f8fbad4c5041079fffa9a65a5b27eb`. Source unchanged (`git status --short` empty). No live provider calls or source writes.

## S20-R2-L2-1 — Legal topic names collide with inherited client state

- Class: `hostile-input` (C3); severity: **MAJOR**.
- Reachability: **REAL documented user path**. Both `constructor` and `__proto__` satisfy the contract's `[a-z0-9_-]{1,80}` topic-key grammar. Real MC1 commands store them and real MR2 reads return their valid records; no SQL corruption or invented response is needed.
- Location: `src/smi_review/static/client/monitoring-form.mjs:88`, `:104`, `:122`, `:153`, `:187`; screen failure at `src/smi_review/static/client/monitoring.mjs:736`.
- Expected: contract Definitions **Topic key**, AC1, AC11 and AC14 require the topic view and one form state for each admitted key. A successful MC1 can be reopened and operated in M1.
- Actual: `topics` starts as `{}`. Looking up either admitted inherited property returns `Object.prototype`/the constructor instead of an absent form. Applying the first real MR2 read throws while reading `command.kind`; mounting the real screen also throws at `state?.allowed.includes(...)`. The saved topic cannot be operated in M1.
- All instances: `constructor` and `__proto__` are **all** Object.prototype property names admitted by this lowercase grammar. The probe enumerates this set. The same backing dictionary also receives the new-topic receipt's target state, so creating and then reopening these keys shares the defect.
- Reproduction (from the pinned source directory):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/dispatches/S20-r2-review/l2_real.py
node /Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/dispatches/S20-r2-review/l2_real_client.mjs
```

Literal relevant output (complete logs: `l2_real.log`, `l2_real_client.log`; the Node probe exits 1):

```text
MC1 __proto__ 200 configured
MR2 __proto__ 200 __proto__ 1
MC1 constructor 200 configured
MR2 constructor 200 constructor 1
MC1 cushion-control 200 configured
MR2 cushion-control 200 cushion-control 1
ADDRESS {"view":"topic","topic":"__proto__"}
CLIENT __proto__ TypeError: Cannot read properties of undefined (reading 'kind')
ADDRESS {"view":"topic","topic":"constructor"}
CLIENT constructor TypeError: Cannot read properties of undefined (reading 'kind')
ADDRESS {"view":"topic","topic":"cushion-control"}
CLIENT cushion-control loaded 1
ALL_INHERITED_ADMITTED ["constructor","__proto__"]
MOUNT __proto__ TypeError: Cannot read properties of undefined (reading 'includes')
MOUNT constructor TypeError: Cannot read properties of undefined (reading 'includes')
```

The client consumes `l2_real_bodies.json`, written directly from the real MR2 envelopes of that managed PostgreSQL run. The mounted screen uses the repository DOM harness, not a human browser.

## S20-R2-L2-2 — Activation replay decodes unused damaged configuration before duplicate lookup

- Class: `hostile-input` (C3.7); severity: **MINOR**, known-issue eligible.
- Reachability: **SYNTHETIC stored corruption**. SQL replaces an owner-written activation's configuration with a 5,000-digit JSON integer. No documented producer writes that configuration, so this finding is capped at MINOR.
- Location: `src/smi_monitoring/polling/store.py:86`, `:94`.
- Expected: contract AC4's MC2 order checks the saved request before current settings/state and returns `duplicate` for the equal replay; AC4/E75 preserves replay identity despite later state changes. C3.7 requires covering every loader on the real path. Reading an unused damaged configuration must not defeat the saved-request result.
- Actual: the saved-request queries use `connection.execute('SELECT * ...')`, so the ordinary JSON driver tries converting the configuration before the code inspects only the saved digest and ID. The equal MC2 replay instead returns 503 `unavailable`, retry `unknown-external-response`, reason null.
- All instances: both saved-request queries in `activate` use the same ordinary `SELECT *` decoder, before and after the recent workspace lock (`:86` and `:94`). The normal MR2 read of this corrupt row is tolerant and still returns 200; the failure is the command replay path.
- Reproduction:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/dispatches/S20-r2-review/l2_probe.py
```

Literal relevant output (`l2_probe_matrix.log`):

```text
MATRIX_FAILURES []
ACTIVATION_REPLAY 503 {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}
1 passed, 2 warnings in 16.88s
```

This is new evidence beyond the decided C4 correction: it reaches a POST replay's ordinary driver loader, rather than the already corrected assessment/window read sentinel paths.

## Probe coverage and limits

- `l2_probe.py`: **945** real route reads, not 1,071 (the initial progress estimate was corrected). Fifteen stored JSON columns × seven tamper values × nine routes. Columns: source-policy document; revision document; window coverage/acquisition; observation body/acquisition/missing_fields; activation configuration; volume method/limitations; semantic method/configuration/limitations/judgments/usage. Values: list, null, empty object, positive and negative 5,000-digit integers, `1e400`, depth 10,000. Every read returned 200. Corruptions were restored between cases; schemas were isolated and cleaned by the fixture.
- Initial matrix setup run `review-20261224150048-57928` failed in the probe itself because policy rows use `context_id`, not `id`. Exact log retained as `l2_probe_setup_failure.log`: `psycopg.errors.UndefinedColumn: column "id" does not exist` and `1 failed, 2 warnings in 1.64s`. The corrected run `review-20261224150112-58387` completed; exact log is `l2_probe_matrix.log`.
- `l2_real.py`, managed run `review-20261224150655-64503`: seventeen exact query roundtrips cover CJK/Latin adjacency, NFC/NFD accents, full width, case-fold-sensitive text, Korean particles, punctuation/emoji, exclusion/negation text, and fragment/whole-token spellings. Empty and whitespace queries return `400 invalid_monitoring_topic_query`. S20 preserves the existing offline matching rule (E02); its substring matching is unchanged in this range.
- Real directory, missing-parent and overlong fixture paths each return `503 recent_x_fixture_unavailable` before a window is saved, and full monitoring-table digests stay unchanged. Literal outputs are in `l2_real.log`. Changed S20 persistence uses PostgreSQL; no new filesystem save path was found to subject to a first-file-save failure. The fixture checks exercise real filesystem errors at the applicable I/O boundary.
- Node probes: `l2_keys.mjs` (recorded-body preliminary control) and `l2_real_client.mjs` (real PostgreSQL response bodies and real reducer/screen modules).
- Database commands ran serially through the named managed wrapper with explicit lead turns; the DB turn is released. No full-suite rerun, no sibling hunts/votes/verifier artifacts read, no secret files or environment values inspected.

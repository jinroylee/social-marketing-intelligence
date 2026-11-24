# L2 findings

Activation: cwd `/Users/makinarocks/smi-h2/sources/review/8e837e0bdfad442c887d1a03c4644869/tree`; HEAD `a9aa0c0b9a2758da377cc84a8099bc29b60d3234`; branch name empty (detached).

Both reproductions ran together with real PostgreSQL, public owners and simulated external HTTP. The source was not changed. Probe: `OUT/test_L2_hostile.py`; literal complete output: `OUT/L2-db-probes.log`. Here `OUT` is `/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review`.

Actual command:

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/L2-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/8e837e0bdfad442c887d1a03c4644869/dispatches/S09-r1-review/test_L2_hostile.py
```

Managed run: `review-20261124214602-6931`; final result `2 failed, 4 warnings in 4.92s`.

## S09-R1-L2-1

- Class: `composition-order` (C2.1 explicit override, C2.4 bound).
- Severity: **BLOCKER** (AC6 fails).
- Location: `src/smi_runtime/runtime.py:300`.
- Input: **real**, through the public, specified `LocalRuntime.tick(actor, TickBounds)` interface. Start a runtime whose configured pool has two slots; pass `TickBounds(max_tasks=2, max_polls=1, max_concurrency=1, max_seconds=1)` for this tick, with two queued real acquisition tasks. The trusted worker observation hook holds each started call until released.
- Expected: S09 §Owners specifies `tick(actor, TickBounds)`; AC5 says the supplied bounds govern the tick, and AC6 requires at most `max_concurrency` executing at once. At most one call may start while the first remains held.
- Actual: `_refill` uses `self.settings.tick.max_concurrency` instead of the supplied `bounds.max_concurrency`. Two calls enter the worker simultaneously even though the tick's explicit concurrency bound is one.
- Reproduction: common command above, test `test_lower_tick_concurrency_is_observed`.

Literal output:

```text
L2 concurrency: 2 simultaneous calls with per-tick max_concurrency=1
>       assert len(entered)<=1
E       AssertionError: assert 2 <= 1
```

- All instances: the single shared `_refill` implementation at line 300 ignores the explicit concurrency bound in every entry path: initial task admission (`runtime.py:293`), refills after later components (`runtime.py:202`), and the final blocking refill (`runtime.py:204`). Other supplied bounds are read from `bounds`, so this specifically drops `max_concurrency`.
- Decided-list overlap: none.

## S09-R1-L2-2

- Class: `hostile-input` (C3.6 large valid input), `composition-order` (C2.2 cap before eligibility).
- Severity: **BLOCKER** (AC8 fails).
- Locations: `src/smi_runtime/runtime.py:384`; `src/smi_monitoring/polling/store.py:113`.
- Input: **real** accumulated polling history. Five topics have 1,000 historical collected windows each, and a sixth has a newly collected baseline and detection window in the same activation. This is within the installed 50-topic and 1,000-window/occurrence-per-topic limits. The probe bulk-seeds the older history to avoid 5,000 HTTP simulations, then collects the two target windows through real `RecentPolling.run_due` with simulated HTTP. It uses the real volume owner for both subsequent ticks.
- Expected: AC8 requires each saved detection window with its same-activation cadence baseline and no request result to reach `detect`, in order and within tick bounds; subsequent ticks must advance through that backlog. `docs/monitoring.md`'s runtime volume section likewise states that every such saved pair is processed. There is no 5,000-window lifetime cutoff in the runtime contract.
- Actual: each volume turn requests the oldest 5,000 collected identities. `collected_windows` has neither pagination nor a filter for completed volume work. The sixth topic's baseline and detection window never enter the candidate set, even after earlier pairs receive assessments; later ticks keep the same prefix forever. A restart also begins at that prefix. The same omission affects a new window collected in the current tick, since `_collected` is only consulted while iterating the truncated prefix.
- Reproduction: common command above, test `test_latest_saved_windows_remain_visible_above_5000`.

Literal output:

```text
L2 volume backlog: 5002 saved; 5000 visible; 0 of 2 newest visible
L2 volume ticks: 29 29 detect attempts; states healthy healthy
L2 target assessments after two ticks: 0
>       assert {w['window_id'] for w in targets} <= {w['window_id'] for w in visible}
E       AssertionError: assert {'03e5b94e-d2...08074876784c'} <= {'0009e4d9-ec...4fbe2e7', ...}
```

- All instances: the runtime has one volume candidate-read path (`runtime.py:384`). The shared owner read at `polling/store.py:101–114` always applies the absolute oldest-first cap and rejects limits above 5,000. Thus all saved pairs beyond that fixed workspace-wide prefix are affected, across topics, later ticks, new collections and restarts.
- Decided-list overlap: none.

## Passing hostile controls

`OUT/L2-probes.py`, run through the same managed wrapper with `uv run --locked python <absolute OUT>/L2-probes.py`; managed run `review-20261124214626-7661`; complete output `OUT/L2-pure-probes.log`:

```text
unicode identity controls: 15 passed (exact opaque identities; no text matcher added)
config hostile controls: 10 passed (huge signed integers, nonfinite, wrong types, deep nesting, duplicate, empty, size cap)
CLI prefix controls: 24 passed
cursor hostile controls: 6 passed
```

These cover mixed CJK/Latin, NFC/NFD accents, full-width forms, case-folding differences, empty and whitespace identities, punctuation/emoji and exclusion/negation identities; 5,000-digit signed config integers, wrong numeric types and nonfinite values, 10,000-level nesting, duplicate keys, empty and oversized files; abbreviated flags/subcommands; million-character cursors and overflow UTC instants. Exact opaque identities are preserved. No human-text matcher was added (C1 is contract-declared N/A), and no new filesystem path contract was added (C3.4 is contract-declared N/A).

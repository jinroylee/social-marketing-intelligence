# S16-R4-L4-1 — A route-snapshot refusal is absent from the D1 reason catalog

- Class: `registry-drift` (C5.1, C5.6).
- Severity: **MINOR**. Real, rare operator input: a previously valid live manifest is edited to contain a parseable ISO expiry without an offset. This needs no database tampering or fabricated owner result.
- Primary location: `src/smi_review/static/client/catalogs.mjs:5492` (`DISCOVERY_OCCURRENCE_REASON_TEXT`).
- Producer: `src/smi_tasks/contracts.py:111` calls `smi_ingestion.adapters.local.parse_time`; `src/smi_ingestion/adapters/local.py:19` emits `timestamp_requires_timezone`. `AcquisitionTasks.scheduled_live_authority` forwards the code at `src/smi_tasks/store.py:238`; a due tick retains it as the refused occurrence reason at `src/smi_tasks/schedules/__init__.py:517`.

**Expected.** Contract E40 requires EN and KO catalog text for every occurrence refusal emitted by functions reached from `submit_scheduled`/the route snapshot. AC8 requires the catalog text of `live_authority.reason` for an out-of-date live authority. C5.1/C5.6 require agreement between the complete emitter set and the display map. An installed producer code must receive its own reason text; the fallback is for an unknown stored/future code.

**Actual.** The real route snapshot emits `timestamp_requires_timezone`, but the D1 map has no entry and neither locale has its D1 text. Both the live-authority explanation and the retained refusal explanation show only `Unknown value` / `알 수 없는 값`. The committed owner-set check misses this because `occurrence_refusals()` builds its call table only from `smi_tasks/store.py`, `smi_tasks/contracts.py` and `smi_tasks/schedules/__init__.py` (`tests/test_discovery_display.py:110`), so its traversal stops before the imported `parse_time` emitter.

**Reproduction.** Obtain the lead DB slot, then run from the pinned review source:

```sh
PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/l4-uv-cache /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/l4-registry-probe.py
node /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/l4-catalog-probe.mjs
```

The Python probe uses the existing real PostgreSQL fixture and public DC1/DC2/DC3/DR1 handlers; it saves and activates a valid live route, edits only its OUT-owned manifest to add `policy.expires_at = "2026-12-31T00:00:00"`, then reads/ticks/reads. It forbids external HTTP. Managed run `review-20261220103313-23078` exited 0. Literal product output:

```text
{"saved": "saved", "activation": "activated"}
{"DR1_http": 200, "live_authority": {"state": "out_of_date", "reason": "timestamp_requires_timezone"}}
{"DC3_status": "acknowledged", "occurrences": [{"status": "refused", "reason": "timestamp_requires_timezone", "task": null}]}
```

The Node probe renders these real results through the actual schema/function used by the screen. Literal output (also retained in `l4-catalog-probe.txt`):

```text
{"reason":"timestamp_requires_timezone","mapped":false}
{"locale":"en","live_authority_reason":"Unknown value","occurrence_reason":"Unknown value"}
{"locale":"ko","live_authority_reason":"알 수 없는 값","occurrence_reason":"알 수 없는 값"}
```

**Every instance found.** One missing producer code, affecting both EN and KO in both `DISCOVERY_DISPLAY.schedule.live_authority.reason` (`catalogs.mjs:6070`, rendered at `discovery.mjs:361`) and `DISCOVERY_DISPLAY.schedule.occurrences.*.reason` (`catalogs.mjs:6076`, rendered at `discovery.mjs:466`). The incomplete producer-set traversal at `tests/test_discovery_display.py:110` leaves both instances undetected. `git grep -n timestamp_requires_timezone -- src tests docs implementation-roadmap` finds its existing ingestion emitters but no D1 map/catalog entry. None of the claims disclosed in the staged decided/known inputs names this code omission; the previously accepted S16-R3-C6 concerns missing authority **fields**, not a missing emitted refusal **code**.

Other completed L4 probes: inspected S16 public adapter/owner/documentation changes; literal-searched each of 358 codes across 27 D1 maps using `git grep`; verified all 47 tracked AGENTS/CLAUDE pairs are relative `CLAUDE.md -> AGENTS.md` symlinks. Evidence: `l4-registry-literal-audit.json`. The existing Node discovery/display tests pass (34/34; `l4-node-tests.log`) despite this omission. Known doc/refusal-order/hard-coded-limit claims were excluded. Source remains unchanged. No full suite was rerun.

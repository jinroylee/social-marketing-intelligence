# S20 review round 2 — candidates (merged by the Claude fallback review lead)

Review head `78a2896298f8fbad4c5041079fffa9a65a5b27eb` (product content equal to the code head `d60166b7`). Baseline `cda051a85a061f876919d46fe15d09f1b7a24448`. Product range `git diff cda051a8 d60166b7 -- src tests tools docs pyproject.toml implementation-roadmap`.

Sources merged: `verify-r1.md` (Codex lead, one PARTIAL item: C12), `hunt-L1.md` and `hunt-L2.md` (Codex lead), `hunt-L3.md` and `hunt-L4.md` (this lead's fresh hunters). Probe files named `S20-r2-review/...` are in `/Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/dispatches/S20-r2-review/`; probe files named `probes-L3/...` and `probes-L4/...` are in this OUT directory `/Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/dispatches/S20-r2-cont/`.

How I checked the baseline: `git cat-file -e cda051a8:<path>` and `git show cda051a8:<path>`. `monitoring.mjs`, `monitoring-form.mjs`, `monitoring-display.mjs` and `src/smi_review/monitoring_reads.py` do not exist at the baseline. `PollingStore.topic_view` does not exist at the baseline. The two `SELECT * FROM monitoring_poll_activations WHERE workspace_id=%s AND request_id=%s` replay queries of `activate` are at baseline `polling/store.py:58` and `:63`.

Dropped as decided: none. Verify-r1 C7 (runtime AGENTS.md:11) is on the decided list and is not a candidate. L3 and L4 both confirm that a late control read ends its check as `failed`, the GF4 point that the decided list asks this review to confirm; no candidate.

Summary: 7 candidates. Proposed severity: 1 MAJOR, 6 MINOR. PRE-EXISTING: 1 (C5).

---

## C1 — Topic keys `constructor` and `__proto__` collide with inherited client state

- Lens: L2 (hostile input). Source: hunt-L2 S20-R2-L2-1.
- Tag: hostile-input (catalog C3). Not a round 1 item.
- Proposed severity: **MAJOR**.
- PRE-EXISTING: **no** (`monitoring-form.mjs` and `monitoring.mjs` are new in the range).
- Location: `src/smi_review/static/client/monitoring-form.mjs:88` (`topics: {}`), with the lookups at `:104`, `:122`, `:153`, `:187` (for example `const form = state.topics[topic]`); screen failure at `src/smi_review/static/client/monitoring.mjs:736` (`state?.allowed.includes(...)`).
- Expected: contract Definitions "Topic key" (`[a-z0-9_-]{1,80}`), AC1, AC11 and AC14: each admitted key has a topic view and one form state; a topic saved by a successful MC1 can be reopened and operated in M1.
- Actual: the reducer keeps per-topic forms in a plain object `{}`. For the admitted keys `constructor` and `__proto__`, `state.topics[key]` returns an inherited `Object.prototype` member and not "absent". Applying the first real MR2 read throws `TypeError: Cannot read properties of undefined (reading 'kind')`; mounting the real screen throws `TypeError: Cannot read properties of undefined (reading 'includes')`. The saved topic cannot be operated in M1. The control key `cushion-control` works.
- Input: **REAL** — both keys match the contract grammar; real MC1 commands save them and real MR2 reads return valid records (no SQL tampering).
- All instances: `constructor` and `__proto__` are all `Object.prototype` property names admitted by the lowercase grammar (probe enumerates the set). The same dictionary receives the new-topic receipt's target state, so create-then-reopen shares the defect.
- Reproduction (verbatim from the hunter, run from the pinned source directory):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/dispatches/S20-r2-review/l2_real.py
node /Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/dispatches/S20-r2-review/l2_real_client.mjs
```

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

The client probe consumes `S20-r2-review/l2_real_bodies.json` (real MR2 envelopes from that managed PostgreSQL run) and mounts the screen through the repository DOM harness `tests/client/monitoring-harness.mjs`.

---

## C2 — A late MR1/MR2 freshness read for a closed key still changes the retained form

- Lens: L1 (spec intent). Source: hunt-L1 S20-R2-L1-1.
- Tag: spec-intent, freshness/navigation (catalog C6.12). Not a round 1 item.
- Proposed severity: **MINOR** (hunter's proposal).
- PRE-EXISTING: **no** (`monitoring.mjs` is new in the range).
- Location: `src/smi_review/static/client/monitoring.mjs:555-556` (`if (closed) return response; if (seq !== null) answerRead(topic, seq, response);`); the response is applied at `:532-536`. The `current()` guard (`:548`) is applied only later in `show`/`withhold`.
- Expected: contract AC13, final bullet: "A late response for a closed or replaced key changes nothing." The criterion lists `monitoring-topics` and `monitoring-topic:<key>` among the open reads.
- Actual: `openRead` checks only whether the whole monitoring mount is closed. After navigation removed this resource, a late answer still calls `answerRead`, which dispatches `loaded` and changes the closed topic's `stored`, `edited`, `base_version` and `last_read`; for MR2 it also changes the retained `topicData`. In a clean form, its stored revision and its displayed value change after its key has closed.
- Input: **REAL** documented navigation/revalidation sequence through the in-tree real-client harness with recorded MR1/MR2 envelopes; a second writer supplies revision 2 while the topic read is delayed. No PostgreSQL tampering.
- All instances: ordinary MR1 reads (`monitoring-topics`, reducer topic `NEW_TOPIC`) and ordinary MR2 reads (`monitoring-topic:<key>`). Other read kinds have no form sequence. Command/recovery reads are not the reproduction.
- Reproduction (verbatim):

```sh
node /Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/dispatches/S20-r2-review/l1-closed-key.mjs
```

```text
closed view: /monitoring/topics before version: 1 before query: cushion
closed view: /monitoring/topics after version: 2 after query: late after close
closed MR1 before: cushion
closed MR1 after: late defaults after close
```

---

## C3 — Contract AC16 still says "the 54 reasons" (carried round 1 C12, PARTIAL)

- Lens: verify-r1 (PARTIAL item C12) and L4 (S20-RK-L4-2). Duplicates merged.
- Tag: doc-drift / registry-drift. Carried round 1 item **C12** (Answerer decision (b): 53 reasons, `invalid_recent_x_policy` removed; "the number becomes 53 in the contract and every repeated count").
- Proposed severity: **MINOR** (original C12 severity).
- PRE-EXISTING: **no** (at the baseline 54 was the correct count; the round 1 decision made this instance stale).
- Location: `.scratch/pilot-roadmap/contracts/S20-contract.md:278` (AC16 catalog coverage).
- Expected: 53 (same contract `:82` "53 codes, S20-R1-C12" and E52 `:352` "53 reasons"; decided list: "The count of M1 reasons is now 53 everywhere").
- Actual: AC16 says "... blockers, the 54 reasons, the text codes, ...". Code `monitoring_reads.py:81` `M1_REASONS` has 53; catalogs have 106 `monitoring.reason.*` keys (53 EN, 53 KO); `docs/local-review.md:580` and `src/smi_review/AGENTS.md:58` say 53; tests assert 53.
- Input: **REAL** (tracked contract text). No runtime effect.
- All instances: one (`git grep` for "54 reasons|54 codes|the 54" in src, tests, docs finds nothing else).
- Reproduction (verbatim from verify-r1):

```sh
git grep -n -o -E '53 codes|54 reasons' -- .scratch/pilot-roadmap/contracts/S20-contract.md docs/local-review.md
```

```text
.scratch/pilot-roadmap/contracts/S20-contract.md:82:53 codes
.scratch/pilot-roadmap/contracts/S20-contract.md:278:54 reasons
docs/local-review.md:580:53 codes
```

---

## C4 — With the polling tables missing, MR2 shows the `monitoring_state_unreadable` blocker and MC2 answers 503 with reason null

- Lens: L4. Source: hunt-L4 S20-RK-L4-1.
- Tag: registry-drift / doc-drift. Not a round 1 item.
- Proposed severity: **MINOR** (hunter: documented but rare older-database state).
- PRE-EXISTING: **no** (`PollingStore.topic_view` and `monitoring_reads.py` are new in the range).
- Location: `src/smi_monitoring/polling/store.py:212-214` (schema not installed → `'activation_blockers': None`); `src/smi_review/monitoring_reads.py:786` (`'activation_blockers': [STATE_UNREADABLE] if blockers is None else blockers`).
- Expected: contract "Activation blockers": the ordered list of codes that MC2 returns now; "The first code equals the MC2 reason"; `monitoring_state_unreadable` alone is for settings or an activation that cannot be read. Docstring `polling/store.py:209`: blockers are `None` when the current settings or the enabled activation cannot be read. `src/smi_monitoring/polling/AGENTS.md` (S20 paragraph): `topic_state`/`topic_view` give empty values when the polling schema is not installed. `docs/local-review.md:717`: if the optional polling tables are missing, the panel shows no activated history and older local databases stay preserved.
- Actual: nothing stored is unreadable, yet MR2 gives `activation_blockers: ['monitoring_state_unreadable']` and M1 shows "The stored settings or the stored activation cannot be read." (EN `catalogs.mjs:2505`). MC2 fails on the missing table and answers 503 `unavailable`, retry `unknown-external-response`, reason null, so the first blocker does not equal the MC2 reason.
- Input: documented older-database state (`docs/local-review.md:717`); the probe makes it by dropping the two polling tables. Lead note for voters: decide whether this state is REAL (documented caller/user path) or SYNTHETIC.
- All instances: one path (`topic_view` with `_installed` false). `topic_state` gives `not_activated` correctly.
- Reproduction (verbatim; managed wrapper; probe `probes-L4/t/test_l4_polling_missing.py`, log `probes-L4/polling_missing.log`):

```text
MR2 polling_state not_activated
MR2 activation_blockers ['monitoring_state_unreadable']
MR2 allowed_actions ['configure_topic', 'collect_offline', 'assess_volume', 'assess_controversy']
MR1 polling_state not_activated
MC2 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
1 passed
```

---

## C5 — MC2 activation replay decodes an unused damaged configuration before the duplicate lookup

- Lens: L2. Source: hunt-L2 S20-R2-L2-2.
- Tag: hostile-input (catalog C3.7). Related to round 1 C4 (damaged stored values); new evidence: this is the POST replay's ordinary driver JSON loader, not the corrected read paths.
- Proposed severity: **MINOR** (synthetic stored corruption; capped at MINOR).
- PRE-EXISTING: **yes** — the same two `SELECT *` replay queries are at baseline `src/smi_monitoring/polling/store.py:58` and `:63`. (The M1 MC2 route that reaches them is new in the range.)
- Location: `src/smi_monitoring/polling/store.py:86` and `:94` (`connection.execute('SELECT * FROM monitoring_poll_activations WHERE workspace_id=%s AND request_id=%s', ...)`).
- Expected: contract AC4 MC2 order checks the saved request before current settings/state and returns `duplicate` for the equal replay; AC4/E75 keeps replay identity despite later state changes; C3.7: cover every loader on the real path.
- Actual: `SELECT *` makes the JSON driver convert the `configuration` column before the code inspects only `request_digest` and `id`. With a 5,000-digit JSON integer in `configuration`, the equal MC2 replay returns 503 `unavailable`, retry `unknown-external-response`, reason null. The normal MR2 read of the same row still returns 200.
- Input: **SYNTHETIC** (SQL replaces an owner-written configuration; no documented producer writes it).
- All instances: both replay queries in `activate` (before and after the workspace lock, `:86` and `:94`).
- Reproduction (verbatim):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -q -s /Users/makinarocks/smi-h2/outputs/review/e806e692c5f34e23883867383b39da9e/dispatches/S20-r2-review/l2_probe.py
```

```text
MATRIX_FAILURES []
ACTIVATION_REPLAY 503 {"code": "unavailable", "phase": "command", "retry_kind": "unknown-external-response", "next_action": "inspect", "reason": null}
1 passed, 2 warnings in 16.88s
```

---

## C6 — `docs/monitoring.md:149` still says "The topic view shows the latest 100 windows … Older windows reopen by ID."

- Lens: L3. Source: hunt-L3 S20-R2-L3-1.
- Tag: doc-drift (stale prose). Same class as round 1 **C5** (accepted MINOR), which corrected the twin sentence in `docs/user-guide.md:880`.
- Proposed severity: **MINOR**.
- PRE-EXISTING: **no** as a defect (the sentence is unchanged from the baseline, where it was true; the change made it stale). Lead note: the sentence sits in the "Reopen and lifecycle" section that lists the Python operations `list_topics`, `read_topic`, `read_window`, `timeline`, `read_observation`; `read_topic` still caps at 100 windows (`src/smi_monitoring/recent/store.py:210`). Voters decide whether "topic view" there reads as the Python `read_topic` result or as the M1 topic view.
- Location: `docs/monitoring.md:149`.
- Expected: after S20 the same document uses "topic view" for the M1 topic view (`:430` "the topic view of M1"); M1 pages windows (MR3 limit 1–100, default 25, `next_cursor` reaches every window; contract AC2; `docs/user-guide.md:880` as corrected by C5). The retired English topic page that showed the latest 100 windows is gone (S20-Q2).
- Actual: the sentence still states the retired behaviour.
- Input: **REAL** (tracked doc text).
- All instances: only `docs/monitoring.md:149` (no other "latest 100 windows", "Topic pages" or "timeline page" in docs or AGENTS.md).
- Reproduction (verbatim; saved in `probes-L3/doc-drift.txt`):

```text
$ git grep -n "The topic view shows the latest 100 windows" HEAD -- docs
HEAD:docs/monitoring.md:149:... Window reads pin the original membership and return at most 100 observations. The topic view shows the latest 100 windows and all bounded topic revisions. Older windows reopen by ID.
$ git grep -n "topic view of M1" HEAD -- docs/monitoring.md
HEAD:docs/monitoring.md:430:A repeated deactivation leaves the activation disabled. Use the public polling read or the topic view of M1 to inspect that state.
$ git show cda051a8:docs/user-guide.md | grep -n "Topic pages show the latest 100 windows"
880:... Topic pages show the latest 100 windows. Exact older IDs reopen older windows.   (the twin that C5 corrected)
$ grep -n "_limited(query, 100)" src/smi_review/monitoring_reads.py
567:    key, limit, before = _topic_path(captures), _limited(query, 100), query.get('cursor')   (MR3 windows: pages, cursor)
```

---

## C7 — Registry literals that the "one spelling" rule forbids; the new registries are documented as covered but no check enforces them

- Lens: L4. Source: hunt-L4 S20-RK-L4-3.
- Tag: registry-drift (catalog C5.5). Not a round 1 item.
- Proposed severity: **MINOR** (today every literal equals its constant; no response changes).
- PRE-EXISTING: **no** overall. Partial: the `semantic/store.py` notification literal `'collection_saturated'` is also at baseline `semantic/store.py:222`; the `docs/development.md:511-512` registry rows (volume, controversy), the new registry modules and `monitoring_reads.py` are new in the range.
- Location: `src/smi_monitoring/semantic/store.py:320`; `tests/h3_registry_scan.py:42-56` (`OWNERS`, `MODULES`) and `:79` (`CONSUMERS['recent']`); `src/smi_review/monitoring_reads.py:104-109` (`_FIXTURE_TIME`, `_FIXTURE_CODES`) and other literals (`:539`, `:583`, `:590`, `:605`, `:620`, `:661`).
- Expected: contract `:277`: the owners import their codes from the new registries `smi_monitoring/alerts/codes.py` and `smi_monitoring/semantic/codes.py`. `docs/development.md:503`: emitters raise, return and store the constants; consumers import the registry module. `docs/development.md:511-512` lists the volume and controversy registries as covered; rule "One spelling" (`:517`): in an owner module no string literal equals a code of its registry.
- Actual: (1) `semantic/store.py:320` uses the literal `'collection_saturated'` instead of `codes.COLLECTION_SATURATED`. (2) `tests/h3_registry_scan.py` still covers only the five H3 registries, so no check applies the rule to the volume and controversy registries. (3) `monitoring_reads.py` has 19 literals equal to recent-registry codes, including the hand copy `_FIXTURE_CODES`/`_FIXTURE_TIME`; it is not in `CONSUMERS['recent']`, and no test ties `_FIXTURE_CODES` to the codes the offline route raises. If the owner later adds a file-read code, MC4 would answer 400 with reason null instead of 503 `recent_x_fixture_unavailable` (contract `:88`).
- Input: **REAL** (the files in the tree); the behavioural consequence is a future-change risk.
- All instances: `semantic/store.py:320`; 19 literals in `monitoring_reads.py`; missing coverage in `tests/h3_registry_scan.py`. The alerts owner has no literal equal to a volume code.
- Reproduction (verbatim; `probes-L4/literal_probe.py` and `probes-L4/literal_m1.py`, both `ast` only; full list in `probes-L4/literal_m1.log`):

```text
$ python3 probes-L4/literal_probe.py        # owner literals equal to their own new registry
src/smi_monitoring/semantic/method.py:68: 'incomplete'      (a sample class, other meaning: not counted)
src/smi_monitoring/semantic/store.py:320: 'collection_saturated'
$ python3 probes-L4/literal_m1.py           # monitoring_reads.py literals equal to recent/polling codes
src/smi_review/monitoring_reads.py:104: 'invalid_recent_x_time' ['recent']
src/smi_review/monitoring_reads.py:104: 'recent_x_timezone_required' ['recent']
src/smi_review/monitoring_reads.py:107: 'recent_x_route_unavailable' ['recent']
... (19 lines in total, probes-L4/literal_m1.log)
src/smi_review/monitoring_reads.py:661: 'invalid_monitoring_topic' ['recent']
```

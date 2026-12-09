# L4 findings

Activation: source `/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree`; HEAD `81f0be22db7d82adfb86c822c6f21d01d7c5cb58`; `git branch --show-current` returned an empty line (detached). Range reviewed: `4499aa6f0cb1b8f15847295e998d1f7ce03073a2..1e7657256b4d`, product paths only. Source remains clean. No source writes, full-suite rerun or live providers.

## S13-R1-L4-1 — unknown collection-valued enum members raise instead of using the closed fallback

- Class: `registry-drift` (C5.2; also C3.7).
- Severity: **MINOR**. Reproduction input is **synthetic**: SQL substitutes an object/array for an actor-kind or interpretation-status enum. The task and completed worker run are real F13 producers on managed PostgreSQL; the malformed leaf is not produced by a documented caller.
- Locations / all instances found: `src/smi_tasks/progress.py:79` (`known_actor` tests an untyped `kind` for membership in a set); `src/smi_tasks/status.py:126` (`_interpretation` tests an untyped `status` for membership in a frozenset). `src/smi_tasks/lineage/current.py:57` consumes the first predicate for each `resumed_by` entry. Both lists and objects fail in both predicates. The same `known_actor` predicate also serves TR2 `execution.owner`, TR2 `initiator`, and TR4 `producer`; the HTTP reproduction uses the JSON `resumed_by` field, which can store the offending values without removing schema constraints.
- Expected: contract AC4/AC6 and S13-G20 require HTTP 200 for wrong-type stored values; contract Definitions / S13-G22 and `docs/tasks.md:865` require an actor outside the exact known shape to read as null. `docs/tasks.md:835` calls `interpretation` a closed projection, and `docs/tasks.md:837` requires wrong-type scalars to read as null. Unknown enum values must not defeat their fallback.
- Actual: `kind=[]` / `{}` in a saved recovery actor makes TR4 return 503 `unavailable`; `coverage.interpretation.status=[]` / `{}` makes TR2 return the same 503. A direct predicate probe identifies the exception as `TypeError: unhashable type: 'list'` / `'dict'`.
- New relative to decided list: none of these enum-leaf tamper cases is on the decided list. These S13 projection modules are added in the range (baseline has no `progress.py`, `status.py`, or `lineage/current.py`); **PRE-EXISTING: no** for these public reads.
- Reproduction file: `OUT/l4_probe.py`, cases `resumed-list`, `resumed-object`, `interpretation-list`, `interpretation-object`. It admits and completes a campaign task through `campaign_task` / `OfflineTaskWorker`, updates only the named JSON field with SQL, then calls the real loopback API through `served_tasks`.

Exact managed command used (the review lead granted the exclusive lease; released after completion):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests /Users/makinarocks/workspace/personal/social-marketing-intelligence/.venv/bin/python -m pytest -q -s -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/l4-pytest /Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/l4_probe.py
```

Literal output (pytest's progress `F` precedes later printed lines):

```text
resumed-list HTTP 503 error= {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
Fresumed-object HTTP 503 error= {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
Finterpretation-list HTTP 503 error= {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
Finterpretation-object HTTP 503 error= {"code": "unavailable", "phase": "request", "retry_kind": "same-read", "next_action": "retry-read", "reason": null}
```

## S13-R1-L4-2 — the closed scope projection copies malformed leaf objects and their arbitrary text

- Class: `doc-drift` (C4.1; also C3.7 / AC7).
- Severity: **MINOR**. Reproduction input is **synthetic**: SQL sets the stored `scope.route` scalar to an object containing a harmless invented `/tmp` marker. No real secret was used or exposed.
- Locations / all instances of this unchecked-copy class found: `src/smi_tasks/status.py:85` copies every retained `SCOPE_KEYS` value unchanged; `src/smi_tasks/status.py:88` does the same for `DISCOVERY_KEYS` and `SCHEDULE_KEYS`. Thus the key allowlist does not enforce the type or closed value of the non-free-text leaves. The reproduction exercises `route`; the same copying expressions own the other scope-key, discovery-key and schedule-key values. The explicitly permitted free-text fields (`purpose`, `search_queries`, `discovery.query`) are not the finding.
- Expected: contract AC4 says a wrong-type stored scalar reads as null; AC7 allows free text only in `purpose`, `search_queries`, and `discovery.query` and prohibits paths/arbitrary text in any S13 body. `docs/tasks.md:837` states the scalar fallback, while `docs/tasks.md:870` states the source-free/limited-free-text promise. The actual copy at `status.py:85` does not implement those documented rules.
- Actual: after a real F13 task completes, replacing `scope.route` with `{"secret":"/tmp/L4_PRIVATE_PATH"}` yields HTTP 200 with that entire object and path in `data.scope.route`, instead of a null/unreadable scalar. The API body therefore contains arbitrary tampered text outside the explicitly permitted free-text fields. This is a behavior/documentation disagreement, not a formatting issue.
- New relative to decided list: no corresponding decided point. `status.py` and TR2 are added in this range; **PRE-EXISTING: no** for this new read.
- Reproduction: same exact managed command above, `OUT/l4_probe.py::test_tampered_closed_values[scope-route]`. The test executes:

```python
sql(tasks, "UPDATE acquisition_tasks SET scope=jsonb_set(scope,'{route}',%s::jsonb) WHERE id=%s",
    (json.dumps({'secret':'/tmp/L4_PRIVATE_PATH'}), task_id))
status, body = client.get(f'/tasks/{task_id}')
assert 'L4_PRIVATE_PATH' not in json.dumps(body)
```

Literal output:

```text
Fscope-route HTTP 200 scope.route= {"secret": "/tmp/L4_PRIVATE_PATH"}
```

The shared run ended `5 failed, 1 warning in 7.48s`; all five failures assert the contract's expected behavior. The warning is pytest's `Unknown config option: cache_dir` caused by disabling its cache plugin, not a product finding. Full output: `/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/runs/review-20261209171047-67842/stdout.log`.

## Other probes

- Read every named staged S13 input, the review harness, the edge-case catalog and L4 brief; no prohibited reports, answers, votes or holdouts opened.
- Read the scoped documentation/AGENTS changes, DDL, owner reads, event writer, API routes/fault adapter and client consumers; searched tracked paths with `git grep` for new codes, task-route/timeline claims, repeated limits/table counts and code-set consumers. Generated catalogs were read only for consumer/map comparison.
- Imported actual owner sets and actual Node maps: `phases owner-only [] client-only []`, `states owner-only [] client-only []`, `codes owner-only [] client-only []`.
- `node --test tests/client/tasks.test.mjs`: `tests 17`, `pass 17`, `fail 0`.
- `node tools/check_client.mjs`: `Client catalogs passed: 602 keys in EN/KO; 458 references checked.`
- All five changed modules' `CLAUDE.md` files are relative symlinks to sibling `AGENTS.md` (`True` for each).
- `git status --porcelain` after all probes: empty. Database lease explicitly released to the lead.

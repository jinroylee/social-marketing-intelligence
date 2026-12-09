# Vote C5 (claude-1)

Vote: REAL. Severity: MINOR (synthetic input only: SQL tamper of `scope`/`supplementation`, no file or documented caller writes these shapes). PRE-EXISTING tag agreed (same operations at 4499aa6), but S13 now explicitly requires tolerance.

Requirement: contract AC4 "A stored JSON value of a wrong type (S13-G20): ... an object or list (`scope`, `limits`, `progress`, `coverage`) reads as the unreadable value ... TR2 answers HTTP 200"; AC6 "A stored JSON value of a wrong type ... in the task row ... TR4 answers HTTP 200 (S13-G20)"; constraint S13-G20 "The task reads return HTTP 200 and show a stored value of a wrong type as unreadable or empty". Code at head: store.py:538 runs `scope - 'selection_policy' - 'capability'` in SQL for any non-dict scope (fails on a jsonb scalar); store.py:566-568 `dict(row['supplementation'])` and iterates `support` unchecked; lineage/__init__.py:72 `'schedule' in task['scope']` before `in task['scope']['schedule']`.

Own probe (own_repro=true): OUT/vote-C5-claude-1-work/test_probe.py; F13 campaign task run once, then SQL `UPDATE acquisition_tasks SET <col>=<json>`; owner `read`, `TaskLineage.read`, HTTP TR2/TR4.
Command: dbtest_lock.sh --managed review -- env PYTHONPATH=$TREE/src:$TREE/tests uv run --locked --no-sync python -m pytest -p conftest -p no:cacheprovider --confcutdir=$W --basetemp $W/tmp -s -q $W/test_probe.py  (run_id review-20261210043133-63855; 8 passed, probes print, do not assert)
Literal output (condensed one line per case; order: owner read | TaskLineage | TR2 | TR4):
  scope null      InvalidParameterValue: cannot delete from scalar | same | HTTP 503 | HTTP 503
  scope 7         InvalidParameterValue: cannot delete from scalar | same | HTTP 503 | HTTP 503
  scope "x"       InvalidParameterValue: cannot delete from scalar | same | HTTP 503 | HTTP 503
  scope []        RETURN | RETURN | HTTP 200 | HTTP 200   (control)
  scope {"schedule": 3}  RETURN | TypeError: argument of type 'int' is not a container or iterable | HTTP 200 | HTTP 503
  supplementation "x"    ValueError: dictionary update sequence element #0 has length 1; 2 is required | same | HTTP 503 | HTTP 503
  supplementation {"support": 2}       TypeError: 'int' object is not iterable | same | HTTP 503 | HTTP 503
  supplementation {"support": [null]}  TypeError: 'NoneType' object is not subscriptable | same | HTTP 503 | HTTP 503

Conclusion: a scalar `scope` (named in AC4's list) makes TR2 and TR4 answer 503 and the owner read raise, contrary to AC4/AC6/S13-G20; the `scope.schedule` and `supplementation` shapes break TR4 (and TR2 for supplementation) the same way. The array control shows the tolerant path exists but misses scalars. Reachable only through direct database tampering, hence MINOR.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

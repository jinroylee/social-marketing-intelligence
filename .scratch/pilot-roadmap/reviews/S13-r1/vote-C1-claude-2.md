# C1 — claude-2
Vote: REAL. Severity: MINOR. own_repro: true.
AC4's final bullet explicitly names `progress`: a wrong-type stored object/list reads as the unreadable value with code `task_value_unreadable`; TR2 answers 200. `docs/tasks.md:837` repeats this requirement.
S13-G20 allows unreadable or empty generally; AC4 supplies the more specific TR2 requirement. No decided point exempts progress.
At pinned HEAD `81f0be22db7d82adfb86c822c6f21d01d7c5cb58`, `src/smi_tasks/store.py:549` replaces every non-dict progress value with the status fallback; `src/smi_tasks/status.py:212,228` projects that as normal progress.
Independent probe `test_c1_claude2_probe.py::test_wrong_type_progress_http` admits a real F13 campaign task, confirms the normal HTTP result, stores the JSON string `"wrong-progress-type"` through SQL, and reads the actual loopback HTTP TR2 again.
Executed under the explicitly granted database lease:
```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/src:/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/tests UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/c1-claude2-uv-cache uv run --locked --no-sync python -m pytest -p no:cacheprovider --basetemp /Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/c1-claude2-tmp -s -q /Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/test_c1_claude2_probe.py
```
Literal output:
```text
C1_INDEPENDENT {"after_http": 200, "after_progress": {"phase": "queued"}, "before_http": 200, "before_progress": {"phase": "queued"}}
E       AssertionError: assert {'phase': 'queued'} == {'state': 'un...e_unreadable'}
1 failed, 1 warning in 2.21s
```
Managed run: `review-20261209171618-70894`; database lease explicitly released after completion.
The wrong-type input is synthetic; no documented producer is claimed to emit it, so MINOR is the severity ceiling.
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

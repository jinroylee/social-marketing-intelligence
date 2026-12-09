## S13-R1-L1-1 — Wrong-type progress is displayed as recorded progress

- Class: `spec-intent` (C3.7); severity: **MINOR**.
- Input: **synthetic**, explicit SQL tamper of a queued F13 task's `progress` to a JSON string. The task itself is admitted by the real campaign producer. No claim that a documented producer stores this value.
- Location: `src/smi_tasks/status.py:212`, `src/smi_tasks/status.py:228`; fallback source `src/smi_tasks/store.py:552`.
- Expected: AC4's final bullet and `docs/tasks.md:837` say a wrong-type stored `progress` object reads as `{"state":"unreadable","code":"task_value_unreadable"}` and TR2 still answers 200.
- Actual: TR2 returns `{"phase":"queued"}`. The shared reader turns the damaged value into a task-status fallback; the new status projection then presents that fallback as recorded progress. Unlike `scope`, `limits` and `coverage`, it never preserves the unreadable marker. Existing E19 coverage asserts `waiting.code` and `resumable`, so it does not catch the wrong `progress` projection.
- All instances found: the TR2 `progress` projection at line 228; it applies to every non-object stored progress value. The tested instance is a JSON string.
- Decided-list status: not a decided point. This is the more specific wrong-type projection required by AC4, not a request to change valid legacy values.
- Reproduction: `test_l1_probe.py::test_progress_wrong_type` in this directory. The probe admits the task, applies `UPDATE acquisition_tasks SET progress='"not-an-object"'::jsonb WHERE id=%s`, and reads the real HTTP TR2.

## S13-R1-L1-2 — Retention removes the replay identity with the event

- Class: `spec-intent` (C2.8/C6.4); severity: **MINOR**.
- Input: **synthetic**. The probe invokes the task owner's event writer directly with a replayed effect after 1,000 later owner-written events; the chosen `waiting:original` / `waiting:later:N` effect strings are synthetic, rather than worker-produced attempt/recovery identities. No documented end-to-end worker path to this replay is claimed.
- Location: `src/smi_tasks/progress.py:139`, `src/smi_tasks/progress.py:142`.
- Expected: the Effect identity definition (S13-G5) says only a replay of the same commit is not written again; AC1 says a replay writes no event. Retention should remove display history without making an already recorded effect new.
- Actual: the only deduplication record is the retained event row. Once it is deleted, `ON CONFLICT (task_id,effect)` no longer recognizes its effect. The replay inserts a fresh event and advances the head. The E70 test checks only a replay whose original event is still retained; the retention tests do not compose this behavior with replay.
- All instances found: the shared `progress.record` writer, affecting any effect whose original row has left the retained 1,000-event window. No independent deduplication state was found in the schema or worker call paths.
- Decided-list status: not a decided point. The reproduction composes the accepted retention and replay rules; it does not object to the 1,000-event cap.
- Reproduction: `test_l1_probe.py::test_replay_after_retention` in this directory. It writes an original effect, writes 1,000 later events, then replays the original effect and compares heads.

Both database probes were run sequentially under the expressly granted review lease with this exact command:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/tests:/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree/src UV_CACHE_DIR=/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/uv-cache uv run --locked --no-sync python -m pytest -p no:cacheprovider --basetemp /Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/l1-tmp -s -q /Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/dispatches/S13-r1-review/test_l1_probe.py
```

Literal output from managed run `review-20261209170533-65073`:

```text
PROGRESS {"http": 200, "progress": {"phase": "queued"}}
FREPLAY {"after_head": 1003, "before_head": 1002, "removed_through": 3}
F
E       AssertionError: assert {'phase': 'queued'} == {'state': 'un...e_unreadable'}
E       assert 1003 == 1002
2 failed, 1 warning in 3.73s
```

Full literal output: `../../runs/review-20261209170533-65073/stdout.log` relative to this directory's parent generation layout (absolute: `/Users/makinarocks/smi-h2/outputs/review/cd74e0f20e1e4e1985a3d1670412b85d/runs/review-20261209170533-65073/stdout.log`). An earlier collection-only invocation failed because the external probe needed the explicit tests PYTHONPATH; it executed neither test.

Other verification: `node --test tests/client/tasks.test.mjs` passed 17/17. Activation: cwd `/Users/makinarocks/smi-h2/sources/review/cd74e0f20e1e4e1985a3d1670412b85d/tree`, HEAD `81f0be22db7d82adfb86c822c6f21d01d7c5cb58`, branch output empty (detached HEAD). `git status --short` is empty after the probes. No full suite or live provider call was run.

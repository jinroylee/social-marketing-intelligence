# Group S28, M2, L1, D1: accepted correction before the record

| ID | Source | Result |
| --- | --- | --- |
| G1-C1 | Coordinator, 2026-12-29: four known failures of the base on Python 3.13 (`test_source_selection_gatefix2` depth10000 x3, `test_source_selection_tasks` test_r33 depth10000), PRE-EXISTING (S27) | accepted, MINOR (synthetic stored damage). `execute_next` in `src/smi_tasks/plans/__init__.py` calls `checkpoint.get` on a value that is not a dict. The worker stops with `AttributeError` and not with the refusal of the adapter. |

Reason to correct it now: the group rule says that a failed stage blocks closure. The CI uses Python 3.13. On 3.13 these four are the only known failures; the seven failures of Python 3.14 do not occur there. The correction makes a complete record possible, with the coverage stage.

Correction instruction: a checkpoint that is not a dict is never in the phase `select`; the call goes to the primary collector, as for each other checkpoint, and the installed refusal of the collector applies. Use the form of `:630` of the same file. The four existing tests are the regression tests. No other behaviour changes and no existing test changes.

## Second correction (2026-12-30, after the first group record)

| ID | Source | Result |
| --- | --- | --- |
| G1-C2 | Group record at `c80118fb`: 12,802 of 12,803 Python tests passed. `tests/test_discovery_rows.py::test_e70_dr3_follows_a_graceful_stop_a_kill_a_sigstop_and_a_restart` failed at line 470: `TypeError: '>' not supported between instances of 'str' and 'NoneType'` | accepted, a fault in the test (PRE-EXISTING since S16). The runtime saves its instance as `running` before its first tick, so `last_tick_at` can be empty. The test reads the third instance in that time, freezes it, and later compares the empty time. |

Correction instruction: the test waits until the third instance has a `last_tick_at` value before it sends SIGSTOP, and it uses the values of that later read. Each present assertion stays, with its exact limits. No product code changes. The Coordinator decided this edit of an existing test under the standing order of the product owner (recommended option, no weaker check); the sign-off pack lists it.

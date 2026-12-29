# Group S28, M2, L1, D1: accepted correction before the record

| ID | Source | Result |
| --- | --- | --- |
| G1-C1 | Coordinator, 2026-12-29: four known failures of the base on Python 3.13 (`test_source_selection_gatefix2` depth10000 x3, `test_source_selection_tasks` test_r33 depth10000), PRE-EXISTING (S27) | accepted, MINOR (synthetic stored damage). `execute_next` in `src/smi_tasks/plans/__init__.py` calls `checkpoint.get` on a value that is not a dict. The worker stops with `AttributeError` and not with the refusal of the adapter. |

Reason to correct it now: the group rule says that a failed stage blocks closure. The CI uses Python 3.13. On 3.13 these four are the only known failures; the seven failures of Python 3.14 do not occur there. The correction makes a complete record possible, with the coverage stage.

Correction instruction: a checkpoint that is not a dict is never in the phase `select`; the call goes to the primary collector, as for each other checkpoint, and the installed refusal of the collector applies. Use the form of `:630` of the same file. The four existing tests are the regression tests. No other behaviour changes and no existing test changes.

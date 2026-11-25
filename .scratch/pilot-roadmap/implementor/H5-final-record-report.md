# H5 final record (harness v2 step 10)

## Before the run

- HEAD: 85e99e325134b2fb8c725a50fcfe812237893064. `git status` is clean.
- `git diff --stat a22ed9e8db384429b816a57be612ac9196314618 HEAD -- . ':!.scratch'` is empty.
- CREATEDB check, run `implementor-20261125225806-37875` (booleans only): `rolcreatedb True`, `rolsuper False`, `role_can_create True`.
- No product code, tests, docs or tools were changed.

## Recorder run

- **Command:** `dbtest_lock.sh --managed implementor -- uv run --locked python tools/check_record.py --base 4a8935e760c37ac2005bd8591c96e0d0d074f918 --label H5-final`.
  - It ran inside a scratchpad limiter that puts the recorder in its own session, with a 4500 s limit over the whole process group.
  - It ran without `--parallel`, so the python stage was serial (owner decision n1).
- **Run id:** implementor-20261125225830-39060 (source_sha 85e99e3).
- **Wrapper exit code:** 0. The recorder exit code was 0, and no lease remains.
- **Record:** `.scratch/pilot-roadmap/harness/check-records/85e99e325134-1795615112635633000-ee3eeded7bd8495b9c2dc840b5731543.json` in the control checkout.
  - The record's fields:
    - exit_code 0, **valid true**, source_unchanged true, termination null, launch_error null;
    - mode full, label H5-final, base_sha 4a8935e;
    - approval_context de0f3e44…e808.
  - The record lists the stages as `{"node": "completed", "python": "completed"}`.
  - The coverage stage also ran; its output is in the log, below.
- **Duration:** 2660.97 s (44:21) in the record. The limiter measured 2662.8 s.

## Stages (from the run log)

| Stage | Result |
|---|---|
| guard | passed, 0 PROTECTED_CHANGE, TEST_CHANGE or ASSERTION_CHANGE diagnostics |
| lint | ruff "All checks passed!" |
| types | mypy 2.4.1, 2 changed Python files, no issues |
| imports | import-linter 2.17, 11 kept, 0 broken |
| docs | links, ERD coverage and symlinks passed; freshness passed |
| client_catalog | 51 keys in EN/KO, 54 references |
| node | 53 pass, 0 fail, 0 cancelled |
| python (serial, with coverage) | 4496 passed, 0 failed, 0 errors, 0 skipped, in 2654.31 s |
| coverage | diff-cover 11.0.4, 68 changed lines, 0 missing, **100.0 %** (tools/check.py 100 %, tools/h1/evidence.py 100 %) |

The known test_h1_round6 ready-file race did not occur, so no rerun was needed.

Lessons applied:
- IMPLEM-003: the recorder entry point, not direct pytest.
- IMPLEM-007: a real documented invocation on the ticket's range.

# X1 report: coordinator tools for a second writer

Goal: let the coordinator run `implementor2` next to the first Implementor, with no change of the managed flow.

- Start: `9c2847f6`. Tools and docs head: `918e98392e3aed54ba87612f7b180ecf72880c26`. The commit of this report changes only `.scratch`. Nothing was pushed.
- Not changed: `src/`, `tools/`, CI, `pyproject.toml`, `harness/roles.json`.
- Lessons applied: IMPLEM-001, 002, 007, 010, 014, 021, 022.

## Decision during the ticket

The managed tool refuses a `roles.json` with an `implementor2` entry (`invalid_input`, `tools/role_worktrees/model.py:260`). I ran its check on the real file with and without the entry. The coordinator chose option (a): the record is in `harness/roles-writer2.json`.

## Items

| Item | Files | Commit | Tests |
|---|---|---|---|
| 1. `--env-db` | `tools/dbtest_lock.sh` | `ec4e16b8` | `tests/test_dbtest_lock.py`, 7 |
| 2. `agents.py` | `tools/agents.py` | `6d9602a7` | `tests/test_agents.py`, 7 new |
| 3. `preflight.py` | `tools/preflight.py` | `d70d52bc` | `tests/test_preflight.py`, 5 new |
| 4. `render.py --writer2` | `tools/render.py` | `1e66ab23` | `tests/test_render.py`, 4 |
| Answer (a) | `tools/second_writer.py` (new), one line of `tools/dispatch.sh` | `8912ca88` | `tests/test_second_writer.py`, 4 |
| 5. Runbook | `ORCHESTRATION.md` | `918e9839` | `tools/check_docs.py` |

## Behaviour to know

- **`--env-db`** removes the variables that the managed mode removes: each `PG*`, each `H2_*_DB` and both `SMI_*DATABASE_URL`. It sets `PGPASSFILE=/dev/null` as the managed mode does. The output of the env file is dropped, because a syntax error in that file would print a line with a value.
- **`second_writer.py`** is the one place for the worktree, the branch, the variable name and the record of `implementor2`.
- **`agents.py ensure`** writes one file for one role. A missing launcher now gives a message for that role; before, it stopped the tool with an exception. The brief of `implementor2` has one more paragraph, because the Implementor brief says that the worktree is managed.
- **`preflight.py`** for `implementor2` checks its worktree and also keeps the clean check of the control checkout, because the ticket permits only the managed-source check to be skipped. For the other roles it does not read the new file. Thus a second writer that is down holds no dispatch of the first writer.
- **`render.py --writer2`** writes the result path as an absolute path in the control checkout. A relative path would point into `/Users/makinarocks/smi-b`, where `dispatch.sh` does not look.

## Evidence

- All tool tests: 81 passed, 0 failed (54 before this ticket, 27 new).
- ruff on the tools folder: 25 findings before and after, none in new code. ruff is clean on the new files.
- `tools/check_docs.py`: pass.
- Real runs: `agents.py ensure --role implementor2 --dry-run` reports the missing launcher. `second_writer.py implementor` prints the handle of the first writer. `preflight.py --role implementor2 --phase plan --no-status` holds on the missing record, the missing worktree and my uncommitted files; each other generic check passes.

## Not verified

- `agents.py status` and `agents.py tabs` were run only with fake terminals. They call `orca`, and this ticket does not permit that.
- A real start of `implementor2`, a real dispatch to it and a real database run: the worktree, the launcher and the database variable do not exist yet.

## For the coordinator

1. Merge this branch into coord first. Then create the worktree, so that it has the new `dbtest_lock.sh`.
2. `agents.py` expects `Opus 5\.5` for the Implementor. This session runs Opus 5.6 and the launcher starts `--model opus`. When the screen shows only 5.6, `ensure` treats a healthy Implementor as dead and starts it again. `implementor2` has the same expectation, as the ticket says. I did not change the pattern.
3. `wait.sh` reads only `roles.json`, so it does not work for `implementor2`. Use `wait_role.sh`, which takes the handle.
4. No tool checks that `H2_IMPLEMENTOR2_DB` is a different database from the three managed ones. A wrong value would let two writers use one database with no lock.

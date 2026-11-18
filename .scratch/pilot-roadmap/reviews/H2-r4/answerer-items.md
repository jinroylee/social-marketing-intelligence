# H2 round 4 — items for the Answerer

Tally (tools/tally.py, reviews/H2-r4/tally.txt): C1 ACCEPT; C2 ACCEPT; C3 ANSWERER; C4 ACCEPT; C5 ANSWERER; C6 ACCEPT.

## Item C3 — PRODUCT DECISION vote

Votes: {'PRODUCT DECISION': 1, 'REAL': 2} claude-1=PRODUCT DECISION/MINOR/repro claude-2=REAL/MINOR/repro validator=REAL/MINOR/repro

Candidate text (from reviews/H2-r4/candidates.md):

## C3 — argument validation runs after `Config.load`, so invalid input exits 1 when the layout is unavailable
- Lens: L1 (H2-R4-L1-2). Tag: spec-intent / composition-order. Proposed severity: MINOR. PRE-EXISTING: no (module new since baseline; behaviour present since the original CLI, not a round-3 change — L1 did not test `d5db56d`).
- File:line: `tools/role_worktrees/cli.py:34-48` (`Config.load` before the checks in `Layout.create/refresh` and `execution.run`).
- Expected: constraint 20 / contract Q9, Q18, R13, R100, R101, AC15: empty argv, missing `--sha`, option-looking or malformed revision, credential-looking argv exit 2; invalid input must not depend on layout state. `docs/development.md` states input refusals exit 2.
- Actual: with no `layout.json` (or any layout-level operational refusal such as ENAMETOOLONG on the layout path) these exit 1 `unavailable`; with a valid layout they exit 2 `invalid_input`. `--run-id` format, `--sha` on the wrong operation and stray `--` are checked before load, so the order is inconsistent within the CLI.
- New evidence vs decided list: none of H2-R1-C17/C18, H2-R2-C4/C6 or H2-R3-C2 covers argument-vs-layout precedence.
- Reproduction (layout directory exists, no `layout.json`):
  ```
  run --layout .../nolayout --role review --                 -> {"origin": "tool", "status": "unavailable", "code": 1}  exit=1
  run --layout .../nolayout --role review -- cmd password=x  -> {"origin": "tool", "status": "unavailable", "code": 1}  exit=1
  create --layout .../nolayout --role review                 -> {"origin": "tool", "status": "unavailable", "code": 1}  exit=1   (no --sha)
  create ... --sha HEAD                                      -> same, exit=1
  ```
  Same arguments with the fixture layout (`test_probe3.py`): every case exits 2 `invalid_input`. No state is written either way.
- All instances: empty command (`run`), credential-looking command token, missing `--sha` for create/refresh, non-hex or option-looking `--sha`.

## Item C5 — PRODUCT DECISION vote

Votes: {'REAL': 2, 'PRODUCT DECISION': 1} claude-1=REAL/MINOR/repro claude-2=REAL/MINOR/repro validator=PRODUCT DECISION/MINOR/repro

Candidate text (from reviews/H2-r4/candidates.md):

## C5 — `status` of a ready reader reports `drift` during a `refresh` of that role
- Lens: L3 (H2-R4-L3-2). Tag: behaviour-change. Proposed severity: MINOR. PRE-EXISTING: no (round-3 regression; at `d5db56d` status returned ok).
- File:line: `tools/role_worktrees/permissions.py:113-115` (new loop requiring `source.parent`, `sources/<role>`, `sources` and the layout root to have no write bits) with `tools/role_worktrees/layout.py:159` (`parent.chmod(0o755)` in `_prepare`, held open across `materialize`, `uv sync`, `npm ci` until the reseal at `:171`). `status` does not take `admission`.
- Expected: contract Q5/R96: drift means actual source/index/profile/permission drift of the ready record; N6 and docs: "failed refresh preserves A", "status/run of A validate A". A refresh in progress is not drift of A; the recorded assignment is still A until `write_json`. Relates to decided H2-R3-C5 (unsealed `sources/<role>` while previous generation reports ready) — that finding concerned the failure path; this is the in-progress window.
- Actual: while `_prepare` has the role's source parent unsealed, any `status` returns `Refused(1,'drift')` for the still-ready generation A. A coordinator polling status during a multi-minute refresh sees false drift (docs treat drift as restore/retire-recreate territory). `run` takes admission first and gets `busy`, so only `status` / callers of `validate` outside admission are affected.
- New evidence vs H2-R3-C5: the in-progress window and false `drift` verdict, produced by the C5 fix's added ancestor-permission check; C5 was about failure leaving the path writable.
- Reproduction (`p/test_probe2.py`: controlled runtime whose `prepare` calls `layout.status('review')` during `layout.refresh('review', b)`): `d5db56d` → `STATUS_DURING_REFRESH [('ok', True)]`; `a37308c` → `STATUS_DURING_REFRESH [('refused', 1, 'drift')]`.
- All instances: refresh of a role with an older record (create of an absent role has no older ready record).

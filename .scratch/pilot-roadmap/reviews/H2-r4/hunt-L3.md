# H2 round 4 — hunt L3 (composition and regression)

Head reviewed: a37308c (product code last changed f45de31). Correction diff `d5db56d..a37308c` read in full; probes compared d5db56d against a37308c in temporary detached worktrees (removed afterwards). Probe scripts live in the scratchpad under `p/` (test_probe1.py, test_probe2.py, test_probe3.py, cmp.py), outside the repo, run with `PYTHONPATH=tests:.` and `-p no:cacheprovider`. No database, no provider calls.

## H2-R4-L3-1 — behaviour-change — MINOR
Writer holdout-link check now stats host paths and turns any non-"missing" stat error into exit 1 `unavailable` for a public absolute link.

- Location: `tools/role_worktrees/projection.py:94` (`ancestor.stat()` inside `holdout_target`, only `FileNotFoundError` and `NotADirectoryError` caught); also `:86` (`anchor.stat()`) and `case_aliases` `samefile` at `:90`-area. Reached from `writer_holdout_links` (`:128`) from `project()` for the implementor role.
- Expected: `tools/role_worktrees/AGENTS.md` and `docs/development.md` (r3 text): "Public and unrelated outside writer links retain their existing behavior"; test `test_C3_writer_public_links_and_status_validation` (round 2) shows an unrelated absolute outside link creates a ready writer. Before r3 the check was purely lexical (d5db56d) and never failed on host filesystem errors.
- Actual: a tracked symlink whose absolute target lies below a directory the tool cannot search (EACCES), or through a host symlink loop (ELOOP), makes writer `create` refuse with exit 1 `unavailable`; `refresh` and `status` go through the same `project()` call.
- Reproduction (`$S/p/test_probe1.py`: tracked `unrelated-outside-link -> <tmp>/blocked/inner/x`, `blocked` chmod 000, `layout.create('implementor', sha)`):
  - d5db56d: `RESULT ok True`
  - a37308c: `RESULT refused 1 unavailable`
- Instances (same function): writer create, refresh (`layout.py` refresh calls `project`), status/validate (`Layout.validate` implementor branch calls `project`). ELOOP and any other errno from `stat` behave the same; I ran only the EACCES case.
- Note: the writer link refusal itself is round 2 (not at b662c7a), so this is a regression introduced by the round-3 correction, not by the ticket baseline.

## H2-R4-L3-2 — behaviour-change — MINOR
`status` of a ready reader reports `drift` (exit 1, not-ready) for the whole duration of a `refresh` of that role, where it reported ready before round 3.

- Location: `tools/role_worktrees/permissions.py:113-115` (new loop requires `source.parent`, `sources/<role>`, `sources`, and the layout root to have no write bits) combined with `tools/role_worktrees/layout.py:159` (`parent.chmod(0o755)` in `_prepare`, held open across `materialize`, `uv sync` and `npm ci` until the `finally`/`:171` reseal). `status` does not take `admission`, so nothing serializes it against the unsealed window.
- Expected: contract Q5/R96: drift means actual source/index/profile/permission drift of the ready record; contract N6 and docs: "failed refresh preserves A", "status/run of A validate A". A refresh in progress is not drift of A, and the role's ready assignment A is still the recorded one until `write_json`.
- Actual: while `_prepare` has the role's source parent unsealed, any `status` call returns `Refused(1,'drift')` for the still-ready generation A.
- Reproduction (`$S/p/test_probe2.py`: controlled runtime whose `prepare` calls `layout.status('review')` during `layout.refresh('review', b)`):
  - d5db56d: `STATUS_DURING_REFRESH [('ok', True)]`
  - a37308c: `STATUS_DURING_REFRESH [('refused', 1, 'drift')]`
- Instances: same window exists in `create` for a role being (re)created only when an older record exists, i.e. refresh; `run` takes admission first and gets `busy`, so only `status` (and any caller of `validate` outside admission) is affected. The coordinator polling status during a multi-minute refresh sees a false drift, which per docs is treated as "restore or retire/recreate" territory.

## H2-R4-L3-3 — behaviour-change — MINOR
A pre-child output-directory failure raised by the new r3 cleanup block drops the already-observed lock-probe receipt.

- Location: `tools/role_worktrees/execution.py:66-75` (`output.mkdir` failure branch raises `path_refusal(error)` outside the later `except (Refused,OSError)` that attaches `handle.lock_probe`; `:111-113` is where receipts are attached on the other paths).
- Expected: `docs/development.md` ("Acceptance copies observed receipts into its evidence even for nonzero refusal or launch outcomes") and `tools/role_worktrees/AGENTS.md` ("Acceptance retains observed refusal receipts even for nonzero outcomes"); contract R130 attempt-bound receipt. `accept()` reads `error.receipt` from the refusal.
- Actual: the lease helper has already published `handle.lock_probe` when the mkdir fails, but the resulting `Refused` has `receipt=None`, so acceptance records `lock_probe: None` for that role.
- Reproduction (`$S/p/test_probe3.py`: pool handle with `lock_probe=controlled_receipt(...)`, `Path.mkdir` of the run output raises EACCES):
  - a37308c: `RECEIPT 1 unavailable receipt_present= False`
- Instances: the same `Refused` is raised for ENAMETOOLONG (`unsupported_path`) at the same site. Before r3 the same failure was an unclassified `OSError` that also carried no receipt, so this is an incomplete correction rather than a new loss; limited impact because acceptance is incomplete on any nonzero outcome.

## Probes that found nothing
- `credential_token` r3 change (`\w` lookbehind plus NFC): compared old (d5db56d) and new over every code point U+0080..U+2FFFF in four templates (`Xpassword=x`, `XPASSWORD=x`, `--Xpassword=x`, `a Xpassword=x`). All differences are old True, new False, and only for categories Ll, Lm, Lo, Lt, Lu, Nd, Nl, No (letters/digits attached directly before an ASCII key). No punctuation, format, mark or space character changed. This is the decided R3-C3 design, not raised.
- Probe cost/order of the new `probe_path` calls: create probes before admission/initialize for an absent role, run probes before admission and after run-id/argv validation; no order inversion found.
- `path_boundary` on `Layout.state/validate/status/create/refresh/remove`, `run`, `accept`, `project`, `Config.load`, `write_json`: callers in `acceptance.accept` now record an `OSError` from a runner as a Refused result instead of aborting; CLI behaviour for non-ENAMETOOLONG OSError is unchanged (exit 1 `unavailable`). No consumer in the repo (`routing.py`, `manage_role_worktrees.py`, `accept_role_worktrees.py`) catches OSError from these calls.
- `_prepare` reordering (`parent.chmod` inside the try, `created` flag, reseal before validate): failure after `base.mkdir()` still cleans only the owned worktree; failure before it touches nothing beyond a possible reseal. No regression found.
- Case-alias logic (`case_aliases`, `keys` fold) on the case-insensitive host: unique folded keys guaranteed by `snapshot` collision refusal; no false refusal found for public links.

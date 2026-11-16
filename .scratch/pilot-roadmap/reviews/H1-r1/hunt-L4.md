# H1 review round 1 - lens L4 (contracts and drift) findings

Review head eb4b625, baseline 4403f6c. Findings: 4 (H1-R1-L4-1 MAJOR, H1-R1-L4-2 MAJOR, H1-R1-L4-3 MINOR, H1-R1-L4-4 MINOR).
Probes were read-only; synthetic repositories lived under the session scratchpad and were deleted. The real trust store was not touched.

## H1-R1-L4-1  registry-drift  MAJOR
Pytest terminal summaries containing `warning(s)` are classified `unparseable`, so a fully passing run can never be a valid full record and a failing run loses all Python counts.

- Where: `tools/h1/evidence.py:74-93` (`python_counts`; word list at line 81 is `passed|failed|errors?|skipped|xfailed|xpassed|deselected`; `PYTHON` tuple at line 9).
- Expected: contract R87 ("Terminal output includes xpassed/deselected/cancelled, warnings, no tests ... Parse framed terminal summaries ... supplemental counts per Q18") and AC9/R43 ("A failed child keeps its actual exit code and available counts"). Pytest itself emits `warning`/`warnings` as a summary category.
- Actual: any summary line with a warnings category returns `None`, state `unparseable`, all seven Python counts null. No test covers it (`git grep -i warning eb4b625 -- tests/test_h1_*.py tests/h1_support.py` has no match).
- Reproduction 1 (the real pytest emits this summary; command run from the repo root, temp test file outside the repo):
  `uv run --locked pytest -q --tb=short --maxfail=0 --continue-on-collection-errors -p no:cacheprovider --rootdir=<scratch>/pt <scratch>/pt/test_w.py | tail -1`
  output: `2 passed, 1 warning in 0.00s`
- Reproduction 2 (parser, literal output):
  ```
  '5 passed, 1 warning in 0.30s' -> None
  '5 passed, 2 warnings in 0.30s' -> None
  '1 failed, 4 passed, 3 warnings in 1.00s' -> None
  '1432 passed in 986.09s (0:16:26)' -> {'passed': 1432, 'failed': 0, ...}
  ```
- Reproduction 3 (`outcomes()` over a framed log with all seven stages, python tail `5 passed, 1 warning in 0.30s`, child exit 0), literal result:
  `({'python': {'passed': None, 'failed': None, 'errors': None, 'skipped': None, 'xfailed': None, 'xpassed': None, 'deselected': None}, 'node': {'pass': 4, 'fail': 0, 'cancelled': 0}}, {'python': 'unparseable', 'node': 'completed'}, False)`
  With python tail `1 failed, 4 passed, 3 warnings in 1.00s` and exit 1: python counts all None, state `unparseable`, valid True (failure evidence kept, counts lost).
  Consequence: `record()` returns `2 RECORD_INVALID` for a green suite as soon as one warning appears (`tools/h1/recording.py:245`, `valid = ... valid` from `outcomes`).
- Instances of the class (pytest summary tokens the consumer does not know): `warning`/`warnings` (shown above); also `rerun` and `N subtests passed` return None (`'1 passed, 1 rerun in 1s' -> None`, `'3 passed, 2 subtests passed in 0.1s' -> None`; plugin-dependent, lower likelihood).

## H1-R1-L4-2  registry-drift  MAJOR
CI supplies `github.event.before` as the baseline, which is the all-zero SHA on the first push of a new branch (and on tag pushes). The guard rejects it, so the shared check fails with INPUT_INVALID in CI for that event.

- Where: `.github/workflows/checks.yml:11,43-45` (`on: push:` for every branch; `SMI_CHECK_BASE: ${{ github.event.pull_request.base.sha || github.event.before }}`); consumer `tools/h1/git_inputs.py:56-58` (`resolve_base` / `commit`).
- Expected: contract Q11 / AC1 / R76: "CI must fetch the comparison history and provide a valid explicit baseline where needed". `docs/development.md` ("CI fetches history and supplies its event baseline").
- Actual: for push events with no previous commit (new branch, tag), GitHub documents `before` as 40 zeros (GitHub documented behavior; not reproducible locally). The guard then exits 2. A force-push whose `before` commit is not fetched fails the same way.
- Reproduction (the workflow value replaced by its zero-SHA case, run at the review head):
  ```
  $ SMI_CHECK_BASE=0000000000000000000000000000000000000000 uv run --locked python tools/check_test_integrity.py --head eb4b625
  comparison base=unresolved head=unresolved-head
  "<git>":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
  exit=2
  ```
  An empty value (e.g. any event with neither field) behaves the same: `"<base>":1: INPUT_INVALID`, exit 2 (Q12: present-but-empty base is invalid).
- Related drift in the same diagnostic: the remediation text is a single constant (`tools/h1/common.py:11`) so INPUT_INVALID (and APPROVAL_INVALID) tell the reader to "Restore the change or request exact product-owner approval", which cannot fix a bad baseline (AC6 asks for a remediation per violation).

## H1-R1-L4-3  doc-drift  MINOR
Documentation outside the H1 section states behavior or prerequisites the code at the head no longer has.

1. `docs/development.md:48` - "The shared check keeps its bounded failure output for routine local and CI verification." Code: `tools/check.py:95-96` runs pytest with `--maxfail=0 --continue-on-collection-errors` (no early stop), and `docs/development.md:10` (same file) says it "runs every collectable pytest test".
2. `README.md:30-34` (Verify) and `docs/user-guide.md:1010-1015` (25.1) list `uv sync --locked`, `check.py --static`, `check.py` with no `npm ci --prefix tools --ignore-scripts`. The guard needs the locked Acorn parser when a Node test file is in the comparison. AC12 requires the docs to state the command prerequisite; only `docs/development.md:7` and `tools/AGENTS.md` do.
   Reproduction (temporary clone of the review head in the scratchpad, no `tools/node_modules`, one commit appending a comment to `tests/client/api.test.mjs`):
   ```
   $ python3 tools/check_test_integrity.py --base HEAD~1 --head HEAD
   comparison base=eb4b625963974724f7671c232400782df043c35f head=3702badb9386f181059236e8ce885726f205415e
   "tests/client/api.test.mjs":1: INPUT_INVALID: Restore the change or request exact product-owner approval; agents cannot grant it.
   exit=2
   ```
   The diagnostic does not mention the missing parser install.
3. `docs/development.md:14` (CI paragraph) says CI "invokes this same command"; the workflow now also runs `npm ci --prefix tools` and sets `SMI_CHECK_BASE` (not stated there; the H1 section covers it).

## H1-R1-L4-4  doc-drift  MINOR
Documentation says diagnostic paths "escape terminal controls"; the renderer escapes only JSON controls (U+0000-U+001F, quote, backslash) and U+2028/U+2029, so DEL and C1 controls (U+007F, U+0080-U+009F, including 8-bit CSI U+009B) reach the terminal raw.

- Where: `tools/h1/common.py:27-29` (`Violation.render`, `json.dumps(..., ensure_ascii=False)` plus two replacements). Docs: `docs/development.md:216` ("Diagnostic paths are JSON quoted, retain exact Unicode/Git spelling and escape terminal controls"); contract Q09 ("escaped quotes, backslashes and control characters"), R73 ("no terminal control execution").
- Reproduction (literal, shown through `unicode_escape` so the raw bytes are visible):
  `Violation('tests/a\x9b[2Jb\x7f.py', 1, 'TEST_CHANGE').render()` ->
  `"tests/a\x9b[2Jb\x7f.py":1: TEST_CHANGE: Restore the change or request exact product-owner approval; agents cannot grant it.`
  (`\x9b` and `\x7f` are emitted as raw characters; ESC U+001B is escaped, which is the only control the tests cover.)
- Instances: DEL (U+007F) and U+0080-U+009F; the same renderer is used for guard diagnostics in `tools/check.py:52-53`, `tools/check_test_integrity.py:30-31`.

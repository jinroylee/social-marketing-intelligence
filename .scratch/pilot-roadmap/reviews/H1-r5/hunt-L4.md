# H1 round 5 — hunter L4 (contracts and drift)

Review head `7c72e7b` (product files last changed at `0b1cad3`). Scope: correction diff `aca807d..7c72e7b` plus the accepted classes across `4403f6c..7c72e7b`.
All probes ran against synthetic repositories built with `tests/h1_support.py::Repo` and `tools.h1.guard.inspect` from a scratch directory outside the repository. Nothing was written inside the repository except this file. No database, trust-store or provider access.

Two findings follow. Everything else I tried in the correction diff held (see "Probes that found nothing").

---

## H1-R5-L4-1 — doc-drift — MINOR

- **Location:** `docs/development.md:190` (line unchanged by H1). Code side: `.github/workflows/checks.yml:42` (`- run: npm ci --prefix tools --ignore-scripts`), `tools/package.json:1`, `tools/package-lock.json`.
- **Expected:** CLAUDE.md "Keep `docs/` aligned with the current implementation"; contract AC12 and catalog C4 row 1 (docs state the behaviour the code has).
- **Actual:** Line 190 says "CI installs the same version with pinned setup-node v7.1.0, without package-manager caching or npm dependencies." The H1 change added `npm ci --prefix tools --ignore-scripts` to the CI job (Acorn 8.15.0 is an npm dependency the guard cannot run without). The same file says the opposite at lines 7, 17 and 212, so the document contradicts itself. The "Client and API verification" command block that follows (lines 193-199: `node tools/check_client.mjs`, `tools/check.py --static`, `tools/check.py`) also omits the `npm ci` prerequisite that the guard needs when Node test sources are in the diff.
- **Reproduction:**
  ```
  $ git show 4403f6c:docs/development.md | grep -c "without package-manager caching or npm dependencies"
  1
  $ git grep -n "without package-manager caching or npm dependencies" 7c72e7b -- docs/development.md | cut -c1-60
  7c72e7b:docs/development.md:190:The shared command now requires Node.js 22 or newer and runs the actual catalog checker …
  $ git grep -n "npm ci" 7c72e7b -- .github/workflows/checks.yml
  7c72e7b:.github/workflows/checks.yml:42:      - run: npm ci --prefix tools --ignore-scripts
  ```
  The baseline had no `npm ci` step (`git show 4403f6c:.github/workflows/checks.yml` has none), so the sentence was true at baseline and became false in H1.
- **Instances of the class found in the range:** only `docs/development.md:190`.
  `implementation-roadmap/gap-analysis.md:31` ("tools/check.py runs no client checks") is also false, but it was already false at baseline `4403f6c` (baseline `tools/check.py` ran `check_client.mjs` and `node --test`), so it is PRE-EXISTING and not an H1 defect. I list it only so it is not mistaken for an H1 instance.
- **Not on the decided list.** H1-R1-C8 covered `development.md:48`, README and user-guide only.

---

## H1-R5-L4-2 — behaviour-change — MINOR

- **Location:** `tools/h1/events.py:32-33` (`Runner.run`: `while chunk := process.stdout.read(65536): self.write(chunk)`); same pattern at `tools/h1/recording.py:222` (`process.stdout.read(65536)`).
- **Expected:** REVIEW.md "Existing callers whose behaviour changed without the spec asking for it"; catalog C6 row 1 (each existing caller's result before and after). The baseline `tools/check.py` (`git show 4403f6c:tools/check.py`) ran every stage with `subprocess.run(command, cwd=root, check=False)`, so stdout/stderr were inherited and the local developer and the CI log saw lint, Node and pytest progress live. Neither the ticket (requirements 1-6) nor the contract (AC6, AC10, N6) asks for the shared check to withhold output until the child exits; N6 says "Stream log bytes", and AC6 says "The shared check preserves a nonzero guard result and its diagnostic".
- **Actual:** `BufferedReader.read(65536)` on a pipe blocks until 65536 bytes have accumulated or EOF. A `pytest -q` run prints only a few KB, so no pytest output reaches the terminal, the CI log or (in the recorder) the stored log file until the stage exits. The recorder reads `check.py`'s stdout with the same call, so there are two stacked delays. If the process is killed first (the 20-minute CI `timeout-minutes`, a cancelled job, SIGKILL), everything the child printed is lost, so a hung or too-slow run leaves no pytest progress in the log. Stderr is also merged into stdout (`stderr=subprocess.STDOUT`) for every stage except the preflight message, and pytest now sees a pipe rather than the caller's terminal.
- **Reproduction (live-ness):**
  ```
  # child prints "line i" at t=0,1,2,3 s with flush; Runner.run copies to sys.stdout.buffer
  $ .venv/bin/python p6.py
  [+4.1s] b'line 0\nline 1\nline 2\nline 3\n'
  ```
  All four lines arrive at +4.1 s, when the child exits, although line 0 was printed at +0 s.
- **Reproduction (loss on kill):**
  ```
  # child prints "progress i" every second for 30 s; runner killed after 5 s
  $ timeout -s KILL 5 .venv/bin/python p10.py; echo "exit=$?"
  exit=137
  ```
  Nothing was printed in the 5 seconds although the child had emitted five flushed lines. (Probe scripts are in the hunter scratchpad: `/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/177303a4-eb1f-43bf-88e1-1ecf9caa6e7b/scratchpad/p/p6.py`, `p10.py`; they call `tools.h1.events.Runner(None).run(...)` directly.)
- **Instances:** `tools/h1/events.py:33` (shared check, affects local and CI) and `tools/h1/recording.py:222` (recorder display and log writes).
- **Severity note:** MINOR because the final log and counts are complete and correct when the run finishes; the defect is the lost or delayed progress and the lost partial output on an abnormal end. A fix would be `read1()`/`os.read` instead of `read(n)`.
- **Not on the decided list.**

---

## Observations not filed (no breach shown)

- **CI budget.** `.github/workflows/checks.yml:13` sets `timeout-minutes: 20`, and `docs/development.md:190` says "CI permits twenty minutes". The check-record evidence measures the full pytest stage at 1195.40 s (19m55s; `reviews/H1-evidence/r4-fix/H1-r4-fix-pytest-full.log`), i.e. 4.6 s under 1200 s on the local machine. The other stages are small: in my runs ruff 0.08 s, `check_docs.py` 0.06 s, the guard 0.9 s, Node 0.08 s. No measurement of the CI runner exists, and checkout/`uv sync`/`npm ci` time is not measured, so no breach is demonstrated and I do not file one. For the record: the H1 test files are 833 tests and take about 240 s of that total (`H1-r4-fix-C1-after.log`: 835 passed in 239.74 s); the full-run time was 986 s at round 1 (`H1-r1-pytest-final.log`) and 1195 s now, so the margin is about 5 s. Any further H1 test growth or a slower runner would exceed the stated 20-minute limit. Finding 2 above would also hide the diagnosis of such a timeout.

## Probes that found nothing (all expected results held)

Node classification (R108/R109), 40 forms in `.mjs`/`.cjs`, across named/default/namespace/CJS imports:
interpolated and plain template titles, `'a'+'b'`, const title and const alias, `for (const n of [...])`, `[...].forEach(n=>…)` (arrow and function expression, extra `index` param), `function f(){}; test(f)`, const arrow callback, template title with `{skip:false}` (clean) and `{skip:true}` or unknown argument-1 options (SUPPRESSION_ADDED), unresolved `opts`/`c.name`/`makeTitle()`/`1`/tagged template/conditional first arguments (SUPPRESSION_ADDED), `describe(opts,…)`, `it(opts,…)`, `t.test(opts,…)`, `let` title, reassigned callback, shadowed const, const cycle, array with a spread or a non-string element, imported callback identifier, `mock.fn/method/getter/timers` including via `nt.mock` and `{mock}=require` (clean). A 60-step doubling alias chain resolves in 0.3 s (no exponential time). Earlier-round controls (R3-C1, R3-C2, R3-C3, R3-C9, R2-C4, R4-C2, R4-C3) re-probed: all as accepted.
Template members: cooked-escape `test[`sk\x69p`]`, `process[`ex\x69t`]`, destructured `{[`skip`]:om}=test`, `t[`runOnly`]`, `Object.assign` with template members; substitution templates stay clean (R105).
Python lambda defaults (R107): 45 placements (nested def/lambda, class body, comprehension, decorator argument, annotation, type-parameter bound/default, f-string, match subject/guard, with item, except type, dict/slice/star/await/for iterator, lambda inside a lambda default or body) — all refused TEST_CHANGE where the default calls `sys.exit`/alias/`os._exit`/`os.exec*`/`exit`/`quit`/`builtins.exit`; lambda body, bare `@sys.exit`, bare `metaclass=sys.exit` and helper-call defaults stay clean; explicit `@sys.exit()` and `metaclass=sys.exit()` refused. Walrus in a lambda default binds the enclosing scope correctly (baseline `base:=2` refused, function-local clean). No crash or spurious INPUT_INVALID.
Suppression markers (R105/C5), Python and Node: `type: ignore` and `pragma: no cover` with spacing variants after CJK, accented, ideographic-space and no prefix (flagged); after `x_` (clean); `type: ignored`, `pragma: no coverage`, `Type: Ignore`, `type: IGNORE`, `pragma no cover`, `xtype: ignore`, `typed: ignore` (clean); block and line JS comments after CJK (flagged). The Python lookaround and the JS `\b` agree on every case tried.
Docs against code: rule IDs (`tools/h1/common.py:9`) equal `docs/development.md` and `tools/AGENTS.md` lists; STARS tables equal the documented star-import tables; stage order `tools/h1/evidence.py:11` equals `tools/check.py`; Acorn 8.15.0 equal in `package.json`, `package-lock.json`, `parser.mjs`, docs; input limits 8 MiB / 32 MiB / depth 64 equal `common.py`/`guard.py`; protected-path list equals `git_inputs.py:143-157`; `--maxfail=0 --continue-on-collection-errors` equal in `tools/check.py:96`, `docs/development.md:279`, both roadmap gap-analysis files (template and rendered); no remaining `--maxfail=1` or "first failure" statement about the shared check; `tools/CLAUDE.md` and `tools/h1/CLAUDE.md` are relative symlinks to `AGENTS.md`; `docs/development.md` and `tools/h1/AGENTS.md` statements added in the correction (overload classifier, callback/title categories, lambda defaults, markers) match `js_names.mjs`, `parser.mjs`, `syntax.py`.
Focused regression run: `tests/test_h1_guard.py tests/test_h1_corrections.py tests/test_h1_round2.py tests/test_h1_round3.py tests/test_h1_round4.py` — `801 passed in 252.74s` (not the full suite).
Known fail-closed behaviour seen and not filed: a JS expression nested deeper than the recursive walker supports (about 3000 chained `+` terms, a 5000-long const alias chain) exits 2 `INPUT_INVALID`; this is the documented parser-resource refusal (Q10) and pre-existing in `walk`.

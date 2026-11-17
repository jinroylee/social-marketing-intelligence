# H2 round 2 — hunt L2 (hostile input)

Review head 688fe75 (product code last changed f196ac0; control checkout at 83606af has identical product files). Read-only.
Probes live in the scratchpad `/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/b8d833ad-563b-4d54-bdb8-79913fc39aeb/scratchpad/` (p1..p18.py, h.py, cfg.py); they import the real `tools.role_worktrees` code and build synthetic Git repos/layouts only in that directory. Run with `PYTHONDONTWRITEBYTECODE=1 <repo>/.venv/bin/python pN.py`.
Note: every `tools/role_worktrees/*.py` file is new since b662c7a, so "pre-existing" is not applicable; "regression" below means relative to 908266c (round-1 head).

## Probes that found nothing (kept so the lead does not repeat them)
- `read_json` (via `status`): empty, whitespace, BOM, 4300/4301/5000-digit and negative ints, `1e999`, `NaN`, `-Infinity`, 50k-digit float, 5000-digit exponent, depth 17 (value and key side), 70000-deep `[`, 20000-deep `{`, 65537 bytes, lone surrogates in value and key, duplicate and escaped-duplicate keys, invalid UTF-8, NUL, trailing garbage, two documents, top-level list/null, FIFO, directory — all exit 2 without traceback (p8, p9). Dangling symlink is covered under "not reported".
- CLI: `--run-id` empty, space, `é`, 65 chars, newline, full-width, Arabic-Indic digits, `x.y` all exit 2; 64 chars and `-x` pass (p6). Abbreviated `--run`, `--lay`, `--ro` exit 2; `--layout -- ...` exit 2. Surrogate-escaped argv (`--layout $'/tmp/\xff'`) exit 2. `accept_role_worktrees.py --bas` exit 2.
- Absent-role `run` exit 1 / `remove` exit 0 leave the layout directory untouched (`['layout.json']`) (p6).
- Containment aliasing (case alias, NFD vs NFC repo directory, `..`, trailing `./`) for holdout/external/layout root all exit 2; full-width alias is correctly distinct (p7, p10).
- Reader projection: NFC/NFD, `ß/ss`, `İ` vs `i̇`, Kelvin sign, long-s, final sigma, ligature, directory case, file/dir name collisions all exit 2; cafe/café/caféine, Aster/Ａｓｔｅｒ, ガ/ｶﾞ, `İ`/`i`, `-term`/`not term`/`without term`, one-space/`!!!`/emoji names all retained (p17). `.ENV`, `.Env.local`, `.env.d/`, `ANSWERS`, `İssues` and mixed-case pilot paths are excluded (p3). Symlink walk: targets into `.env`, `.ENV`, `d/.env`, through a directory link, `answers`, `ANSWERS`, NFD alias, non-UTF-8, NUL, empty, self, 2-cycle, backslash, newline, 60000-component target, `../..` escape all refused with `unsafe_link`; `d/`, `d//ok`, `./d/./ok`, CJK target accepted (p4). Self-growing link on a 20000-file tree: 9.4 s, quadratic but the real tree (1737 paths) is not affected (p5b).
- The real repository at HEAD projects for implementor (1737 paths, `.env.example` visible), review (627) and validator (622) without refusal; no private path or `.env*` file visible to readers (p16).
- Database connection-key parsing and receipt validation: read only; no reachable crash found.

## Findings

### H2-R2-L2-1 — hostile-input / regression — MAJOR
`tools/role_worktrees/model.py:85-92` (`credential_token`), used by `tools/role_worktrees/execution.py:44` and `model.py:100,210`.

Expected: AC13 "never ... accepts secret values as command arguments"; R101/G14 "Credential-looking token passed as metadata/extra argv -> Exit 2 fixed sanitized diagnostic; no launch". Round 1 (C16) asked for the screen to widen, not narrow. At 908266c the screen was `'postgresql://' in a or 'postgres://' in a or re.search(r'\bpassword\s*=', a, re.I)`.

Actual: the replacement only recognises `password=` when it is at the start of a `/`-separated part (after optional `-`/`--`) or is the whole `--password` option. Any libpq keyword string with the password after another key, or any `--opt=password=...`, now passes and the child is launched (exit 1 `absent` in the probe is the next gate, i.e. the argument was accepted). Old code rejected all of these.

Reproduction (`p2.py`, stub layout whose `state()` returns None, so exit 2 = screen rejected, exit 1 absent = screen accepted):
```
['pytest','--dsn','host=localhost password=s3cret']        -> exit 1 absent      (908266c: exit 2)
['pytest','--dsn=host=localhost user=u password=s3cret']   -> exit 1 absent      (908266c: exit 2)
['pytest','--dsn','password=s3cret']                       -> exit 2 invalid_input
['pytest','postgresql://u:p@h/d']                          -> exit 2 invalid_input
```
Direct (`p1.py`, `p18.py`; new vs 908266c regex):
```
'host=localhost password=s3cret'        new=False old=True
'dbname=x user=y password=z'            new=False old=True
'?user=a&password=s'                    new=False old=True
'a;password=x'                          new=False old=True
'x password = y'                        new=False old=True
'--dsn=host=h password=x'               new=False old=True
'--dsn=password=s3cret'                 False
'--conninfo=user=u password=s3cret'     False
'SMI_TEST_DATABASE_URL=host=h password=s3cret'  False
```
All instances of the class: every call site of `credential_token` — `execution.run` argv (line 44), `absolute()` (layout/holdout/external/state paths, `model.py:100`), `Config.load` required/optional input paths (`model.py:210`). Same weakness at each; only the argv site is security-relevant.
Also unmatched (spelling gaps, same class as decided C16, listed for completeness): `postgresql+pg8000://u:p@h/d`, `postgresql+psycopg_async://...`, `postgresql+psycopg3://...`, `--passwd=x`, `--pwd=x`. The `postgres://` lookbehind also makes `xpostgres://h` and `_postgres://h` pass, which is intended.
New evidence vs decided C16: C16 was accepted for missed spellings and pytest-id false matches; this is a regression that stops rejecting the keyword-DSN form (the form `psycopg.conninfo` itself documents) that 908266c rejected.

### H2-R2-L2-2 — hostile-input — MINOR
`tools/role_worktrees/projection.py:102` (`text = blob(config.repo, tree[path]).decode('utf-8')`) and `tools/role_worktrees/projection.py:155-156` (`signature`).

Expected: R126/AC15 — a candidate that cannot be published is refused with a fixed class and, for document problems, the source document named; parser problems exit 2 or a named exit-1 refusal, never an unclassified exception (REVIEW.md: "parsers and CLI that crash").
Actual: a tracked durable document (`docs/*.md`, `README.md`, `GLOSSARY.md`, `AGENTS.md`) that is not valid UTF-8 makes `project()` raise a bare `UnicodeDecodeError`; the CLI's catch-all turns it into `{"status":"unavailable","code":1}` with no document name. The symlink branch of the same function converts the same error to `unsafe_link`, so the inconsistency is within one function.
Reproduction (`p11.py`, `p12.py`):
```
project(...) with docs/a.md = b'caf\xe9 [x](b.md)\n'  -> EXC UnicodeDecodeError 'utf-8' codec can't decode byte 0xe9 ...
CLI: create --role review --sha <that commit>          -> (1, '', '{"origin":"tool","status":"unavailable","code":1}')
```
Instances in the same class: (a) the doc decode above; (b) `signature()` encodes `p+':'...` with `.encode()`; a tracked file name that is not valid UTF-8 (Linux; macOS cannot check it out) passes `snapshot`/`excluded`/`project` and then raises `UnicodeEncodeError` (`p14.py`: `project ok ['README.md', 'src/caf\udce9.txt']` then `signature EXC UnicodeEncodeError`). `Layout._prepare` catches only `(Refused, OSError)` (`layout.py:156`), so this error, raised after `materialize`, bypasses the cleanup branch and leaves a registered generation worktree with no state record (`p15.py`, error injected at the same call with the same exception type):
```
EXC UnicodeEncodeError
registered worktrees besides control: 1
state record: False
generation dirs: ['df713c8e73f448e1a66a714d2fbaa67d']
```
`Layout.validate` calls `signature` too, so `status`/`run` of a ready role would raise the same way after such a refresh. The real tracked tree has no non-ASCII-invalid names (1737 paths checked), so reachability is limited to hostile or future candidates.

### H2-R2-L2-3 — hostile-input — MINOR
`tools/role_worktrees/model.py:108-110` (`absolute`, `except OSError as error: raise Refused(1 if error.errno==errno.ENAMETOOLONG else 2, 'invalid_input')`).

Expected: R24/AC15 — invalid input emits exit 2; exit 1 is "operational refusal". Status and code must agree.
Actual: an over-long path (component > 255 bytes, or total over the OS limit) gives status `invalid_input` with exit code 1, self-contradicting; every other malformed path gives exit 2. Callers that branch on 1 vs 2 (R24: "only 0 is success", numeric exit preserved) treat a permanent input error as retryable.
Reproduction (`p7.py`, `accept_role_worktrees.py`):
```
holdout = <base>/<200 chars>/.../ (30 levels)      -> 1  {"origin": "tool", "status": "invalid_input", "code": 1}
holdout = <base>/<300-char component>              -> 1  {"origin": "tool", "status": "invalid_input", "code": 1}
external input = <300-char component>              -> 1  {"origin": "tool", "status": "invalid_input", "code": 1}
accept_role_worktrees.py --layout /d/d/... (3000)  -> {"code": 1, "status": "acceptance_incomplete", "reason": "invalid_input"}  exit 1
(compare: holdout under a regular file             -> 2  invalid_input)
```
Instances: `--layout`, `holdout`, `roles_file`, `external` entries and all `state['paths']` values — every `absolute()` caller. No contract row, test or doc states the long-path exit; searched contract, spec, constraints and `tests/test_role_worktrees*.py` for ENAMETOOLONG/long path with no match, so this is an undocumented choice that contradicts R24.

### H2-R2-L2-4 — hostile-input / text-unicode — MINOR (class decided as H2-R1-C20; new evidence only)
`tools/role_worktrees/projection.py:20,39` (`VOTE_FILES`, the `reviews/` rule).

Expected: spec/contract "earlier votes" excluded from every reader; R83 "forbidden siblings absent; forbidden selection exits 2". Decided C20 accepted that the rule matched three basenames only; the correction widened it to four basenames plus a `votes` directory component.
Actual: the rule is still a finite basename list, so vote artifacts with any other basename or extension are selectable and published. Reproduction (`p3.py`; selecting the path as a required input):
```
reviews/H2/vote-hunter.md        OK  (selected, visible)
reviews/H2/voter-1.md            OK
reviews/H2/votes-L1.md           OK
reviews/H2/validator-votes.md    OK
reviews/H2/claude-vote.md        OK
reviews/H2/votes.json            OK
reviews/H2/Votes/a.md            REFUSED (2, 'excluded_selection')   (directory form works)
reviews/H2/Claude-Votes.md       REFUSED (2, 'excluded_selection')   (case fold works)
```
What is new vs C20: the fix still leaves the same class open for five shapes (singular `vote`, `<x>-votes`, `votes.<other ext>`, `voter-*`). Real tracked names so far are `claude-votes.md`, `validator-vote.md`, `votes/<id>-claude-<n>.md`, so exposure depends on future naming; reviews/ is default-deny and only an explicit selection can hit this.

## Not reported (below the evidence bar)
- Doc-link regex false/missed matches (`b.md?x=1`, `b.md "t"`, `b(1).md`, ` b.md`) — decided C13 REJECT.
- `status` on a layout whose `layout.json` is a dangling symlink prints `present:false` exit 0 while `create` exits 2 for the same file — rare, no contract row.
- Quadratic symlink walk on 20000-file trees — measured 9.4 s, not near the real repository size.
- Echo of up to unbounded link-target text in `missing_document_target.path` — JSON-escaped, no secret content, contract R126 asks for the target.

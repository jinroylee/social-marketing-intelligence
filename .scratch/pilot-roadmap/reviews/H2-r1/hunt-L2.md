# H2 review round 1, lens L2 (hostile input): findings

Head 908266c, range b662c7a..908266c (product files only). All files under tools/role_worktrees/ are new in the range, so none of the findings is PRE-EXISTING.
Probes live outside the repo in the scratchpad folder `.../scratchpad/l2/` (common.py, p1.py ... p16.py). They use temporary repositories, the controlled `Prepared` runtime port, no real database, no real layout. Run as `uv run --locked --project <repo> python pN.py`.
Common fixture (common.py) mirrors tests/test_role_worktrees.py `fixture` (synthetic Repo + layout.json with the three roles).

Summary: 10 findings (3 MAJOR on real-repo / containment, others MAJOR/MINOR).

---

## H2-R1-L2-1  [hostile-input / text-unicode]  MAJOR
Writer (implementor) create refuses every revision that tracks any `.env*` file, including the real `.env.example`.
- Location: tools/role_worktrees/projection.py:74-76 (`project`, implementor branch) fed by `excluded()` -> `secret_path` at projection.py:32-33.
- Expected: contract round-0 Q3 "Writer secret handling stays unchanged except no tool import/copy of secret files"; R35/AC2 "Create implementor ... Writer is on integration/pilot-roadmap at A"; spec requirement 1 (create the implementor worktree). Q17 refuses writer revisions only for tracked historical holdout entries. R51 (tracked `.env` sentinels) is a reader row.
- Actual: any tracked path whose component starts with `.env` (or credentials.json, auth.json, id_rsa ...) raises `Refused(1,'excluded_revision')` for the writer. The real repository tracks `.env.example` at the root (also at b662c7a), so a real `create --role implementor` can never succeed.
- Reproduction (p4.py, read-only projection against the real repo objects):
  ```
  908266c implementor ('Refused', 1, 'excluded_revision')
  b662c7a implementor ('Refused', 1, 'excluded_revision')
  ```
  and p6.py (temp repo with a tracked `.env.example`, branch tip == SHA):
  ```
  writer ('Refused', 1, 'excluded_revision')
  review ('ok', {'role': 'review', 'present': True, 'ready': True, ...})
  ```
- No test covers a writer revision with a `.env*` entry (tests/test_role_worktrees.py `.env` hits are reader rows only).
- Other instances: same refusal for any tracked `auth.json`, `credentials.json`, `id_rsa`, `id_ed25519` at any depth in a writer revision (same code path).

## H2-R1-L2-2  [hostile-input]  MAJOR
Reader create/refresh refuses (exit 2 `unsafe_link`) any visible symlink that points at an in-tree directory. The real repo tracks one.
- Location: projection.py:120-130 (`project`, "Resolve included symlinks" loop): `if target not in visible or excluded(...): raise Refused(2,'unsafe_link')`; `visible` holds blob paths only, never directories.
- Expected: contract visibility profile "tracked public files ... remain included subject to ... safe links"; AC5/AC6 "Source, tests, tools and durable docs needed by the shared check remain available"; N6 "symlink targets ... match that commit". A relative symlink to a directory inside the tree is a safe link.
- Actual: `.claude/skills/frontend-design -> ../../.agents/skills/frontend-design` (mode 120000, tracked at 908266c and b662c7a; target directory is tracked with 2 files). The target resolves to `.agents/skills/frontend-design`, a directory, so it is not in `visible` and the whole publication is refused.
- Reproduction (p14.py, temp repo with `.agents/skills/x/SKILL.md` and symlink `.claude/skills/x -> ../../.agents/skills/x`):
  ```
  review w/ dir symlink ('Refused', 2, 'unsafe_link')
  writer w/ dir symlink ('ok', ...)
  ```
  Together with L2-3 below, review and validator creation on the real head cannot succeed. (A raw reader create on real head currently stops earlier, at L2-3's real-doc instance; this symlink is the next blocker.)
- Also: a non-UTF-8 symlink blob raises raw `UnicodeDecodeError` at projection.py:125 (see L2-3 for the exit class).

## H2-R1-L2-3  [text-unicode / hostile-input]  MAJOR
Durable-doc link extraction (`re.findall(r'\]\(([^)]+)\)')`) yields false matches and missed matches, and each one refuses reader publication.
- Location: projection.py:99-118 (link scan), 101 (`.decode('utf-8')`).
- Expected: contract visibility profile / Docs prerequisites (AC6): "pinned tracked targets of local durable-document links"; refusal is for "missing or fixed-excluded targets". Text that is not a local link, or a valid link, must not be a missing target.
- Actual, probe p7.py (each case is one doc `docs/a.md`; `Refused(1,'missing_document_target')` unless noted):
  | doc text | result |
  | `[x](b.md "Title")` (valid Markdown title) | Refused 1 missing_document_target |
  | `[x](b_(1).md)` (parentheses in target) | Refused 1 |
  | fenced code block containing `[x](nonexistent.md)` | Refused 1 (code, not a link) |
  | inline code `` `[text](path)` `` | Refused 1 (code, not a link) |
  | `[x](/docs/b.md)` (root-absolute) | Refused 1 |
  | `[x](b.md?plain=1)` | Refused 1 |
  | `[x](b.md` newline `)` | Refused 1 |
  | `[x](B.md)` where tree has `b.md` | Refused 1 |
  | link spelled NFD (`cafe`+U+0301) to a tree path stored NFC (git precomposeunicode) | Refused 1 |
  | doc with invalid UTF-8 bytes | raw `UnicodeDecodeError` -> CLI exit 1 `unavailable` (not a classed refusal, not exit 2) |
  Control cases that pass: plain link, `<my file.md>`, CJK names, percent-encoded CJK, link to a directory, link to `../`.
- Real-repo instance (p5.py, same logic over 908266c): `docs/adr/0024-governed-literal-retrieval.md` links to `../../.scratch/pilot-roadmap/implementor/S07-r2-benchmark.json` (fixed-excluded), so `project(review|validator)` at the real head returns `('Refused', 1, 'missing_document_target')` (p4.py). That specific refusal follows the contract's rule; it is listed as the real-head consequence, not as a defect by itself.
- Note: the rest of the module compares paths with NFC plus casefold; the link resolution alone is exact-byte, so accents and case are missed matches in this one stage.

## H2-R1-L2-4  [hostile-input]  MAJOR
Containment checks are lexical and case-sensitive; a case alias of the control checkout, layout root or an input path defeats them on a case-insensitive filesystem (macOS APFS default, the operator platform).
- Location: model.py:99-100 (`overlap`), model.py:154 (root vs registered worktrees), model.py:163 (holdout vs root and worktrees), model.py:191 (`external.is_relative_to(w)`).
- Expected: AC7/AC8/R15 "holdout root is inside review, validator, implementor or the control checkout -> exit 2"; R14 "an alias of an occupied managed path refuses"; Q13 "Reject ... overlapping/symlinked placements with exit 2"; AC14 "overlapping roots".
- Actual (p12.py, p13.py on this machine, where `Path(str(repo).upper()).exists()` is True):
  ```
  holdout=LAYOUT-ROOT case alias           ('ok', <Layout>)      # exact spelling -> Refused 2
  holdout=repo case alias                  ('ok', <Layout>)      # exact spelling -> Refused 2
  root case-alias inside repo              ('ok', Config(root=.../REPO/lay ...))   # exact -> Refused 2
  external input inside repo, case alias   ('ok', Config(...))                     # exact -> Refused 2
  ```
  So a holdout directory, layout root/state/outputs, or an external input can be placed inside the control checkout (or the layout root) by changing the case of one path component; later steps (state paths compared as strings, git worktree registration) then disagree on identity.
- Other instances of the class: NFC/NFD aliasing of the same directory on APFS goes through the same string comparisons (not separately probed).

## H2-R1-L2-5  [hostile-input]  MAJOR
A credential-looking token in optional input metadata is accepted, persisted in the layout config and echoed by `status`; the same token in `required` exits 1 instead of 2.
- Location: model.py:171-178 (`Config.load`, inputs entries only check shape, relative form and control characters); layout.py `status` returns `inputs` verbatim.
- Expected: R101/G14 "Credential-looking token passed as metadata/extra argv -> Exit 2 fixed sanitized diagnostic; token absent from output/state"; AC13 "never ... includes them in its own output/errors"; Constraints "Invalid metadata is exit 2 even if it resembles a DSN" (contract CLI secrecy bullet). `absolute()` applies the `postgresql://`/`password=` test to path metadata but the inputs lists skip it.
- Actual (p1.py):
  ```
  optional ('ok', {... 'inputs': {'optional': ['password=hunter2'], ...}})
  status inputs {'required': [...], 'optional': ['password=hunter2'], 'external': []}
  required ('Refused', 1, 'missing_input')
  ```
  The token is emitted in status (and in the routing handoff, which copies `status['inputs']`).
- Related: `label`/`credential_env` are regex-limited, so only inputs lists (and roles.json string fields echoed through `status['terminal']`) are unchecked.

## H2-R1-L2-6  [hostile-input / text-unicode]  MINOR
Argv credential screen uses `\bpassword\s*=`, which does not match when `password` is preceded by a word character, and is case-sensitive for URI schemes; it also matches non-credential text.
- Location: execution.py:43 (also model.py:82-90 `absolute`, same regex).
- Expected: R101 "Credential-looking token passed as ... extra argv -> Exit 2 ... no launch".
- Actual (p10.py; REJECTED means exit 2, otherwise validation was passed and the run proceeded to the next step, here `absent`):
  ```
  'PGPASSWORD=x'      passed validation
  'DB_PASSWORD=x'     passed validation
  'my_password=x'     passed validation
  'PostgreSQL://u:pw@localhost/db'  passed validation
  'postgresql+psycopg://u:pw@localhost/db' passed validation
  'tests/test_x.py::test[password=1]'  REJECTED(2)   (false match on an ordinary pytest id)
  ```
  `\b` is a non-boundary between `G`/`_` and `P`, so the common `PGPASSWORD=`/`*_PASSWORD=` argv forms are not caught.

## H2-R1-L2-7  [hostile-input]  MAJOR
An explicit empty `--run-id ''` is silently replaced by a generated id instead of being refused.
- Location: cli.py:46 (`args.run_id or uuid.uuid4().hex`).
- Expected: REVIEW.md "Explicit user input silently dropped or overridden by derived or default behaviour"; execution.run validates run_id (`[A-Za-z0-9_-]{1,64}`, exit 2); contract Q14 "dispatch/wait agree on the exact new completion path and matching generation/dispatch identity". `--sha ''`, `--layout ''` are refused with exit 2, so this is the one empty explicit flag that is overridden.
- Reproduction (p9.py, `cli.run` replaced by a recorder):
  ```
  '' rc 0 run_id passed: ['eeebe9e47cd54b8884efc7116bbe39cc']
  'ok-id' rc 0 run_id passed: ['ok-id']
  ```
  A coordinator script that passes `--run-id "$UNSET"` gets a run under a random output directory and polls the wrong completion path.

## H2-R1-L2-8  [hostile-input]  MINOR
Lone surrogates in string metadata (JSON escape `\ud800`) escape as `UnicodeEncodeError`, giving exit 1 `unavailable` instead of exit 2 `invalid_input`.
- Location: model.py:82-96 (`absolute` catches only OSError/RuntimeError around `lstat`); reached for `holdout`, `repo`, `roles_file`, `inputs.*.external`.
- Expected: Q11/R104/AC15 "invalid ... wrong shapes ... exit 2 and no traceback"; "Invalid metadata exits 2".
- Reproduction (p2.py, CLI `status`):
  ```
  surrogate holdout (1, '', '{"origin":"tool","status":"unavailable","code":1}')
  repo          (1, ...unavailable...)
  roles_file    (1, ...unavailable...)
  external      (1, ...unavailable...)
  ```
  No traceback and no value echo; only the exit class is wrong. Library callers of `Config.load` see a raw `UnicodeEncodeError` (p1.py).

## H2-R1-L2-9  [hostile-input]  MINOR
A named pipe at `layout.json` makes every command (status, create, ...) hang forever.
- Location: model.py:51 (`os.open(path, os.O_RDONLY | os.O_NOFOLLOW)` blocks on a FIFO before the `S_ISREG` check at the next lines); cli.py:34 (`exists()` precedes it).
- Expected: Q12 "regular non-symlink file", R11 invalid/empty state -> exit 2; no hang.
- Reproduction: `mkfifo <dir>/layout.json; timeout 8 python tools/manage_role_worktrees.py status --layout <dir> --role review; echo rc=$?` -> `rc=124` (no output, killed by timeout).
- Same helper reads `state/<role>.json` and `roles.json`; a FIFO there hangs the same way (`O_NONBLOCK` before fstat would avoid it).

## H2-R1-L2-10  [text-unicode / hostile-input]  MINOR
Earlier-vote exclusion matches three basenames only, so other earlier vote files can be selected into a reader.
- Location: projection.py:38 (`name in {'claude-votes.md','validator-vote.md','votes.md'}`).
- Expected: contract profile "interrupted reviews, earlier votes and other role lessons override selection"; Q1/R83 "forbidden siblings absent".
- Actual (p15.py, p16.py): the repo's own earlier vote files `.scratch/pilot-roadmap/reviews/H1-r4/votes/C1-claude-1.md` (and any other file under a `votes/` directory, or a name like `vote-validator.md`) are not excluded; selecting one as a required input publishes it:
  ```
  reviews/H1-r4/votes/C1-claude-1.md False
  reviews/H2-r0/vote-validator.md False
  earlier vote visible in review tree: True | sibling claude-votes.md visible: False
  ```
  Default-deny hides them unless selected, so exposure needs an explicit selection by the layout author, which the override rule is meant to block.

---

## Probes that found nothing (all ran against the real code)
- JSON boundaries (p3.py): depth 16 accepted, 17 refused; 32768-deep arrays and objects refused (no RecursionError escape); 4,300 vs 4,301-digit integer, 1e999, 60k-digit float, NaN, trailing garbage, empty, BOM, invalid UTF-8, raw NUL, duplicate key via escape (`"a"` vs `"a"`) all exit 2 without traceback.
- CLI flags (p9.py): `--rol`, `--sh`, `--he` exit 2; `-h` exit 0 (R34).
- Casefold/NFC comparison (p8.py): single-character partitions identical to canonical caseless matching across Latin/Greek/Cyrillic/CJK ranges; only exotic Greek sequences with U+0345 plus extra marks differ from NFD(casefold(NFD)), which is outside the spec's finite NFC/casefold rule and irrelevant to the ASCII private names.
- Database parameters (p11.py): multi-host, `hostaddr`, `service`, `passfile`, `options`, `sslmode!=disable`, `host=@/abstract`, duplicate-host tricks, remote and URI `?host=` overrides all refuse; noted without a finding: fullwidth-digit port passes the `isdigit` test (fails later at connect, exit 1), `connect_timeout=0/abc/-1` accepted (libpq treats 0/negative as no timeout).
- NFC/NFD/casefold collisions at snapshot (R120-R122 style) and links with CJK/percent-encoding behave per contract.
- Writer-only paths: `--sha` forms (uppercase, short, option-looking, tree object) exit 2/1 per R13.

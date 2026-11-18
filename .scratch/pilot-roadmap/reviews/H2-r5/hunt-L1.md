# H2 round 5, hunter L1 (spec intent), review head be6db2c

One candidate finding. Lens question: does the code do what the spec objective and each acceptance criterion require?

## H2-R5-L1-1 — Credential screen lets `password=` through when it follows an unbalanced bracket, against the round-4 documented boundary

- Class: hostile-input (credential-screen class, accepted in rounds 1-4), doc-drift
- Severity: MINOR (wrong result on a rare reachable input; the documentation also misstates the behaviour)
- Location: `tools/role_worktrees/model.py:114-115` (`credential_token`: the `re.sub(r'\[[^\[\]]*\]','',value)` strip and the `(?<![A-Za-z0-9_\[\]-])` lookbehind). Consumers: `tools/role_worktrees/cli.py:40` (run argv), `tools/role_worktrees/execution.py` (run argv screen), `model.py` `absolute()` (layout/state/path inputs) and `Config.load` (`inputs.required`/`optional` paths).
- Expected:
  - Contract R101/G14 and AC13/AC15: a credential-looking token passed as metadata or extra argv exits 2 with a fixed diagnostic. The finite screen covers `password` assignments and options ending in password at argv/path boundaries.
  - `docs/development.md:326` (added in the round-4 correction): "Literal bracketed ID/name spans preserve their contents across scripts; supported credential forms outside those spans remain screened." `tools/role_worktrees/AGENTS.md` carries the same boundary.
  - Only a balanced bracket span is a literal pytest-ID span.
- Actual:
  - The round-4 fix strips only balanced `[...]` spans.
  - The lookbehind still excludes `[` and `]` as the character before the assignment name.
  - A `password=` assignment immediately after an unclosed `[` or a stray `]` is therefore not screened, although it is outside any bracketed span.
  - Pre-existing: the `[`/`]` lookbehind exclusion is present in the a37308c code. The r4 doc sentence promising screening outside spans is new at be6db2c, and the r4 strip leaves the unbalanced case uncovered.
- Reproduction (literal output):

```
$ uv run --locked python - <<'EOF'
import sys;sys.path.insert(0,'.')
from tools.role_worktrees.model import credential_token as c
for t in ['password=x','x]password=x',']password=x','[password=x','--opt=[password=x','a]--password=x','test[a]]password=x','x]PGPASSWORD=y','tests/test_x.py::test[password=1]']:
    print(repr(t),c(t))
EOF
'password=x' True
'x]password=x' False
']password=x' False
'[password=x' False
'--opt=[password=x' False
'a]--password=x' False
'test[a]]password=x' False
'x]PGPASSWORD=y' False
'tests/test_x.py::test[password=1]' False

$ for t in 'password=x' ']password=x' '[password=x'; do uv run --locked python tools/manage_role_worktrees.py run --layout <scratch>/nolayout --role review -- cmd "$t"; echo "rc=$? token=$t"; done
{"origin": "tool", "status": "invalid_input", "code": 2}
rc=2 token=password=x
{"origin": "tool", "status": "unavailable", "code": 1}
rc=1 token=]password=x
{"origin": "tool", "status": "unavailable", "code": 1}
rc=1 token=[password=x
```

  The unscreened tokens pass the syntax screen (exit 1 comes from the missing layout, so they reach the resource check). The same function used as a path screen:

```
absolute('<scratch>/nosuch/password=1')   -> Refused 2 invalid_input
absolute('<scratch>/nosuch/]password=1')  -> accepted
absolute('<scratch>/nosuch/[password=1')  -> accepted
```

- All instances: every `credential_token` consumer shares the single function, so the instance list is the same for run argv (cli and execution), `absolute()` (layout root, state/path inputs) and `inputs.required`/`optional` paths. The tokens that slip through are those where `password=`, `--password=` or `PGPASSWORD=` follows an unbalanced `[` or `]`, or a `]` left after the balanced-span strip (`test[a]]password=x`).
- Decided-list relation: related to H2-R1-C16, H2-R2-C1, H2-R3-C3 and H2-R4-C1, all credential-screen narrowing. New evidence: the unbalanced-bracket residue is not covered by the r4 fix or its tests (`tests/test_role_worktrees_round4.py`, `test_C1_bracket_and_word_controls` and `test_unicode_attached_password_assignments_refused`, cover only balanced brackets and Unicode attachment).
- Suggested direction (not required): drop `\[\]` from the lookbehind now that balanced spans are stripped, so an unbalanced bracket no longer hides an assignment, while `test[password=1]` stays safe through the existing strip.

## Probes run and checked (no candidate)

All probe scripts are in `/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/3aea4c7b-5a77-4e80-8874-47bccbf49bce/scratchpad/L1/`.

- `p1.py`: ran `projection.project` for implementor, review and validator at be6db2c against the real repository (metadata and docs blobs only, no worktree created). Readers are refused nowhere and see the spec, contracts, REVIEW.md, lenses, templates and exact role lessons. Only `.env.example` is hidden outside `.scratch`. The writer sees the full tree. AC5/AC6 and the R126 real-candidate case hold.
- `test_probe1.py`: a real 3-second managed child through `execution.run` on a synthetic layout. Concurrent calls returned: status of the running role ok with ready=True (stable); refresh, remove, a second run and create on the running role exit 1 `busy`; status of the other role ok. `cli status` exited 0 during the run and the run finished with code 0. R136 stable-run, lifecycle contention and other-role independence behave as specified.
- `flockrace.py`: tried to break the `stable_source` EX to SH `flock` conversion on Darwin: 3,995,332 conversions against a contender with 3,264,130 EX|NB acquisitions, 0 conversion failures. The conversion is atomic here; no race finding.
- Read the full correction diff `a37308c..be6db2c` (cli, execution, layout, model, projection, docs, AGENTS.md). Checked against R135/R136, constraints 35/36 and the AC1/AC14/AC15 text: argument syntax precedes layout access, status admission coordination, receipt retention, NUL link refusal and host-link traversal order. Docs and AGENTS.md statements match the code; the only mismatch is the credential-screen sentence above.
- Mapped each AC1-AC20 and the R-row classes to code paths in `tools/role_worktrees/*`. Nothing absent or read narrowly beyond the finding above. Pending-by-contract items (acceptance run, activation, provisioning, human approval) were not treated as findings.

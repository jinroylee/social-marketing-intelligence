# H2 round 3 — independent validator vote

Review head: `d5db56dfa082302bc8119bc1d955c421eca7b338` (product last changed at `333726c`). Control HEAD during validation: `282e94f67cae446b8cd7462b05281a0fae03aec0`; `git diff d5db56d -- tools/role_worktrees tests/test_role_worktrees.py tests/test_role_worktrees_round2.py docs/development.md` was empty. The reviewed implementation therefore matches the requested head.

**Votes: REAL 5, NOT REAL 1, PRODUCT DECISION 0.** Severity of real findings: MAJOR 1, MINOR 4. Each candidate was independently reproduced. Only the stated new claims were judged; previous decisions were not reopened.

The supplied check record is valid and failed at the expected protected-file guard, with Python/Node not_run. Per the ticket, no full suite was run. All probes below used temporary synthetic repositories, the existing controlled `Prepared` runtime, and no database connections. No real holdout, credentials, trust store or prohibited review material was accessed. Temporary repositories were removed. No product files were edited.

## C1 — REAL / MAJOR / own_repro=true

Location: `tools/role_worktrees/projection.py:73–97`; create, refresh and status all use this resolver. AC8 forbids a writer link into the external holdout; the new claim is alias bypass of the already-decided exact-target refusal.

Own reproduction: run the shared probe below with `c1`. A test-owned empty reserved directory makes `samefile` establish actual directory identity without reading any contents. Literal output:

```text
C1 exact REFUSE 1 excluded_revision
C1 case ACCEPT same_directory=True
C1 host-alias ACCEPT same_directory=True
```

The lexical comparison does not recognize filesystem case aliases or `/var` versus `/private/var`. The same resolver's exact-key lookup also warrants controls for tracked link chains. This is an ordinary revision accepted by writer create, not a deliberate permission or Git-administration escape. MAJOR: a reachable alias defeats the specified refusal. No confidentiality claim is needed.

**CORRECTION INSTRUCTION:** Reject tracked writer symlinks resolving to the configured external holdout or descendants under supported host aliases, while never opening holdout contents. Commit regression `test_writer_holdout_aliases_refuse_before_publication` first: temporary repo, reserved empty synthetic target, exact spelling, case alias on a case-insensitive host, existing-ancestor alias and `/var` alias where supported; create and refresh must refuse `(1, excluded_revision)` without changing source/state/registration. Add a status control using a committed writer link and controls for absolute/relative targets, descendants, tracked directory/link chains, dot segments and Unicode normalization supported by the host. Public and unrelated outside links retain their existing behavior. Scope: writer link resolution and its three consumers, tests and matching docs; do not change reader visibility, real holdout contents or the threat boundary.

## C2 — REAL / MINOR / own_repro=true

Locations: `model.py:82–83,109–112`, `cli.py:38–39,56–58`, `acceptance.py:96–98`; derived layout/generation/output and metadata accesses share the class. R132 and constraint 32 explicitly require operational exit 1 / unsupported_path across consumers.

Own reproduction: shared `c2`, a nonexistent absolute path with components no longer than 200 characters. Literal output:

```text
C2 root_len 1015 child_len 1027 absolute_passes True
C2 status 1 {"origin":"tool","status":"unavailable","code":1}
C2 create 2 {"origin": "tool", "status": "invalid_input", "code": 2}
C2 remove 2 {"origin": "tool", "status": "invalid_input", "code": 2}
C2 refresh 2 {"origin": "tool", "status": "invalid_input", "code": 2}
C2 run 2 {"origin": "tool", "status": "invalid_input", "code": 2}
C2 acceptance 2 {"code": 2, "status": "acceptance_incomplete", "reason": "invalid_input"}
C2 read_json 2 invalid_input
```

This independently establishes the composed-path claim. I did not independently establish the separate orphan-generation subclaim; C5 establishes the early-mkdir cleanup boundary with an injected OS failure. MINOR: rare valid host-limit input has the wrong status/code.

**CORRECTION INSTRUCTION:** Preserve host ENAMETOOLONG as `(1, unsupported_path)` from every relevant path operation, with acceptance wrapping that reason, without guessed portable limits, traceback, value echo or resource mutation. Commit `test_composed_and_derived_long_paths_keep_unsupported_path` first: a host-derived multi-component valid root accepted by `absolute()` whose metadata/generation child causes ENAMETOOLONG; exercise status/create/refresh/remove/run/acceptance and layout/roles/external/persisted metadata consumers. Expected fixed code/reason and unchanged prior resources/modes/registrations. Add deterministic errno-injection controls for derived generation and output operations, plus malformed/traversing/symlink cases remaining exit 2. Scope: error classification and transactional cleanup at these existing boundaries; preserve all other refusal classes and do not change the shared checker.

## C3 — REAL / MINOR / own_repro=true

Location: `tools/role_worktrees/model.py:88`; consumed by execution argv, absolute paths and input profile paths. R92's literal Unicode/bracket paths and the accepted ordinary pytest-ID exemption must compose. The new claim is the ASCII-only adjacency regression, not a request to allow real password assignments.

Own reproduction (`credential_token` and actual `execution.run` before role/database admission):

```text
C3 'tests/test_x.py::test[a-b-password=1]' refused=False
C3 'tests/test_x.py::test[한글-password=1]' refused=True
C3 'tests/test_x.py::test[é-password=1]' refused=True
C3 'tests/test_x.py::test[password=1]' refused=False
C3 'user=fixture password=synthetic' refused=True
C3 run 'tests/test_x.py::test[a-b-password=1]' 1 absent
C3 run 'tests/test_x.py::test[한글-password=1]' 2 invalid_input
C3 run 'tests/test_x.py::test[é-password=1]' 2 invalid_input
```

Identical literal test-ID structure changes refusal solely with the adjacent script. Comma/space-separated bracket content is not needed to accept this narrower claim. MINOR: valid uncommon node IDs are rejected.

**CORRECTION INSTRUCTION:** Make the existing literal-ID/name exemption independent of ASCII versus CJK/accented adjacency while retaining the finite credential grammar. Commit `test_unicode_literal_password_ids_match_ascii_controls` first: ASCII/CJK/accented/NFC/NFD/full-width ordinary node IDs with the same hyphen/bracket structure reach the normal admission boundary (absent role => 1 absent), and literal profile paths remain eligible. Real keyword DSNs, leading/non-leading password assignments, supported URI/driver spellings and password flags must still refuse before launch across argv/path/profile consumers; preserve --no-password and existing ASCII controls. Scope: the shared token classifier and focused boundary tests. Do not broaden accepted credentials or invent a general secret-content classifier.

## C4 — REAL / MINOR / own_repro=true

Locations: `docs/development.md:316`, `tools/role_worktrees/AGENTS.md`, against resolver `projection.py:73–97`. AC19/R17 require docs and module instructions to state the installed policy. C1's exact-target control independently reproduced the operational refusal.

Own command: `git grep -n -E 'excluded_revision|symlink|tracked link' -- docs/development.md tools/role_worktrees/AGENTS.md`. Its only hits were development.md lines 11 (instruction symlinks) and 310 (forbidden-symlink input paths); neither documents the writer revision-link refusal. Paragraph inspection additionally returned:

```text
C4 docs/development.md writer_link_policy_paragraphs=0
C4 tools/role_worktrees/AGENTS.md writer_link_policy_paragraphs=0
```

The historical-holdout paragraph covers tracked historical roots, not a public writer link to the configured external directory. MINOR doc omission introduced with the round-2 behavior.

**CORRECTION INSTRUCTION:** State in development docs and module instructions that writer create/refresh/status reject tracked links into the external reserved holdout with exit 1 excluded_revision, how supported aliases/chains are evaluated, and that holdout content is never read. Commit a behavior-first documentation regression `test_documented_writer_holdout_link_refusal` using an exact synthetic link and all three consumers, plus a semantic docs assertion for this policy. Expected refusal with unchanged state and accurate docs; avoid an exact sentence/keyword-only proxy. Scope: these two instruction/document sources and their relative CLAUDE symlink relationship; obtain applicable exact protected approval through the existing process, without editing the real trust store or weakening H1.

## C5 — REAL / MINOR / own_repro=true

Locations: `tools/role_worktrees/layout.py:144–146`, `permissions.py:verify`. G1/constraint 4/R66 require failed preparation to preserve the previous ready source and lifecycle-controlled placement.

Own reproduction: shared `c5`. Create reader A, commit B, inject ENOSPC only at the new generation's `Path.mkdir`, then perform an ordinary rename under the actual worker identity without chmod. Literal output:

```text
C5 before 0o555
C5 failure OSError 28
C5 after 0o755 record_unchanged=True status_ready=True
C5 ordinary_generation_rename True
```

The failure happens before the cleanup/finally block. The prior record survives, but its containing role directory becomes writable and status still advertises ready. MINOR because the triggering filesystem failure is rare; its concrete impact is loss of the placement invariant. This covers create/refresh preparation and any mkdir OSError; downstream materialize/runtime failures already enter the finally block.

**CORRECTION INSTRUCTION:** Reseal source parents on every failed preparation path, including failures at generation-directory creation, and ensure readiness validation catches compromised parent placement protection. Commit `test_generation_mkdir_failure_preserves_ready_parent` first: review and validator A, request B, inject ENOSPC/EDQUOT/EIO/ENAMETOOLONG/FileExistsError at base.mkdir; state/SHA/source/registration and ancestor modes remain unchanged, ordinary old-generation rename fails, status is accurate and retry succeeds after removing the injection. Include absent-role creation and downstream preparation controls; preserve existing exception sanitation/classification. Scope: lifecycle preparation cleanup and relevant permission validation, without broad permission changes, force cleanup of unmanaged paths or discarded evidence.

## C6 — NOT REAL / severity NONE / own_repro=true

Location: `tools/role_worktrees/projection.py:53–54`. The observed refusal is real, but the claimed requirement for accepting hidden unsupported names is absent. Constraint 16 prohibits reading excluded **contents**; it does not promise acceptance of every unsupported Git metadata encoding. development.md:310 already states unqualifiedly: “Unsupported UTF-8 Git names refuse before checkout with unsupported_git_path.” The decided C5 row also does not restrict the policy to visible paths.

Own reproduction inserted only an index entry for a synthetic hidden raw-byte name, then exercised both lifecycle paths and direct projection with a blob spy:

```text
C6 hidden_refresh 1 unsupported_git_path blob_reads=1 record_unchanged=True
C6 hidden_create 1 unsupported_git_path
C6 direct_project 1 unsupported_git_path content_blob_calls=0
```

The refresh's one blob read is validation of the old valid generation; direct projection refuses on metadata before any blob content call. No excluded content is read. Thus the metadata refusal conforms to the documented interface. Hidden-name acceptance would require a new product decision; it is not a proven correctness defect at this head.

**CORRECTION INSTRUCTION (conditional only):** No correction is required under the current interface. If the product owner accepts a change to allow unsupported names only when fixed-excluded, first specify whether collision/unsupported metadata validation still spans hidden entries. Then commit `test_hidden_raw_git_names_follow_approved_policy`: hidden name omitted with zero excluded-blob reads and visible name still refuses `(1, unsupported_git_path)`, through create/refresh/status with unchanged failed-refresh assignment. Scope: explicit metadata policy, projection/tests and accurate docs; do not decode lossily, publish private bytes or silently reinterpret the existing global refusal.

## Reproduction method

Commands were `uv run --locked python - <<'PY'` with `sys.dont_write_bytecode=True`, `sys.path.insert(0, str(Path('tests').resolve()))`, imports from the current product code, and the existing synthetic `test_role_worktrees.fixture.__wrapped__` generator. Each fixture used a resolved `tempfile.TemporaryDirectory`, called `next(generator)` once and finalized it in `finally` before temporary-directory removal. No pytest database hooks were invoked.

Critical runnable probe bodies (use that fixture as `f`):

```python
# C1 (each variant starts after the prior writer has been removed):
h = Path(f.value['holdout']); h.mkdir()  # empty, test-owned synthetic directory
for label, target in [('exact', str(h)), ('case', str(h.with_name(h.name.upper()))),
                      ('host-alias', str(h).replace('/private/var/', '/var/', 1))]:
    link = f.repo.path/'public-link'
    link.unlink(missing_ok=True); link.symlink_to(target)
    sha = f.repo.commit(); git(f.repo.path, 'branch', '-f', 'integration/pilot-roadmap', sha)
    view = f.load()
    try:
        ready = view.create('implementor', sha)
        print(label, 'ACCEPT', os.path.samefile(Path(ready['paths']['source'])/'public-link', h))
        view.remove('implementor')
    except Refused as e:
        print(label, 'REFUSE', e.code, e.kind)

# C2 (fresh temporary path; this host's PATH_MAX is 1024):
long = str(Path(tempdir).resolve())
while len(long) < 1015:
    long += '/' + 'x'*min(200, 1015-len(long)-1)
assert absolute(long) == Path(long)
# Call cli.main for status/create/remove/refresh/run with --layout long,
# --role review; create/refresh add --sha 0*40, run adds -- true.
# Call acceptance.main with --layout long --base 0*40 --sha 0*40.
# Call read_json(Path(long)/'layout.json'). Capture Refused.code/kind.

# C3: call credential_token(token), then execution.run(f.load(), 'review',
# [token], 'probe', inherited={}) for each literal token printed above.

# C5 (fresh fixture):
view = f.load(); old = view.create('review', f.sha())
b = add(f, {'public.txt': 'two\n'}); parent = f.root/'sources/review'
original = Path.mkdir

def fail(path, *args, **kwargs):
    if path.parent == parent:
        raise OSError(errno.ENOSPC, 'controlled full device')
    return original(path, *args, **kwargs)

with patch.object(Path, 'mkdir', fail):
    try:
        view.refresh('review', b)
    except OSError:
        pass
print(oct(parent.stat().st_mode & 0o777), view.status('review')['ready'])
base = Path(old['paths']['generation']); moved = base.with_name(base.name+'-moved')
base.rename(moved); print(moved.exists()); moved.rename(base)

# C6 (fresh fixture; no excluded contents are opened):
oid = git(f.repo.path, 'hash-object', '-w', '--stdin', data=b'SYNTHETIC sentinel').strip()
git(f.repo.path, 'update-index', '-z', '--index-info',
    data=b'100644 '+oid+b' 0\t.scratch/pilot-roadmap/answers/caf\xe9.md\0')
git(f.repo.path, 'commit', '-qm', 'synthetic hidden raw name')
with patch.object(projection, 'blob', side_effect=AssertionError('unexpected content read')):
    try:
        projection.project(f.load().config, 'review', f.sha())
    except Refused as e:
        print(e.code, e.kind)  # 1 unsupported_git_path; spy not called
```

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"NOT REAL","severity":"NONE","own_repro":true}
```

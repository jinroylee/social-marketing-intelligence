# H2 round 4 — independent validator vote

Review head: `a37308c677ebb58d3aa0bece9b2f1ca57ed7bf88`.
Execution checkout: `b209e9c1c3402b4954d43ab79d51257588d41384`; `git diff --exit-code a37308c HEAD -- tools tests docs/development.md` was empty (exit 0), so the exercised implementation, fixtures and cited development contract match the requested review head. No prohibited vote/hunt/private input was opened.

Votes: **5 REAL (MINOR), 0 NOT REAL, 1 PRODUCT DECISION (provisional MINOR)**. Each candidate was independently reproduced. The reproduction assertions characterize present behavior; their passing does not mean the defects are fixed.

The supplied check record is valid with exit 1 and Python/Node not_run; protected-file approval remains pending. Per the ticket, no full suite was run. Focused probes used synthetic repositories, a nonexistent reserved holdout and controlled database ports only; no real database connections, real holdout access, source checkout/switch or trust-store writes. Tests executed sequentially, with no PostgreSQL-touching test to put through dbtest_lock.sh.

## C1 — REAL, MINOR; own_repro=true

Location: `tools/role_worktrees/model.py:114`; shared consumers are `execution.run`, `absolute` and input metadata validation.
Expected: R101/G14 and AC13/15 require credential-looking extra argv/metadata to refuse with sanitized exit 2. The accepted bracketed-test-ID correction does not authorize weakening password assignment recognition.
Own reproduction (synthetic `password=x`, never an actual secret):
```text
C1 'password=x' screen=True exit=2 {"origin": "tool", "status": "invalid_input", "code": 2}
C1 'Xpassword=x' screen=True exit=2 {"origin": "tool", "status": "invalid_input", "code": 2}
C1 '日本password=x' screen=False exit=1 {"origin": "tool", "status": "absent", "code": 1}
C1 'épassword=x' screen=False exit=1 {"origin": "tool", "status": "absent", "code": 1}
C1 '한password=x' screen=False exit=1 {"origin": "tool", "status": "absent", "code": 1}
```
`absolute('/safe/한password=x')` also succeeds while the ASCII prefixed control refuses. The absent-role exit proves the Unicode token reaches operational handling instead of input refusal. This is new missed-match evidence, not a re-vote on the accepted false-positive finding.

**CORRECTION INSTRUCTION:** Restore recognition of finite password assignment spellings attached to Unicode text while retaining legitimate bracketed pytest IDs. Commit `test_unicode_attached_password_assignments_refused` first: parameterize CJK/Hangul, NFC/NFD accents, Unicode digits, ASCII prefixes, zero/one/two leading hyphens, case variants and PGPASSWORD; use synthetic `x`. Expected: the helper recognizes assignments and CLI argv, absolute-path and input-metadata consumers exit 2 without values, mutation or child launch. Include bracketed pytest IDs next to the same Unicode prefixes, `--no-password`, URI/keyword-DSN and ordinary-word controls. Limit changes to the shared finite screen and its callers' regression coverage; do not add a general secret scanner or regress H2-R3-C3.

## C2 — REAL, MINOR; own_repro=true

Location: `tools/role_worktrees/projection.py:73`, `:83`, `:94`, reached by writer projection in create/refresh/status.
Expected: `docs/development.md:318` and module instructions explicitly preserve unrelated outside writer links. Identity checks introduced for the accepted alias finding must not refuse unrelated links merely because target metadata is inaccessible.
Own create reproduction, using tracked synthetic symlinks and a controlled prepared runtime:
```text
C2 eacces create 1 unavailable
C2 eloop create 1 unavailable
C2 long300 create 1 unsupported_path
C2 public create ready=True
```
The blocked directory is test-owned (chmod 000), the loop is test-owned, and the long component is 300 `x` characters. No target content is opened. The NUL subclaim was not needed for this vote and was not independently exercised. The shared `project()` call also establishes the refresh/status instances.

**CORRECTION INSTRUCTION:** Preserve unrelated writer links while still rejecting links into the reserved holdout through supported aliases. Commit `test_unrelated_writer_link_metadata_errors_preserve_lifecycle` first: temporary targets with EACCES, ELOOP, long components, missing targets and normal public links; exercise create, refresh and status. Expected: unrelated links retain their exact committed target bytes and lifecycle succeeds; direct/descendant/host-alias/tracked-chain holdout controls still refuse before publication. Add a synthetic NUL Git-link-blob case to settle its supported behavior without an uncaught exception. Cover errors in both `case_aliases` and `holdout_target`; do not swallow all failures globally, read target contents or weaken configured layout-path validation/R132.

## C3 — REAL, MINOR; own_repro=true

Location: `tools/role_worktrees/cli.py:43` loads configuration before operation-specific argument checks in layout/execution.
Expected: Q9, Q18, AC15, R100 and R101 explicitly assign exit 2 to empty command, missing/malformed SHA and credential-looking argv. These facts are decidable without reading layout state.
Own CLI reproduction with an existing empty layout directory:
```text
C3 ['run', '--'] exit=1 {"origin": "tool", "status": "unavailable", "code": 1}
C3 ['run', '--', 'cmd', 'password=x'] exit=1 {"origin": "tool", "status": "unavailable", "code": 1}
C3 ['create'] exit=1 {"origin": "tool", "status": "unavailable", "code": 1}
C3 ['create', '--sha', 'HEAD'] exit=1 {"origin": "tool", "status": "unavailable", "code": 1}
C3 ['refresh', '--sha', 'bad'] exit=1 {"origin": "tool", "status": "unavailable", "code": 1}
```
The directory remained empty. This is argument/configuration precedence, not a repeated absent-role mutation or long-path finding.

**CORRECTION INSTRUCTION:** Perform operation syntax, finite credential-token and full-SHA-format validation before operational configuration loading. Commit `test_invalid_operation_arguments_precede_layout_load` first: the five cases above plus refresh without SHA, option-looking revision, NUL command token and invalid run ID, across missing/invalid/operationally unavailable and valid layouts. Expected: sanitized exit 2 and no filesystem/connection/child changes. Controls: valid arguments with unavailable layout retain exit 1; nonexistent well-formed commit remains operational; valid wrong object type retains its specified classification; help/status absence and parser flag behavior remain unchanged. Keep Git object existence/type checks at the repository boundary and preserve module entry-point validation.

## C4 — REAL, MINOR; own_repro=true

Location: `tools/role_worktrees/projection.py:113`, then `:128`.
Expected: AC8, constraint 17 and the accepted H2-R3-C1 alias correction prohibit published writer links to the reserved holdout. The new evidence concerns `..` after a host symlink, not the already-decided plain alias.
Own fixture: `hl -> sub/deep`, tracked `link -> <base>/hl/../../reserved-holdout`; the reserved directory is never created/read.
```text
C4 create ready=True kernel target equals reserved holdout=True holdout exists=False
```
The kernel-resolution comparison uses `os.path.realpath` on the published symlink. `status('implementor')` also returns ready. Lexical collapse changes the target before host identity comparison.

**CORRECTION INSTRUCTION:** Resolve supported host-symlink traversal in filesystem order before consuming subsequent `..`, while retaining tracked-link resolution and absent reserved suffix handling. Commit `test_writer_host_alias_dotdot_holdout_refused` first: the fixture above, absolute/relative tracked targets, tracked directory-chain variants and reserved descendants; expected create/refresh exit 1 excluded_revision before publication, preserving old state on refresh, and status refuses an equivalent invalid writer. Controls: plain aliases, case/NFC-NFD variants supported by the host, nonexistent reserved roots, harmless `..` and unrelated outside links (including C2 errors). Do not create/read holdout contents, normalize away commit bytes or broaden the reader permission model.

## C5 — PRODUCT DECISION, provisional MINOR; own_repro=true

Location: `tools/role_worktrees/permissions.py:113`, `layout.py:159` and unlocked `Layout.status`.
Own runtime callback calls status after B materializes but while A is still the recorded assignment:
```text
C5 review during=[(1, 'drift')] after ready=True
C5 validator during=[(1, 'drift')] after ready=True
```
Both refreshes complete normally and status is ready afterward. The transient response is independently confirmed; the claim that this response violates specified status semantics is not settled.
Reading 1: G1/N6's previous-ready-generation guarantee implies A remains inspectable during preparation, so return A ready or a distinct transient busy response.
Reading 2: Q5/R96 explicitly require actual permission validation; the ancestor really is writable during `_prepare`, so `drift` correctly reflects the instantaneous state. G1/N6 and R134 guarantee preservation after failed refresh, without explicitly defining concurrent status responses during a successful refresh. Q6 does not explicitly assign status an admission/busy policy.
The previously accepted failure-path defect is not reopened. Product must choose the concurrent-status contract before treating this narrower transient diagnostic as a correctness finding. Recommend fail-fast `busy` during lifecycle contention, followed by normal validation after admission is available.

**CORRECTION INSTRUCTION (conditional on accepting the transient-status requirement):** Commit `test_status_during_reader_refresh_has_transient_semantics` first for both reader roles: inspect in controlled runtime preparation with A recorded/B unpublished, then on successful and failed completion. Expected under the recommended policy: exit 1 busy during contention, B ready after success, A ready after failure; actual idle permission drift still returns drift and is never repaired. If product instead requires A-ready throughout, the test must also prove the old published domain's ordinary-write controls remain enforced. Limit the correction to explicit concurrent inspection/lifecycle policy; never disable permission checks, relax reader permissions for runs or change active/stale lease ownership.

## C6 — REAL, MINOR; own_repro=true

Location: `tools/role_worktrees/execution.py:69`–`:74`; acceptance consumes refusal receipts at `acceptance.py:82`.
Expected: `docs/development.md:339` and module instructions require acceptance to retain observed receipts even for nonzero refusal outcomes; R130 requires actual attempt-bound observations.
Own controlled pool obtains a valid synthetic receipt before output mkdir is injected to fail:
```text
C6 errno=13 1 unavailable observed receipt=True attached receipt=False
C6 errno=63 1 unsupported_path observed receipt=True attached receipt=False
```
On this macOS host errno 63 is ENAMETOOLONG. The exception branch precedes the later receipt-attaching handler, so acceptance receives None. Nonzero acceptance remains incomplete either way; the defect loses required failure evidence, not a false success.

**CORRECTION INSTRUCTION:** Preserve every already-observed attempt-bound receipt on pre-child refusals after helper readiness. Commit `test_output_mkdir_refusal_retains_observed_receipt` first: controlled valid receipt; inject EACCES and ENAMETOOLONG at run output creation, including partial ancestor creation; assert exact receipt on Refused, correct sanitized status/code, no child, safe lease release/cleanup. Add acceptance-consumer coverage showing the same receipt in nonzero evidence; controls for existing receipt retention, helper loss, post-run drift, normal/signal/launch failure and failures before any observation (None remains valid). Audit sibling pre-child exception sites after helper readiness, without fabricating receipts or changing acceptance completeness/lease recovery rules.

## Reproduction artifact and command

The complete independent characterization probe is embedded below for rerunning; save it as `/tmp/h2-validator-r4-probes/test_validator.py`. It imports the public synthetic fixture and uses no application database fixture. From the repository root:

```sh
PYTHONPATH="$PWD/tests:$PWD" uv run --locked pytest -q -s -p no:cacheprovider --rootdir=/tmp/h2-validator-r4-probes /tmp/h2-validator-r4-probes/test_validator.py
```

Observed: `15 passed in 7.00s`. No skipped, xfailed or deselected tests. Only these focused characterization probes were run.

```python
from contextlib import contextmanager
import errno,json,os,sys
from pathlib import Path
from types import SimpleNamespace
import pytest
from test_role_worktrees import fixture,Prepared,add
from test_role_worktrees_round1 import bindings
from role_worktrees_support import controlled_receipt
from tools.role_worktrees import Refused,cli,execution
from tools.role_worktrees.model import git,credential_token,absolute


def test_C1(fixture,capsys):
    f=fixture
    for token in ['password=x','Xpassword=x','日本password=x','épassword=x','한password=x']:
        code=cli.main(['run','--layout',str(f.root),'--role','review','--','cmd',token])
        output=capsys.readouterr()
        with capsys.disabled():print('C1',repr(token),'screen='+str(credential_token(token)),'exit='+str(code),output.err.strip())
        assert code==(1 if token[0] in '日é한' else 2)
    with pytest.raises(Refused):absolute('/safe/Xpassword=x')
    assert absolute('/safe/한password=x')==Path('/safe/한password=x')

@pytest.mark.parametrize('kind',['eacces','eloop','long300','public'])
def test_C2(fixture,kind):
    f=fixture
    if kind=='eacces':
        blocked=f.root.parent/'blocked';blocked.mkdir();blocked.chmod(0)
        target=str(blocked/'inner'/'x')
    elif kind=='eloop':
        loop=f.root.parent/'loop';loop.symlink_to(loop);target=str(loop/'x')
    elif kind=='long300':target='x'*300
    else:target='public.txt'
    (f.repo.path/'outside-link').symlink_to(target);sha=f.repo.commit()
    git(f.repo.path,'branch','-f','integration/pilot-roadmap',sha)
    layout=f.load()
    try:
        result=layout.create('implementor',sha)
        print('C2',kind,'create ready='+str(result['ready']))
        assert kind=='public'
        assert layout.status('implementor')['ready']
    except Refused as error:
        print('C2',kind,'create',error.code,error.kind)
        assert kind!='public' and error.code==1

@pytest.mark.parametrize('arguments',[['run','--'],['run','--','cmd','password=x'],['create'],['create','--sha','HEAD'],['refresh','--sha','bad']])
def test_C3(tmp_path,arguments,capsys):
    path=tmp_path/'missing-layout';path.mkdir()
    code=cli.main([arguments[0],'--layout',str(path),'--role','review',*arguments[1:]])
    output=capsys.readouterr()
    with capsys.disabled():print('C3',arguments,'exit='+str(code),output.err.strip())
    assert code==1 and json.loads(output.err)['status']=='unavailable'
    assert list(path.iterdir())==[]


def test_C4(fixture):
    f=fixture;layout=f.load();base=f.root.parent
    (base/'sub'/'deep').mkdir(parents=True);(base/'hl').symlink_to(base/'sub'/'deep')
    target=str(base/'hl')+'/../../reserved-holdout'
    (f.repo.path/'link').symlink_to(target);sha=f.repo.commit()
    git(f.repo.path,'branch','-f','integration/pilot-roadmap',sha)
    ready=layout.create('implementor',sha);link=Path(ready['paths']['source'])/'link'
    resolves=os.path.realpath(link)==str(layout.config.holdout)
    print('C4 create ready='+str(ready['ready']),'kernel target equals reserved holdout='+str(resolves),'holdout exists='+str(layout.config.holdout.exists()))
    assert resolves and layout.status('implementor')['ready']

@pytest.mark.parametrize('role',['review','validator'])
def test_C5(fixture,role):
    f=fixture;layout=f.load();a=f.sha();old=layout.create(role,a)
    b=add(f,{'public.txt':'two\n'});observed=[]
    class During(Prepared):
        def prepare(self,*args):
            try:observed.append(('ok',layout.status(role)['sha']==a))
            except Refused as error:observed.append((error.code,error.kind))
            assert layout.state(role)['sha']==a
            super().prepare(*args)
    layout.runtime=During();new=layout.refresh(role,b)
    print('C5',role,'during='+repr(observed),'after ready='+str(layout.status(role)['ready']))
    assert observed==[(1,'drift')] and new['sha']==b

@pytest.mark.parametrize('err',[errno.EACCES,errno.ENAMETOOLONG])
def test_C6(fixture,monkeypatch,err):
    f=fixture;layout=f.load();layout.create('review',f.sha());receipts=[]
    @contextmanager
    def pool(config,role,env,params,attempt):
        receipt=controlled_receipt(config,role,attempt);receipts.append(receipt)
        yield SimpleNamespace(pid=999998,poll=lambda:None,lock_probe=receipt)
    original=Path.mkdir
    def mkdir(path,*args,**kwargs):
        if path.name=='receipt-probe' and path.parent.name=='runs':raise OSError(err,'SYNTHETIC')
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,'mkdir',mkdir)
    with pytest.raises(Refused) as caught:
        execution.run(layout,'review',[sys.executable,'-c','pass'],'receipt-probe',inherited=bindings(f),pool=pool)
    error=caught.value
    print('C6 errno='+str(err),error.code,error.kind,'observed receipt='+str(bool(receipts)),'attached receipt='+str(error.receipt is not None))
    assert receipts and error.receipt is None

```

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"validator","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```

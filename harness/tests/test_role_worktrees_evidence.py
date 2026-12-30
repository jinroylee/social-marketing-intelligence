"""H2-A6 and H2-A8: managed-run evidence frames match the log, and managed children select the role's environment."""

import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from h1_support import ROOT
from test_role_worktrees import add, fixture as fixture
from test_role_worktrees_round1 import bindings, pool
from tools.stage_evidence import load_frames, outcomes
from harness.tools.role_worktrees import Config, Layout, execution
from harness.tools.role_worktrees.model import git
from harness.tools.role_worktrees.runtime import managed_environment

# uv's own freshness keys for this project shape: ctime of pyproject.toml and of the src directory.
FRESHNESS=('pyproject.toml','src')
INSTALL_KEYS='install-keys.json'


def freshness(source):
    return {name:os.stat(Path(source)/name).st_ctime_ns for name in FRESHNESS}


class FreshnessRecorded:
    """Controlled dependency port that records uv's freshness keys the way an install does.

    A finishing step returned by prepare records them again, as a real re-sync would.
    """

    def prepare(self,source,generation,environment):
        environment.mkdir(parents=True)
        def record():(environment/INSTALL_KEYS).write_text(json.dumps(freshness(source)))
        record()
        return record


# Stands in for `uv run --locked python tools/check.py ...`: uv writes its own selection warning and
# reinstall messages to the child's output before tools/check.py's runner starts counting bytes.
UV_STAND_IN='''
import json, os, sys
project = os.environ['UV_PROJECT_ENVIRONMENT']
if os.environ.get('VIRTUAL_ENV') not in (None, project):
    sys.stderr.write('warning: `VIRTUAL_ENV=%s` does not match the project environment path `%s` and will be '
        'ignored; use `--active` to target the active environment instead\\n' % (os.environ['VIRTUAL_ENV'], project))
keys = os.path.join(project, 'install-keys.json')
current = {name: os.stat(name).st_ctime_ns for name in ('pyproject.toml', 'src')}
with open(keys) as stream:
    stale = json.load(stream) != current
if stale:
    sys.stderr.write('   Building sample @ file://%s\\n      Built sample @ file://%s\\n'
        'Uninstalled 1 package in 1ms\\nInstalled 1 package in 2ms\\n' % (os.getcwd(), os.getcwd()))
    with open(keys, 'w') as stream:
        json.dump(current, stream)
sys.stderr.flush()
sys.path.insert(0, sys.argv[1])
from tools.stage_runner import Runner
runner = Runner(sys.argv[sys.argv.index('--events-file') + 1])
runner.run('guard', [sys.executable, '-c', 'print("comparison base=%s head=working-tree-and-index")' % sys.argv[sys.argv.index('--base') + 1]], cwd='.')
sys.exit(runner.finish(0))
'''

FOREIGN_VIRTUAL_ENV='/control-checkout/.venv'


@pytest.fixture
def reader(fixture,tmp_path):
    f=fixture
    add(f,{'pyproject.toml':'[project]\nname = "sample"\nversion = "0"\n'})
    layout=Layout(Config.load(f.root),runtime=FreshnessRecorded())
    layout.create('review',f.sha())
    stand_in=tmp_path/'uv-stand-in.py';stand_in.write_text(UV_STAND_IN)
    def check(run_id,inherited):
        events=Path(layout.state('review')['paths']['outputs'])/'runs'/run_id/'events.jsonl'
        command=[sys.executable,str(stand_in),str(ROOT),'run','--locked','python','tools/check.py',
            '--base','b'*40,'--events-file',str(events)]
        result=execution.run(layout,'review',command,run_id,inherited=inherited,pool=pool)
        assert (result['status'],result['code'])==('child',0)
        output=Path(result['output'])
        return output,load_frames(output/'events.jsonl'),result['code']
    return SimpleNamespace(f=f,layout=layout,check=check)


def assert_framed(output,frames,code):
    """The runner's frames account for every log byte (harness/tools/h1 validation is unchanged)."""
    outcomes(output/'stdout.log',frames,code)
    assert (output/'stdout.log').read_bytes().startswith(b'comparison base=')


def test_A6_first_reader_run_after_freeze_has_framed_evidence(reader):
    assert_framed(*reader.check('first',bindings(reader.f)))


def test_A6_foreign_virtual_env_is_not_inherited(reader):
    reader.check('warm-up',bindings(reader.f))
    assert_framed(*reader.check('foreign',{**bindings(reader.f),'VIRTUAL_ENV':FOREIGN_VIRTUAL_ENV}))


def test_A6_documented_invocation_environment_is_not_inherited(reader,monkeypatch):
    """Acceptance runs inherit the caller's process environment, as under `uv run` in the control checkout."""
    reader.check('warm-up',bindings(reader.f))
    for name,value in bindings(reader.f).items():monkeypatch.setenv(name,value)
    monkeypatch.setenv('VIRTUAL_ENV',FOREIGN_VIRTUAL_ENV)
    assert_framed(*reader.check('caller',None))


@pytest.mark.parametrize('name',['VIRTUAL_ENV','CONDA_PREFIX','UV_PROJECT','UV_WORKING_DIRECTORY','UV_PYTHON','UV_PROJECT_ENVIRONMENT'])
def test_A6_managed_environment_drops_environment_selection(name):
    assert name not in managed_environment({name:'/caller/selection','PATH':'/bin'},'/role-environment')


def test_A6_runtime_resyncs_after_the_source_is_frozen(tmp_path,monkeypatch):
    from harness.tools.role_worktrees.runtime import Runtime
    source=tmp_path/'source';generation=tmp_path/'generation';environment=tmp_path/'environment'
    (source/'tools').mkdir(parents=True);generation.mkdir()
    for name in ('package.json','package-lock.json'):(source/'tools'/name).write_text('{}')
    calls=[]
    def run(command,**kwargs):
        calls.append((command,kwargs))
        return SimpleNamespace(stdout=str(source/'src/smi_ingestion/__init__.py').encode())
    monkeypatch.setattr('harness.tools.role_worktrees.runtime.subprocess.run',run)
    monkeypatch.setenv('VIRTUAL_ENV',FOREIGN_VIRTUAL_ENV)
    finish=Runtime().prepare(source,generation,environment)
    sync,=[call for call in calls if call[0][0]=='uv']
    assert 'VIRTUAL_ENV' not in sync[1]['env']
    assert callable(finish)
    calls.clear();finish()
    assert calls==[sync]


# H2-A8: the documented invocation runs the tool under `uv run` from the control checkout, so the caller
# has VIRTUAL_ENV set and that environment's bin first on PATH. A managed child's bare interpreter
# must still be the role's own and import application modules from the role's source.

REPORT='import sys, smi_ingestion; print(sys.prefix); print(smi_ingestion.__file__)'


def virtual_environment(path,source):
    """A real interpreter environment whose site-packages points at ``source``/src, as an editable install does."""
    import venv
    venv.EnvBuilder(symlinks=True,with_pip=False).create(path)
    site,=Path(path).glob('lib/python*/site-packages')
    (site/'smi_ingestion_source.pth').write_text(str(Path(source)/'src')+'\n')


class EnvironmentPrepared(FreshnessRecorded):
    """Controlled dependency port that installs a real interpreter environment for the role's source."""

    def prepare(self,source,generation,environment):
        record=super().prepare(source,generation,environment)
        virtual_environment(environment,source)
        return record


@pytest.fixture
def caller(tmp_path):
    """The control checkout's environment, with its own copy of the application module."""
    control=tmp_path/'control-checkout'
    (control/'src/smi_ingestion').mkdir(parents=True)
    (control/'src/smi_ingestion/__init__.py').write_text('')
    virtual_environment(control/'.venv',control)
    return control/'.venv'


@pytest.fixture
def roles(fixture):
    f=fixture
    sha=add(f,{'pyproject.toml':'[project]\nname = "sample"\nversion = "0"\n','src/smi_ingestion/__init__.py':''})
    git(f.repo.path,'branch','-f','integration/pilot-roadmap',sha)
    layout=Layout(Config.load(f.root),runtime=EnvironmentPrepared())
    for role in ('implementor','review','validator'):layout.create(role,sha)
    return SimpleNamespace(f=f,layout=layout)


def caller_environment(f,caller,virtual_env=True):
    inherited={**bindings(f),'PATH':os.pathsep.join([str(caller/'bin'),*os.environ['PATH'].split(os.pathsep)])}
    if virtual_env:inherited['VIRTUAL_ENV']=str(caller)
    return inherited


def reported(roles,role,command,run_id,inherited):
    result=execution.run(roles.layout,role,command,run_id,inherited=inherited,pool=pool)
    assert (result['status'],result['code'])==('child',0)
    prefix,module=(Path(result['output'])/'stdout.log').read_text().split()
    return Path(prefix).resolve(),Path(module).resolve()


def assert_role_selected(roles,role,prefix,module):
    paths=roles.layout.state(role)['paths']
    assert prefix==Path(paths['environment']).resolve()
    assert module.is_relative_to(Path(paths['source']).resolve()/'src')


@pytest.mark.parametrize('role',['implementor','review','validator'])
@pytest.mark.parametrize('name',['python','python3'])
def test_A8_managed_run_bare_python_uses_role_environment(roles,caller,role,name):
    inherited=caller_environment(roles.f,caller)
    assert_role_selected(roles,role,*reported(roles,role,[name,'-c',REPORT],'bare-'+name,inherited))


@pytest.mark.parametrize('role',['implementor','review','validator'])
def test_A8_bare_python_uses_role_environment_without_inherited_virtual_env(roles,caller,role):
    inherited=caller_environment(roles.f,caller,virtual_env=False)
    assert_role_selected(roles,role,*reported(roles,role,['python','-c',REPORT],'no-virtual-env',inherited))


def test_A8_explicit_role_interpreter_still_uses_role_environment(roles,caller):
    interpreter=str(Path(roles.layout.state('review')['paths']['environment'])/'bin/python')
    inherited=caller_environment(roles.f,caller)
    assert_role_selected(roles,'review',*reported(roles,'review',[interpreter,'-c',REPORT],'explicit',inherited))


# Stands in for `uv run --locked python tools/check.py ...` whose check stage starts a bare `python`.
UV_BARE_STAGE=UV_STAND_IN.replace(
    "runner.run('guard', [sys.executable, '-c', 'print(\"comparison base=%s head=working-tree-and-index\")' % sys.argv[sys.argv.index('--base') + 1]], cwd='.')",
    "runner.run('guard', ['python', '-c', %r], cwd='.')" % REPORT)


def test_A8_uv_shaped_child_keeps_framed_evidence_and_selects_role_environment(roles,caller,tmp_path):
    assert UV_BARE_STAGE!=UV_STAND_IN
    stand_in=tmp_path/'uv-bare-stage.py';stand_in.write_text(UV_BARE_STAGE)
    outputs=Path(roles.layout.state('review')['paths']['outputs'])/'runs'
    command=lambda run_id:[sys.executable,str(stand_in),str(ROOT),'run','--locked','python','tools/check.py',
        '--base','b'*40,'--events-file',str(outputs/run_id/'events.jsonl')]
    execution.run(roles.layout,'review',command('warm-up'),'warm-up',inherited=bindings(roles.f),pool=pool)
    result=execution.run(roles.layout,'review',command('caller'),'caller',inherited=caller_environment(roles.f,caller),pool=pool)
    assert (result['status'],result['code'])==('child',0)
    output=Path(result['output'])
    outcomes(output/'stdout.log',load_frames(output/'events.jsonl'),result['code'])
    prefix,module=(Path(p).resolve() for p in (output/'stdout.log').read_text().split())
    assert_role_selected(roles,'review',prefix,module)


def selected_path(monkeypatch,tmp_path,path,**inherited):
    """The PATH a reader child gets from the caller's process environment."""
    from harness.tools.role_worktrees.runtime import reader_environment
    for name in ('PATH','VIRTUAL_ENV','CONDA_PREFIX'):monkeypatch.delenv(name,raising=False)
    if path is not None:monkeypatch.setenv('PATH',path)
    for name,value in inherited.items():monkeypatch.setenv(name,value)
    env=reader_environment({'paths':{'environment':str(tmp_path/'role-env')}},tmp_path/'run')
    assert 'VIRTUAL_ENV' not in env
    return env.get('PATH')


def test_A8_path_puts_role_bin_first_and_drops_only_the_inherited_virtual_env_bin(monkeypatch,tmp_path):
    role=str(tmp_path/'role-env/bin')
    path=os.pathsep.join(['/control/./.venv/bin/','/opt/conda/bin',role,'/usr/bin','/bin'])
    assert selected_path(monkeypatch,tmp_path,path,VIRTUAL_ENV='/control/.venv',CONDA_PREFIX='/opt/conda')==\
        os.pathsep.join([role,'/opt/conda/bin','/usr/bin','/bin'])


def test_A8_path_keeps_the_inherited_conda_prefix_bin(monkeypatch,tmp_path):
    path=os.pathsep.join(['/opt/conda/bin','/usr/bin'])
    assert selected_path(monkeypatch,tmp_path,path,CONDA_PREFIX='/opt/conda')==\
        os.pathsep.join([str(tmp_path/'role-env/bin'),'/opt/conda/bin','/usr/bin'])


def test_A8_path_without_inherited_virtual_env_only_leads_with_role_bin(monkeypatch,tmp_path):
    path=os.pathsep.join(['/other/.venv/bin','/usr/bin'])
    assert selected_path(monkeypatch,tmp_path,path)==os.pathsep.join([str(tmp_path/'role-env/bin'),'/other/.venv/bin','/usr/bin'])


@pytest.mark.parametrize('path',[None,''])
def test_A8_absent_or_empty_path_is_left_as_it_is(monkeypatch,tmp_path,path):
    assert selected_path(monkeypatch,tmp_path,path,VIRTUAL_ENV='/control/.venv')==path


def test_A8_preparation_leads_with_role_bin_and_keeps_its_explicit_probe(tmp_path,monkeypatch):
    from harness.tools.role_worktrees.runtime import Runtime
    source=tmp_path/'source';generation=tmp_path/'generation';environment=tmp_path/'environment'
    (source/'tools').mkdir(parents=True);generation.mkdir()
    for name in ('package.json','package-lock.json'):(source/'tools'/name).write_text('{}')
    calls=[]
    def run(command,**kwargs):
        calls.append((command,kwargs))
        return SimpleNamespace(stdout=str(source/'src/smi_ingestion/__init__.py').encode())
    monkeypatch.setattr('harness.tools.role_worktrees.runtime.subprocess.run',run)
    monkeypatch.setenv('VIRTUAL_ENV',FOREIGN_VIRTUAL_ENV)
    monkeypatch.setenv('PATH',os.pathsep.join([FOREIGN_VIRTUAL_ENV+'/bin','/usr/bin']))
    Runtime().prepare(source,generation,environment)
    assert [call[1]['env']['PATH'] for call in calls]==[os.pathsep.join([str(environment/'bin'),'/usr/bin'])]*3
    assert calls[-1][0][:2]==[str(environment/'bin/python'),'-c']

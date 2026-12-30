"""Accepted H2 provisioned-acceptance regressions through the real database helper launch."""

import json
from pathlib import Path
import shlex
import sys
from types import SimpleNamespace

import pytest

from test_role_worktrees import fixture as fixture
from test_role_worktrees_round1 import bindings
from harness.tools.role_worktrees import database, execution


# Loaded by the real helper interpreter only: it records the helper's bytecode settings and
# replaces the network connection with in-process advisory-lock namespaces (no real database).
HELPER_SITE='''
import json, os, sys
with open(os.environ['A1_HELPER_FLAGS'], 'a') as stream:
    stream.write(json.dumps({'dont_write_bytecode': sys.dont_write_bytecode,
        'pycache_prefix': sys.pycache_prefix}) + '\\n')
import psycopg
held = {}
class Result:
    def __init__(self, value): self.value = value
    def fetchone(self): return (self.value,)
class Connection:
    def __init__(self, dbname): self.dbname = dbname; self.keys = set()
    def execute(self, query, args):
        key = (self.dbname, args[0])
        if 'try_advisory_lock' in query:
            success = held.setdefault(key, self) is self
            if success: self.keys.add(key)
        else:
            success = held.get(key) is self
            if success: del held[key]; self.keys.discard(key)
        return Result(success)
    def close(self):
        for key in self.keys: held.pop(key, None)
        self.keys.clear()
    def __enter__(self): return self
    def __exit__(self, *args): self.close()
psycopg.connect = lambda **kwargs: Connection(kwargs['dbname'])
'''


def helper_interpreter(tmp_path,real):
    """Return an executable that runs the real interpreter with the controlled connection site."""
    site=tmp_path/'helper-site';site.mkdir()
    (site/'sitecustomize.py').write_text(HELPER_SITE)
    flags=tmp_path/'helper-flags.jsonl'
    wrapper=tmp_path/'helper-python'
    wrapper.write_text('#!/bin/sh\nPYTHONPATH=%s A1_HELPER_FLAGS=%s exec %s "$@"\n'%(
        shlex.quote(str(site)),shlex.quote(str(flags)),shlex.quote(real)))
    wrapper.chmod(0o755)
    return wrapper,flags


def test_A1_real_helper_launch_leaves_run_output_to_the_tool(fixture,tmp_path,monkeypatch):
    f=fixture;layout=f.load();layout.create('review',f.sha())
    real=sys.executable
    wrapper,flags=helper_interpreter(tmp_path,real)
    # database.lease launches sys.executable: the real helper script, under the managed environment.
    monkeypatch.setattr(sys,'executable',str(wrapper))
    outputs=Path(layout.state('review')['paths']['outputs'])
    for run_id in ('probe-1','probe-2'):
        result=execution.run(layout,'review',[real,'-c','pass'],run_id,inherited=bindings(f))
        assert (result['status'],result['code'])==('child',0)
        assert database.receipt_matches(result['lock_probe'],layout.config,'review',run_id)
        run=outputs/'runs'/run_id
        assert {'stdout.log','result.json'}<={path.name for path in run.iterdir()}
        assert json.loads((run/'result.json').read_text())==result
        assert not (f.root/'leases/review.active.json').exists()
    observed=[json.loads(line) for line in flags.read_text().splitlines()]
    assert len(observed)==2
    for helper in observed:
        # The helper writes no bytecode at all: not in a run output, the source tree or the tool tree.
        assert helper['dont_write_bytecode'] is True
        assert helper['pycache_prefix'] is None or not Path(helper['pycache_prefix']).is_relative_to(outputs)
    with pytest.raises(database.Refused) as error:
        execution.run(layout,'review',[real,'-c','pass'],'probe-1',inherited=bindings(f))
    assert (error.value.code,error.value.kind)==(1,'run_id_used')


# A sleeping stand-in for pytest: `-m pytest` resolves to it through the child's working directory.
PYTEST_STAND_IN='''
import pathlib, sys, time
pathlib.Path(sys.argv[1]).write_text('ready')
time.sleep(60)
'''


def role_interpreters(layout,role):
    """Give a role environment the interpreter names a real uv environment has."""
    import os
    environment=Path(layout.state(role)['paths']['environment']);bin=environment/'bin'
    os.chmod(environment,0o755);bin.mkdir()
    (bin/'python').symlink_to(sys.executable)
    for name in ('python3','python%d.%d'%sys.version_info[:2]):(bin/name).symlink_to('python')
    return bin


@pytest.fixture
def witnessed(fixture,tmp_path):
    """Start real children in their own process groups behind active managed leases."""
    import subprocess,time
    from harness.tools.role_worktrees.model import write_json
    f=fixture;layout=f.load();sha=f.sha();children=[]
    for role in ('review','validator'):layout.create(role,sha)
    stand_in=tmp_path/'stand-in';stand_in.mkdir();
    for name in ('pytest.py','pytest_stand_in.py'):(stand_in/name).write_text(PYTEST_STAND_IN)
    def start(role,run_id,argv):
        state=layout.state(role);output=Path(state['paths']['outputs'])/'runs'/run_id;output.mkdir(parents=True)
        (output/'events.jsonl').write_text(json.dumps({'offset':0,'kind':'start','stage':'python'})+'\n')
        ready=tmp_path/(role+'.ready')
        child=subprocess.Popen([*argv,str(ready)],cwd=stand_in,start_new_session=True,
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        children.append(child)
        deadline=time.monotonic()+30
        while not ready.exists():
            assert child.poll() is None and time.monotonic()<deadline
            time.sleep(.02)
        write_json(f.root/'leases'/(role+'.active.json'),{'schema_version':1,'role':role,
            'generation':state['generation'],'run_id':run_id,'process_groups':[999998,child.pid],'status':'active'})
        return child
    try:yield SimpleNamespace(layout=layout,start=start)
    finally:
        for child in children:child.kill();child.wait()


@pytest.mark.parametrize('names',[('python','python'),('python3','python'),('python','python3'),('python3','python%d.%d'%sys.version_info[:2])])
def test_A3_witness_recognises_each_role_environment_interpreter(witnessed,names):
    from harness.tools.role_worktrees.acceptance import python_witness
    layout=witnessed.layout;children={}
    for role,name in zip(('review','validator'),names,strict=True):
        bin=role_interpreters(layout,role)
        children[role]=witnessed.start(role,'overlap',[str(bin/name),'-m','pytest'])
    observation=python_witness(layout,'overlap')
    assert observation is not None and observation['pytest_children']=={role:child.pid for role,child in children.items()}


@pytest.mark.parametrize('case',['outside-interpreter','other-role-interpreter','not-pytest','pytest-prefixed-module'])
def test_A3_witness_still_refuses_other_processes(witnessed,case):
    from harness.tools.role_worktrees.acceptance import python_witness
    layout=witnessed.layout
    bins={role:role_interpreters(layout,role) for role in ('review','validator')}
    witnessed.start('validator','overlap',[str(bins['validator']/'python3'),'-m','pytest'])
    argv={'outside-interpreter':[sys.executable,'-m','pytest'],
        'other-role-interpreter':[str(bins['validator']/'python3'),'-m','pytest'],
        'not-pytest':[str(bins['review']/'python3'),'pytest.py'],
        'pytest-prefixed-module':[str(bins['review']/'python3'),'-m','pytest_stand_in']}[case]
    witnessed.start('review','overlap',argv)
    assert python_witness(layout,'overlap') is None


def test_A2_h2_suite_is_hermetic_under_a_managed_run_environment(tmp_path):
    """Run the environment-sensitive H2 tests with the outer environment a managed run supplies."""
    import subprocess
    from h1_support import ROOT
    from harness.tools.role_worktrees.runtime import reader_environment
    env=reader_environment({'paths':{'environment':sys.prefix}},tmp_path/'run')
    assert {'PYTEST_ADDOPTS','PYTHONPYCACHEPREFIX','UV_PROJECT_ENVIRONMENT','UV_CACHE_DIR','UV_NO_CONFIG','RUFF_CACHE_DIR'}<=env.keys()
    result=subprocess.run([sys.executable,'-m','pytest','-q','--tb=short',
        'harness/tests/test_role_worktrees.py::test_R70_R116_acceptance_evaluator_uses_full_commands'],
        cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
    assert result.returncode==0,result.stdout.decode(errors='replace')
    assert b'5 passed' in result.stdout

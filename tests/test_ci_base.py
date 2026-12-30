"""The CI entry point selects the comparison commit from the event, before the shared check starts."""

import json
import os
import subprocess
import sys

import pytest

from git_repo import ROOT, Repo
from tools import ci_base as ci
from tools.ci_base import BaselineUnavailable, select_base
from tools.repository import Invalid, git


@pytest.mark.parametrize('kind',['branch','tag','push','pull_request'])
def test_ci_baseline_selection_for_new_branch_push(tmp_path,kind):
    assert 'python -m tools.ci_base' in (ROOT/'.github/workflows/checks.yml').read_text()
    repo=Repo(tmp_path/'repo')
    branch=git(repo.path,'symbolic-ref','--short','HEAD').decode().strip()
    remote=tmp_path/'origin.git'
    git(repo.path,'clone','--bare','--quiet',str(repo.path),str(remote))
    git(repo.path,'remote','add','origin',str(remote))
    repo.write('tests/test_case.py','def test_case():\n    assert x\n');candidate=repo.commit()
    event={'before':'0'*40,'repository':{'default_branch':branch},'ref':'refs/tags/new' if kind=='tag' else 'refs/heads/new'}
    if kind=='push':event['before']=repo.base
    if kind=='pull_request':event['pull_request']={'base':{'sha':repo.base}}
    selected=select_base(repo.path,event,'pull_request' if kind=='pull_request' else 'push')
    assert selected==repo.base and selected!=candidate


def test_unavailable_event_history_refuses_actionably(tmp_path):
    repo=Repo(tmp_path/'repo')
    for event,name in [({'before':'f'*40},'push'),({'before':'0'*40},'push'),({},'other')]:
        with pytest.raises(BaselineUnavailable,match='comparison|Comparison'):
            select_base(repo.path,event,name)


@pytest.mark.parametrize('event_name',['push','pull_request'])
def test_fetches_unavailable_nonzero_event_commit(tmp_path,event_name):
    repo=Repo(tmp_path/'repo')
    remote=Repo(tmp_path/'remote',{'tests/test_case.py':'def test_case():\n    assert x==1\n','README.md':'remote-only'})
    git(repo.path,'remote','add','origin',str(remote.path))
    with pytest.raises(Invalid):git(repo.path,'cat-file','-e',remote.base+'^{commit}')
    repo.write('tests/test_case.py','def test_case():\n    assert x\n');repo.commit()
    event={'before':remote.base} if event_name=='push' else {'pull_request':{'base':{'sha':remote.base}}}
    assert select_base(repo.path,event,event_name)==remote.base


def test_checkout_fetched_fork_survives_unavailable_origin(tmp_path,monkeypatch):
    repo=Repo(tmp_path/'repo')
    git(repo.path,'update-ref','refs/remotes/origin/main',repo.base)
    repo.write('tests/test_case.py','def test_case():\n    assert x\n');repo.commit()
    calls=[]
    def unavailable(*args):
        calls.append(args)
        raise ci.BaselineUnavailable('Comparison origin is unavailable')
    monkeypatch.setattr(ci,'_fetch',unavailable)
    event={'before':'0'*40,'repository':{'default_branch':'main'}}
    assert ci.select_base(repo.path,event,'push')==repo.base
    assert calls==[]


@pytest.mark.parametrize('root',[False,True])
@pytest.mark.parametrize('ref',['refs/heads/new','refs/tags/new','refs/heads/main'])
def test_creation_event_requires_a_distinct_comparison(tmp_path,root,ref):
    repo=Repo(tmp_path/'repo',{'README.md':'base'})
    git(repo.path,'update-ref','refs/remotes/origin/main',repo.base)
    event={'before':'0'*40,'repository':{'default_branch':'main'},'ref':ref}
    event_file=tmp_path/'event.json';event_file.write_text(json.dumps(event))
    program=f"import sys;sys.path.insert(0,{str(ROOT)!r});from tools.ci_base import main;raise SystemExit(main())"
    env=dict(os.environ,GITHUB_EVENT_PATH=str(event_file),GITHUB_EVENT_NAME='push')
    child=subprocess.run([sys.executable,'-c',program],cwd=repo.path,env=env,capture_output=True,text=True)
    assert child.returncode==2 and 'comparison' in child.stderr and 'distinct fork' in child.stderr
    with pytest.raises(BaselineUnavailable,match='distinct fork comparison'):
        select_base(repo.path,event,'push')
    if not root:
        repo.write('README.md','candidate');repo.commit()
        assert select_base(repo.path,event,'push')==repo.base


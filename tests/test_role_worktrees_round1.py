"""Accepted H2 round-1 regressions over controlled repositories and boundary ports."""

from contextlib import contextmanager
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from test_role_worktrees import fixture, add, refused, P
from tools.role_worktrees.model import git
from tools.role_worktrees import execution


def bindings(f):
    return {f.value['roles'][r]['credential_env']:f'host=localhost port=6543 dbname={r} user=fixture' for r in f.value['roles']}


@contextmanager
def pool(*args):
    yield SimpleNamespace(pid=999998,poll=lambda:None)


def test_writer_secret_named_tracked_paths(fixture):
    f=fixture
    names=['.env.example','nested/.ENV.local','nested/.envrc','nested/.env.d/file',
        'credentials.json','.credentials.json','nested/auth.json','nested/id_rsa','id_ed25519']
    sha=add(f,dict.fromkeys(names,'SYNTHETIC tracked fixture'))
    git(f.repo.path,'branch','-f','integration/pilot-roadmap',sha)
    layout=f.load();ready=layout.create('implementor',sha)
    source=Path(ready['paths']['source'])
    assert all((source/name).is_file() for name in names)
    assert layout.status('implementor')['sha']==sha
    assert execution.run(layout,'implementor',[sys.executable,'-c','pass'],'writer',inherited=bindings(f),pool=pool)['code']==0
    newer=add(f,{'public.txt':'newer public'})
    assert layout.refresh('implementor',newer)['sha']==newer
    for role in ('review','validator'):
        reader=Path(layout.create(role,newer)['paths']['source'])
        assert all(not (reader/name).exists() for name in names)
    assert not layout.remove('implementor')['present']


@pytest.mark.parametrize('root',['holdout','harness/holdout'])
def test_C1_historical_holdout_still_refused(fixture,root):
    f=fixture;sha=add(f,{P+root+'/sentinel':'SYNTHETIC'})
    git(f.repo.path,'branch','-f','integration/pilot-roadmap',sha)
    refused(1,lambda:f.load().create('implementor',sha))

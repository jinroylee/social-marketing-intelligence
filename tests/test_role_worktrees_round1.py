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


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('kind',['directory','file','chain','directory-chain'])
def test_reader_public_directory_symlink(fixture,role,kind):
    f=fixture
    add(f,{'.agents/skills/x/SKILL.md':'public skill','dir/public.txt':'public payload'})
    links={'directory':{'link':'.agents/skills/x'},'file':{'link':'dir/public.txt'},
           'chain':{'link':'middle','middle':'dir/public.txt'},
           'directory-chain':{'link':'middle','middle':'dir'}}[kind]
    for path,target in links.items():(f.repo.path/path).symlink_to(target)
    f.repo.commit();ready=f.load().create(role,f.sha());source=Path(ready['paths']['source'])
    assert os.readlink(source/'link')==links['link']
    target=source/'link'/('SKILL.md' if kind=='directory' else 'public.txt') if kind in {'directory','directory-chain'} else source/'link'
    assert target.read_text() in {'public skill','public payload'}


@pytest.mark.parametrize('target',['absent','/outside','../outside',P+'answers', 'link'])
def test_C2_unsafe_links_remain_refused(fixture,target):
    from tools.role_worktrees import projection
    f=fixture;(f.repo.path/'link').symlink_to(target);f.repo.commit()
    refused(2,lambda:projection.project(f.load().config,'review',f.sha()))


def test_C2_non_utf8_link_is_input_refusal(fixture):
    from tools.role_worktrees import projection
    f=fixture;oid=git(f.repo.path,'hash-object','-w','--stdin',data=b'\xff').decode().strip()
    git(f.repo.path,'update-index','--add','--cacheinfo','120000',oid,'invalid-link')
    git(f.repo.path,'commit','-qm','raw synthetic symlink')
    refused(2,lambda:projection.project(f.load().config,'review',f.sha()))


def test_default_h2_tests_without_private_handoff(tmp_path):
    import subprocess
    from h1_support import ROOT, Repo
    public=Repo(tmp_path/'public',{'README.md':'public source','.gitignore':'__pycache__/\n.pytest_cache/\n'})
    paths=['tests/test_role_worktrees.py','tests/test_role_worktrees_entry.py','tests/h1_support.py',
           'docs/development.md','.github/workflows/checks.yml']
    paths+=git(ROOT,'ls-files','tools').decode().splitlines()
    for name in paths:
        if name.startswith('tools/') and not name.endswith(('.py','.mjs')):continue
        if Path(ROOT/name).is_symlink():continue
        public.write(name,(ROOT/name).read_bytes())
    neutral='tests/fixtures/role_worktrees/handoff.md'
    if (ROOT/neutral).exists():public.write(neutral,(ROOT/neutral).read_bytes())
    public.write('tests/conftest.py',f'"""Controlled SMI_TEST_DATABASE_URL interface."""\nimport sys\nsys.path.insert(0,{str(ROOT)!r})\n__import__("tools.h1.common")\n')
    private=public.path/P/'implementor';assert not private.exists()
    result=subprocess.run([sys.executable,'-m','pytest','-q',
        'tests/test_role_worktrees.py::test_legacy_and_handoff_contracts',
        'tests/test_role_worktrees_entry.py','--tb=short'],cwd=public.path,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env={**os.environ,'PYTEST_ADDOPTS':''},timeout=240)
    assert result.returncode==0,result.stdout.decode(errors='replace')
    assert b'19 passed' in result.stdout and not private.exists()

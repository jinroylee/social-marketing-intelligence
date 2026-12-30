"""Accepted H2 round-3 regressions over synthetic layouts and controlled failures."""

import json
import os
from pathlib import Path
import unicodedata

import pytest

from test_role_worktrees import fixture as fixture
from test_role_worktrees import add
from harness.tools.role_worktrees import Refused
from harness.tools.role_worktrees.model import git,worktrees


def snapshot(root):
    return {str(p.relative_to(root)):(p.lstat().st_mode,
        p.read_bytes() if p.is_file() and not p.is_symlink() else None)
        for p in [root,*root.rglob('*')]}


@pytest.mark.parametrize('operation',['create','refresh','status'])
@pytest.mark.parametrize('alias',['case','ancestor','host','unicode','tracked-chain','relative-dot'])
@pytest.mark.parametrize('existing',[False,True])
def test_writer_holdout_aliases_refuse_before_publication(fixture,operation,alias,existing):
    f=fixture;holdout=Path(f.value['holdout']).with_name('Café-holdout')
    f.value['holdout']=str(holdout);(f.root/'layout.json').write_text(json.dumps(f.value))
    if existing:holdout.mkdir()
    layout=f.load();a=f.sha();git(f.repo.path,'branch','-f','integration/pilot-roadmap',a)
    old=layout.create('implementor',a) if operation!='create' else None
    source=Path(old['paths']['source']) if old else f.root/'sources/implementor/placeholder/tree'
    case_supported=holdout.parent.with_name(holdout.parent.name.swapcase()).exists()
    target=holdout/'nested/item' if existing else holdout
    if alias in {'case','tracked-chain'} and case_supported:
        target=holdout.with_name(holdout.name.upper())/('nested/item' if existing else '')
    elif alias=='ancestor' and case_supported:target=Path(str(target).swapcase())
    elif alias=='unicode':target=Path(unicodedata.normalize('NFD',str(target)))
    elif alias=='host':
        raw=str(target)
        if raw.startswith('/private/var/'):target=Path(raw[len('/private'):])
        elif raw.startswith('/private/tmp/'):target=Path(raw[len('/private'):])
    raw=str(target)
    if alias=='relative-dot':raw='./'+os.path.relpath(target,source/'nested')
    repo_source=source if operation=='status' else f.repo.path
    (repo_source/'nested').mkdir()
    if alias=='tracked-chain':
        (repo_source/'Middle').symlink_to(target)
        raw='../mIDDLE' if case_supported else '../Middle'
    (repo_source/'nested/link').symlink_to(raw)
    if operation=='status':
        git(source,'add','.');git(source,'commit','-qm','synthetic aliased writer link');b=a
    else:
        f.repo.commit();b=f.sha()
        if operation=='create':git(f.repo.path,'branch','-f','integration/pilot-roadmap',b)
    record=layout.record_path('implementor');before=record.read_bytes() if old else None
    registered=worktrees(f.repo.path)
    with pytest.raises(Refused) as error:
        layout.status('implementor') if operation=='status' else getattr(layout,operation)('implementor',b)
    assert (error.value.code,error.value.kind)==(1,'excluded_revision')
    assert worktrees(f.repo.path)==registered and (record.read_bytes() if record.exists() else None)==before
    if existing:assert list(holdout.iterdir())==[]
    else:assert not holdout.exists()
    if operation=='refresh':assert layout.status('implementor')['sha']==a


def long_root(parent,margin=6):
    limit=os.pathconf(parent,'PC_PATH_MAX')
    raw=str(parent);remaining=limit-margin-len(raw)
    while remaining>0:
        count=min(100,remaining-1)
        if count<1:break
        raw+='/'+'x'*count;remaining=limit-margin-len(raw)
    return Path(raw)


@pytest.mark.parametrize('operation',['status','create','refresh','remove','run','acceptance'])
def test_composed_and_derived_long_paths_keep_unsupported_path(fixture,operation,capsys):
    from harness.tools.role_worktrees import cli,acceptance
    from harness.tools.role_worktrees.model import absolute
    f=fixture;root=long_root(f.root);assert absolute(str(root))==root
    before=snapshot(f.root);registered=worktrees(f.repo.path)
    if operation=='acceptance':
        code=acceptance.main(['--layout',str(root),'--base',f.sha(),'--sha',f.sha()])
        response=json.loads(capsys.readouterr().out);assert response['reason']=='unsupported_path'
    else:
        args=[operation,'--layout',str(root),'--role','review']
        if operation in {'create','refresh'}:args+=['--sha',f.sha()]
        if operation=='run':args+=['--','controlled']
        code=cli.main(args);response=json.loads(capsys.readouterr().err)
        assert response['status']=='unsupported_path'
    assert code==1 and 'xxx' not in json.dumps(response)
    assert snapshot(f.root)==before and worktrees(f.repo.path)==registered


@pytest.mark.parametrize('name',['layout.json','roles.json','review.json','review.active.json'])
def test_C2_metadata_open_errno_is_operational(fixture,monkeypatch,name):
    import errno
    from harness.tools.role_worktrees.model import read_json
    target=fixture.root/name;before=snapshot(fixture.root);original=os.open
    def opened(path,*args,**kwargs):
        if Path(path)==target:raise OSError(errno.ENAMETOOLONG,'synthetic')
        return original(path,*args,**kwargs)
    monkeypatch.setattr(os,'open',opened)
    with pytest.raises(Refused) as error:read_json(target)
    assert (error.value.code,error.value.kind)==(1,'unsupported_path')
    assert snapshot(fixture.root)==before


@pytest.mark.parametrize('operation',['create','refresh'])
def test_C2_generation_errno_preserves_resources(fixture,monkeypatch,operation):
    import errno
    f=fixture;layout=f.load();a=f.sha();ready=layout.create('review',a)
    if operation=='create':layout.remove('review')
    b=add(f,{'public.txt':'next'});before=snapshot(f.root);registered=worktrees(f.repo.path)
    original=Path.mkdir
    def mkdir(path,*args,**kwargs):
        if path.parent==f.root/'sources/review':raise OSError(errno.ENAMETOOLONG,'synthetic')
        return original(path,*args,**kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(Path,'mkdir',mkdir)
        with pytest.raises(Refused) as error:getattr(layout,operation)('review',b)
        assert (error.value.code,error.value.kind)==(1,'unsupported_path')
    assert snapshot(f.root)==before and worktrees(f.repo.path)==registered
    if operation=='refresh':assert layout.status('review')['generation']==ready['generation']


@pytest.mark.parametrize('stage',['mkdir','probe'])
def test_C2_output_errno_releases_unstarted_ownership(fixture,monkeypatch,stage):
    import errno
    from contextlib import contextmanager
    from types import SimpleNamespace
    from harness.tools.role_worktrees import execution
    from test_role_worktrees_round1 import bindings
    f=fixture;layout=f.load();ready=layout.create('review',f.sha());before=snapshot(f.root)
    output=Path(ready['paths']['outputs'])/'runs/long';original=Path.mkdir;handles=[];active=[False]
    original_exists=Path.exists
    @contextmanager
    def pool(*args):
        handle=SimpleNamespace(pid=999998,poll=lambda:None);handles.append(handle);active[0]=True
        try:yield handle
        finally:active[0]=False
    def mkdir(path,*args,**kwargs):
        if path==output and stage=='mkdir':raise OSError(errno.ENAMETOOLONG,'synthetic')
        return original(path,*args,**kwargs)
    def exists(path):
        if path==output and active[0] and stage=='probe':raise OSError(errno.ENAMETOOLONG,'synthetic')
        return original_exists(path)
    monkeypatch.setattr(Path,'mkdir',mkdir);monkeypatch.setattr(Path,'exists',exists)
    with pytest.raises(Refused) as error:
        execution.run(layout,'review',['controlled'],'long',inherited=bindings(f),pool=pool,
            launch=lambda *a,**k:pytest.fail('child launched after unsupported output path'))
    assert (error.value.code,error.value.kind)==(1,'unsupported_path')
    assert handles[0].release_safe is True and snapshot(f.root)==before


def test_C2_host_derived_generation_refuses_before_initialization(fixture):
    f=fixture;root=long_root(f.root.parent,margin=50);root.mkdir(parents=True)
    (root/'layout.json').write_text(json.dumps(f.value));f.root=root
    layout=f.load();before=snapshot(root);registered=worktrees(f.repo.path)
    with pytest.raises(Refused) as error:layout.create('review',f.sha())
    assert (error.value.code,error.value.kind)==(1,'unsupported_path')
    assert snapshot(root)==before and worktrees(f.repo.path)==registered


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('operation',['create','refresh'])
@pytest.mark.parametrize('failure',['ENOSPC','EDQUOT','EIO','ENAMETOOLONG','exists'])
def test_generation_mkdir_failure_preserves_ready_parent(fixture,monkeypatch,role,operation,failure):
    import errno
    from types import SimpleNamespace
    from harness.tools.role_worktrees import layout as lifecycle
    f=fixture;layout=f.load();a=f.sha();ready=layout.create(role,a)
    if operation=='create':layout.remove(role)
    b=add(f,{'public.txt':'next'});parent=f.root/'sources'/role
    collision=parent/('f'*32)
    if failure=='exists':
        parent.chmod(0o755);collision.mkdir();(collision/'evidence').write_text('unmanaged sentinel');parent.chmod(0o555)
    before=snapshot(f.root);registered=worktrees(f.repo.path);original=Path.mkdir
    def mkdir(path,*args,**kwargs):
        if path.parent==parent:raise OSError(getattr(errno,failure),'synthetic')
        return original(path,*args,**kwargs)
    with monkeypatch.context() as patch:
        if failure=='exists':patch.setattr(lifecycle.uuid,'uuid4',lambda:SimpleNamespace(hex='f'*32))
        else:patch.setattr(Path,'mkdir',mkdir)
        with pytest.raises((OSError,Refused)):getattr(layout,operation)(role,b)
    assert snapshot(f.root)==before and worktrees(f.repo.path)==registered
    if operation=='refresh':
        assert layout.status(role)['generation']==ready['generation']
        generation=Path(ready['paths']['generation'])
        with pytest.raises(OSError):generation.rename(generation.with_name('ordinary-moved'))
    if failure=='exists':
        assert (collision/'evidence').read_text()=='unmanaged sentinel'
        parent.chmod(0o755);(collision/'evidence').unlink();collision.rmdir();parent.chmod(0o555)
    assert getattr(layout,operation)(role,b)['sha']==b


@pytest.mark.parametrize('role',['review','validator'])
@pytest.mark.parametrize('ancestor',['role','sources','root'])
def test_C5_readiness_refuses_writable_placement_ancestor(fixture,role,ancestor):
    layout=fixture.load();ready=layout.create(role,fixture.sha())
    target={'role':fixture.root/'sources'/role,'sources':fixture.root/'sources','root':fixture.root}[ancestor]
    target.chmod(0o755)
    try:
        with pytest.raises(Refused) as error:layout.status(role)
        assert (error.value.code,error.value.kind)==(1,'drift')
    finally:target.chmod(0o555)
    assert layout.status(role)['generation']==ready['generation']


@pytest.mark.parametrize('prefix',['a-b','한글','é','e\u0301','ＡＢＣ'])
def test_unicode_literal_password_ids_match_ascii_controls(fixture,prefix):
    from harness.tools.role_worktrees import execution
    from harness.tools.role_worktrees.model import absolute
    f=fixture;layout=f.load();token=f'tests/test_x.py::test[{prefix}-password=1]'
    with pytest.raises(Refused) as error:execution.run(layout,'review',[token],'unicode')
    assert (error.value.code,error.value.kind)==(1,'absent')
    assert absolute(str(f.root)+'/'+token)==f.root/token
    literal=f'docs/literal[{prefix}-password=1].md'
    for selection in ('required','optional'):
        f.value['inputs']['review'][selection]=[literal]
        (f.root/'layout.json').write_text(json.dumps(f.value))
        assert f.load().config.inputs['review'][selection]==[literal]
    assert not (f.root/'sources').exists()


@pytest.mark.parametrize('name',['docs/development.md','harness/tools/role_worktrees/AGENTS.md'])
@pytest.mark.parametrize('operation',['create','refresh','status'])
def test_documented_writer_holdout_link_refusal(fixture,name,operation):
    import re
    from h1_support import ROOT
    f=fixture;layout=f.load();a=f.sha();git(f.repo.path,'branch','-f','integration/pilot-roadmap',a)
    old=layout.create('implementor',a) if operation!='create' else None
    repo=Path(old['paths']['source']) if operation=='status' else f.repo.path
    (repo/'external-link').symlink_to(f.value['holdout'])
    git(repo,'add','.');git(repo,'commit','-qm','synthetic writer link');b=git(repo,'rev-parse','HEAD').decode().strip()
    if operation=='create':git(f.repo.path,'branch','-f','integration/pilot-roadmap',b)
    record=layout.record_path('implementor');before=record.read_bytes() if old else None;registered=worktrees(f.repo.path)
    with pytest.raises(Refused) as error:
        layout.status('implementor') if operation=='status' else getattr(layout,operation)('implementor',b)
    assert (error.value.code,error.value.kind)==(1,'excluded_revision')
    assert worktrees(f.repo.path)==registered and (record.read_bytes() if record.exists() else None)==before
    paragraphs=(ROOT/name).read_text().lower().replace('`','').split('\n\n')
    policies=[p for p in paragraphs if re.search(r'writer[^.]*create[^.]*refresh[^.]*status[^.]*(?:refuse|reject)[^.]*holdout[^.]*exit 1 excluded_revision',p)]
    assert len(policies)==1
    policy=policies[0]
    assert re.search(r'git[^.]*metadata',policy) and re.search(r'aliases[^.]*chains|chains[^.]*aliases',policy)
    assert re.search(r'never[^.]*read[^.]*holdout[^.]*content',policy)


@pytest.mark.parametrize('role',['implementor','review','validator'])
@pytest.mark.parametrize('operation',['create','refresh'])
@pytest.mark.parametrize('directory',['src/','.scratch/pilot-roadmap/reviews/unselected/',
    '.scratch/pilot-roadmap/answers/','.scratch/pilot-roadmap/implementor/'])
def test_hidden_raw_git_names_follow_approved_policy(fixture,monkeypatch,role,operation,directory):
    import sys
    from harness.tools.role_worktrees import projection,execution
    from test_role_worktrees_round1 import bindings,pool
    f=fixture;layout=f.load();a=f.sha();git(f.repo.path,'branch','-f','integration/pilot-roadmap',a)
    old=layout.create(role,a)
    if operation=='create':layout.remove(role);old=None
    oid=git(f.repo.path,'hash-object','-w','--stdin',data=b'SYNTHETIC excluded blob').strip()
    git(f.repo.path,'update-index','-z','--index-info',data=b'100644 '+oid+b' 0\t'+directory.encode()+b'caf\xe9.md\0')
    git(f.repo.path,'commit','-qm','synthetic unsupported tree name');b=f.sha()
    if role=='implementor' and not old:git(f.repo.path,'branch','-f','integration/pilot-roadmap',b)
    before=snapshot(f.root);registered=worktrees(f.repo.path);reads=[];original=projection.blob
    def blob(*args):reads.append(args);return original(*args)
    with monkeypatch.context() as patch:
        patch.setattr(projection,'blob',blob)
        with pytest.raises(Refused) as error:getattr(layout,operation)(role,b)
        assert (error.value.code,error.value.kind)==(1,'unsupported_git_path')
        assert all(item[1][1]!=oid.decode() for item in reads) and 'caf' not in str(error.value)
    assert snapshot(f.root)==before and worktrees(f.repo.path)==registered
    if old:
        assert layout.status(role)['generation']==old['generation'] and layout.status(role)['sha']==a
        assert execution.run(layout,role,[sys.executable,'-c','pass'],'supported-A',inherited=bindings(f),pool=pool)['code']==0


@pytest.mark.parametrize('name',['docs/development.md','harness/tools/role_worktrees/AGENTS.md'])
def test_C6_whole_tree_path_encoding_documentation(name):
    import re
    from h1_support import ROOT
    paragraphs=(ROOT/name).read_text().lower().replace('`','').split('\n\n')
    policies=[p for p in paragraphs if re.search(r'(?:every|all)[^.]*tracked[^.]*pathname[^.]*including[^.]*hidden[^.]*excluded',p)]
    assert len(policies)==1
    policy=policies[0]
    assert 'strict utf-8' in policy and re.search(r'exit 1 unsupported_git_path[^.]*before[^.]*checkout',policy)
    assert re.search(r'excluded[^.]*blob[^.]*(?:unread|never[^.]*read)',policy)
    assert re.search(r'failed refresh[^.]*preserv[^.]*ready',policy)

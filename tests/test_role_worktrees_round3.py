"""Accepted H2 round-3 regressions over synthetic layouts and controlled failures."""

import json
import os
from pathlib import Path
import unicodedata

import pytest

from test_role_worktrees import fixture as fixture
from test_role_worktrees import add
from tools.role_worktrees import Refused
from tools.role_worktrees.model import git,worktrees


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

"""Accepted H2 provisioned-acceptance regressions through the real database helper launch."""

import json
from pathlib import Path
import shlex
import sys

import pytest

from test_role_worktrees import fixture as fixture
from test_role_worktrees_round1 import bindings
from tools.role_worktrees import database, execution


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

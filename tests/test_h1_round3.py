"""Closed-scope H1 round-three regressions over isolated Git repositories."""

import json
import os
from pathlib import Path
import signal
import subprocess
import sys

import pytest

from h1_support import ROOT, Repo, child_script, launched
from tools.h1.common import Invalid
from tools.h1.guard import inspect
from tools.h1.recording import record


def bounded(command, *, data=None, cwd=None):
    child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, cwd=cwd, start_new_session=True)
    try:
        out, err = child.communicate(data, timeout=10)
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        child.communicate()
        pytest.fail('isolated inspection did not finish within 10 seconds')
    return child.returncode, out, err


def refused(repo, rule, *, approve=True):
    result = inspect(repo.path, repo.base)
    assert result.exit_code == 1 and rule in {v.rule for v in result.violations}
    if approve:
        paths = sorted({v.path for v in result.violations})
        repo.approve(paths)
        assert inspect(repo.path, repo.base).violations == []
    return result


@pytest.mark.parametrize('member,call', [('.b',False),("['b']",False),('.b',True)])
def test_node_long_member_chain_inspection_finishes(tmp_path, member, call):
    source = 'const x = a' + member * 30 + ('();' if call else ';')
    repo = Repo(tmp_path/'repo', {'README.md':'base'})
    repo.write('tests/chain.mjs', source)
    code, out, _ = bounded([sys.executable, str(ROOT/'tools/check_test_integrity.py'),
        '--repo', str(repo.path), '--base', repo.base])
    assert code == 0 and b'CHANGE:' not in out
    code, out, _ = bounded(['node', str(ROOT/'tools/h1/parser.mjs'), '.mjs'], data=source.encode())
    assert code == 0
    units = json.loads(out)['units']
    assert len(units) == 1 and units[0][0].count('"type":"MemberExpression"') == 30

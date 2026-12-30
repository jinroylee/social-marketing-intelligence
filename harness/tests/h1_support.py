"""Synthetic Git/trust stores and real controlled child processes for H1."""

from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.tools.h1.common import RULES
from harness.tools.h1.git_inputs import tree, read_blob
from tools.repository import git, root


class Repo:
    def __init__(self, path, files=None):
        self.path = path
        path.mkdir()
        subprocess.run(['git', 'init', '-q', str(path)], check=True)
        git(path, 'config', 'user.email', 'fixture@example.invalid')
        git(path, 'config', 'user.name', 'Synthetic fixture')
        for name, data in (files or {'tests/test_case.py': 'def test_case():\n    assert x == 1\n'}).items():
            self.write(name, data)
        self.base = self.commit()

    def write(self, name, data):
        path = self.path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if data is None:
            path.unlink(missing_ok=True)
        else:
            path.write_bytes(data.encode() if isinstance(data, str) else data)
        return path

    def commit(self):
        git(self.path, 'add', '-A')
        git(self.path, 'commit', '-qm', 'synthetic fixture')
        return git(self.path, 'rev-parse', 'HEAD').decode().strip()

    def approve(self, paths, *, rules=None, malformed=None, revoked=False):
        assert root(self.path) != ROOT  # Never provision the production store.
        before = tree(self.path, self.base)
        entries = []
        for name in paths:
            old = read_blob(self.path, before.get(name), name)
            path = self.path / name
            new = os.fsencode(os.readlink(path)) if path.is_symlink() else path.read_bytes() if path.exists() else None
            mode = '120000' if path.is_symlink() else '100755' if path.exists() and os.access(path, os.X_OK) else '100644' if path.exists() else None
            entries.append({'path': name, 'before_sha256': hashlib.sha256(old).hexdigest() if old is not None else None,
                'after_sha256': hashlib.sha256(new).hexdigest() if new is not None else None,
                'before_mode': before[name].mode if name in before else None, 'after_mode': mode,
                'rules': list(rules or RULES)})
        manifest = malformed if malformed is not None else {'schema_version': 1, 'approvals': [{'ticket': 'H1-test', 'base_sha': self.base, 'paths': entries}]}
        data = manifest if isinstance(manifest, bytes) else json.dumps(manifest).encode()
        blob = subprocess.run(['git', '-C', str(self.path), 'hash-object', '-w', '--stdin'], input=data, capture_output=True, check=True).stdout.strip()
        tools = subprocess.run(['git', '-C', str(self.path), 'mktree'], input=b'100644 blob '+blob+b'\tcheck_approvals.json\n', capture_output=True, check=True).stdout.strip()
        top = subprocess.run(['git', '-C', str(self.path), 'mktree'], input=b'040000 tree '+tools+b'\ttools\n', capture_output=True, check=True).stdout.strip()
        approval = git(self.path, 'commit-tree', top.decode(), '-m', 'synthetic human reference').decode().strip()
        context = {'schema_version': 1, 'approvals': [{'approval_commit': approval, 'manifest_sha256': hashlib.sha256(data).hexdigest(), 'decision_id': 'synthetic-decision'}],
                   'revoked': ['synthetic-decision'] if revoked else []}
        location = self.path / '.git/h1-trust/context.json'
        location.parent.mkdir(parents=True, exist_ok=True)
        location.write_text(json.dumps(context))
        return location


def launched(counter=None, after=None):
    def launch(command, **kwargs):
        if counter is not None:
            counter.append(command)
        process = subprocess.Popen([sys.executable, *command[4:]], **kwargs)
        if after is None:
            return process
        class Observed:
            stdout, pid = process.stdout, process.pid
            def wait(self):
                code = process.wait()
                after()
                return code
        return Observed()
    return launch


def child_script(*, python=b'2 passed in 0.01s\n', node='\u2139 tests 4\n\u2139 pass 4\n\u2139 fail 0\n\u2139 cancelled 0\n\u2139 duration_ms 1\n'.encode(), code=0, prefix=b'', sleep=0):
    return '''import argparse,json,os,sys,time
p=argparse.ArgumentParser();p.add_argument('--base');p.add_argument('--events-file');a=p.parse_args()
assert all(k not in os.environ for k in %r)
events=open(a.events_file,'xb');offset=0
def frame(**v):
    events.write((json.dumps(dict(offset=offset,**v))+'\\n').encode());events.flush()
for stage in ('guard','lint','types','imports','docs','client_catalog','node','database','python','coverage'):
    frame(kind='start',stage=stage)
    data=%r if stage=='node' else %r+%r if stage=='python' else b''
    time.sleep(%r if stage=='python' else 0)
    os.write(1,data);offset+=len(data)
    frame(kind='end',stage=stage,exit_code=%r if stage=='python' else 0)
frame(kind='finish',exit_code=%r)
sys.exit(%r)
''' % (('PYTEST_ADDOPTS','PYTEST_PLUGINS','PYTEST_DISABLE_PLUGIN_AUTOLOAD','PYTHONPATH','PYTHONHOME','NODE_OPTIONS','NODE_PATH'),node,prefix,python,sleep,code,code,code)

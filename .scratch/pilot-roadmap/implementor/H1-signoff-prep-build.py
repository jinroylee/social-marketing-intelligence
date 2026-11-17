"""Prepare immutable request objects and exercise approval only in a disposable clone."""

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
BASE = '4403f6cf6310de88da5a727e5bdeee3afec0cfc2'
CANDIDATE = 'c3a9d7156c4dcdf293c057dd062bf603d9a48ac4'
BRANCH = 'approval/H1-signoff-2026-11-17'
OUT = ROOT / '.scratch/pilot-roadmap/implementor'


def git(repo, *args, data=None, env=None):
    return subprocess.run(['git', '-C', str(repo), *args], input=data, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout


def metadata(path):
    """Observe names/stat metadata only, without reading any real authority bytes."""
    if not path.exists() and not path.is_symlink():
        return {'exists': False}
    result = {}
    def visit(current):
        st = current.lstat()
        result[str(current.relative_to(path))] = [st.st_mode, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]
        if current.is_dir() and not current.is_symlink():
            for child in sorted(current.iterdir()):
                visit(child)
    visit(path)
    return {'exists': True, 'entries': result}


def snapshot(revision):
    result = {}
    for record in git(ROOT, 'ls-tree', '-rz', '--full-tree', revision).split(b'\0'):
        if record:
            fields, path = record.split(b'\t', 1)
            mode, kind, oid = fields.split()
            result[os.fsdecode(path)] = (mode.decode(), oid.decode(), kind.decode())
    return result


def issues(output):
    return [(json.loads(path), int(line), rule) for path, line, rule in re.findall(
        r'^("(?:[^"\\]|\\.)*"):(\d+): ([A-Z_]+): ', output.decode(), re.M)]


def main():
    candidate = git(ROOT, 'rev-parse', CANDIDATE+'^{commit}').decode().strip()
    common = Path(os.fsdecode(git(ROOT, 'rev-parse', '--path-format=absolute', '--git-common-dir').strip())).resolve()
    real_store = common / 'h1-trust'
    before_store = metadata(real_store)
    logs = []
    result_data = None
    try:
        with tempfile.TemporaryDirectory(prefix='h1-signoff-prep-') as temporary:
            clone = Path(temporary) / 'repo'
            subprocess.run(['git', 'clone', '--quiet', '--no-hardlinks', '--no-checkout', str(ROOT), str(clone)], check=True)
            synthetic_common = Path(os.fsdecode(git(clone, 'rev-parse', '--path-format=absolute', '--git-common-dir').strip())).resolve()
            assert synthetic_common != common and not synthetic_common.is_relative_to(common)
            assert not (synthetic_common / 'objects/info/alternates').exists()
            context = synthetic_common / 'h1-trust/context.json'
            assert not context.exists()

            def guard(label, head):
                command = [sys.executable, str(ROOT/'tools/check_test_integrity.py'), '--repo', str(clone), '--base', BASE, '--head', head]
                run = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                logs.append(f'[{label}] command={json.dumps(command)}\n'.encode()+run.stdout+f'command_exit={run.returncode}\n\n'.encode())
                return run, issues(run.stdout)

            unapproved, found = guard('candidate-without-context', candidate)
            assert unapproved.returncode == 1
            assert Counter(rule for _, _, rule in found) == {'PROTECTED_CHANGE': 22, 'TEST_CHANGE': 4, 'ASSERTION_CHANGE': 4}
            paths = {}
            for path, _, rule in found:
                paths.setdefault(path, set()).add(rule)
            assert len(paths) == 23
            assert paths['tests/test_repository_checks.py'] == {'TEST_CHANGE', 'ASSERTION_CHANGE'}
            assert all(rules == {'PROTECTED_CHANGE'} for path, rules in paths.items() if path != 'tests/test_repository_checks.py')
            old, new = snapshot(BASE), snapshot(candidate)
            assert 'tools/check_approvals.json' not in new
            entries = []
            for path, rules in sorted(paths.items()):
                item = {'path': path}
                for prefix, state in [('before', old), ('after', new)]:
                    blob = state.get(path)
                    assert blob is None or blob[2] == 'blob'
                    item[prefix+'_sha256'] = hashlib.sha256(git(ROOT, 'cat-file', 'blob', blob[1])).hexdigest() if blob else None
                    item[prefix+'_mode'] = blob[0] if blob else None
                item['rules'] = sorted(rules)
                entries.append(item)
            manifest = {'schema_version': 1, 'approvals': [{'ticket': 'H1', 'base_sha': BASE, 'paths': entries}]}
            data = (json.dumps(manifest, indent=2, ensure_ascii=True)+'\n').encode()
            manifest_hash = hashlib.sha256(data).hexdigest()
            blob_oid = git(ROOT, 'hash-object', '-w', '--stdin', data=data).decode().strip()
            with tempfile.TemporaryDirectory(prefix='h1-approval-index-') as index_root:
                env = dict(os.environ, GIT_INDEX_FILE=str(Path(index_root)/'index'))
                git(ROOT, 'read-tree', candidate, env=env)
                git(ROOT, 'update-index', '--add', '--cacheinfo', f'100644,{blob_oid},tools/check_approvals.json', env=env)
                tree = git(ROOT, 'write-tree', env=env).decode().strip()
            existing = subprocess.run(['git','-C',str(ROOT),'rev-parse','--verify','refs/heads/'+BRANCH], capture_output=True)
            if existing.returncode == 0:
                approval = existing.stdout.decode().strip()
                assert git(ROOT, 'rev-parse', approval+'^{tree}').decode().strip() == tree
                assert git(ROOT, 'rev-parse', approval+'^').decode().strip() == candidate
            else:
                approval = git(ROOT, 'commit-tree', tree, '-p', candidate, '-m', 'chore(H1): request exact protected-change approval (human installation required)').decode().strip()
                git(ROOT, 'update-ref', 'refs/heads/'+BRANCH, approval, '0'*40)
            assert git(ROOT, 'show', approval+':tools/check_approvals.json') == data
            assert git(ROOT, 'diff-tree', '--no-commit-id', '--name-only', '-r', candidate, approval).decode().splitlines() == ['tools/check_approvals.json']
            (OUT/'H1-signoff-prep-manifest.json').write_bytes(data)
            git(clone, 'fetch', '--quiet', str(ROOT), 'refs/heads/'+BRANCH+':refs/heads/'+BRANCH)
            reference = {'approval_commit': approval, 'manifest_sha256': manifest_hash, 'decision_id': 'H1-signoff-2026-11-17'}
            context.parent.mkdir()
            context.write_text(json.dumps({'schema_version':1,'approvals':[reference],'revoked':[]})+'\n')
            approved, approved_issues = guard('candidate-with-synthetic-context', candidate)
            assert approved.returncode == 0 and approved_issues == []
            manifest_head, manifest_issues = guard('approval-branch-is-not-the-candidate', approval)
            assert manifest_head.returncode == 1 and manifest_issues == [('tools/check_approvals.json',1,'PROTECTED_CHANGE')]
            context.write_text(json.dumps({'schema_version':1,'approvals':[reference],'revoked':[reference['decision_id']]})+'\n')
            revoked, revoked_issues = guard('candidate-with-synthetic-revocation', candidate)
            assert revoked.returncode == 1 and revoked_issues == found
            result_data = dict(base_sha=BASE,candidate_sha=candidate,approval_commit=approval,approval_branch=BRANCH,
                manifest_path='tools/check_approvals.json',manifest_sha256=manifest_hash,manifest_blob_oid=blob_oid,
                covered_paths=entries,proposed_context_entry=reference,real_git_common_dir=str(common),
                real_store_before=before_store,synthetic_common_dir=str(synthetic_common),
                synthetic_exits={'without_context':1,'with_context':0,'approval_branch':1,'revoked':1})
    finally:
        after_store = metadata(real_store)
        logs.append(('real_trust_store_metadata_unchanged='+str(after_store==before_store)+'\n').encode())
        (OUT/'H1-signoff-prep-synthetic.log').write_bytes(b''.join(logs))
        assert after_store == before_store
    assert result_data is not None
    result_data['real_store_after'] = after_store
    result_data['synthetic_directory_removed'] = not Path(result_data['synthetic_common_dir']).exists()
    assert result_data['synthetic_directory_removed']
    (OUT/'H1-signoff-prep-evidence.json').write_text(json.dumps(result_data,indent=2)+'\n')
    print(json.dumps({k:result_data[k] for k in ('candidate_sha','approval_commit','approval_branch','manifest_sha256','synthetic_exits','real_store_before','real_store_after','synthetic_directory_removed')},indent=2))


if __name__ == '__main__':
    main()

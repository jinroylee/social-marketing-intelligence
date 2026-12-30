"""NUL-safe Git snapshots and the fixed, human-provisioned approval channel."""

from dataclasses import dataclass
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tomllib

from tools.repository import FILE_LIMIT, Invalid, commit, encoded, git, secret_path, strict_json

from .common import TOTAL_LIMIT, RULES, digest, shape, version


@dataclass(frozen=True)
class Blob:
    mode: str
    oid: str | None = None
    working: Path | None = None


@dataclass(frozen=True)
class Trust:
    """Validated grants, their execution identity and aggregate input charge."""

    grants: list
    context_digest: str
    input_bytes: int


def common_dir(repo):
    return Path(os.fsdecode(git(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir').strip())).resolve()


def main_root(repo):
    common = common_dir(repo)
    return common.parent if common.name == '.git' else Path(os.fsdecode(git(repo, 'worktree', 'list', '--porcelain').split(b'\n')[0][9:]))


def tree(repo, revision):
    result = {}
    for record in git(repo, 'ls-tree', '-rz', '--full-tree', revision).split(b'\0'):
        if record:
            meta, path = record.split(b'\t', 1)
            mode, _, oid = meta.split()
            result[os.fsdecode(path)] = Blob(mode.decode(), oid.decode())
    return result


def flagged_paths(repo):
    """Read index flags without changing them or opening tracked contents."""
    return [os.fsdecode(entry[2:]) for entry in git(repo, 'ls-files', '-v', '-z').split(b'\0')
        if entry and (entry[:1].islower() or entry[:1].upper() == b'S')]


def views(repo, head=None):
    if head is not None:
        return [tree(repo, commit(repo, head))]
    index = {}
    for record in git(repo, 'ls-files', '-s', '-z').split(b'\0'):
        if record:
            meta, path = record.split(b'\t', 1)
            mode, oid, stage = meta.split()
            if stage != b'0':
                raise Invalid(path='<index>')
            index[os.fsdecode(path)] = Blob(mode.decode(), oid.decode())
    working = dict(index)
    changed = git(repo, 'diff', '--name-only', '-z', '--no-renames').split(b'\0')
    changed += [os.fsencode(path) for path in flagged_paths(repo) if monitored(path)]
    changed += git(repo, 'ls-files', '--others', '--exclude-standard', '-z').split(b'\0')
    for raw in changed:
        if not raw:
            continue
        path = os.fsdecode(raw)
        target = repo / path
        try:
            mode = target.lstat().st_mode
        except FileNotFoundError:
            working.pop(path, None)
            continue
        if stat.S_ISLNK(mode):
            working[path] = Blob('120000', working=target)
        elif stat.S_ISREG(mode):
            working[path] = Blob('100755' if mode & 0o111 else '100644', working=target)
        else:
            working[path] = Blob('unsupported', working=target)
    return [index, working]


def read_blob(repo, blob, path):
    if blob is None:
        return None
    if secret_path(path) or blob.mode not in {'100644', '100755', '120000'}:
        raise Invalid(path=path)
    try:
        if blob.working:
            if blob.mode == '120000':
                return os.fsencode(os.readlink(blob.working))
            if blob.working.stat().st_size > FILE_LIMIT:
                raise Invalid(path=path)
            data = blob.working.read_bytes()
        else:
            if int(git(repo, 'cat-file', '-s', blob.oid)) > FILE_LIMIT:
                raise Invalid(path=path)
            data = git(repo, 'cat-file', 'blob', blob.oid)
        if len(data) > FILE_LIMIT:
            raise Invalid(path=path)
        return data
    except (OSError, ValueError):
        raise Invalid(path=path) from None


def ascii_lower(value):
    return value.translate(str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'))


def protected(path):
    low = ascii_lower(path)
    parts = low.split('/')
    return (any(p in {'agents.md', 'claude.md', 'conftest.py'} for p in parts)
        or parts[0] in {'.github', '.claude', '.codex', '.cursor', '.agents'}
        or low in {'.gitignore', 'pytest.ini', '.pytest.ini', 'pytest.toml', '.pytest.toml', 'tox.ini', 'setup.cfg', 'ruff.toml', '.ruff.toml',
            'tools/check.py', 'tools/check_docs.py', 'tools/check_client.mjs', 'tools/ci_base.py',
            'tools/repository.py', 'tools/stage_runner.py', 'tools/stage_evidence.py',
            'tools/check_approvals.json', 'tools/package.json', 'tools/package-lock.json',
            'tools/docs_freshness.py', 'tools/docs_freshness_allowlist.toml', 'tools/registry_literal_exceptions.toml',
            'tools/generate_client_registry.py'}
        or low.startswith(('harness/state/replay/', 'harness/state/lenses/', 'harness/state/holdout/'))
        or low in {'harness/state/review.md', 'harness/state/harness-v2.md', 'harness/state/templates/validator-vote.md'}
        # All other harness files are protected, except the tests, which have the test rules, and the runtime state.
        or (low.startswith('harness/') and not low.startswith(('harness/state/', 'harness/tests/'))))


def test_path(path):
    """Tell if the syntax rules for tests apply to the path."""
    return path.startswith(('tests/', 'harness/tests/'))


def monitored(path):
    return protected(path) or test_path(path) or ascii_lower(path) == 'pyproject.toml'


def gate_config(data, path):
    try:
        config = tomllib.loads((data or b'').decode())
        tool = config.get('tool', {})
        return {key: tool[key] for key in ('pytest', 'ruff') if key in tool}
    except (ValueError, UnicodeError, RecursionError, AttributeError):
        raise Invalid(path=path) from None


def _full_sha(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{40}', value) is not None


def _path(value):
    return (isinstance(value, str) and value and not any(c in value for c in '*?[]') and '\x00' not in value and not value.startswith('/') and not re.match(r'^[A-Za-z]:', value)
        and PurePosixPath(value).as_posix() == value and all(p not in {'', '.', '..'} for p in value.split('/')))


def trust(repo):
    """Read only the fixed external context and immutable manifest Git objects."""
    context_path = common_dir(repo) / 'h1-trust/context.json'
    try:
        if context_path.exists() and context_path.stat().st_size > FILE_LIMIT:
            raise Invalid(path='<approval-context>')
        raw = context_path.read_bytes() if context_path.exists() else b'{"schema_version":1,"approvals":[],"revoked":[]}'
    except OSError:
        raise Invalid('APPROVAL_INVALID', '<approval-context>') from None
    charged = len(raw) if context_path.exists() else 0
    if charged > TOTAL_LIMIT:
        raise Invalid(path='<approval-context>')
    context = strict_json(raw, '<approval-context>')
    shape(context, ('schema_version', 'approvals', 'revoked')); version(context['schema_version'])
    if (not isinstance(context['approvals'], list) or not isinstance(context['revoked'], list)
            or any(not isinstance(v, str) or not v for v in context['revoked'])):
        raise Invalid('APPROVAL_INVALID', '<approval-context>')
    grants, manifests = [], []
    for entry in context['approvals']:
        shape(entry, ('approval_commit', 'manifest_sha256', 'decision_id'))
        if (not _full_sha(entry['approval_commit']) or not isinstance(entry['manifest_sha256'], str)
            or not re.fullmatch('[0-9a-f]{64}', entry['manifest_sha256']) or not isinstance(entry['decision_id'], str) or not entry['decision_id']):
            raise Invalid('APPROVAL_INVALID', '<approval-context>')
        try:
            oid = tree(repo, commit(repo, entry['approval_commit']))['tools/check_approvals.json']
        except (Invalid, KeyError):
            raise Invalid('APPROVAL_INVALID', '<approvals>') from None
        data = read_blob(repo, oid, 'tools/check_approvals.json')
        charged += len(data)
        if charged > TOTAL_LIMIT:
            raise Invalid(path='<approvals>')
        if digest(data) != entry['manifest_sha256']:
            raise Invalid('APPROVAL_INVALID', '<approvals>')
        manifest = strict_json(data)
        shape(manifest, ('schema_version', 'approvals')); version(manifest['schema_version'])
        if not isinstance(manifest['approvals'], list):
            raise Invalid('APPROVAL_INVALID', '<approvals>')
        for approval in manifest['approvals']:
            shape(approval, ('ticket', 'base_sha', 'paths'))
            if not isinstance(approval['ticket'], str) or not approval['ticket'] or not _full_sha(approval['base_sha']) or not isinstance(approval['paths'], list):
                raise Invalid('APPROVAL_INVALID', '<approvals>')
            for item in approval['paths']:
                shape(item, ('path', 'before_sha256', 'after_sha256', 'before_mode', 'after_mode', 'rules'))
                if not _path(item['path']) or ((repo / item['path']).is_dir() and not (repo / item['path']).is_symlink()) or not isinstance(item['rules'], list) or not item['rules'] or any(not isinstance(r, str) or r not in RULES for r in item['rules']):
                    raise Invalid('APPROVAL_INVALID', '<approvals>')
                for prefix in ('before', 'after'):
                    value, mode = item[prefix + '_sha256'], item[prefix + '_mode']
                    if not ((value is None and mode is None) or (isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value)
                            and isinstance(mode, str) and mode in {'100644', '100755', '120000', '160000'})):
                        raise Invalid('APPROVAL_INVALID', '<approvals>')
                if entry['decision_id'] not in context['revoked']:
                    grants.append((approval['base_sha'], item))
        manifests.append(manifest)
    return Trust(grants, digest(encoded({'context': context, 'manifests': manifests})), charged)


def covered(grants, base, path, old, new, old_mode, new_mode, rule):
    return any(b == base and item['path'] == path and rule in item['rules']
        and item['before_sha256'] == (digest(old) if old is not None else None)
        and item['after_sha256'] == (digest(new) if new is not None else None)
        and item['before_mode'] == old_mode and item['after_mode'] == new_mode for b, item in grants)

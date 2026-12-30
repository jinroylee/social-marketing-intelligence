"""Serialized, script-written attempts bound to source and human approval identity."""

import fcntl
import math
import os
from pathlib import Path, PurePosixPath
import re
import signal
import subprocess
import sys
import time
import uuid

from tools.repository import Invalid, commit, encoded, git, resolve_base, root, strict_json
from tools.stage_evidence import NODE, PYTHON, file_hash, load_frames, outcomes

from .common import digest
from .git_inputs import flagged_paths, main_root, trust

COMMAND = ['uv', 'run', '--locked', 'python', 'tools/check.py']
SANITATION = 'h1-runner-overrides-v1'
OVERRIDES = ('PYTEST_ADDOPTS', 'PYTEST_PLUGINS', 'PYTEST_DISABLE_PLUGIN_AUTOLOAD', 'PYTHONPATH', 'PYTHONHOME', 'NODE_OPTIONS', 'NODE_PATH')
OUTPUTS = (('.scratch', 'pilot-roadmap', 'implementor'), ('.scratch', 'pilot-roadmap', 'harness', 'check-records'))
INTERIM_FIELDS = frozenset({'recorder', 'sha', 'label', 'repo', 'branch', 'command', 'started_at', 'duration_s',
    'exit_code', 'counts', 'maxfail_1', 'check_py_sha256', 'head_still_matches', 'log', 'log_sha256'})


class RerunAvailable(Invalid):
    """An intact matching attempt is invalid, but a new attempt can be appended."""


def _interim(value):
    """Recognize historical bootstrap rows, which never qualify for reuse."""
    return (isinstance(value, dict) and set(value) == INTERIM_FIELDS
        and value['recorder'] == 'check_record.py interim-v1'
        and isinstance(value['sha'], str) and re.fullmatch('[0-9a-f]{40}', value['sha']) is not None
        and value['command'] == ' '.join(COMMAND))


def clean(repo):
    """Inspect names/modes only; output exceptions never admit executable inputs."""
    if flagged_paths(repo):
        return False
    entries = iter(git(repo, 'status', '--porcelain=v1', '-z', '--untracked-files=all').split(b'\0'))
    for entry in entries:
        if not entry:
            continue
        code, path = entry[:2], os.fsdecode(entry[3:])
        if code != b'??':
            return False
        parts = PurePosixPath(path).parts
        if not any(parts[:len(prefix)] == prefix and len(parts) > len(prefix) for prefix in OUTPUTS):
            return False
        file = repo / path
        if file.is_symlink() or file.suffix.lower() in {'.py', '.pyc', '.js', '.mjs', '.cjs', '.sh', '.toml', '.ini', '.cfg', '.yml', '.yaml'} or os.access(file, os.X_OK):
            return False
    return True


def _atomic(path, value):
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temporary.open('xb') as output:
            output.write(encoded(value) + b'\n')
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _append_index(directory, row):
    """Publish the previous byte prefix plus one row without a torn append."""
    path = directory / 'index.jsonl'
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temporary.open('xb') as output:
            if path.exists():
                with path.open('rb') as previous:
                    while chunk := previous.read(65536):
                        output.write(chunk)
            output.write(encoded(row) + b'\n')
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _artifact(directory, value):
    if not isinstance(value, str) or Path(value).name != value or not value or value in {'.', '..'}:
        raise Invalid('RECORD_INVALID')
    path = directory / value
    if path.is_symlink() or not path.is_file():
        raise Invalid('RECORD_INVALID')
    return path


def _read(path):
    try:
        return strict_json(path.read_bytes())
    except (OSError, Invalid):
        raise Invalid('RECORD_INVALID') from None


def _index(directory):
    path = directory / 'index.jsonl'
    if not path.exists():
        return []
    rows = []
    try:
        with path.open('rb') as stream:
            for line in stream:
                if not line.endswith(b'\n'):
                    raise Invalid('RECORD_INVALID')
                value = strict_json(line)
                if not _interim(value) and (not isinstance(value, dict) or set(value) != {'identity', 'sha', 'attempt', 'attempt_sha256'}):
                    raise Invalid('RECORD_INVALID')
                rows.append(value)
    except (OSError, Invalid):
        raise Invalid('RECORD_INVALID') from None
    return rows


def _validate(directory, entry, *, require_valid=True):
    path = _artifact(directory, entry['attempt'])
    if file_hash(path) != entry['attempt_sha256']:
        raise Invalid('RECORD_INVALID')
    value = _read(path)
    if not isinstance(value, dict) or value.get('schema_version') != 1 or type(value.get('schema_version')) is not int:
        raise Invalid('RECORD_INVALID')
    if value.get('identity') != entry['identity'] or value.get('sha') != entry['sha'] or digest(encoded(value.get('execution'))) != entry['identity']:
        raise Invalid('RECORD_INVALID')
    execution = value.get('execution')
    if not isinstance(execution, dict) or set(execution) != {'sha', 'base_sha', 'approval_context', 'command', 'mode', 'guard_schema', 'record_schema', 'sanitation_policy'}:
        raise Invalid('RECORD_INVALID')
    if any(value.get(key) != execution[key] for key in ('sha', 'base_sha', 'approval_context', 'command', 'sanitation_policy')) or execution['command'] != COMMAND or execution['mode'] != 'full' or execution['sanitation_policy'] != SANITATION:
        raise Invalid('RECORD_INVALID')
    if any(type(execution[key]) is not int or execution[key] != 1 for key in ('guard_schema', 'record_schema')):
        raise Invalid('RECORD_INVALID')
    if not isinstance(value.get('duration_s'), (float, int)) or isinstance(value['duration_s'], bool) or not math.isfinite(value['duration_s']) or value['duration_s'] < 0:
        raise Invalid('RECORD_INVALID')
    log = _artifact(directory, value['log_file'])
    frames = _artifact(directory, value['frames_file'])
    if file_hash(log) != value.get('log_sha256') or file_hash(frames) != value.get('frames_sha256'):
        raise Invalid('RECORD_INVALID')
    if value.get('log') != str(log.relative_to(directory.parents[3])):
        raise Invalid('RECORD_INVALID')
    counts, stages, valid = outcomes(log, load_frames(frames), value['exit_code'])
    expected_valid = bool(valid and value.get('source_unchanged') is True and value.get('launch_error') is None)
    if encoded(counts) != encoded(value.get('counts')) or stages != value.get('stages') or type(value.get('valid')) is not bool or expected_valid != value['valid'] or type(value.get('source_unchanged')) is not bool:
        raise Invalid('RECORD_INVALID')
    if require_valid and not expected_valid:
        raise RerunAvailable('RECORD_INVALID')
    return value, path


def _latest(directory, identity, sha):
    rows = _index(directory)
    same_sha = [r for r in rows if not _interim(r) and r['sha'] == sha]
    latest_path = directory / f'{sha[:12]}.json'
    if same_sha:
        latest, _ = _validate(directory, same_sha[-1], require_valid=False)
        if _read(latest_path) != latest:
            raise Invalid('RECORD_INVALID')
    elif latest_path.exists():
        history = [r for r in rows if _interim(r) and r['sha'] == sha]
        if not history or _read(latest_path) != history[-1]:
            raise Invalid('RECORD_INVALID')
    matches = [r for r in rows if r.get('identity') == identity]
    if not matches:
        return None
    value, path = _validate(directory, matches[-1])
    pointer = directory / f'{identity}.latest.json'
    if _read(pointer) != value:
        raise Invalid('RECORD_INVALID')
    return value, path


def record(repo, *, base=None, label='', rerun=False, launch=subprocess.Popen):
    """Run or reuse exactly one matching attempt; launch is a controlled unit-test seam."""
    repo = root(repo)
    if not clean(repo):
        return 2, 'DIRTY_TREE', None
    sha = commit(repo, 'HEAD')
    selected = resolve_base(repo, base)
    context = trust(repo).context_digest
    execution = {'sha': sha, 'base_sha': selected, 'approval_context': context, 'command': COMMAND,
        'mode': 'full', 'guard_schema': 1, 'record_schema': 1, 'sanitation_policy': SANITATION}
    identity = digest(encoded(execution))
    main = main_root(repo)
    directory = main / '.scratch/pilot-roadmap/harness/check-records'
    if directory.resolve() != directory:
        raise Invalid('RECORD_INVALID')
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / f'{identity}.lock').open('a+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not clean(repo):
            return 2, 'DIRTY_TREE', None
        if commit(repo, 'HEAD') != sha or trust(repo).context_digest != context:
            raise Invalid('RECORD_INVALID')
        with (directory / 'index.lock').open('a+b') as index_lock:
            fcntl.flock(index_lock, fcntl.LOCK_EX)
            _index(directory)
        if not rerun:
            previous = _latest(directory, identity, sha)
            if previous:
                value, path = previous
                return value['exit_code'], 'REUSED' if value['exit_code'] == 0 else 'CHECK_FAILED', path
        stamp = f'{sha[:12]}-{time.time_ns()}-{uuid.uuid4().hex}'
        log = directory / f'{stamp}.log'
        frames = directory / f'{stamp}.frames.jsonl'
        attempt = directory / f'{stamp}.json'
        process, code, launch_error = None, None, None
        start = time.monotonic()
        env = {key: value for key, value in os.environ.items() if key not in OVERRIDES}
        env['SMI_CHECK_BASE'] = selected
        command = COMMAND + ['--base', selected, '--events-file', str(frames)]
        try:
            with log.open('xb') as output:
                if not (repo / 'tools/check.py').is_file():
                    raise FileNotFoundError
                process = launch(command, cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, start_new_session=True)
                while chunk := process.stdout.read1(65536):
                    output.write(chunk)
                    output.flush()
                    if hasattr(sys.stdout, 'buffer'):
                        sys.stdout.buffer.write(chunk)
                        sys.stdout.buffer.flush()
                    else:
                        sys.stdout.write(chunk.decode('utf-8', errors='replace'))
                        sys.stdout.flush()
                code = process.wait()
        except (OSError, KeyboardInterrupt):
            if process is None:
                launch_error = 'check_launch_unavailable'
            else:
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                except (OSError, AttributeError):
                    pass
                code = process.wait()
        duration = time.monotonic() - start
        if not log.exists():
            log.touch()
        if not frames.exists():
            frames.touch()
        counts = {'python': dict.fromkeys(PYTHON), 'node': dict.fromkeys(NODE)}
        states = {'python': 'not_run', 'node': 'not_run'}
        valid = False
        try:
            counts, states, valid = outcomes(log, load_frames(frames), code)
        except Invalid:
            pass
        try:
            unchanged = clean(repo) and commit(repo, 'HEAD') == sha and trust(repo).context_digest == context
        except Invalid:
            unchanged = False
        valid = bool(valid and unchanged and launch_error is None)
        value = {'schema_version': 1, 'identity': identity, 'execution': execution, 'sha': sha, 'base_sha': selected,
            'approval_context': context, 'command': COMMAND, 'sanitation_policy': SANITATION, 'label': label,
            'exit_code': code, 'termination': {'signal': -code} if isinstance(code, int) and code < 0 else None,
            'launch_error': launch_error, 'counts': counts, 'stages': states, 'valid': valid,
            'source_unchanged': unchanged, 'duration_s': duration, 'log_file': log.name, 'frames_file': frames.name,
            'log': str(log.relative_to(main)), 'log_sha256': file_hash(log), 'frames_sha256': file_hash(frames)}
        _atomic(attempt, value)
        with (directory / 'index.lock').open('a+b') as index_lock:
            fcntl.flock(index_lock, fcntl.LOCK_EX)
            _index(directory)
            row = {'identity': identity, 'sha': sha, 'attempt': attempt.name, 'attempt_sha256': file_hash(attempt)}
            _append_index(directory, row)
            _atomic(directory / f'{identity}.latest.json', value)
            _atomic(directory / f'{sha[:12]}.json', value)
        if not valid:
            return 2, 'RECORD_INVALID', attempt
        return code, 'RECORDED' if code == 0 else 'CHECK_FAILED', attempt

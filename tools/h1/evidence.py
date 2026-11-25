"""Validate runner frames and extract only terminal, stage-attributed counts."""

import hashlib
import json
import re

from .common import Invalid, encoded

PYTHON = ('passed', 'failed', 'errors', 'skipped', 'xfailed', 'xpassed', 'deselected')
NODE = ('pass', 'fail', 'cancelled')
STAGES = ('guard', 'lint', 'types', 'imports', 'docs', 'client_catalog', 'node', 'database', 'python', 'coverage')
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')


def file_hash(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(65536):
            result.update(chunk)
    return result.hexdigest()


def outcomes(log, frames, child_exit):
    """Rederive states/counts from runner-owned start/end byte offsets."""
    counts = {'python': dict.fromkeys(PYTHON), 'node': dict.fromkeys(NODE)}
    states = {'python': 'not_run', 'node': 'not_run'}
    size = log.stat().st_size
    active, seen, previous, finished = None, [], 0, False
    with log.open('rb') as stream:
        for frame in frames:
            if finished:
                raise Invalid('RECORD_INVALID')
            if not isinstance(frame, dict) or type(frame.get('offset')) is not int or not previous <= frame['offset'] <= size:
                raise Invalid('RECORD_INVALID')
            previous = frame['offset']
            kind = frame.get('kind')
            if kind == 'start':
                stage = frame.get('stage')
                if active is not None or stage not in STAGES or len(seen) >= len(STAGES) or stage != STAGES[len(seen)]:
                    raise Invalid('RECORD_INVALID')
                active = (stage, previous)
                seen.append(stage)
                if stage in states:
                    states[stage] = 'interrupted'
            elif kind == 'end':
                if active is None or active[0] != frame.get('stage') or type(frame.get('exit_code')) is not int:
                    raise Invalid('RECORD_INVALID')
                stage, start = active
                if stage in states:
                    # Only a bounded terminal tail is needed for summaries; all
                    # original output bytes remain in the immutable streamed log.
                    stream.seek(max(start, previous - 1024 * 1024))
                    text = ANSI.sub('', stream.read(previous - stream.tell()).decode('utf-8', errors='replace')).replace('\r', '\n')
                    parsed = python_counts(text) if stage == 'python' else node_counts(text)
                    states[stage] = 'completed' if parsed is not None and frame['exit_code'] >= 0 else 'unparseable'
                    if parsed is not None and frame['exit_code'] >= 0:
                        counts[stage] = parsed
                active = None
            elif kind == 'finish':
                if active is not None or finished or frame.get('exit_code') != child_exit or previous != size:
                    raise Invalid('RECORD_INVALID')
                finished = True
            else:
                raise Invalid('RECORD_INVALID')
    complete = finished and active is None and type(child_exit) is int and child_exit >= 0
    success = complete and child_exit == 0 and seen == list(STAGES) and all(states[s] == 'completed' for s in states)
    if success:
        p, n = counts['python'], counts['node']
        success = not (p['failed'] or p['errors'] or p['deselected'] or n['fail'] or n['cancelled']) and (
            sum(p[k] for k in ('passed', 'failed', 'errors', 'skipped', 'xfailed', 'xpassed')) > 0 and n['pass'] > 0)
    return counts, states, complete and (child_exit != 0 or success)


def python_counts(text):
    lines = [line.strip().strip('= ').strip() for line in text.split('\n') if line.strip()]
    if not lines:
        return None
    final = lines[-1]
    if re.fullmatch(r'no tests ran in [\d.]+s(?: \([^\n]+\))?', final):
        return dict.fromkeys(PYTHON, 0)
    summary = r'((?:\d+ (?:passed|failed|errors?|skipped|xfailed|xpassed|deselected|warnings?|reruns?|subtests passed)(?:, )?)+) in [\d.]+s(?: \([^\n]+\))?'
    match = re.fullmatch(summary, final)
    if not match:
        return None
    if len(lines) > 1 and re.fullmatch(summary, lines[-2]):
        return None
    result = dict.fromkeys(PYTHON, 0)
    for value, key in re.findall(r'(\d+) (passed|failed|errors?|skipped|xfailed|xpassed|deselected)', match[1]):
        key = 'errors' if key in {'error', 'errors'} else key
        if len(value) > 4300:
            return None
        result[key] += int(value)
    return result


def node_counts(text):
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    found = {}
    # Node terminal counters are a contiguous final metadata block. Printed test
    # body text cannot replace it, even when it resembles another runner summary.
    for line in reversed(lines):
        match = re.fullmatch(r'(?:#|ℹ) (tests|suites|pass|fail|cancelled|skipped|todo|duration_ms) ([\d.]+)', line)
        if not match:
            break
        key, value = match.groups()
        if key in found or (key != 'duration_ms' and not value.isdigit()) or len(value) > 4300:
            return None
        found[key] = float(value) if key == 'duration_ms' else int(value)
    return {k: found.get(k, 0) for k in NODE} if {'pass', 'fail'} <= found.keys() else None


def load_frames(path):
    try:
        with path.open('rb') as stream:
            frames = []
            for line in stream:
                if len(line) > 4096:
                    raise Invalid('RECORD_INVALID')
                frames.append(json.loads(line))
            return frames
    except (OSError, ValueError, UnicodeError):
        raise Invalid('RECORD_INVALID') from None


def attempt_digest(value):
    return hashlib.sha256(encoded(value)).hexdigest()

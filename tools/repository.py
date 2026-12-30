"""Bounded Git and JSON inputs of the repository checks.

The shared check and the CI base selection read Git revisions and one JSON event through these functions.
A refusal raises ``Invalid``. It has a rule and a path, and never the inspected text or a raw Git error.
"""

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import subprocess

FILE_LIMIT = 8 * 1024 * 1024


class Invalid(Exception):
    """A sanitized boundary refusal; never carries inspected text or raw errors."""

    def __init__(self, rule='INPUT_INVALID', path='<input>'):
        self.rule, self.path = rule, path


class Parser(argparse.ArgumentParser):
    """An argument parser that exits 2 with one fixed message and does not repeat the refused arguments."""

    def error(self, message):
        self.exit(2, '"<arguments>":1: INPUT_INVALID: Use complete documented flags and valid commits.\n')


def encoded(value):
    """Return the canonical JSON bytes of ``value``: sorted keys, ASCII, no spaces, finite numbers only."""
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False).encode()


def strict_json(data, path='<approvals>'):
    """Decode bounded UTF-8 JSON, rejecting duplicate keys and non-finite numbers."""
    if len(data) > FILE_LIMIT or data.startswith(b'\xef\xbb\xbf'):
        raise Invalid(path=path)
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise Invalid(path=path)
            result[key] = value
        return result
    def integer(value):
        if len(value) > 4300:
            raise Invalid(path=path)
        return int(value)
    def constant(_):
        raise Invalid(path=path)
    try:
        value = json.loads(data.decode('utf-8'), object_pairs_hook=pairs, parse_int=integer, parse_constant=constant)
        stack = [(value, 0)]
        while stack:
            item, depth = stack.pop()
            if isinstance(item, (dict, list)):
                depth += 1
            if depth > 64:
                raise Invalid(path=path)
            if isinstance(item, dict):
                stack.extend((v, depth) for v in item.values())
            elif isinstance(item, list):
                stack.extend((v, depth) for v in item)
        encoded(value)
        return value
    except (UnicodeError, ValueError, TypeError, RecursionError, OverflowError):
        raise Invalid(path=path) from None


def git(repo, *args):
    """Return the output bytes of one Git command in ``repo``."""
    try:
        return subprocess.run(['git', '-C', str(repo), *args], capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        raise Invalid(path='<git>') from None


def root(repo):
    """Return the top directory of the worktree that contains ``repo``."""
    return Path(os.fsdecode(git(repo, 'rev-parse', '--show-toplevel').strip())).resolve()


def commit(repo, value):
    """Return the full commit ID of a revision; a value that Git could read as an option is refused."""
    if not isinstance(value, str) or not value or value.startswith('-'):
        raise Invalid(path='<base>')
    return git(repo, 'rev-parse', '--verify', '--end-of-options', value + '^{commit}').strip().decode('ascii')


def resolve_base(repo, explicit=None):
    """Return the comparison commit: the explicit value, then ``SMI_CHECK_BASE``, then ``HEAD~1``."""
    selected = explicit if explicit is not None else os.environ.get('SMI_CHECK_BASE', 'HEAD~1')
    return commit(repo, selected)


def secret_path(path):
    """Tell if the file name is one of the reserved names of secret files; the file is not opened."""
    name = PurePosixPath(path).name.lower()
    return name.startswith('.env') or name in {'credentials.json', '.credentials.json', 'auth.json', 'id_rsa', 'id_ed25519'}

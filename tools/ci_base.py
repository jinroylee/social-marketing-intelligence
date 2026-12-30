"""Select the comparison commit of a CI run from the event, before the shared check starts."""

import os
from pathlib import Path
import re
import sys

from tools.repository import FILE_LIMIT, Invalid, commit, git, root, secret_path, strict_json


class BaselineUnavailable(Exception):
    """CI cannot establish its requested comparison from available history."""


REMEDY = 'Comparison history is unavailable; fetch the event base or default-branch fork and rerun CI.'


def _fetch(repo, refspec):
    try:
        git(repo, 'fetch', '--no-tags', 'origin', refspec)
    except Invalid:
        raise BaselineUnavailable(REMEDY) from None


def _event_commit(repo, value):
    if not isinstance(value, str) or re.fullmatch('[0-9a-f]{40}', value) is None or value == '0' * 40:
        raise BaselineUnavailable('A valid event comparison commit is required; inspect the push/PR event history.')
    try:
        return commit(repo, value)
    except Invalid:
        _fetch(repo, value)
        try:
            return commit(repo, value)
        except Invalid:
            raise BaselineUnavailable(REMEDY) from None


def select_base(repo, event, event_name):
    """Preserve PR/push bases; resolve a distinct fork for branch/tag creation."""
    try:
        repo = root(repo)
        if not isinstance(event, dict):
            raise BaselineUnavailable(REMEDY)
        if event_name == 'pull_request':
            return _event_commit(repo, event.get('pull_request', {}).get('base', {}).get('sha'))
        if event_name != 'push':
            raise BaselineUnavailable('Unsupported CI event; select an explicit comparison commit.')
        before = event.get('before')
        if before not in (None, '', '0' * 40):
            return _event_commit(repo, before)
        branch = event.get('repository', {}).get('default_branch')
        if not isinstance(branch, str) or not branch:
            raise BaselineUnavailable('The default branch comparison is missing from the event; restore its history.')
        git(repo, 'check-ref-format', '--branch', branch)
        remote = 'refs/remotes/origin/' + branch
        try:
            default = commit(repo, remote)
        except Invalid:
            _fetch(repo, '+refs/heads/' + branch + ':' + remote)
            default = commit(repo, remote)
        candidate = commit(repo, 'HEAD')
        fork = commit(repo, git(repo, 'merge-base', candidate, default).decode().strip())
        if fork == candidate:
            raise BaselineUnavailable('No distinct fork comparison commit is available; provide the intended event history.')
        return fork
    except (Invalid, AttributeError, TypeError, UnicodeError):
        raise BaselineUnavailable(REMEDY) from None


def main():
    """Read only the Actions event file and print the selected public commit ID."""
    try:
        path = Path(os.environ.get('GITHUB_EVENT_PATH', ''))
        if secret_path(str(path)) or not path.is_file() or path.stat().st_size > FILE_LIMIT:
            raise BaselineUnavailable('CI comparison event input is unavailable; restore the Actions event file.')
        event = strict_json(path.read_bytes(), '<ci-event>')
        print(select_base(Path.cwd(), event, os.environ.get('GITHUB_EVENT_NAME', '')))
        return 0
    except BaselineUnavailable as error:
        print('CI comparison unavailable: ' + str(error), file=sys.stderr)
        return 2
    except (Invalid, OSError):
        print('CI comparison unavailable: ' + REMEDY, file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

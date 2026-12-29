"""List the minimum checks for one pilot ticket on a committed tree. Never run tests."""

import argparse
from fnmatch import fnmatchcase
import json
from pathlib import PurePosixPath
import re
import shutil
import subprocess

COMMON = """
test_*_docs.py test_*_routes.py test_h3_registr*.py test_h3_docs_freshness.py
test_h5_static_tools.py test_s20_monitoring_limits.py test_s26_reads.py
test_decisions_commands.py test_task_reads_http.py test_s30_governed.py
h3-registry.test.mjs api.test.mjs tasks.test.mjs
"""
OWNERS = {
    'S28': 'test_cost*.py test_task_*.py test_schedules.py test_schedule_allowance.py',
    'M2': 'test_cost*.py test_assistant*.py test_automated_interpretation.py '
          'test_*configuration.py test_s19_live_*.py monitoring*.test.mjs',
    'L1': 'test_cost*.py test_keyword_discovery.py test_source_capabilit*.py '
          'test_s28_*.py test_schedules.py test_schedule_allowance.py',
    'D1': 'test_*configuration.py test_discovery_*.py discovery-display.test.mjs',
}
REFERENCE = re.compile(r'(?<![\w*-])(?:test_[\w*-]+\.py|[\w*-]+\.test\.mjs)\b')


def git(*args, empty_ok=False):
    """Read committed data from the current repository."""
    binary = shutil.which('git')
    if not binary:
        raise ValueError('git missing')
    # Use fixed subcommands and pass revisions after --end-of-options.
    result = subprocess.run([binary, *args], text=True, stdout=subprocess.PIPE)  # noqa: S603
    if result.returncode == 1 and empty_ok:
        return ''
    result.check_returncode()
    return result.stdout


def inventory(head):
    """Require the test layout of the shared checker."""
    files = set(git('ls-tree', '-rz', '--name-only', head, '--', 'tests').split('\0')) - {''}
    suites = set()
    for path in files:
        name = PurePosixPath(path)
        if name.match('test_*.py') or name.match('*_test.py'):
            if name.parent != PurePosixPath('tests'):
                raise ValueError(f'new test layout {path}')
            suites.add(path)
        elif name.match('*.test.mjs'):
            if name.parent != PurePosixPath('tests/client'):
                raise ValueError(f'new client layout {path}')
            suites.add(path)
    return suites


def m2_freshness_removal(base, head):
    """Match only the M2-C6 removal of the user guide example, including both file modes."""
    path = 'tools/docs_freshness_allowlist.toml'
    entries = [git('ls-tree', '--format=%(objectmode) %(objectname)', ref, '--', path).strip()
               for ref in (base, head)]
    return entries == [
        '100644 4059b1857cdcc23abcf3aa195d6df73510e51ddd',
        '100644 6d737a199a3efe6fd97d07427094ab78f6bab385',
    ]


def plan(ticket, base, head, extra):
    """Return a file ledger. A human checks the changed paths and adds missing callers."""
    base, head = (git('rev-parse', '--verify', '--end-of-options', f'{ref}^{{commit}}').strip() for ref in (base, head))
    git('merge-base', '--is-ancestor', base, head)
    delta = git('diff', '--no-renames', '--name-only', '-z', base, head, '--')
    changed = {p for p in delta.split('\0') if p and not p.startswith('.scratch/')}
    if not changed:
        raise ValueError('no ticket changes')
    suites = inventory(head)
    if inventory(base) - suites:
        raise ValueError('test removal or rename')
    reasons = {path: [] for path in sorted(suites)}
    for path in sorted(changed):
        if path in suites:
            reasons[path].append('new or changed')
        elif ticket == 'M2' and path == 'tools/docs_freshness_allowlist.toml' and m2_freshness_removal(base, head):
            continue
        elif path in ('tests/conftest.py', 'tests/worker_databases.py') or (
            not path.startswith(('src/', 'docs/', 'tests/'))
            and path not in ('GLOSSARY.md', 'README.md', '.env.example')
        ):
            raise ValueError('change outside the pilot scope')
    for path in reasons:
        if path.startswith((f'tests/test_{ticket.lower()}_', f'tests/client/{ticket.lower()}-')):
            reasons[path].append('ticket suite')
    contract = git('show', f'{head}:.scratch/pilot-roadmap/contracts/{ticket}-contract.md')
    for rule, patterns in [
        ('shared contracts', COMMON.split()),
        ('affected owners', OWNERS[ticket].split()),
        ('ticket contract', sorted(set(REFERENCE.findall(contract)))),
    ]:
        if not patterns:
            raise ValueError(f'empty selection for {rule}')
        for pattern in patterns:
            matches = [p for p in reasons if fnmatchcase(PurePosixPath(p).name, pattern)]
            if not matches:
                raise ValueError(f'unresolved test {pattern}')
            for path in matches:
                reasons[path].append(rule)
    # An edited test can also supply fixtures to another suite.
    pending = {p for p in changed if p.startswith('tests/') and p.endswith(('.py', '.mjs'))}
    seen = set()
    while pending:
        path = min(pending)
        pending.remove(path)
        seen.add(path)
        hits = git('grep', '-lzF', '-e', PurePosixPath(path).stem, head, '--', 'tests/*.py',
                   'tests/*.mjs', empty_ok=True)
        for item in hits.split('\0'):
            caller = item.removeprefix(head + ':')
            if not caller or caller == path:
                continue
            if caller in reasons:
                reasons[caller].append(f'references {path}')
            if caller not in seen:
                pending.add(caller)
    for path in extra:
        if path not in suites:
            raise ValueError('unknown extra test')
        reasons[path].append('caller review')
    selected = [p for p, why in reasons.items() if why]
    return {
        'ticket': ticket, 'base': base, 'head': head, 'status': 'requires caller review',
        'review_paths': sorted(changed),
        'python': [p for p in selected if p.endswith('.py')],
        'node': [p for p in selected if p.endswith('.mjs')],
        'reasons': {p: reasons[p] for p in selected},
        'deferred_to_same_suite_in_group_record': [p for p, why in reasons.items() if not why],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ticket', choices=OWNERS)
    parser.add_argument('base')
    parser.add_argument('--head', default='HEAD')
    parser.add_argument('--add', action='append', default=[])
    args = parser.parse_args()
    try:
        print(json.dumps(plan(args.ticket, args.base, args.head, args.add), indent=2))
    except (ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'HOLD. Use the full check. {error}\n')

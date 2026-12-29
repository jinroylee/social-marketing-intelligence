"""List each removed and added line of the existing test files between two commits, with its line number and its ticket.

The ticket of an added line comes from the subject of the commit that `git blame` names. A removed line has the ticket of its hunk.
Usage: python3 changed_lines.py <base> <head> > changed-lines.txt
"""
import re
import subprocess
import sys

base, head = sys.argv[1:3]


def git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True, check=True).stdout


subjects = {}


def ticket(sha):
    if sha not in subjects:
        subject = git('log', '-1', '--format=%s', sha)
        found = re.search(r'\b(S28|M2|L1|D1)\b', subject)
        subjects[sha] = found[1] if found else '?' + sha[:8] + ' ' + subject.strip()
    return subjects[sha]


files = git('diff', '--name-only', '--diff-filter=MDR', base, head, '--', 'tests').split()
total = [0, 0]
tickets = {}
for path in files:
    blame = {}
    for number, line in enumerate(git('blame', '-l', '-s', f'{base}..{head}', '--', path).splitlines(), 1):
        if not line.startswith('^'):
            blame[number] = ticket(line.split()[0])
    print(f'\n== {path}')
    hunks = re.split(r'^(?=@@ )', git('diff', '-U0', base, head, '--', path), flags=re.M)[1:]
    for hunk in hunks:
        old_start, new_start = map(int, re.match(r'@@ -(\d+)(?:,\d+)? \+(\d+)', hunk).groups())
        removed = [line[1:] for line in hunk.splitlines()[1:] if line.startswith('-')]
        added = [line[1:] for line in hunk.splitlines()[1:] if line.startswith('+')]
        names = [blame.get(new_start + offset, '?') for offset in range(len(added))]
        together = '+'.join(sorted(set(names))) or '?'
        tickets.setdefault(path, set()).update(names or ['?'])
        for offset, line in enumerate(removed):
            print(f'- {old_start + offset} [{together}]: {line}')
        for offset, line in enumerate(added):
            print(f'+ {new_start + offset} [{names[offset]}]: {line}')
        total[0] += len(removed)
        total[1] += len(added)
print(f'\nfiles {len(files)}, removed {total[0]}, added {total[1]}')
for path, names in tickets.items():
    print(path, '+'.join(sorted(names)))

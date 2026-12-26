"""List each removed and added line of the existing test files between two commits, with its old or new line number and entry.

Usage: python3 changed_lines.py <base> <head> > changed-lines.txt
"""
import re
import subprocess
import sys

base, head = sys.argv[1:3]
ENTRY = {'test_supplementation': 'T1', 'test_pilot_configuration': 'T2', 'test_source_selection_live': 'T3', 'test_task_callers': 'T4', 'test_task_parity': 'T5',
         'test_task_reads_http': 'T6', 'test_task_status': 'T7', 'tasks.test': 'T8', 'h3_registry_scan': 'T9', 'test_runtime_tick': 'T10',
         'test_runtime_maintenance': 'T11', 'test_runtime_docs': 'T12', 'test_conversation_docs': 'T13', 'test_graph_pages': 'T13', 'test_s20_docs': 'T13',
         'test_s21_docs': 'T13', 'test_runtime_health': 'T14', 'test_s26_client_display': 'T15', 'test_discovery_display': 'T16'}


def git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True, check=True).stdout


files = git('diff', '--name-only', '--diff-filter=MDR', base, head, '--', 'tests').split()
total = [0, 0]
for path in files:
    entry = ENTRY[re.sub(r'\.(py|mjs)$', '', path.rsplit('/', 1)[1])]
    lines = git('diff', '-U0', base, head, '--', path).splitlines()
    print(f'\n== {entry} {path}')
    old = new = 0
    for line in lines[4:]:
        if hunk := re.match(r'@@ -(\d+)(?:,\d+)? \+(\d+)', line):
            old, new = int(hunk[1]), int(hunk[2])
        elif line.startswith('-'):
            print(f'- {old}: {line[1:]}')
            old += 1
            total[0] += 1
        elif line.startswith('+'):
            print(f'+ {new}: {line[1:]}')
            new += 1
            total[1] += 1
print(f'\nfiles {len(files)}, removed {total[0]}, added {total[1]}')

"""List each removed and added line of the existing test files between two commits, with its old or new line number and entry.

Usage: python3 changed_lines.py <base> <head> > changed-lines.txt
"""
import re
import subprocess
import sys

base, head = sys.argv[1:3]
ENTRY = {'test_completion_inbox': 'T1', 'test_campaign_regeneration': 'T2', 'test_assistant_enrichment': 'T3', 'test_decisions_retirement': 'T4',
         'test_quantitative_alerts': 'T5', 'test_semantic_alerts': 'T6', 'test_s19_live_volume': 'T7', 'test_s20_retirement': 'T8', 'test_s22_retirement': 'T9',
         'test_s23_app_routes': 'T10', 'test_s24_app': 'T10', 'test_source_capabilities_api': 'T11', 'test_runtime_health': 'T12', 'test_runtime_docs': 'T13',
         'test_runtime_tick': 'T14', 'test_s26_client_display': 'T15', 'test_decisions_commands': 'T16', 'test_graph_screen': 'T17', 'test_conversation_docs': 'T19',
         'test_graph_pages': 'T19', 'test_s20_docs': 'T19', 'test_s21_docs': 'T19', 'test_s22_docs': 'T19, T29', 'test_h5_static_tools': 'T20',
         'discovery-display.test': 'T22', 'test_runtime_acceptance': 'T23', 'test_client_foundation': 'T26', 'test_s23_engagement_docs': 'T27', 'test_s27_docs': 'T28',
         'test_s24_coverage': 'T30', 'test_task_reads_http': 'T31', 'discovery.test': 'T32', 'test_s24_configuration': 'S29-D2/D5', 'test_s24_reads': 'S29-D2/D5',
         'test_s24_runtime': 'S29-D2/D5', 'test_s24_docs': 'S29-D2/D5', 'test_s27_signoff_checks': 'S29-D2/D5'}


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

"""One temporary product mutation at a time; each file is restored after its run. Each new sign-off check must fail under its mutation.

Usage, from the worktree root through the managed database wrapper: python mutate.py
"""
import re
import subprocess
import sys

TARGET, CLIENT = 'tests/test_s29_signoff_checks.py', 'src/smi_review/static/client/'
M = [
    ('M1 the screen shows the items of a page in the other order', CLIENT + 'inbox.mjs', 'for (const item of rows(data.items)) { const node = itemNode(item);',
     'for (const item of [...rows(data.items)].reverse()) { const node = itemNode(item);'),
    ('M2 the outcome text of an alert is another text', CLIENT + 'catalogs.mjs', "'inbox.outcome.alert_created': 'Alert created'", "'inbox.outcome.alert_created': 'Event recorded'"),
    ('M3 two methods have the same label', CLIENT + 'catalogs.mjs', "'inbox.ownerKind.controversy': 'Semantic X alert'", "'inbox.ownerKind.controversy': 'X volume alert'"),
    ('M4 the architecture has no statement about the email channel', 'docs/architecture.md',
     ' The optional runtime component `notifications` sends source-free emails after a person activates the email channel.', ''),
    ('M5 an old stored reason is renamed', 'src/smi_tasks/lineage/__init__.py', "'supplementary_source_failure'", "'supplementary_source_failed'"),
    ('M6 an old client reason key is renamed', CLIENT + 'catalogs.mjs', "'discovery.runtimeReason.cost_control_missing':", "'discovery.runtimeReason.cost_control_absent':"),
    ('M7 a stored reason of S29 leaves the client map', CLIENT + 'catalogs.mjs', "'monitoring.storedReason.delivery_busy':", "'monitoring.storedReason.delivery_waits':"),
]


def run():
    out = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', TARGET], capture_output=True, text=True).stdout
    return sorted(set(re.findall(r'^(?:FAILED|ERROR) \S+?::(.+?)(?: - .*)?$', out, re.M))), out.strip().splitlines()[-1]


for name, path, old, new in M:
    text = open(path, encoding='utf-8').read()
    assert old in text, name  # M6 and M7 have two places, EN and KO: only the first one changes.
    try:
        open(path, 'w', encoding='utf-8').write(text.replace(old, new, 1))
        print('MUT', name, '->', *run(), flush=True)
    finally:
        open(path, 'w', encoding='utf-8').write(text)
print('RESTORED', *run(), flush=True)

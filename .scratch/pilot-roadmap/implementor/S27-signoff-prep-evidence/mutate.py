"""One temporary product mutation at a time; each file is restored after its run. Each new sign-off check must fail under its mutation.

Usage, from the worktree root through the managed database wrapper: python mutate.py
"""
import re
import subprocess
import sys

P, R = 'src/smi_tasks/plans/', 'src/smi_review/static/client/catalogs.mjs'
PY, JS = 'tests/test_s27_signoff_checks.py', 'tests/client/task-plan.test.mjs'
M = [
    ('M1 a registered reason that no code writes', PY, P + 'codes.py', "    'approved_scope', 'broad_sample_collected',", "    'approved_scope', 'ghost_reason', 'broad_sample_collected',"),
    ('M2 a registered state that no code writes', PY, P + 'codes.py', "'completed', 'stopped')\n", "'completed', 'stopped', 'ghost')\n"),
    ('M3 an old shared code is no plan reason', PY, P + 'codes.py', 'SHARED_REASONS = (STOP_REASONS | WAIT_REASONS) - OWNER_REASONS',
     "SHARED_REASONS = (STOP_REASONS | WAIT_REASONS) - OWNER_REASONS - {'cost_control_missing'}"),
    ('M4 a supplied-reference task reads its old document', PY, P + 'store.py', '        if route not in PLANNED_ROUTES:\n            return None\n',
     "        if route not in PLANNED_ROUTES and not task['has_document']:\n            return None\n"),
    ('M5 TR2 shows the operation ID', PY, 'src/smi_tasks/status.py', "'available_count', 'decided_at')", "'available_count', 'decided_at', 'operation_id')"),
    ('M6 a cost code as a literal in the plan execution', PY, P + '__init__.py', "reason = None if control else 'shared_cost_configuration_required'",
     "reason = None if control else 'cost_control_missing'"),
    ('M7 an old stored reason is renamed', PY, 'src/smi_tasks/lineage/__init__.py', "'supplementary_source_failure'", "'supplementary_source_failed'"),
    ('M8 an old client reason key is renamed', PY, R, "'discovery.runtimeReason.cost_control_missing':", "'discovery.runtimeReason.cost_control_absent':"),
    ('M9 the plan state text shows its code', JS, R, "'task.planState.recorded': 'The task has a saved plan.'", "'task.planState.recorded': 'The plan is recorded.'"),
    ('M10 the method text shows its code', JS, R, "'task.planStatement.registered': 'The saved method versions.'", "'task.planStatement.registered': 'The registered method versions.'"),
]


def run(target):
    command = ['node', '--test', target] if target == JS else [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', target]
    out = subprocess.run(command, capture_output=True, text=True).stdout
    if target == JS:
        return sorted(set(re.findall(r'^✖ (.+?) \(', out, re.M))), ', '.join(re.findall(r'^ℹ ((?:pass|fail) \d+)', out, re.M))
    return sorted(set(re.findall(r'^FAILED \S+?::(.+?)(?: - .*)?$', out, re.M))), out.strip().splitlines()[-1]


for name, target, path, old, new in M:
    text = open(path, encoding='utf-8').read()
    assert old in text, name  # M8 has two places, EN and KO: only the first one changes.
    try:
        open(path, 'w', encoding='utf-8').write(text.replace(old, new, 1))
        print('MUT', name, '->', *run(target), flush=True)
    finally:
        open(path, 'w', encoding='utf-8').write(text)
for target in (PY, JS):
    print('RESTORED', target, *run(target), flush=True)

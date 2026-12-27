"""S29 AC16: each code map of the N1 display equals the set of values that its owner writes (E136, E216).

The sets come from the owners: a constant where the owner has one, else an ``ast`` read of the producer, so a new producer value
without a client text fails here.
"""

from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
from pathlib import Path

from smi_monitoring import alert_events
from smi_monitoring.engagement import method as engagement
from smi_monitoring.semantic.shift import codes as shift
from smi_notifications import codes, contracts
from smi_review import inbox_reads
from smi_runtime.codes import COMPONENTS, STORED_REASONS
from smi_tasks.lineage import TASK_FAILURE_CODES
from smi_tasks.progress import FAILURE_PHASES

ROOT = Path(__file__).parents[1]
NODE = shutil.which('node') or 'node'


def client(expression: str):
    """The value of one JavaScript expression over the display module `m` and the catalog module `c`."""
    script = ("Promise.all([import('./src/smi_review/static/client/inbox-display.mjs'), import('./src/smi_review/static/client/catalogs.mjs')])"
              f".then(([m, c]) => process.stdout.write(JSON.stringify({expression})))")
    process = subprocess.run([NODE, '-e', script], cwd=ROOT, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


def written(path: str, key: str, *, inside: str | None = None) -> set[str]:
    """Each string constant that a dict literal of a module gives to ``key``, also through a conditional expression."""
    def results(node):
        if isinstance(node, ast.IfExp):
            return results(node.body) | results(node.orelse)
        return {node.value} if isinstance(node, ast.Constant) and isinstance(node.value, str) else set()
    tree: ast.AST = ast.parse((ROOT / path).read_text(encoding='utf-8'))
    if inside:
        tree = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == inside)
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for name, value in zip(node.keys, node.values, strict=True):
                if isinstance(name, ast.Constant) and name.value == key:
                    found |= results(value)
    return found


def owner_sets() -> dict[str, set[str]]:
    reads = 'src/smi_review/inbox_reads.py'
    support = {value for path in ('alerts/store.py', 'semantic/store.py', 'engagement/store.py', 'semantic/shift/store.py')
               for value in written(f'src/smi_monitoring/{path}', 'current_support')}
    return {
        'ownerKind': set(codes.OWNER_KINDS), 'ownerState': set(inbox_reads.OWNER_STATES), 'outcome': set(codes.OUTCOMES),
        'attention': set(codes.ATTENTION_STATES), 'disposition': {*codes.DISPOSITIONS, codes.NOT_REGISTERED}, 'deliveryKind': set(codes.DELIVERY_KINDS),
        'deliveryState': set(codes.DELIVERY_STATES), 'attemptState': set(codes.ATTEMPT_STATES), 'deliveryReason': set(codes.DELIVERY_REASONS),
        'channelState': set(codes.CHANNEL_STATES), 'channelReason': {*codes.BLOCK_REASONS, codes.STORAGE_UNINSTALLED}, 'mode': set(codes.MODES),
        'language': set(contracts.LANGUAGES), 'receipt': set(codes.RECEIPT_STATUSES), 'refusal': set(codes.REFUSAL_REASONS),
        'campaignReason': written('src/smi_tasks/notifications/store.py', 'reason', inside='_campaign'), 'support': support,
        'sample': {alert_events.SYNTHETIC, alert_events.SUPPLIED}, 'countBound': written('src/smi_monitoring/alerts/store.py', 'detection_count_bound'),
        'ageBasis': {engagement.MEASURED, engagement.RECEIPT_UPPER_BOUND}, 'direction': set(shift.SHIFT_DIRECTIONS),
        'marketCoverage': written(reads, 'market_coverage'), 'sourceCoverage': written(reads, 'source_coverage'),
        'uncertainty': written(reads, 'uncertainty'), 'freshness': written(reads, 'freshness'), 'evidence': set(inbox_reads.OWNER_STATES) | support,
        'failurePhase': set(FAILURE_PHASES), 'failureCode': set(TASK_FAILURE_CODES)}


def test_e136_e216_each_code_map_equals_its_owner_set():
    maps = client('Object.fromEntries(Object.entries(m.INBOX_MAPS).map(([name, map]) => [name, Object.keys(map)]))')
    expected = owner_sets()
    assert set(maps) == set(expected)
    for name, values in expected.items():
        assert len(maps[name]) == len(set(maps[name])) and set(maps[name]) == values, name
    assert len(expected['refusal']) == 15 and expected['campaignReason'] == {'published_support_unavailable', 'no_new_usable_evidence'}
    assert expected['support'] == {'available', 'unavailable'} and expected['countBound'] == {'exact', 'lower_bound'}


def test_e136_the_actions_the_statement_keys_and_the_runtime_values_have_their_texts():
    keys = client('[Object.keys(c.catalogs.en), Object.keys(c.catalogs.ko)]')
    statement = {'decision', 'population', 'market_coverage', 'source_coverage', 'time_window', 'method_versions', 'evidence', 'uncertainty', 'freshness', 'limits'}
    wanted = {f'inbox.field.{key}' for key in statement | set(inbox_reads.LIMITS)} | {f'inbox.control.{action}' for action in codes.ACTIONS}
    wanted |= {f'{space}.{reason}' for space in ('discovery.runtimeReason', 'monitoring.storedReason') for reason in STORED_REASONS}
    wanted |= {f'discovery.component.{name}' for name in COMPONENTS}
    assert set(codes.RUNTIME_REASONS) <= STORED_REASONS and len(codes.RUNTIME_REASONS) == 15
    for locale in keys:
        assert wanted <= set(locale)


def test_e131_the_catalogs_hold_the_new_prerequisites_and_not_the_old_one():
    text = (ROOT / 'src/smi_review/static/client/catalogs.mjs').read_text(encoding='utf-8')
    assert 'email_transport_uninstalled' not in text
    for space in ('discovery', 'monitoring'):
        for code in ('email_configuration_required', 'email_cost_accounting_uninstalled'):
            assert len(re.findall(rf"^    '{space}\.prerequisite\.{code}': ", text, re.M)) == 2

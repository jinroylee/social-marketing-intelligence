"""S30 AC15: each code map of the P1 display equals the set of values that its owner writes (E127, E130).

The sets come from the owners: a constant where the owner has one, else an ``ast`` read of the producer, so a new producer value
without a client text fails here. ``LEARNING_MAPS.reason`` equals ``P1_REASONS`` in the same order.
"""

from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
from pathlib import Path

from smi_review.learning_reads import ACTIONS, ORIGINAL_LANGUAGE, P1_REASONS, RESULT_KINDS, SUBMISSION
from smi_review.quality.records import LABELS

ROOT = Path(__file__).parents[1]
NODE = shutil.which('node') or 'node'


def client_maps() -> dict[str, list[str]]:
    script = ("import('./src/smi_review/static/client/learning-display.mjs').then(m => process.stdout.write(JSON.stringify("
              "Object.fromEntries(Object.entries(m.LEARNING_MAPS).map(([name, map]) => [name, Object.keys(map)])))))")
    process = subprocess.run([NODE, '-e', script], cwd=ROOT, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


def tree(path: str) -> ast.Module:
    return ast.parse((ROOT / path).read_text(encoding='utf-8'))


def function(path: str, name: str) -> ast.FunctionDef:
    return next(node for node in ast.walk(tree(path)) if isinstance(node, ast.FunctionDef) and node.name == name)


def strings(node: ast.AST) -> set[str]:
    return {item.value for item in ast.walk(node) if isinstance(item, ast.Constant) and isinstance(item.value, str)}


def results(node: ast.AST) -> set[str]:
    """The string constants that an expression can give as its value: a constant, or a branch of a conditional expression."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return {node.value}
    if isinstance(node, ast.IfExp):
        return results(node.body) | results(node.orelse)
    return set()


def quality_values() -> set[str]:
    """Each status that ``records.assessment`` writes into ``quality``: the dict values and each ``quality[key] = ...`` value."""
    body = function('src/smi_review/quality/records.py', 'assessment')
    found: set[str] = set()
    for node in ast.walk(body):
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'quality' and isinstance(node.value, ast.Dict):
            found |= {value.value for value in node.value.values if isinstance(value, ast.Constant)}
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Subscript) and getattr(node.targets[0].value, 'id', None) == 'quality':
            found |= results(node.value)
    return found


def recording_statuses() -> set[str]:
    """Each value of a ``recording_status`` key in a dict literal of the quality owner."""
    found: set[str] = set()
    for node in ast.walk(tree('src/smi_review/quality/store.py')):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values, strict=True):
                if isinstance(key, ast.Constant) and key.value == 'recording_status':
                    found |= results(value)
    return found


def source_fields() -> set[str]:
    """The source field set of the packet support (``quality/sources.py``): the set literal that holds ``caption``."""
    sets = [strings(node) for node in ast.walk(tree('src/smi_review/quality/sources.py')) if isinstance(node, ast.Set)]
    return next(found for found in sets if 'caption' in found)


def shortlist_statuses() -> set[str]:
    """The newest ``shortlist_revisions`` status check of the campaign schema."""
    schema = (ROOT / 'src/smi_campaigns/schema.sql').read_text(encoding='utf-8')
    checks = re.findall(r"shortlist_revisions_status_check CHECK \(status IN \(([^)]*)\)\)", schema)
    return set(re.findall(r"'([^']+)'", checks[-1]))


def support_states() -> set[str]:
    """The planning note support states: the states that ``smi_campaigns.reads`` gives, and the owner's unavailable state."""
    source = (ROOT / 'src/smi_campaigns/planning/store.py').read_text(encoding='utf-8')
    found = {'available', 'review_required', 'unavailable'}
    assert all(f'"{state}"' in source or f"'{state}'" in source for state in ('available', 'unavailable'))
    return found


def test_e130_the_reason_map_is_p1_reasons_in_order():
    assert client_maps()['reason'] == list(P1_REASONS)


def test_e127_each_code_map_equals_its_owner_set():
    maps = {name: set(values) for name, values in client_maps().items()}
    receipts = (ROOT / 'src/smi_review/static/client/learning-form.mjs').read_text(encoding='utf-8')
    expected = {
        'supportState': support_states(),
        'label': set(LABELS),
        'quality': quality_values(),
        'recordingStatus': recording_statuses(),
        'resultKind': set(RESULT_KINDS),
        'translatorKind': {'human', 'automation'},
        'shortlistStatus': shortlist_statuses(),
        'actorKind': {'human', 'automation'},
        'sourceMode': {'current_knowledge', 'frozen_dataset'},
        'action': set(ACTIONS),
        'sourceField': source_fields(),
        'originalLanguage': {ORIGINAL_LANGUAGE},
        'planStatus': {'proposed'},
        'outcomeAccess': {'not_verified'},
        'basis': {'human_supplied'},
        'submission': {SUBMISSION},
        'receipt': set(re.findall(r"'(\w+)'", re.search(r'RECEIPT_STATUSES = Object\.freeze\(\[([^\]]*)\]', receipts)[1])),
    }
    assert set(maps) == set(expected) | {'reason'}
    for name, values in expected.items():
        assert maps[name] == values, name
    assert maps['quality'] == {'pending', 'recorded', 'failed', 'not_validated'}
    assert maps['recordingStatus'] == {'recorded', 'pending', 'support_unavailable'}

"""S26 AC15: each code map of the S1 display equals the set of values that its owner writes (E97 for the non-empty sets).

The sets come from the owners: a constant where the owner has one, else an ``ast`` read of the producer function, so a new
producer value without a client text fails here. The guard reasons (S26-G17) come from each ``dispatch_guard`` callable of
``src``: the string constants and registry attributes that it gives as its result.
"""

from __future__ import annotations

import ast
import hashlib
import importlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from smi_costs import codes as cost_codes, ledger
from smi_review.spending_reads import S1_REASONS, TRUSTED_OPERATIONS

ROOT = Path(__file__).parents[1]
NODE = shutil.which('node') or 'node'
REGISTRIES = ('smi_costs.codes', 'smi_monitoring.polling.codes', 'smi_monitoring.recent.codes', 'smi_monitoring.semantic.codes',
              'smi_campaigns.codes', 'smi_assistant.codes')


def client_maps() -> dict[str, set[str]]:
    script = ("import('./src/smi_review/static/client/spending-display.mjs').then(m => process.stdout.write(JSON.stringify("
              "Object.fromEntries(Object.entries(m.SPENDING_MAPS).map(([name, map]) => [name, Object.keys(map)])))))")
    process = subprocess.run([NODE, '-e', script], cwd=ROOT, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stderr
    return {name: set(values) for name, values in json.loads(process.stdout).items()}


def registry_value(name: str) -> str | None:
    """The value of an UPPER_CASE registry attribute, from the first registry module that defines it."""
    for module_name in REGISTRIES:
        try:
            module = importlib.import_module(module_name)
        except ModuleNotFoundError:
            continue
        if isinstance(getattr(module, name, None), str):
            return getattr(module, name)
    return None


def strings(node: ast.AST) -> set[str]:
    """The string constants and the registry attribute values below one expression (a test or a comparison is skipped)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return {node.value}
    if isinstance(node, ast.Attribute) and node.attr.isupper():
        value = registry_value(node.attr)
        return {value} if value is not None else set()
    if isinstance(node, ast.IfExp):
        return strings(node.body) | strings(node.orelse)
    if isinstance(node, ast.BoolOp):
        return set().union(*(strings(value) for value in node.values))
    return set()


def function(path: str, name: str) -> ast.FunctionDef:
    tree = ast.parse((ROOT / path).read_text())
    return next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == name)


def assigned(path: str, name: str, targets: set[str]) -> set[str]:
    """The values that the function ``name`` assigns to one of ``targets`` (a name or a dict key)."""
    found: set[str] = set()
    for node in ast.walk(function(path, name)):
        if isinstance(node, ast.Assign | ast.AnnAssign) and node.value is not None:
            names = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(target, ast.Name) and target.id in targets for target in names):
                found |= strings(node.value)
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values, strict=True):
                if isinstance(key, ast.Constant) and key.value in targets:
                    found |= strings(value)
    return found


def returned(path: str, name: str) -> set[str]:
    return set().union(*(strings(node.value) for node in ast.walk(function(path, name)) if isinstance(node, ast.Return) and node.value))


def guard_reasons() -> set[str]:
    """The string constants and registry attributes of each ``dispatch_guard`` callable of ``src`` (a lambda or a named function)."""
    found: set[str] = set()
    for path in sorted((ROOT / 'src').rglob('*.py')):
        tree = ast.parse(path.read_text())
        functions = {node.name: node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
        for node in ast.walk(tree):
            if not isinstance(node, ast.keyword) or node.arg != 'dispatch_guard':
                continue
            target = node.value
            if isinstance(target, ast.Name) and target.id in functions and target.id != 'dispatch_guard':
                target = functions[target.id]
            if isinstance(target, ast.Lambda):
                found |= strings(target.body)
            elif isinstance(target, ast.FunctionDef):
                # The result of a named guard: each value given to `reason` and each returned value.
                for inner in ast.walk(target):
                    if isinstance(inner, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'reason' for t in inner.targets):
                        found |= strings(inner.value)
                    if isinstance(inner, ast.Return) and inner.value is not None:
                        found |= strings(inner.value)
    return found


def registered() -> set[str]:
    values: set[str] = set()
    for module_name in REGISTRIES:
        try:
            module = importlib.import_module(module_name)
        except ModuleNotFoundError:
            continue
        values |= {value for key, value in vars(module).items() if key.isupper() and isinstance(value, str)}
    return values


def receipt_statuses() -> set[str]:
    """The SC1 receipt statuses: each constant status of ``_receipt`` and the outcomes of the last return of the claim write."""
    tree = ast.parse((ROOT / 'src/smi_review/spending_scopes.py').read_text())
    constants = {call.args[0].value for call in ast.walk(tree) if isinstance(call, ast.Call) and getattr(call.func, 'id', None) == '_receipt'
                 and isinstance(call.args[0], ast.Constant)}
    last = max((node for node in ast.walk(function('src/smi_costs/store.py', 'configure_scope_request')) if isinstance(node, ast.Return)),
               key=lambda node: node.lineno)
    outcome = next(value for key, value in zip(last.value.keys, last.value.values, strict=True) if getattr(key, 'value', None) == 'outcome')
    return constants | strings(outcome)


def owner_sets() -> dict[str, set[str]]:
    figures = 'src/smi_costs/ledger.py'
    return {
        'reason': set(S1_REASONS), 'classification': set(ledger.CLASSIFICATIONS), 'measurementBasis': set(ledger.MEASUREMENT_BASES),
        'entryKind': set(ledger.ENTRY_KINDS), 'admissionState': set(ledger.ADMISSION_STATES), 'outcome': set(ledger.OUTCOMES),
        'reportBasis': set(ledger.REPORT_BASES), 'actorKind': set(ledger.ACTOR_KINDS), 'costCode': set(cost_codes.COST_CODES),
        'trustedOperation': set(TRUSTED_OPERATIONS),
        'coverageStatus': assigned(figures, 'operation_figures', {'status'}),
        'boundStatus': assigned(figures, 'operation_figures', {'bound_status'}),
        'billingState': assigned(figures, 'operation_figures', {'billing'}),
        'meterHealth': assigned(figures, 'operation_figures', {'health'}),
        'enforcementBasis': returned(figures, 'enforcement_basis'),
        'decision': returned(figures, 'decision') | assigned(figures, 'allowance_figures', {'reason'}),
        'definitionState': assigned('src/smi_costs/store.py', 'stored_scopes', {'state'}),
        'receipt': receipt_statuses(),
        'taskCoverage': assigned('src/smi_costs/store.py', 'task_operations', {'coverage'}),
        'coverageScope': assigned(figures, 'scope_statement', {'market_coverage', 'source_coverage'}),
        'guardReason': guard_reasons(),
    }


def test_ac15_each_code_map_equals_its_owner_set():
    client, owners = client_maps(), owner_sets()
    assert set(client) == set(owners)
    for name, values in owners.items():
        assert values, name
        assert client[name] == values, (name, sorted(client[name] ^ values))


def test_g17_the_guard_reasons_are_the_named_codes():
    assert guard_reasons() == {'semantic_support_changed_before_dispatch', 'ranking_support_changed_before_dispatch',
                               'answer_support_changed_before_dispatch', 'monitoring_poll_reactivation_required',
                               'recent_x_collection_not_permitted', 'monitoring_poll_authority_changed', 'live_x_source_cooldown'}


def test_ac15_the_ast_reader_sees_a_new_producer_value(tmp_path, monkeypatch):
    source = "def operation_figures():\n    status = 'a' if x else 'b'\n    status = 'new_status'\n"
    (tmp_path / 'src').mkdir()
    (tmp_path / 'src' / 'f.py').write_text(source)
    monkeypatch.setattr(__import__(__name__), 'ROOT', tmp_path)
    assert assigned('src/f.py', 'operation_figures', {'status'}) == {'a', 'b', 'new_status'}


def test_e127_the_drift_test_sees_a_new_guard_literal_in_a_copy_of_a_store(tmp_path, monkeypatch):
    """S26-G17: in a copy of `src`, one new `dispatch_guard` literal in a store copy adds one code, so the equality test fails."""
    shutil.copytree(ROOT / 'src', tmp_path / 'src', ignore=shutil.ignore_patterns('__pycache__', '*.mjs', '*.css', '*.json'))
    store = tmp_path / 'src/smi_campaigns/store.py'
    store.write_text(store.read_text() + "\n\ndef _drift():\n    return admit(dispatch_guard=lambda: 'new_guard_literal')\n")
    monkeypatch.setattr(__import__(__name__), 'ROOT', tmp_path)
    assert guard_reasons() - {'new_guard_literal'} == {'semantic_support_changed_before_dispatch', 'ranking_support_changed_before_dispatch',
                                                        'answer_support_changed_before_dispatch', 'monitoring_poll_reactivation_required',
                                                        'recent_x_collection_not_permitted', 'monitoring_poll_authority_changed',
                                                        'live_x_source_cooldown'}
    assert 'new_guard_literal' in guard_reasons()
    with pytest.raises(AssertionError):
        test_g17_the_guard_reasons_are_the_named_codes()


# S26-G18: the digests of these sets at the ticket base 7987374 (sorted JSON, SHA-256; catalog keys of the EN and KO blocks).
BASE_DIGESTS = {
    'COST_CODES': ('3fa694fb330774a4530cfb755e304601b9bec2a407dacc9e8cd5ce6642e6e301', 62),
    'STORED_REASONS': ('e97aef67fc9629369aa804e300ba1f44c53f670faae1ebb2adb91a82e8af66d9', 208),
    'CONTROVERSY_REASONS': ('35da30b6e1e5dab7d4ce54c4c1b620d13e640e66b992a2abfbfcc4a066ceb7be', 87),
    'discovery.runtimeReason.': ('29d3da401a9871471581d769229a7d7572e65b29de0858ab0ac19dddfd477a21', 416),
    'monitoring.storedReason.': ('a9ad722fff8476e09bf8f2c74b0b4cbd077572c81e7856df77fa69f3b7e2be1f', 466),
}


def test_e128_cost_and_consumer_registries_and_their_client_maps_equal_the_base():
    from smi_monitoring.semantic.codes import CONTROVERSY_REASONS
    from smi_runtime.codes import STORED_REASONS
    catalog = (ROOT / 'src/smi_review/static/client/catalogs.mjs').read_text()
    values = {'COST_CODES': cost_codes.COST_CODES, 'STORED_REASONS': STORED_REASONS, 'CONTROVERSY_REASONS': CONTROVERSY_REASONS}
    for prefix in ('discovery.runtimeReason.', 'monitoring.storedReason.'):
        values[prefix] = re.findall(r"'(" + re.escape(prefix) + r"[a-z0-9_]+)':", catalog)
    for name, members in values.items():
        assert (hashlib.sha256(json.dumps(sorted(members)).encode()).hexdigest(), len(members)) == BASE_DIGESTS[name], name

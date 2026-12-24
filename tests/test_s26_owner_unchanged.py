"""S26 E57, E62, E63: the strict owner reads keep their base results after the ledger moved into ``smi_costs.ledger``.

``tests/fixtures/s26/base-owner-results.json`` was recorded from the base code (before S26 changed ``store.py``) over the
ledger of ``s26_ledger.build``. UUIDs become their first-seen order and every ISO time becomes ``<time>``, because both change
by run; each other value is compared exactly.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from s26_ledger import SCOPES, build
from test_tasks import HUMAN

pytestmark = pytest.mark.clock_sensitive

FIXTURE = Path(__file__).parent / 'fixtures' / 's26' / 'base-owner-results.json'
_UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
_TIME = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?[+-]\d{2}:\d{2}')


def normalized(value, names):
    """``value`` with each UUID named by its first-seen order and each ISO time replaced."""
    if isinstance(value, dict):
        return {normalized(k, names): normalized(v, names) for k, v in value.items()}
    if isinstance(value, list):
        return [normalized(v, names) for v in value]
    if isinstance(value, str):
        value = _UUID.sub(lambda m: names.setdefault(m[0], f'<uuid{len(names)}>'), value)
        return _TIME.sub('<time>', value)
    return value


def snapshot(ledger) -> dict:
    """The strict owner results over the built ledger, in a fixed order."""
    costs, names = ledger.costs, {}
    for name in sorted(ledger.operations):
        normalized(ledger.operations[name], names)
    result = {
        'allowance': {scope: costs.allowance(scope, HUMAN) for scope in sorted(SCOPES)},
        'read': {name: costs.read(oid, HUMAN) for name, oid in sorted(ledger.operations.items())},
        'list': costs.list(HUMAN),
        'list_task': costs.list(HUMAN, task_id=ledger.task_id),
        'task_operations': costs.task_operations(ledger.task_id, HUMAN),
        'scope': {scope: costs.scope(scope, HUMAN) for scope in sorted(SCOPES)},
    }
    return normalized(result, names)


def test_e62_strict_owner_reads_equal_the_recorded_base_results(stack, tmp_path):
    ledger = build(stack, tmp_path)
    expected = json.loads(FIXTURE.read_text())
    assert expected['read'], 'the recording holds reads'
    assert snapshot(ledger) == expected


def test_e63_readiness_allowance_diagnostics_are_unchanged(stack, tmp_path):
    """The readiness projection reads ``allowance``; its blocked reason and fields are the base values for each scope."""
    ledger = build(stack, tmp_path)
    expected = json.loads(FIXTURE.read_text())['allowance']
    for scope in SCOPES:
        found = normalized(ledger.costs.allowance(scope, HUMAN), {})
        assert found['blocked_reason'] == expected[scope]['blocked_reason']
        assert {k: v for k, v in found.items() if k != 'updated_at'} == {k: v for k, v in expected[scope].items() if k != 'updated_at'}

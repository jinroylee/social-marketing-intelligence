"""S27 sign-off: the checks that the edited tests T5, T7, T9 and T15 no longer make in the same strength."""

from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

import pytest

import h3_registry_scan as scan
from s27_support import POST, PROFILE, Live
from task_events_support import served_tasks
from test_supplementation import profile
from test_task_status import DEEP, SUPPLEMENTATION, campaign_task, reads_answer, run, sql
from test_tasks import HUMAN
from smi_tasks.plans import codes, store

ROOT = Path(__file__).parents[1]
PLANS = 'src/smi_tasks/plans'
# The 18 reasons and the 14 codes of other owners that the nickname fill stored before S27.
OLD_REASONS = {
    'approved_profile_not_discovered', 'awaiting_mapping', 'capability_unavailable', 'field_already_supported', 'field_observed',
    'field_still_unknown', 'insufficient_information_value', 'knowledge_scan_limit', 'knowledge_support_unavailable', 'primary_source_failure',
    'prior_support_scan_limit', 'profile_supplementation_authorization_required', 'profile_target_not_approved',
    'shared_cost_configuration_required', 'source_failure', 'source_support_unavailable', 'unchanged_evidence', 'valuable_missing_field'}
OLD_SHARED = {
    'live_discovery_disabled', 'live_discovery_credentials_required', 'live_operation_authorization_required', 'live_source_use_authorization_required',
    'record_limit_reached', 'request_limit_reached', 'byte_limit_reached', 'cost_operation_already_executed', 'cost_operation_in_flight_or_uncertain',
    'cost_accounting_period_inactive', 'cost_control_missing', 'cost_scope_paused', 'cost_coverage_unavailable', 'cost_allowance_exhausted'}


def texts(node):
    """The string leaves of an expression; a condition, an ``or`` and a tuple are open."""
    if isinstance(node, ast.Constant):
        return {node.value} if isinstance(node.value, str) else set()
    parts = [node.body, node.orelse] if isinstance(node, ast.IfExp) else node.values if isinstance(node, ast.BoolOp) else []
    return set().union(*map(texts, parts))


def written(name):
    """The literals that the plan owner writes as the ``state`` or the ``reason`` of a step, read from its source."""
    found, argument = set(), {'state': 3, 'reason': 4}[name]
    pair = {'state': 0, 'reason': 1}[name]

    def assigned(target, value):
        if isinstance(target, ast.Name) and target.id == name:
            found.update(texts(value))
        elif isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple) and len(target.elts) == len(value.elts):
            for part, item in zip(target.elts, value.elts, strict=True):
                assigned(part, item)
    for node in ast.walk(ast.parse((ROOT / PLANS / '__init__.py').read_text())):
        if isinstance(node, ast.Call):
            called = node.func.attr if isinstance(node.func, ast.Attribute) else ''
            found.update(*(texts(item.value) for item in node.keywords if item.arg == name))
            if called == 'move' and len(node.args) > argument:
                found.update(texts(node.args[argument]))
            if called == '_stop' and name == 'reason':
                found.update(texts(node.args[0]))
        elif isinstance(node, ast.Dict):
            found.update(*(texts(value) for key, value in zip(node.keys, node.values, strict=True) if isinstance(key, ast.Constant) and key.value == name))
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                assigned(target, node.value)
        elif isinstance(node, ast.For) and isinstance(node.iter, ast.Tuple):
            for item in node.iter.elts:
                assigned(node.target, item)
        elif isinstance(node, ast.FunctionDef) and node.name == '_broad_result':
            for result in ast.walk(node):
                if isinstance(result, ast.Return) and isinstance(result.value, ast.Tuple):
                    found.update(texts(result.value.elts[pair]))
    return found


def test_t5_the_registry_equals_the_values_that_the_owner_source_writes():
    """The old scan read the source of the owner; the edited test compares only the registry with the client maps."""
    assert written('state') == set(codes.STEP_STATES)
    assert written('reason') - set(codes.AVOIDANCE_REASONS) == codes.OWNER_REASONS
    assert {store.decision_of(state) for state in codes.STEP_STATES} == {None, *codes.DECISIONS}


def test_t5_each_code_that_an_old_document_can_hold_stays_a_plan_reason():
    """The old test named 32 codes by their source; the edited test names 14 of them and a count."""
    assert (len(OLD_REASONS), len(OLD_SHARED)) == (18, 14)
    assert OLD_REASONS <= codes.OWNER_REASONS and OLD_SHARED <= codes.SHARED_REASONS


@pytest.mark.parametrize('value', ['"x"', '{"support": 1}', '{"support": [null]}', '{"support": [{"observation_id": 1}]}', '9' * 5001, DEEP],
                         ids=['text', 'number', 'null entry', 'number ID', 'large number', 'deep'])
def test_t7_a_damaged_document_of_a_supplied_reference_task_keeps_the_reads_at_200(stack, tmp_path, value):
    """The edited test moved these values to a keyword task. A supplied-reference task has no plan, so the plan is null."""
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    sql(tasks, SUPPLEMENTATION, (value, task_id))
    assert reads_answer(tasks, task_id)['plan'] is None and tasks.read(task_id, HUMAN)['plan'] is None


@pytest.mark.parametrize(('reply', 'expected'), [
    (PROFILE, {'state': 'completed', 'decision': 'retrieve', 'reason': 'field_observed', 'support_count': 1, 'available_count': 1}),
    ((200, [profile(id='5555')]), {'state': 'stopped', 'decision': 'stop', 'reason': 'source_failure', 'support_count': 1, 'available_count': 1})],
    ids=['completed', 'stopped'])
def test_t7_the_detail_step_of_the_status_has_exactly_its_members(stack, tmp_path, monkeypatch, reply, expected):
    """The old test compared the whole TR2 object; the edited test compares five members of the step."""
    owner = Live(stack, tmp_path, monkeypatch, (POST, reply))
    task_id = owner.run()['task_id']
    with served_tasks(owner.tasks) as client:
        status, body = client.get(f'/tasks/{task_id}')
    detail = body['data']['plan']['steps'][1]
    assert status == 200 and {key: detail.pop(key) for key in expected} == expected
    assert set(detail) == {'number', 'kind', 'route', 'purpose', 'field', 'namespace', 'stop_class', 'source_outcome', 'field_support',
                           'earlier_unknown', 'estimate', 'bounds', 'avoidance', 'decided_at'}


def test_t9_no_module_of_the_plan_owner_writes_a_cost_code_as_a_literal(monkeypatch):
    """The consumer table names only ``codes.py``; the old entry was the module that executed the request."""
    modules = scan.python_files(PLANS)
    assert {f'{PLANS}/__init__.py', f'{PLANS}/store.py', f'{PLANS}/codes.py'} <= set(modules)
    monkeypatch.setitem(scan.CONSUMERS, 'cost', tuple(modules))
    assert set(modules) <= set(scan.scope()['cost'])
    assert [found for found in scan.python_literals() if found.path in modules] == []


# The digests and counts of `tests/test_s26_client_display.py` without S27: the S23 values, because the merged tree (I1) holds S23.
BASE = {'stored': ('2505cb31e4e064dbfe170b40af96bda3abb9c4d217a57b58a2999bdc38a3fe18', 225),
        'discovery.runtimeReason.': ('b1e9733850fa2a05ea8b793e6e728d0d73262feed510898c21bd5d8a2a88e376', 450),
        'monitoring.storedReason.': ('aea53ce5788f8425761c7828458ac4f1272ca9a711a64b339be19f5046b24f45', 500)}


def test_t15_without_the_new_code_the_three_sets_equal_the_base():
    from smi_runtime.codes import STORED_REASONS
    catalog = (ROOT / 'src/smi_review/static/client/catalogs.mjs').read_text()
    values = {'stored': list(STORED_REASONS), **{prefix: re.findall(r"'(" + re.escape(prefix) + r"[a-z0-9_]+)':", catalog) for prefix in BASE if prefix != 'stored'}}
    for name, members in values.items():
        old = sorted(member for member in members if not member.endswith('invalid_discovery_checkpoint'))
        assert (hashlib.sha256(json.dumps(old).encode()).hexdigest(), len(old)) == BASE[name], name

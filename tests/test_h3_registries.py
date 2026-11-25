"""H3 AC10-AC13 agreement tests over the real tree and over synthetic copies of owner modules."""

from __future__ import annotations

import argparse
import ast
import inspect
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import time
from types import SimpleNamespace
import typing

import pytest

import h3_registry_scan as scan

ROOT = scan.ROOT


def copy_tree(tmp_path: Path, *directories: str) -> Path:
    """Copy the registry files and the named owner directories into a synthetic root."""
    root = tmp_path / 'repo'
    for owner, directory in scan.OWNERS.items():
        target = root / directory / 'codes.py'
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / directory / 'codes.py', target)
    for directory in directories:
        shutil.copytree(ROOT / directory, root / directory, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('__pycache__'))
    client = root / scan.CLIENT
    client.mkdir(parents=True, exist_ok=True)
    if not (client / 'api.mjs').exists():
        shutil.copy(ROOT / scan.CLIENT / 'api.mjs', client / 'api.mjs')
    return root


def append(root: Path, path: str, text: str) -> int:
    """Append text to a copied file and return the line number of its first line."""
    file = root / path
    lines = file.read_text().splitlines()
    file.write_text('\n'.join(lines) + '\n' + text + '\n')
    return len(lines) + 1


# Real tree -------------------------------------------------------------------------------------------------


def test_clause_a_passes_on_the_real_tree_and_ignores_excluded_vocabularies():
    """R146: no slot holds an unregistered or built code; ingestion EvidenceError codes and field tuples pass."""
    assert scan.clause_a() == []


def test_baseline_clause_a_result_is_the_two_built_codes():
    """R146: the baseline result recorded before any site edit (see the contract appendix)."""
    baseline = subprocess.run(['git', 'show', 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:src/smi_costs/contracts.py'],
                              cwd=ROOT, capture_output=True, text=True, check=True)
    tree = ast.parse(baseline.stdout)
    built = [line for slot in scan.code_slots(tree) if not isinstance(slot, tuple)
             for line, value in scan.leaves(slot) if value is None]
    assert built == [13]
    recent = ast.parse(subprocess.run(['git', 'show', 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:src/smi_monitoring/recent/store.py'],
                                      cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    assert [line for slot in scan.code_slots(recent) for line, value in scan.leaves(slot) if value is None] == [124]


def test_no_python_literal_equals_a_registered_code_in_scope():
    """AC12 (b): owners, the shared recent emitter and every consumer-table file use registry constants."""
    assert scan.python_literals() == []


def test_no_client_literal_equals_an_api_code_outside_the_registry_module():
    """AC12 client, R75 and R141 on the real tree: api.mjs and i18n.mjs read every API code from registry.mjs."""
    assert scan.client_literals() == []


def test_client_api_and_i18n_import_the_registry_module():
    for name in ('api.mjs', 'i18n.mjs'):
        assert "from './registry.mjs'" in (ROOT / scan.CLIENT / name).read_text(), name


def test_csrf_literal_added_to_a_copy_of_api_mjs_fails(tmp_path):
    """R75: a literal 'csrf_required' in api.mjs outside the registry module fails the agreement test."""
    root = copy_tree(tmp_path)
    line = append(root, f'{scan.CLIENT}/api.mjs', "const stale = 'csrf_required';")
    findings = scan.client_literals(root, exceptions=[])
    assert [(f.path, f.line) for f in findings] == [(f'{scan.CLIENT}/api.mjs', line)]


def test_scope_covers_owners_nested_directories_and_consumer_files():
    files = scan.scope()
    assert 'src/smi_ingestion/adapters/tiktok_keyword/__init__.py' in files['wait']
    assert 'src/smi_ingestion/adapters/bright_data.py' in files['wait']
    assert set(scan.python_files(scan.OWNERS['polling'])) <= set(files['recent'])
    for owner, consumers in scan.CONSUMERS.items():
        for path in consumers:
            assert (ROOT / path).is_file(), path
            assert path in files[owner]


def test_client_literal_scanner_finds_every_spelling():
    """R141 and R75: quoted, unquoted-key and plain template spellings count; a substitution does not."""
    values = scan.codes('api')
    source = "const a = {invalid_request: 'x'};\nif (['retry-read'].includes(a)) {}\nconst t = `csrf_required`;\n" \
             "const u = `${x}csrf_required`;\n// 'conflict' in a comment\nconst r = /'not_found'/.test(s);\n" \
             "error.code === \"unavailable\";\n"
    assert sorted(scan.js_literals(source, values)) == [
        (1, 'invalid_request'), (2, 'retry-read'), (3, 'csrf_required'), (7, 'unavailable')]


def test_client_error_object_slots_are_read_with_conditional_leaves():
    source = "x = {error: {code: 'unavailable', phase: p,\n retry_kind: c ? 'unknown-external-response' : 'same_read', next_action: `inspect`}};"
    assert list(scan.client_error_slots(source)) == [
        (1, 'code', 'unavailable'), (2, 'retry_kind', 'unknown-external-response'), (2, 'retry_kind', 'same_read'),
        (2, 'next_action', 'inspect')]


def test_registry_mjs_and_excepted_freshness_literal_are_outside_the_client_scan():
    """R141 last two cases: registry.mjs is not scanned; the freshness.mjs withhold reason is an exception."""
    assert scan.CLIENT_REGISTRY not in scan.client_files()
    entries = scan.load_exceptions()
    freshness = [f for f in scan.client_literals(exceptions=[]) if f.path.endswith('freshness.mjs')]
    assert freshness and not [f for f in scan.client_literals(exceptions=entries) if f.path.endswith('freshness.mjs')]


def test_exception_file_is_valid_and_every_entry_is_used():
    """R77: each entry matches a literal in its file."""
    entries = scan.load_exceptions()
    assert entries
    assert scan.unused_exceptions() == []


@pytest.mark.parametrize('text,detail', [
    ('[[exception]]\nfile = "a.py"\nliteral = "x"\n', 'exactly'),
    ('[[exception]]\nfile = "a.py"\nliteral = "x"\nreason = ""\n', 'invalid reason'),
    ('[[exception]]\nfile = "a.py"\nliteral = "x"\nreason = "---"\n', 'invalid reason'),
    ('[[exception]]\nfile = "a.py"\nliteral = "x"\nreason = 5\n', 'not a string'),
    ('[[exception]]\nfile = "a.py"\nliteral = "x"\nreason = "ok"\nline = "3"\n', 'exactly'),
    ('[[exception]]\nfile = "a.py"\nliteral = "x"\nreason = "ok"\n[[exception]]\nfile = "a.py"\nliteral = "x"\nreason = "ok"\n', 'duplicate'),
    ('other = 1\n', 'unknown top-level key'),
    ('a = [' * 10000, 'not valid TOML'),
    ('[[exception]]\nfile = "a.py"\nfile = "b.py"\n', 'not valid TOML'),
])
def test_exception_file_validation_rules(tmp_path, text, detail):
    (tmp_path / 'tools').mkdir()
    (tmp_path / scan.EXCEPTIONS_FILE).write_text(text)
    with pytest.raises(ValueError, match=detail):
        scan.load_exceptions(tmp_path)


def test_exception_file_byte_rules(tmp_path):
    (tmp_path / 'tools').mkdir()
    file = tmp_path / scan.EXCEPTIONS_FILE
    for raw, detail in ((b'\xef\xbb\xbf\n', 'BOM'), (b'\xff\n', 'not valid TOML'), (b'#' * 1_048_577, '1 MiB')):
        file.write_bytes(raw)
        with pytest.raises(ValueError, match=detail):
            scan.load_exceptions(tmp_path)
    file.unlink()
    file.mkdir()
    with pytest.raises(ValueError, match='regular file'):
        scan.load_exceptions(tmp_path)


def test_unused_exception_entry_fails(tmp_path):
    root = copy_tree(tmp_path, 'src/smi_costs')
    entries = [{'file': 'src/smi_costs/store.py', 'literal': 'unavailable', 'reason': 'not present'}]
    assert scan.unused_exceptions(root, entries) == entries


def test_exception_entry_exempts_its_literal_from_clause_a_and_ac12(tmp_path):
    """R77: the excepted literal passes in its file only."""
    root = copy_tree(tmp_path, 'src/smi_costs')
    line = append(root, 'src/smi_costs/store.py', "reason = 'cost_scope_paused'")
    entry = [{'file': 'src/smi_costs/store.py', 'literal': 'cost_scope_paused', 'reason': 'other meaning'}]
    assert scan.python_literals(root, entry) == []
    assert scan.clause_a(root, entry) == []
    assert [f.line for f in scan.python_literals(root, [])] == [line]


# Synthetic owners: one row per mechanism (IMPLEM-005/006) ----------------------------------------------


@pytest.mark.parametrize('text', [
    "raise EvidenceError('cost_scope_paused')",
    "require(False, 'cost_scope_paused')",
    "x = {'reason': 'cost_scope_paused'}",
    "reason = 'cost_scope_paused'",
    "for gate, reason in (('enabled', 'cost_scope_paused'),):\n    pass",
])
def test_registered_literal_fails_once_per_mechanism(tmp_path, text):
    """R73, R74: the literal is found at its file and line (AC12) while clause (a) accepts the registered code."""
    root = copy_tree(tmp_path, 'src/smi_costs')
    line = append(root, 'src/smi_costs/admission.py', text)
    findings = scan.python_literals(root, [])
    assert [(f.path, f.line) for f in findings] == [('src/smi_costs/admission.py', line)]
    assert scan.clause_a(root, []) == []


@pytest.mark.parametrize('text,offset', [
    ("raise EvidenceError('cost_new_code')", 0),
    ("reason = ('cost_new_code' if c else COST_SCOPE_PAUSED)", 0),
    ("refuse(reason='cost_new_code')", 0),
    ("for gate, reason in (('enabled', 'cost_new_code'),):\n    pass", 0),
    ("x = {'blocked_reason': 'cost_new_code'}", 0),
    ("require(ok, code='cost_new_code')", 0),
    ("failure_code = 'x'\ny = {'failure_code': 'cost_new_code'}", 1),
    ("status, reason = 'refused', 'cost_new_code'", 0),
])
def test_unregistered_code_in_each_cost_slot_fails_clause_a(tmp_path, text, offset):
    """R76, R137: each recognized slot form names the file and line of the unregistered code."""
    root = copy_tree(tmp_path, 'src/smi_costs')
    line = append(root, 'src/smi_costs/store.py', text)
    findings = scan.clause_a(root, [])
    assert [(f.path, f.line) for f in findings] == [('src/smi_costs/store.py', line + offset)]
    assert 'cost_new_code' in findings[0].text


@pytest.mark.parametrize('text', [
    "for field in ('scope_id', 'provider'):\n    pass",
    "self._finish(i, UNCERTAIN, 'live_x_new_code')",
])
def test_forms_outside_the_slot_boundary_do_not_fail_clause_a(tmp_path, text):
    """R137 fourth and fifth cases."""
    root = copy_tree(tmp_path, 'src/smi_costs', 'src/smi_monitoring/polling')
    append(root, 'src/smi_costs/store.py' if 'field' in text else 'src/smi_monitoring/polling/store.py', text)
    assert scan.clause_a(root, []) == []


@pytest.mark.parametrize('text', ["return_value = {'status': 'paused'}", "finish(status='paused')"])
def test_unregistered_polling_status_fails_clause_a(tmp_path, text):
    """R136."""
    root = copy_tree(tmp_path, 'src/smi_monitoring/polling')
    line = append(root, 'src/smi_monitoring/polling/store.py', text)
    assert [(f.path, f.line) for f in scan.clause_a(root, [])] == [('src/smi_monitoring/polling/store.py', line)]


def test_polling_slot_accepts_a_recent_code_but_not_a_cost_code(tmp_path):
    root = copy_tree(tmp_path, 'src/smi_monitoring/polling')
    append(root, 'src/smi_monitoring/polling/store.py', "require(ok, 'recent_x_collection_not_permitted')")
    assert scan.clause_a(root, []) == []
    line = append(root, 'src/smi_monitoring/polling/store.py', "require(ok, 'cost_scope_paused')")
    assert [f.line for f in scan.clause_a(root, [])] == [line]


@pytest.mark.parametrize('text', [
    "raise EvidenceError(f'invalid_cost_{name}')",
    "raise EvidenceError('invalid_cost_' + name)",
    "text(x, 'workspace')",
    "text(x, 'scope' + suffix)",
])
def test_built_cost_codes_and_unmapped_text_fields_fail_clause_a(tmp_path, text):
    """R138 synthetic sites."""
    root = copy_tree(tmp_path, 'src/smi_costs')
    line = append(root, 'src/smi_costs/store.py', text)
    assert [(f.path, f.line) for f in scan.clause_a(root, [])] == [('src/smi_costs/store.py', line)]


@pytest.mark.parametrize('text', [
    "ApiFault('unavailable', 503, 'same_read')",
    "ApiFault(UNAVAILABLE, 503, retry_kind='same_read')",
    "ApiFault('no_such_code')",
    "ApiFault(code='no_such_code')",
    "self.reject(404, 'no_such_code')",
    "raise ApiFault(f'{x}')",
])
def test_unregistered_api_slot_value_fails_clause_a(tmp_path, text):
    """R140."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, 'src/smi_review/api/router.py', text)
    assert [(f.path, f.line) for f in scan.clause_a(root, [])] == [('src/smi_review/api/router.py', line)]


@pytest.mark.parametrize('text', [
    "def reject(self, status, code='no_such_code'):\n    pass",
    "class ApiFault(Exception):\n    def __init__(self, code='no_such_code', status=400, retry_kind=RETRY):\n        pass",
    "class ApiFault(Exception):\n    def __init__(self, code=INVALID, status=400, retry_kind='same_read'):\n        pass",
])
def test_unregistered_api_default_fails_clause_a(tmp_path, text):
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, 'src/smi_review/api/router.py', text)
    assert {f.line for f in scan.clause_a(root, [])} <= set(range(line, line + 3))
    assert scan.clause_a(root, [])


def test_client_error_object_with_unregistered_value_fails_clause_a(tmp_path):
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', "const e = {code: 'gone_code', retry_kind: RETRY.SAME_READ, next_action: 'retry_read'};")
    assert [f.line for f in scan.clause_a(root, [])] == [line, line]


@pytest.mark.parametrize('text', ["x = wait('provider_waiting')", "y = CollectedBatch((), {}, False, waiting='provider_waiting')",
                                  "def wait(code='provider_waiting'):\n    pass"])
def test_unregistered_wait_code_fails_clause_a(tmp_path, text):
    root = copy_tree(tmp_path, 'src/smi_ingestion')
    line = append(root, 'src/smi_ingestion/runner.py', text)
    assert [(f.path, f.line) for f in scan.clause_a(root, [])] == [('src/smi_ingestion/runner.py', line)]


def test_wait_literals_and_literal_types_in_ingestion_fail_ac12(tmp_path):
    """R143 and R139: adapters are in the owner; another owner's literal needs no exception."""
    root = copy_tree(tmp_path, 'src/smi_ingestion')
    first = append(root, 'src/smi_ingestion/adapters/tiktok_keyword/__init__.py', "x = 'provider_pending'")
    second = append(root, 'src/smi_ingestion/runner.py', "from typing import Literal\nW = Literal['provider_pending']")
    append(root, 'src/smi_ingestion/adapters/bright_data.py', "y = 'response_too_large'")
    lines = [(f.path, f.line) for f in scan.python_literals(root, scan.load_exceptions())]
    assert lines == [('src/smi_ingestion/adapters/tiktok_keyword/__init__.py', first), ('src/smi_ingestion/runner.py', second + 1)]


def test_ingestion_evidence_errors_and_field_name_tuples_do_not_fail_clause_a():
    """R146: excluded vocabularies of the owners stay outside clause (a)."""
    sources = {path: (ROOT / path).read_text() for path in ('src/smi_costs/contracts.py', 'src/smi_costs/reconciliation.py',
                                                         'src/smi_monitoring/recent/store.py', 'src/smi_ingestion/runner.py')}
    assert "for field in ('scope_id', 'provider', 'service')" in sources['src/smi_costs/contracts.py']
    assert "EvidenceError('invalid_collection_wait')" in sources['src/smi_ingestion/runner.py']
    assert scan.clause_a() == []


# Documented lists (AC13 clause (e)) ----------------------------------------------------------------------


def test_marked_documented_lists_equal_their_registries():
    """R57, R58, R59."""
    found, findings = scan.documented()
    assert findings == []
    names = {(path, name) for path, name, _, _ in found}
    assert {('docs/costs.md', 'cost-refusal-reasons'), ('docs/local-review.md', 'api-error-codes'),
            ('docs/local-review.md', 'api-retry-kinds'), ('docs/tasks.md', 'ingestion-wait-codes')} <= names
    costs = next(listed for path, name, _, listed in found if name == 'cost-refusal-reasons')
    assert 'cost_coverage_unavailable' in costs and len(costs) == 5


def _document(tmp_path, text):
    (tmp_path / 'docs').mkdir(exist_ok=True)
    (tmp_path / 'docs/x.md').write_text(text)
    for owner, directory in scan.OWNERS.items():
        (tmp_path / directory).mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / directory / 'codes.py', tmp_path / directory / 'codes.py')
    return scan.documented(tmp_path, ['docs/x.md'])[1]


WAITS = '- `provider_pending`\n- `provider_operation_ambiguous`\n'


def test_documented_list_with_extra_or_missing_code_fails(tmp_path):
    """R60."""
    extra = _document(tmp_path, '# T\n\n<!-- registry: ingestion-wait-codes -->\n' + WAITS + '- `refused`\n<!-- /registry -->\n')
    assert [(f.path, f.line) for f in extra] == [('docs/x.md', 6)]
    missing = _document(tmp_path, '<!-- registry: ingestion-wait-codes -->\n- `provider_pending`\n<!-- /registry -->\n')
    assert [(f.path, f.line) for f in missing] == [('docs/x.md', 1)] and 'provider_operation_ambiguous' in missing[0].text


@pytest.mark.parametrize('text,line', [
    ('<!-- registry: ingestion-wait-codes -->\n' + WAITS, 1),
    ('<!-- registry: ingestion-wait-codes -->\n<!-- registry: cost-codes -->\n' + WAITS + '<!-- /registry -->\n', 2),
    ('<!-- registry: no_such_registry -->\n' + WAITS + '<!-- /registry -->\n', 1),
    ('text\n<!-- /registry -->\n', 2),
])
def test_malformed_markers_fail_naming_document_and_line(tmp_path, text, line):
    """R96."""
    findings = _document(tmp_path, text)
    assert ('docs/x.md', line) in [(f.path, f.line) for f in findings]


def test_marker_text_in_code_span_or_fence_is_not_a_marker_and_repeats_pass(tmp_path):
    """R144."""
    text = ('Use `<!-- registry: api-error-codes -->` as the marker.\n\n```md\n<!-- registry: api-error-codes -->\n```\n\n'
            '<!-- registry: ingestion-wait-codes -->\n| `provider_pending` | `provider_pending` |\n- `provider_operation_ambiguous`\n'
            '<!-- /registry -->\n')
    assert _document(tmp_path, text) == []


def test_all_eleven_marker_names_resolve_to_registry_sets():
    for name, (owner, attribute) in scan.MARKERS.items():
        assert isinstance(scan.registry(owner)[attribute], frozenset), name
    assert len(scan.MARKERS) == 11


# Consumers: handling and documented fallbacks (AC13 (c), (d)) ----------------------------------------------


def test_api_fault_keeps_each_registered_code_and_retry_kind():
    """R62, R64."""
    from smi_review.api import codes
    from smi_review.api.contracts import ApiFault
    for code in codes.ERROR_CODES:
        assert ApiFault(code).code == code
    for kind in codes.RETRY_KINDS:
        assert ApiFault(retry_kind=kind).retry_kind == kind


@pytest.mark.parametrize('value', ['future_code', 'constructor', '', None, 5, 'INVALID_REQUEST'])
def test_api_fault_unknown_values_give_the_documented_generic_fallbacks(value):
    """R63, R65: not dropped; the generic fallbacks."""
    from smi_review.api.contracts import ApiFault
    assert ApiFault(value).code == 'unavailable'
    assert ApiFault(retry_kind=value).retry_kind == 'unknown-external-response'


def test_api_defaults_and_wait_literal_alias_are_unchanged():
    """R139."""
    from smi_ingestion import codes as wait
    from smi_ingestion.contracts import CollectedBatch
    from smi_review.api.contracts import ApiFault
    from smi_review.api.router import ApiRouter
    fault = inspect.signature(ApiFault.__init__).parameters
    assert (fault['code'].default, fault['status'].default, fault['retry_kind'].default) == ('invalid_request', 400, 'new-human-request')
    assert inspect.signature(ApiRouter.reject).parameters['code'].default == 'invalid_request'
    assert typing.get_type_hints(CollectedBatch)['waiting'] == wait.WaitCode | None
    assert frozenset(typing.get_args(wait.WaitCode)) == wait.WAIT_CODES


def test_error_envelope_next_action_maps_each_registered_retry_kind():
    from datetime import datetime, timezone
    from smi_ingestion.evidence_sets import ActorContext
    from smi_review.api import codes
    from smi_review.api.contracts import ApiFault, RequestContext, error_envelope
    context = RequestContext(ActorContext('w', 'a', 'human'), frozenset())
    for kind, action in codes.NEXT_ACTION.items():
        body = error_envelope(ApiFault('conflict', 409, kind), context, datetime(2026, 1, 1, tzinfo=timezone.utc))
        assert body['error']['retry_kind'] == kind and body['error']['next_action'] == action


@pytest.mark.parametrize('code', ['future_code', 5, None, 'invalid_recent_x_source_time', ['cost_scope_paused'], 'COST_SCOPE_PAUSED'])
def test_safe_reason_unknown_values_give_operator_command_failed(code):
    """R70 and R27: a code outside REASONS (also a registered one) gives the generic fallback."""
    from smi_review.configuration.operator import safe_reason
    assert safe_reason(code) == 'operator_command_failed'


def test_safe_reason_keeps_every_installed_reason_and_reasons_are_named_constants():
    """R135, R27: REASONS and STATUSES use individually named registry constants, no literal."""
    from smi_review.configuration import operator
    for code in operator.REASONS:
        assert operator.safe_reason(code) == code
    tree = ast.parse((ROOT / 'src/smi_review/configuration/operator.py').read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and node.targets[0].id in {'REASONS', 'STATUSES'}:
            elements = node.value.args[0].elts
            assert elements and all(isinstance(e, ast.Attribute) for e in elements)
    findings = [f for f in scan.python_literals() if f.path == 'src/smi_review/configuration/operator.py']
    assert findings == []


def test_a_new_cost_registry_code_does_not_enter_operator_reasons(monkeypatch):
    """R27: REASONS is not derived from the cost set."""
    from smi_costs import codes
    from smi_review.configuration import operator
    monkeypatch.setattr(codes, 'COST_NEW_CODE', 'cost_new_code', raising=False)
    monkeypatch.setattr(codes, 'COST_CODES', codes.COST_CODES | {'cost_new_code'})
    assert len(operator.REASONS) == 69
    assert operator.safe_reason('cost_new_code') == 'operator_command_failed'


class _Polling:
    def __init__(self, result):
        self.result = result

    def run_due(self, worker):
        return self.result


@pytest.mark.parametrize('status,expected', [('future', 'failed'), ('UNCERTAIN', 'failed'), (None, 'failed'),
                                              ('uncertain', 'uncertain'), ('ownership_lost', 'ownership_lost')])
def test_operator_status_projection_uses_statuses_with_failed_fallback(status, expected):
    """R71 and the polling-statuses consumer row."""
    from smi_review.configuration.operator import OperatorCommands
    composed = SimpleNamespace(app=SimpleNamespace(recent_polling=_Polling({'status': status, 'reason': 'future_code'}), worker=None))
    projected = OperatorCommands(composed).execute(argparse.Namespace(command='run-x-due'))
    assert projected == {'status': expected, 'reason': 'operator_command_failed'}


def test_each_polling_status_projects_unchanged():
    from smi_monitoring.polling import codes
    from smi_review.configuration.operator import OperatorCommands
    for status in codes.POLLING_STATUSES:
        composed = SimpleNamespace(app=SimpleNamespace(recent_polling=_Polling({'status': status}), worker=None))
        assert OperatorCommands(composed).execute(argparse.Namespace(command='run-x-due')) == {'status': status}


def test_shared_recent_codes_are_defined_once_and_imported_by_polling():
    """R72."""
    from smi_monitoring.polling import codes as polling
    from smi_monitoring.recent import codes as recent
    shared = {'invalid_recent_x_request', 'invalid_recent_x_version', 'monitoring_topic_version_conflict', 'recent_x_collection_not_permitted'}
    assert shared <= recent.RECENT_X_CODES and not shared & polling.POLLING_CODES
    source = (ROOT / 'src/smi_monitoring/polling/store.py').read_text()
    assert 'from smi_monitoring.recent import codes as recent_codes' in source
    for code in shared:
        assert f'recent_codes.{code.upper()}' in source


def test_evidence_store_refuses_an_unknown_wait_before_any_write():
    """R67: no connection is opened."""
    from smi_ingestion.evidence import EvidenceError, EvidenceStore

    class NoDatabase:
        def connect(self):
            raise AssertionError('no write expected')

    store = EvidenceStore.__new__(EvidenceStore)
    store.db = NoDatabase()
    for waiting in ('future_wait', 5, 'PROVIDER_PENDING', ''):
        with pytest.raises(EvidenceError) as raised:
            store.advance('run', {'step': 1}, complete=False, waiting=waiting, request_attempts=1)
        assert raised.value.code == 'invalid_collection_wait'


def test_meter_failure_consumers_import_the_registry_subset():
    """R68: each listed site classifies with METER_FAILURE_REASONS."""
    for path, count in (('src/smi_assistant/store.py', 1), ('src/smi_campaigns/store.py', 2),
                        ('src/smi_monitoring/semantic/store.py', 1), ('src/smi_costs/store.py', 1)):
        source = (ROOT / path).read_text()
        assert source.count('cost_codes.METER_FAILURE_REASONS') == count, path


@pytest.mark.parametrize('field,code', [('scope_id', 'invalid_cost_scope_id'), ('rate_version', 'invalid_cost_rate_version'),
                                        ('reason', 'invalid_cost_reason'), ('assumptions', 'invalid_cost_assumptions')])
def test_cost_text_helper_keeps_each_baseline_code(field, code):
    """R138: each mapped field gives its baseline code byte for byte; an unmapped field raises KeyError."""
    from smi_costs.contracts import text
    from smi_ingestion.evidence import EvidenceError
    for value in ('', '   ', None, 'x' * 201):
        with pytest.raises(EvidenceError) as raised:
            text(value, field)
        assert raised.value.code == code and type(raised.value.code) is str
    assert text('ok', field) == 'ok'


def test_cost_text_helper_unmapped_field_raises_key_error():
    from smi_costs.contracts import text
    with pytest.raises(KeyError):
        text('', 'workspace')
    with pytest.raises(KeyError):
        text('ok', 'workspace')


def test_cost_scope_document_keeps_field_codes():
    from smi_costs import CostScope
    from smi_ingestion.evidence import EvidenceError
    base = dict(scope_id='s', provider='p', service='v', classification='metered', currency='USD',
                period_start='2026-01-01T00:00:00+00:00', period_end='2026-02-01T00:00:00+00:00', unit='u',
                rate_version='r', unit_rate='1')
    for field in ('scope_id', 'provider', 'service', 'unit', 'rate_version'):
        with pytest.raises(EvidenceError) as raised:
            CostScope(**{**base, field: ''}).document()
        assert raised.value.code == f'invalid_cost_{field}'


@pytest.mark.parametrize('field,value', [('cadence_minutes', 0), ('window_minutes', 10081), ('max_records', 101), ('retention_hours', True)])
def test_recent_topic_setting_codes_are_unchanged(field, value):
    """The four topic-setting codes that the baseline built by concatenation."""
    from smi_ingestion.evidence import EvidenceError
    from smi_monitoring.recent.store import RecentMonitoring
    store = RecentMonitoring.__new__(RecentMonitoring)
    store.require_operator = lambda actor: None
    settings = {'query': 'q', 'cadence_minutes': 5, 'window_minutes': 60, 'max_records': 10, 'retention_hours': 24,
                'source_policy_id': 'p', field: value}
    with pytest.raises(EvidenceError) as raised:
        store.configure('topic', settings, None, expected_version=0, request_id='r')
    assert raised.value.code == f'invalid_monitoring_topic_{field}'


# Generator and client registry (AC12, R79, R97, R145) ------------------------------------------------------


GENERATOR = ROOT / 'tools/generate_client_registry.py'


def _generate(*args, cwd=None, root=ROOT):
    return subprocess.run([sys.executable, str(root / 'tools/generate_client_registry.py'), *args], cwd=cwd or root,
                          capture_output=True, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})


def test_registry_mjs_equals_generator_output_and_generation_is_deterministic():
    first, second = _generate(), _generate()
    assert first.returncode == 0 and first.stderr == b''
    assert first.stdout == second.stdout
    assert (ROOT / scan.CLIENT_REGISTRY).read_bytes() == first.stdout


def test_generator_output_has_no_timestamp_or_environment_text():
    output = _generate().stdout.decode()
    assert str(ROOT) not in output and os.environ.get('USER', '\0') not in output
    import re
    assert not re.search(r'\d{4}-\d\d-\d\d', output)


def test_generator_refuses_any_argument_with_usage_error():
    for args in (['x'], ['--help-me'], ['--out', 'f']):
        result = _generate(*args)
        assert result.returncode == 2 and b'usage' in result.stderr and result.stdout == b''


def test_hand_edited_registry_module_differs_from_generator_output(tmp_path):
    """R79."""
    edited = (ROOT / scan.CLIENT_REGISTRY).read_text().replace('"csrf_required"', '"csrf_needed"', 1)
    assert edited.encode() != _generate().stdout


def test_generator_runs_in_a_read_only_tree_and_writes_nothing(tmp_path):
    """R97."""
    root = tmp_path / 'tree'
    for path in ('tools/generate_client_registry.py', 'src/smi_review/api/codes.py'):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / path, root / path)
    before = sorted(p.relative_to(root) for p in root.rglob('*'))
    for path in root.rglob('*'):
        path.chmod(stat.S_IREAD | stat.S_IEXEC if path.is_dir() else stat.S_IREAD)
    try:
        result = _generate(cwd=tmp_path, root=root)
        assert result.returncode == 0 and result.stdout == _generate().stdout
        assert sorted(p.relative_to(root) for p in root.rglob('*')) == before
    finally:
        for path in [root, *root.rglob('*')]:
            path.chmod(stat.S_IRWXU)


def test_client_registry_values_equal_the_python_registry():
    from smi_review.api import codes
    node = shutil.which('node')
    if node is None:
        pytest.fail('Node is required for the client registry rows')
    script = ("import('./src/smi_review/static/client/registry.mjs').then(m => console.log(JSON.stringify("
              "{e: m.ERROR_CODES, r: m.RETRY_KINDS, n: m.NEXT_ACTION, f: Object.isFrozen(m.ERROR_CODES) && Object.isFrozen(m.NEXT_ACTION)})))")
    import json
    result = json.loads(subprocess.run([node, '--input-type=module', '-e', script], cwd=ROOT, capture_output=True, check=True).stdout)
    assert result == {'e': list(codes.ERROR_CODE_ORDER), 'r': list(codes.RETRY_KIND_ORDER), 'n': codes.NEXT_ACTION, 'f': True}


# Documentation (AC16 owner parts) ------------------------------------------------------------------------


@pytest.mark.parametrize('directory,needle', [
    ('src/smi_costs', 'codes.py'), ('src/smi_monitoring/recent', 'codes.py'), ('src/smi_monitoring/polling', 'codes.py'),
    ('src/smi_ingestion', 'codes.py'), ('src/smi_review/api', 'codes.py'), ('src/smi_review/static/client', 'registry.mjs'),
    ('src/smi_review/configuration', 'REASONS'),
])
def test_owner_agents_files_name_the_registry(directory, needle):
    text = (ROOT / directory / 'AGENTS.md').read_text()
    assert needle in text
    assert (ROOT / directory / 'CLAUDE.md').is_symlink()


@pytest.mark.parametrize('reason', ['future_code', '<script>live_x_unavailable</script>', 'z' * 5000])
def test_recent_view_shows_an_unknown_occurrence_reason_as_escaped_text(reason):
    """R55: the polling-codes consumer renders the stored text escaped; the operator gives the generic fallback."""
    import html
    from smi_review import recent_views
    from smi_review.configuration.operator import safe_reason
    topic = {'topic_key': 'k', 'version': 1, 'source_policy': {}, 'windows': [], 'revisions': [],
             'periodic_polling': {'activations': [], 'occurrences': [
                 {'window_end': 'w', 'state': 'waiting', 'reason': reason, 'window_id': None, 'operation_id': None, 'acquisition': {}}]}}
    page = recent_views.topic(topic, {'observations': [], 'has_more': False}, 'csrf', False)
    assert html.escape(reason) in page and '<script>' not in page
    assert safe_reason(reason) == 'operator_command_failed'


def test_recent_view_shows_each_polling_code_unchanged():
    from smi_monitoring.polling import codes
    from smi_review import recent_views
    for reason in sorted(codes.POLLING_CODES):
        topic = {'topic_key': 'k', 'version': 1, 'source_policy': {}, 'windows': [], 'revisions': [],
                 'periodic_polling': {'activations': [], 'occurrences': [
                     {'window_end': 'w', 'state': 'uncertain', 'reason': reason, 'window_id': None, 'operation_id': None, 'acquisition': {}}]}}
        assert f'· {reason}' in recent_views.topic(topic, {'observations': [], 'has_more': False}, 'csrf', False)


# R148: the four topic-setting codes that the baseline built by concatenation -----------------------------

TOPIC_FIELDS = (('cadence_minutes', 1440), ('window_minutes', 10080), ('max_records', 100), ('retention_hours', 720))


def _configure(settings):
    from smi_ingestion.evidence import EvidenceError
    from smi_monitoring.recent.store import RecentMonitoring
    store = RecentMonitoring.__new__(RecentMonitoring)
    store.require_operator = lambda actor: None
    base = {'query': 'q', 'cadence_minutes': 5, 'window_minutes': 60, 'max_records': 10, 'retention_hours': 24,
            'source_policy_id': 'p'}
    with pytest.raises(EvidenceError) as raised:
        store.configure('topic', {**base, **settings}, None, expected_version=0, request_id='r')
    return raised.value.code


@pytest.mark.parametrize('field,high', TOPIC_FIELDS)
@pytest.mark.parametrize('kind', ['zero', 'above', 'bool'])
def test_r148_each_topic_field_gives_its_baseline_code_from_a_registry_constant(field, high, kind):
    from smi_monitoring.recent import codes as recent_codes
    value = {'zero': 0, 'above': high + 1, 'bool': True}[kind]
    code = _configure({field: value})
    assert code == 'invalid_monitoring_topic_' + field
    assert type(code) is str and code == getattr(recent_codes, code.upper())
    assert code in scan.codes('recent')


def test_r148_four_wrong_fields_give_the_first_field_in_baseline_order():
    assert _configure({field: 0 for field, _ in TOPIC_FIELDS}) == 'invalid_monitoring_topic_cadence_minutes'


def test_r148_site_keeps_the_baseline_fields_limits_and_order():
    baseline = subprocess.run(['git', 'show', 'fb3552cef73242161d8806d3ecf1ca5fe9fe3ae6:src/smi_monitoring/recent/store.py'],
                              cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert ("for field, low, high in (('cadence_minutes', 1, 1440), ('window_minutes', 1, 10080), "
            "('max_records', 1, 100), ('retention_hours', 1, 720)):") in ' '.join(baseline.split())
    assert "'invalid_monitoring_topic_' + field" in baseline
    source = (ROOT / 'src/smi_monitoring/recent/store.py').read_text()
    assert "'invalid_monitoring_topic_' + field" not in source
    loops = [node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.For)
             and isinstance(node.target, ast.Tuple) and [e.id for e in node.target.elts] == ['field', 'low', 'high', 'code']]
    assert len(loops) == 1
    rows = [[ast.unparse(e) for e in row.elts] for row in loops[0].iter.elts]
    assert rows == [[repr(field), '1', str(high), f'recent_codes.INVALID_MONITORING_TOPIC_{field.upper()}']
                    for field, high in TOPIC_FIELDS]


@pytest.mark.parametrize('text', [
    "require(ok, 'invalid_monitoring_topic_' + field)",
    "for field, low, high, code in (('cadence_minutes', 1, 1440, 'invalid_monitoring_topic_new'),):\n    pass",
])
def test_r148_built_or_unregistered_topic_code_in_a_recent_slot_fails_clause_a(tmp_path, text):
    root = copy_tree(tmp_path, 'src/smi_monitoring/recent')
    line = append(root, 'src/smi_monitoring/recent/store.py', text)
    assert [(f.path, f.line) for f in scan.clause_a(root, [])] == [('src/smi_monitoring/recent/store.py', line)]


@pytest.mark.parametrize('field', [field for field, _ in TOPIC_FIELDS])
def test_r148_operator_reasons_do_not_gain_the_topic_codes(field):
    from smi_review.configuration import operator
    code = 'invalid_monitoring_topic_' + field
    assert code not in operator.REASONS
    assert operator.safe_reason(code) == 'operator_command_failed'


# H3 review round 1 corrections ----------------------------------------------------------------------------

C9_OWNERS = [('src/smi_costs', 'cost', 'cost_new_code'), ('src/smi_monitoring/recent', 'recent', 'recent_new_code'),
             ('src/smi_monitoring/polling', 'polling', 'polling_new_code')]
C9_FORMS = {
    'direct-local-subclass': "class Probe(EvidenceError):\n    pass\n\n\nraise Probe('{code}')\n",
    'transitive-subclass': "class A(EvidenceError):\n    pass\n\n\nclass B(A):\n    pass\n\n\nraise B('{code}')\n",
    'attribute-base': "class A(errors.EvidenceError):\n    pass\n\n\nclass B(A):\n    pass\n\n\nraise B('{code}')\n",
    'subclass-code-keyword': "class A(EvidenceError):\n    pass\n\n\nclass B(A):\n    pass\n\n\nraise B(code='{code}')\n",
    'direct-evidence-error': "raise EvidenceError('{code}')\n",
}


@pytest.mark.parametrize('form', sorted(C9_FORMS))
@pytest.mark.parametrize('owner,label,code', C9_OWNERS)
def test_c9_evidence_error_subclass_positional_code_fails_clause_a(tmp_path, owner, label, code, form):
    """AC13(a) slot table, constraint 35: EvidenceError and each direct or transitive subclass hold a code."""
    root = copy_tree(tmp_path)
    text = C9_FORMS[form].format(code=code)
    (root / owner / 'probe.py').write_text(text)
    line = len(text.splitlines())
    assert scan.clause_a(root, exceptions=[]) == [scan.Finding(f'{owner}/probe.py', line,
                                                               f"unregistered {label} code '{code}'")]


@pytest.mark.parametrize('quote', ["'", '"', ''], ids=['single-quoted', 'double-quoted', 'unquoted-control'])
def test_c10_quoted_error_object_keys_are_clause_a_slots(tmp_path, quote):
    """AC13(a) slot table: a string key code, retry_kind or next_action is a slot like the unquoted key."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    keys = [f'{quote}{key}{quote}' for key in ('code', 'retry_kind', 'next_action')]
    line = append(root, f'{scan.CLIENT}/api.mjs',
                  f"const e = {{error: {{{keys[0]}: 'gone_code', {keys[1]}: 'gone-retry', {keys[2]}: 'gone-action'}}}};")
    path = f'{scan.CLIENT}/api.mjs'
    assert sorted(scan.clause_a(root, []), key=str) == sorted(
        (scan.Finding(path, line, f"unregistered API code '{value}'") for value in ('gone_code', 'gone-retry', 'gone-action')),
        key=str)


C11_LIST = '<!-- registry: ingestion-wait-codes -->\n- `gone_wait`\n' + WAITS + '<!-- /registry -->\n'


def test_c11_marked_list_in_any_agents_document_is_checked(tmp_path):
    """Checked documents, constraint 2, AC13(e): the scan reads the freshness check's tracked document set."""
    root = copy_tree(tmp_path)
    for document in ('docs/x.md', 'examples/demo/AGENTS.md', '.github/AGENTS.md', '.scratch/notes/AGENTS.md'):
        (root / document).parent.mkdir(parents=True, exist_ok=True)
        (root / document).write_text(C11_LIST)
    (root / 'examples/demo/CLAUDE.md').symlink_to('AGENTS.md')
    git = ['git', '-c', 'user.email=fixture@example.invalid', '-c', 'user.name=Fixture']
    environment = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    subprocess.run([*git, 'init', '-q'], cwd=root, env=environment, check=True)
    subprocess.run([*git, 'add', '-A'], cwd=root, env=environment, check=True)
    findings = scan.documented(root)[1]
    wrong = "'gone_wait' is not a code of ingestion-wait-codes"
    assert scan.Finding('examples/demo/AGENTS.md', 2, wrong) in findings
    assert sorted(findings, key=str) == sorted([scan.Finding(path, 2, wrong) for path in (
        '.github/AGENTS.md', 'docs/x.md', 'examples/demo/AGENTS.md')], key=str)


@pytest.mark.parametrize('marker', ['<!-- registry: no_such_registry -->', '<!-- registry: api-error-codes -->',
                                    '<!-- /registry -->'])
def test_c12_marker_text_inside_a_multiline_code_span_is_not_a_marker(tmp_path, marker):
    """AC13 marker rule, AC2(a), constraint 39: a line inside a span open across lines is not a marker."""
    assert _document(tmp_path, f'`Example marker:\n{marker}\n`\n') == []


def test_c12_marker_after_a_closed_multiline_span_is_a_marker(tmp_path):
    findings = _document(tmp_path, '`Example\nspan`\n<!-- registry: no_such_registry -->\n')
    assert findings == [scan.Finding('docs/x.md', 3, "unknown registry marker 'no_such_registry'")]


def test_g1_configuration_agents_file_names_each_consumed_registry_module():
    """AC16: the src/smi_review/configuration owner file states the registry modules that operator.py consumes."""
    text = (ROOT / 'src/smi_review/configuration/AGENTS.md').read_text()
    assert [module for module in ('smi_costs.codes', 'smi_monitoring.recent.codes', 'smi_monitoring.polling.codes')
            if module not in text] == []


# --- H3 review round 2 corrections -----------------------------------------------------------------------------

@pytest.mark.parametrize('body,expected', [
    (WAITS + '`gone_\nwait`\n', [(4, "'gone_ wait' is not a code of ingestion-wait-codes")]),
    ('`\nprovider_pending\n`\n`provider_operation_ambiguous`\n', []),
    (WAITS + '\\`gone_wait\\`\n', []),
    (WAITS + '`gone_wait``\n', []),
    ('`provider_pending``\n\n`provider_operation_ambiguous``\n',
     [(1, "ingestion-wait-codes list misses ['provider_operation_ambiguous', 'provider_pending']")]),
    (WAITS + '`gone_wait`\n', [(4, "'gone_wait' is not a code of ingestion-wait-codes")]),
], ids=['multiline-unknown', 'multiline-known', 'escaped-backticks', 'unequal-closing', 'only-unequal', 'control'])
def test_h3r2_c1_marked_list_entries_are_ac2_code_spans(tmp_path, body, expected):
    """AC13 marker/list rule, AC2(a): a region's entries are exactly its AC2(a) code spans."""
    findings = _document(tmp_path, '<!-- registry: ingestion-wait-codes -->\n' + body + '<!-- /registry -->\n')
    assert findings == [scan.Finding('docs/x.md', line, text) for line, text in expected]


@pytest.mark.parametrize('key', ['\\u0063ode', '\\x72etry_kind', '\\u{6e}ext_action', 'co\\de'],
                         ids=['u-escape', 'x-escape', 'u-brace', 'identity-control'])
def test_h3r2_c3_escaped_client_strings_are_decoded(tmp_path, key):
    """AC13(a) slot table, AC12 client rule, constraint 38: strings are read as JavaScript decodes them."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f"const e = {{error: {{'{key}': 'gone_code'}}}};")
    assert scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', line, "unregistered API code 'gone_code'")]
    assert list(scan.js_literals("const q = '\\x63onfiguration-required';", scan.codes('api'))) == [
        (1, 'configuration-required')]


@pytest.mark.parametrize('source,expected', [
    ("const q = '\\x63onfiguration-required';", [(1, 'configuration-required')]),
    ('const q = "\\u0063onfiguration-required";', [(1, 'configuration-required')]),
    ('const q = `\\u{63}onfiguration-required`;', [(1, 'configuration-required')]),
    ("const q = 'configuration-\\\nrequired';", [(1, 'configuration-required')]),
    ("const q = 'configuration-\\\r\nrequired';", [(1, 'configuration-required')]),
    ("const q = 'configuration\\-required';", [(1, 'configuration-required')]),
    ("const q = 'configuration-required\\n';", []),
    ("const q = 'configuration-required\\0';", []),
], ids=['x-escape', 'u-escape', 'u-brace-template', 'line-continuation', 'crlf-continuation', 'identity-control',
        'newline-escape-control', 'nul-escape-control'])
def test_h3r2_c3_escaped_client_literals_are_decoded(source, expected):
    """AC12 client rule: a decoded string literal equal to an API code is reported."""
    assert list(scan.js_literals(source, scan.codes('api'))) == expected


C4_NOT_LEAVES = [
    "code: classify('transport-label')", "'retry_kind': pick('transport-label')",
    "next_action: table['transport-label']",
    "code: kind === 'transport-label' ? ERROR.UNAVAILABLE : ERROR.UNAVAILABLE",
    "code: ['gone_code']", "code: {kind: 'gone_code'}", "code: 'gone_code'.trim()",
    "code: kind === 'gone_code' && ERROR.UNAVAILABLE", "code: f(x) || g('gone_code')",
    "code: f(`gone_${x}`)",
]
C4_LEAVES = [
    ("code: (x || 'gone_code')", "unregistered API code 'gone_code'"),
    ("code: x ? 'gone_code' : ERROR.UNAVAILABLE", "unregistered API code 'gone_code'"),
    ("code: 'gone_code'", "unregistered API code 'gone_code'"),
    ("code: ERROR.UNAVAILABLE || 'gone_code'", "unregistered API code 'gone_code'"),
    ("code: x && 'gone_code'", "unregistered API code 'gone_code'"),
    ("code: a ? b : (c ? 'gone_code' : d)", "unregistered API code 'gone_code'"),
    ("code: (('gone_code'))", "unregistered API code 'gone_code'"),
    ("code: x || `gone_${y}`", 'API slot builds a code at run time'),
    ("code: 'gone_' + y", 'API slot builds a code at run time'),
]


@pytest.mark.parametrize('entry,text', [(entry, None) for entry in C4_NOT_LEAVES] + C4_LEAVES,
                         ids=[f'not-leaf-{i}' for i in range(len(C4_NOT_LEAVES))] + [f'leaf-{i}' for i in range(len(C4_LEAVES))])
def test_h3r2_c4_only_slot_leaves_of_client_error_objects_are_checked(tmp_path, entry, text):
    """AC13 slot-expression rule, constraint 35: the client slot walk applies the closed grammar of ``leaves``."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == ([] if text is None else [scan.Finding(f'{scan.CLIENT}/api.mjs', line, text)])


def _c4_values(depth: int) -> dict[str, str]:
    return {
        'ternary-chain': ''.join(f"c{i} ? 'gone_code' : " for i in range(depth)) + 'ERROR.UNAVAILABLE',
        'or-chain': ' || '.join(['x'] * depth + ["'gone_code'"]),
        'nested-groups': '(' * depth + "'gone_code'" + ')' * depth,
        'nested-branches': ''.join(f"(c{i} ? 'gone_code' : " for i in range(depth)) + 'y' + ')' * depth,
    }


def test_h3r2_c4_deep_client_slot_values_are_walked_without_recursion():
    """Constraint 35 at depth: 3,000 levels give every leaf and no RecursionError."""
    expected = {'ternary-chain': 3000, 'or-chain': 1, 'nested-groups': 1, 'nested-branches': 3000}
    for name, value in _c4_values(3000).items():
        leaves = list(scan.client_error_slots(f'const e = {{code: {value}}};'))
        assert len(leaves) == expected[name] and {leaf[2] for leaf in leaves} == {'gone_code'}, name


def test_h3r2_c4_doubling_the_slot_value_depth_keeps_time_bounded():
    """IMPLEM-004: the leaf walk is linear in the depth of the slot value."""
    def cost(depth):
        sources = [f'const e = {{code: {value}}};' for value in _c4_values(depth).values()]
        best = None
        for _ in range(3):
            started = time.process_time()
            for source in sources:
                list(scan.client_error_slots(source))
            elapsed = time.process_time() - started
            best = elapsed if best is None else min(best, elapsed)
        return best
    assert cost(8000) / max(cost(4000), 1e-6) <= 3


R154_ROWS = [
    ("code: x ?? 'gone_code'", "unregistered API code 'gone_code'"),
    ("retry_kind: x ?? 'gone_code'", "unregistered API code 'gone_code'"),
    ("next_action: x ?? 'gone_code'", "unregistered API code 'gone_code'"),
    ("code: x || 'gone_code'", "unregistered API code 'gone_code'"),
    ('code: x ?? ERROR.UNAVAILABLE', None),
]


@pytest.mark.parametrize('entry,text', R154_ROWS, ids=[f'r154-{i}' for i in range(len(R154_ROWS))])
def test_h3r3_c3_nullish_operands_are_slot_leaves(tmp_path, entry, text):
    """Constraint 47, row R154: the operands of ``??`` are slot leaves, like those of ``||`` and ``&&``."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == ([] if text is None else [scan.Finding(f'{scan.CLIENT}/api.mjs', line, text)])


R3_C1_ENTRIES = [
    "code: ('gone_') + suffix", "code: prefix + ('gone_')", "code: ('gone_') + (suffix)",
    "code: (`gone_${x}`) + suffix", "code: ((('gone_'))) + suffix", "retry_kind: ('gone_') + suffix",
    "'next_action': ('gone_') + suffix", "code: x || ('gone_') + suffix",
    "code: x ? ('gone_') + suffix : ERROR.UNAVAILABLE",
]


@pytest.mark.parametrize('entry', R3_C1_ENTRIES, ids=[f'grouped-{i}' for i in range(len(R3_C1_ENTRIES))])
def test_h3r3_c1_grouped_concatenation_operands_build_a_code(tmp_path, entry):
    """AC13 slot rule, constraint 35: a concatenation operand that is a grouped string builds a code at run time."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]


R3_C2_ROWS = [
    ("code: 'transport-' + label === expected", None),
    ("retry_kind: 'transport-' + label !== expected", None),
    ("next_action: 'transport-' + label < expected", None),
    ("code: () => value || 'transport-label'", None),
    ("code: () => x ? 'transport-label' : y", None),
    ("next_action: (v) => v && 'transport-label'", None),
    ("code: x || ('gone_' + y)", 'API slot builds a code at run time'),
    ("code: x || 'gone_code'", "unregistered API code 'gone_code'"),
]


@pytest.mark.parametrize('entry,text', R3_C2_ROWS,
                         ids=[f'not-leaf-{i}' for i in range(6)] + ['control-concat', 'control-string'])
def test_h3r3_c2_comparisons_and_arrow_functions_are_not_slot_leaves(tmp_path, entry, text):
    """AC13 slot-expression rule, constraint 35: a comparison or an arrow function, like Python ``Compare`` and
    ``Lambda``, has no slot leaf; the leaves inside logical operands are still checked."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == ([] if text is None else [scan.Finding(f'{scan.CLIENT}/api.mjs', line, text)])


R3_C2_PRECEDENCE_ROWS = [
    ("code: x ? () => 'transport-label' : 'gone_code'", "unregistered API code 'gone_code'"),
    ("code: x ? 'gone_code' : (v) => v || 'transport-label'", "unregistered API code 'gone_code'"),
    ("code: a === b || 'gone_code'", "unregistered API code 'gone_code'"),
    ("code: a === b ? 'gone_code' : ERROR.UNAVAILABLE", "unregistered API code 'gone_code'"),
    ("code: 'gone_' + (a < b)", 'API slot builds a code at run time'),
    ("code: 'gone_' + (x >> 1)", 'API slot builds a code at run time'),
    ("code: x = 'gone_code'", None),
    ("code: 'transport-label' in table", None),
    ("code: label instanceof Error", None),
    ("code: 'transport-' + label >= expected", None),
]


@pytest.mark.parametrize('entry,text', R3_C2_PRECEDENCE_ROWS,
                         ids=[f'precedence-{i}' for i in range(len(R3_C2_PRECEDENCE_ROWS))])
def test_h3r3_c2_arrow_and_comparison_follow_javascript_precedence(tmp_path, entry, text):
    """An arrow in a ``?:`` branch hides only that branch; ``?:`` and logical operators split before a comparison;
    a grouped comparison and a shift in a concatenation do not hide it; a plain assignment is unchanged."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == ([] if text is None else [scan.Finding(f'{scan.CLIENT}/api.mjs', line, text)])


R3_C4_ENTRIES = [
    'code: `gone_${`inner_${suffix}`}`', 'code: `gone_${`inner`}`', "code: `gone_${'`'}`",
    'code: x ? `gone_${`inner_${suffix}`}` : ERROR.UNAVAILABLE', 'retry_kind: `gone_${`i${suffix}`}`',
    'next_action: `gone_${`i${suffix}`}`',
]


@pytest.mark.parametrize('entry', R3_C4_ENTRIES, ids=[f'nested-{i}' for i in range(len(R3_C4_ENTRIES))])
def test_h3r3_c4_nested_templates_are_one_run_time_built_leaf(tmp_path, entry):
    """AC13 slot rule, constraint 35: a template whose substitution holds a template or a quoted backtick is one
    template with a substitution, so it builds a code at run time."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]


def _string_facts(source: str) -> list[tuple[int, str]]:
    """Return (line, value) for each string fact that the Acorn reader gives for ``source``, in source order."""
    return [(line, value) for _, line, value in scan.js_facts({'<source>': source})['<source>'].strings]


def test_h3r3_c4_nested_template_lexes_as_one_token():
    """A template ends only at a backtick outside its substitutions (adapted from the removed lexer to the reader)."""
    assert _string_facts("const v = `a${`b${c}`}`; const w = 'x';") == [(1, 'x')]


def _c4_nested_template(depth: int) -> str:
    return 'const v = ' + '`a${' * depth + "'`'" + '}`' * depth + "; const w = 'x';"


def test_h3r3_c4_deep_nested_templates_are_lexed_without_recursion():
    """A template nested 3,000 levels deep is read without a stack overflow; R159: its inner string counts."""
    assert _string_facts(_c4_nested_template(3000)) == [(1, '`'), (1, 'x')]


def test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded():
    """IMPLEM-004: the template read is linear in the nesting depth (counted reader steps, not wall time)."""
    import json, urllib.parse  # A counting spy: the reader's worker thread counts its Array pop steps.
    spy = 'data:text/javascript,' + urllib.parse.quote('import {isMainThread} from "node:worker_threads"; if (!isMainThread) {'
        ' const pop = Array.prototype.pop; let n = 0; Array.prototype.pop = function () { n += 1; return pop.call(this); };'
        ' process.on("exit", () => process.stderr.write(`steps ${n}\\n`)); }')
    def cost(depth):
        request = json.dumps({'files': [{'name': '<source>', 'source': _c4_nested_template(depth)}]})
        result = subprocess.run([shutil.which('node'), '--import', spy, str(scan.JS_SCRIPT), str(scan.JS_TOOLS)],
                                input=request, capture_output=True, text=True, encoding='utf-8', check=True)
        reply = json.loads(result.stdout)  # The reader must actually read: no error reply, the expected facts.
        assert 'error' not in reply and [(l, v) for _, l, v in reply['files'][0]['strings']] == [(1, '`'), (1, 'x')], reply
        return int(result.stderr.split()[-1])
    base = cost(0)  # The steps of the read that do not depend on the depth.
    half, full = cost(8000) - base, cost(16000) - base
    assert half > 0 and abs(full - 2 * half) <= 2


def test_h3r3_c4_template_lines_continue_through_substitutions():
    """Line counting continues inside a substitution and its nested strings and templates."""
    source = "const v = `a${`b\n${'c'}\n`}\n`;\nconst w = 'x';"
    assert _string_facts(source) == [(2, 'c'), (5, 'x')]


R4_C1_PYTHON_ROWS = [
    ("'gone_' + s + t", True), ("p + 'gone_' + s", True), ("('gone_' + s) + t", True),
    ("f'gone_{s}' + t + u", True), ("'gone_%s' % s % t", True), ("c and ('gone_' + s + t)", True),
    ("('gone_' + s + t) if c else COST_SCOPE_PAUSED", True), ("p + s + 'gone_'", True), ("'gone_' + x - y", False),
]


@pytest.mark.parametrize('expr,built', R4_C1_PYTHON_ROWS, ids=[f'python-{i}' for i in range(len(R4_C1_PYTHON_ROWS))])
def test_h3r4_c1_concatenation_chains_build_a_code(tmp_path, expr, built):
    """AC13 slot rule, constraint 35: a string anywhere in a flattened ``+``/``%`` chain builds a code at run time;
    an outer ``-`` is not a concatenation."""
    root = copy_tree(tmp_path, 'src/smi_costs')
    line = append(root, 'src/smi_costs/store.py', f'reason = {expr}')
    expected = [scan.Finding('src/smi_costs/store.py', line, 'cost slot builds a code at run time')] if built else []
    assert scan.clause_a(root, []) == expected


R4_C1_CLIENT_ENTRIES = [
    "code: ('gone_' + s) + t", "code: t + ('gone_' + s)", "retry_kind: (('gone_' + s)) + t",
    "next_action: c ? (('gone_' + s) + t) : ERROR.UNAVAILABLE",
]


@pytest.mark.parametrize('entry', R4_C1_CLIENT_ENTRIES, ids=[f'client-{i}' for i in range(len(R4_C1_CLIENT_ENTRIES))])
def test_h3r4_c1_grouped_nested_client_concatenation_builds_a_code(tmp_path, entry):
    """A grouped ``+`` operand that is itself a concatenation with a string builds a code at run time."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]


def _r4_c1_python_chain(depth: int) -> ast.BinOp:
    node = ast.Constant('gone_', lineno=1, col_offset=0)
    for index in range(depth):
        op = ast.Add() if index % 2 else ast.Mod()
        node = ast.BinOp(node, op, ast.Name('s', ast.Load(), lineno=1, col_offset=0), lineno=1, col_offset=0)
    return node


def _r4_c1_client_chain(depth: int) -> str:
    return 'const e = {code: ' + '(' * depth + "'gone_' + s" + ') + t' * depth + '};'


def test_h3r4_c1_deep_concatenation_chains_are_walked_without_recursion():
    """A chain 3,000 operations deep gives one run-time-built leaf in Python and in the client."""
    assert list(scan.leaves(_r4_c1_python_chain(3000))) == [(1, None)]
    assert [value for _, _, value in scan.client_error_slots(_r4_c1_client_chain(3000))] == [None]


def test_h3r4_c1_doubling_the_chain_depth_keeps_time_bounded():
    """IMPLEM-004: both chain walks are linear in the chain depth."""
    def cost(depth):
        node, source, best = _r4_c1_python_chain(depth), _r4_c1_client_chain(depth), None
        for _ in range(3):
            started = time.process_time()
            list(scan.leaves(node))
            list(scan.client_error_slots(source))
            elapsed = time.process_time() - started
            best = elapsed if best is None else min(best, elapsed)
        return best
    assert cost(8000) / max(cost(4000), 1e-6) <= 3


R4_C3_ROWS = [(entry, None) for entry in (
    "code: 'gone_' + x - y", "code: 'gone_' + x << 1", "code: 'gone_' + x >> 1", "code: 'gone_' + x >>> 1",
    "code: 'gone_' + x | 1", "code: 'gone_' + x & 1", "code: 'gone_' + x ^ 1", "code: x << y + 'gone_'",
    "retry_kind: 'gone_' + x >> 1", "next_action: x || ('gone_' + y | 1)",
    "code: x ? 'gone_' + y >> 1 : ERROR.UNAVAILABLE",
)] + [(entry, 'API slot builds a code at run time') for entry in (
    "code: x - y + 'gone_'", "code: 'gone_' + x * y", "code: 'gone_' + -x",
)]


@pytest.mark.parametrize('entry,text', R4_C3_ROWS, ids=[f'numeric-{i}' for i in range(11)] + [f'control-{i}' for i in range(3)])
def test_h3r4_c3_numeric_outer_operators_are_not_slot_leaves(tmp_path, entry, text):
    """A shift, a bitwise operator or an outer subtraction makes the value a number, as in Python: no leaf."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == ([] if text is None else [scan.Finding(f'{scan.CLIENT}/api.mjs', line, text)])


R4_C3_ASSOCIATIVITY_ROWS = [
    ("code: a - 'gone_' + c", None),
    ("code: a + 'gone_' - c + d", None),
    ("code: a - b + c + 'gone_'", 'API slot builds a code at run time'),
    ("code: x-- + 'gone_'", 'API slot builds a code at run time'),
    ("code: 'gone_' + (x - 1)", 'API slot builds a code at run time'),
    ("code: 1 - x + 'gone_'", 'API slot builds a code at run time'),
    ("code: typeof - x + 'gone_'", 'API slot builds a code at run time'),
]


@pytest.mark.parametrize('entry,text', R4_C3_ASSOCIATIVITY_ROWS,
                         ids=[f'associativity-{i}' for i in range(len(R4_C3_ASSOCIATIVITY_ROWS))])
def test_h3r4_c3_subtraction_follows_left_associativity(tmp_path, entry, text):
    """``+`` and binary ``-`` group to the left, as Python ``BinOp`` does: the operand after the last ``-`` belongs
    to the subtraction, and only later ``+`` operands are concatenation operands."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == ([] if text is None else [scan.Finding(f'{scan.CLIENT}/api.mjs', line, text)])


R4_C4_ROWS = [(entry, 'API slot builds a code at run time') for entry in (
    "code: 'gone_' + value.in", "code: value.instanceof + 'gone_'", "code: 'gone_' + value?.in",
    "retry_kind: 'gone_' + value.in", "next_action: value.instanceof + 'gone_'",
)] + [("code: 'gone_' + value in table", None)]


@pytest.mark.parametrize('entry,text', R4_C4_ROWS, ids=[f'member-{i}' for i in range(5)] + ['control-in'])
def test_h3r4_c4_member_names_in_and_instanceof_are_not_comparisons(tmp_path, entry, text):
    """A member name ``in`` or ``instanceof`` after ``.`` is an operand, not a membership operator."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == ([] if text is None else [scan.Finding(f'{scan.CLIENT}/api.mjs', line, text)])


R4_C4_MEMBER_OPERAND_ROWS = [
    ("code: 'gone_' + value.in - x", None),
    ("code: value.instanceof - x + 'gone_'", 'API slot builds a code at run time'),
    ("code: 'gone_' + value.typeof", 'API slot builds a code at run time'),
]


@pytest.mark.parametrize('entry,text', R4_C4_MEMBER_OPERAND_ROWS,
                         ids=[f'member-operand-{i}' for i in range(len(R4_C4_MEMBER_OPERAND_ROWS))])
def test_h3r4_c4_member_names_end_an_operand(tmp_path, entry, text):
    """A member name that spells an operator word ends an operand, so a ``-`` after it is binary."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == ([] if text is None else [scan.Finding(f'{scan.CLIENT}/api.mjs', line, text)])


def test_h3r4_c4_private_member_name_ends_an_operand(tmp_path):
    """A private name ``#in`` is an operand; ES2022 needs its class, so the fixture declares it."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs',
                  "class K { #in = 1; m() { return {error: {code: 'gone_' + this.#in}}; } }")
    assert scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', line, 'API slot builds a code at run time')]


R4_C2_PREFIXES = [
    'const v = `a_${/* { */ s}`;', 'const v = `a_${/* }` */ s}`;', 'const v = `a_${// {\ns}`;',
    'const v = `a_${/{/.source}`;', 'const v = `a_${/[{]/.source}`;', 'const v = `a_${/`/.source}`;',
]


@pytest.mark.parametrize('prefix', R4_C2_PREFIXES, ids=[f'substitution-{i}' for i in range(len(R4_C2_PREFIXES))])
def test_h3r4_c2_comments_and_regex_in_substitutions_do_not_hide_later_code(tmp_path, prefix):
    """A comment or regex literal in a substitution is one unit: its braces, quotes and backticks are not structure."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs',
                  prefix + "\nconst e = {error: {code: 'gone_code'}};\nconst d = 'csrf_required';")
    k = line + 1 + prefix.count('\n')
    assert scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', k, "unregistered API code 'gone_code'")]
    assert scan.client_literals(root, []) == [
        scan.Finding(f'{scan.CLIENT}/api.mjs', k + 1, "client literal 'csrf_required' of the API registry")]


R4_C2_LEXER_SOURCES = [
    "const v = `a${/* } */ b}`; const w = 'x';", "const v = `a${/* { */ b}`; const w = 'x';",
    "const v = `a${/{/.test(b)}`; const w = 'x';", "const v = `a${b // {\n}`; const w = 'x';",
]


@pytest.mark.parametrize('source', R4_C2_LEXER_SOURCES, ids=[f'lexer-{i}' for i in range(len(R4_C2_LEXER_SOURCES))])
def test_h3r4_c2_comment_in_substitution_lexes_as_one_template(source):
    """A comment or a regex literal in a substitution is one unit (adapted from the removed lexer to the reader)."""
    assert _string_facts(source) == [(1 + source.count('\n'), 'x')]


# --- H3 review round 5 corrections -----------------------------------------------------------------------------

R5_C1_BUILT = 'API slot builds a code at run time'
R5_C1_ROWS = [(entry, R5_C1_BUILT) for entry in (
    "code: 'gone_' + 1e-3", "code: 'gone_' + 1E-2", "code: 'gone_' + .1e-3", "code: 'gone_' + 1.5e-3",
    "code: 'gone_' + x--", "code: 'gone_' + obj.return--", "code: 'gone_' + x-- + y", "retry_kind: 'gone_' + x--",
    "next_action: 'gone_' + 1e-3", "code: c || ('gone_' + x--)", "code: c ? 'gone_' + x-- : ERROR.UNAVAILABLE",
    "code: x - -y + 'gone_'", "code: 'gone_' + 1e+3", "code: x-- + 'gone_'",
)] + [(entry, None) for entry in (
    "code: 'gone_' + x++ - y", "retry_kind: 'gone_' + x++ - y", "code: 'gone_' + 1. - y",
    "next_action: 'gone_' + 1. - y", "code: 'gone_' + /x/ - y",
    "code: 'gone_' + (x++) - y", "code: 'gone_' + x - -y", "code: 'gone_' + 0x1e-3",
)]


@pytest.mark.parametrize('entry,text', R5_C1_ROWS,
                         ids=[f'built-{i}' for i in range(11)] + [f'built-control-{i}' for i in range(3)]
                         + [f'numeric-{i}' for i in range(5)] + [f'numeric-control-{i}' for i in range(3)])
def test_h3r5_c1_numeric_literals_and_update_operators_bound_operands(tmp_path, entry, text):
    """AC13(a), constraint 35, H3-R4-C3: a numeric literal (also with a signed exponent), a regex literal and a
    postfix ``++``/``--`` end an operand; the exponent sign and ``--`` are not a binary subtraction."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{entry}}}}};')
    assert scan.clause_a(root, []) == ([] if text is None else [scan.Finding(f'{scan.CLIENT}/api.mjs', line, text)])


R157_BUILT = ["'gone_' + 1e-3", "'gone_' + x--", "'gone_' + 1e-3 + y", "'gone_' + obj.return--"]
R157_NUMERIC = ["'gone_' + x++ - y", "'gone_' + 1. - y", "'gone_' + /x/ - y", "'gone_' + (x++) - y", "'gone_' + 0x1e-3"]
R157_ROWS = [(key, value, value in R157_BUILT) for key in ('code', 'retry_kind', 'next_action')
             for value in R157_BUILT + R157_NUMERIC]


@pytest.mark.parametrize('key,value,built', R157_ROWS, ids=[f'r157-{i}' for i in range(len(R157_ROWS))])
def test_h3r5_r157_operand_ends_for_every_client_slot_key(tmp_path, key, value, built):
    """Row R157: the first group builds a code at run time for each key; the second group is an outer ``-``."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs', f'const e = {{error: {{{key}: {value}}}}};')
    assert scan.clause_a(root, []) == ([scan.Finding(f'{scan.CLIENT}/api.mjs', line, R5_C1_BUILT)] if built else [])


R5_C2_PREFIXES = [
    'const obj = {return: 4}; const v = `a_${obj.return / 2}`;',
    'const obj = {return: 4}; const v = `a_${obj?.return / 2}`;',
    'const obj = {return: 4}, s = 1; const v = `a_${obj.return / 2 + s}`;',
    'const obj = {return: 4}; const v = `a_${obj.return /*c*/ / 2}`;',
    'const obj = {return: 4}; const v = obj.return / 2;',
]


@pytest.mark.parametrize('prefix', R5_C2_PREFIXES, ids=[f'member-return-{i}' for i in range(len(R5_C2_PREFIXES))])
def test_h3r5_c2_member_return_before_division_does_not_hide_later_code(tmp_path, prefix):
    """AC12, AC13(a), row R158: ``obj.return`` is an operand, so the ``/`` after it is a division, not a regex."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs',
                  prefix + "\nconst e = {error: {code: 'gone_code'}};\nconst d = 'csrf_required';")
    k = line + 1
    assert scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', k, "unregistered API code 'gone_code'")]
    assert scan.client_literals(root, []) == [
        scan.Finding(f'{scan.CLIENT}/api.mjs', k + 1, "client literal 'csrf_required' of the API registry")]


@pytest.mark.parametrize('source,expected', [
    ("const v = obj.return / 2; const w = 'x';", [(1, 'x')]),
    ("const f = () => { return /}`/.source; }; const w = 'x';", [(1, 'x')]),
], ids=['member-return-division', 'keyword-return-regex-control'])
def test_h3r5_c2_member_return_division_keeps_later_strings(source, expected):
    """The reader sees the string after ``obj.return / 2``; after the keyword ``return``, ``/`` opens a regex."""
    assert list(scan.js_literals(source, frozenset({'x'}))) == expected


R156_INSTALL = 'npm ci --prefix tools --ignore-scripts'


def test_h3r5_r156_client_file_that_is_not_module_text_raises_naming_the_file(tmp_path):
    """Row R156: a client file that Acorn rejects makes the scan raise an error that names the file."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    append(root, f'{scan.CLIENT}/api.mjs', 'const = ;')
    with pytest.raises(RuntimeError, match=f'{scan.CLIENT}/api.mjs'):
        scan.clause_a(root, [])
    with pytest.raises(RuntimeError, match=f'{scan.CLIENT}/api.mjs'):
        scan.client_literals(root, [])


def test_h3r5_r156_any_scanned_client_file_that_is_not_module_text_raises(tmp_path):
    """Row R156: the literal scan raises for each client module it reads, not only for api.mjs."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    (root / scan.CLIENT / 'broken.mjs').write_text("const ok = 'csrf_required';\nconst = ;\n")
    with pytest.raises(RuntimeError, match=f'{scan.CLIENT}/broken.mjs'):
        scan.client_literals(root, [])


def test_h3r5_r156_missing_node_raises_naming_the_program(tmp_path, monkeypatch):
    """Row R156: without ``node`` on PATH the client scan raises; it never gives an empty result."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    empty = tmp_path / 'empty-bin'
    empty.mkdir()
    monkeypatch.setenv('PATH', str(empty))
    with pytest.raises(RuntimeError, match='node is not on PATH'):
        scan.clause_a(root, [])
    with pytest.raises(RuntimeError, match='node is not on PATH'):
        scan.client_literals(root, [])


@pytest.mark.parametrize('version', [None, '8.14.0'], ids=['package-missing', 'other-version'])
def test_h3r5_r156_missing_locked_acorn_raises_with_the_install_command(tmp_path, monkeypatch, version):
    """Row R156: a tools directory without the locked Acorn 8.15.0 package makes the scan raise an error that
    names the install command. The fixture is a temporary tools directory; the real node_modules is untouched."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    tools = tmp_path / 'tools'
    tools.mkdir()
    shutil.copy(ROOT / 'tools/package.json', tools / 'package.json')
    if version is not None:
        package = tools / 'node_modules/acorn'
        package.mkdir(parents=True)
        (package / 'package.json').write_text('{"name": "acorn", "version": "%s"}' % version)
    monkeypatch.setattr(scan, 'JS_TOOLS', tools, raising=False)
    with pytest.raises(RuntimeError, match=R156_INSTALL):
        scan.clause_a(root, [])
    with pytest.raises(RuntimeError, match=R156_INSTALL):
        scan.client_literals(root, [])


R155_REMOVED = ('js_tokens', '_js_template', '_js_regex_end', 'JS_REGEX_PREFIXES', '_ends_operand', '_top_level',
                '_TopLevel', '_operands', '_ungroup', '_brackets', '_is', 'JS_PREFIX_WORDS', '_member_name',
                'LOGICAL_PAIRS', 'js_unescape', '_js_escape', 'JS_ESCAPE', 'JS_SINGLE_ESCAPES', 'JS_LINE_TERMINATORS')


def test_h3r5_r155_client_javascript_is_read_by_the_locked_acorn_parser():
    """Row R155, constraint 48: the scan holds no JavaScript lexer; one tracked Node script under tests/ parses
    each client file with the tools-locked Acorn 8.15.0 parser in ECMAScript 2022 module mode."""
    assert [name for name in R155_REMOVED if hasattr(scan, name)] == []
    script = ROOT / 'tests/h3_js_scan.mjs'
    text = script.read_text()
    assert "ecmaVersion: 2022, sourceType: 'module'" in text
    assert "ACORN_VERSION = '8.15.0'" in text and "join(tools, 'node_modules', 'acorn')" in text
    assert scan.JS_SCRIPT == script and scan.JS_TOOLS == ROOT / 'tools'
    tracked = subprocess.run(['git', 'ls-files', '--error-unmatch', 'tests/h3_js_scan.mjs'], cwd=ROOT,
                             capture_output=True, text=True)
    assert tracked.returncode == 0, tracked.stderr


R5_OPTIONAL_KEYWORD_PREFIXES = [
    f'const obj = {{{name}: 4}}; const v = {value};'
    for name in ('return', 'typeof', 'in')
    for value in (f'`a_${{obj?.{name} / 2}}`', f'obj?.{name} / 2')
]


@pytest.mark.parametrize('prefix', R5_OPTIONAL_KEYWORD_PREFIXES,
                         ids=[f'optional-{i}' for i in range(len(R5_OPTIONAL_KEYWORD_PREFIXES))])
def test_h3r5_c2_optional_member_keyword_before_division_is_a_division(tmp_path, prefix):
    """Constraint 49, row R158: a ``/`` after ``?.return``, ``?.typeof`` or ``?.in`` is a division, as after ``.``."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    line = append(root, f'{scan.CLIENT}/api.mjs',
                  prefix + "\nconst e = {error: {code: 'gone_code'}};\nconst d = 'csrf_required';")
    k = line + 1
    assert scan.clause_a(root, []) == [scan.Finding(f'{scan.CLIENT}/api.mjs', k, "unregistered API code 'gone_code'")]
    assert scan.client_literals(root, []) == [
        scan.Finding(f'{scan.CLIENT}/api.mjs', k + 1, "client literal 'csrf_required' of the API registry")]


def test_h3r5_c2_plain_acorn_still_rejects_an_optional_member_keyword_division():
    """Constraint 49: without the plugin of tests/h3_js_scan.mjs, the locked Acorn rejects the valid text that the
    plugin reads; ``node --check`` accepts it."""
    acorn = (scan.JS_TOOLS / 'node_modules/acorn/dist/acorn.mjs').as_uri()
    program = (f"import {{parse, version}} from {acorn!r};\n"
               "for (const name of ['return', 'typeof', 'in']) {\n"
               "  try { parse(`const v = obj?.${name} / 2;`, {ecmaVersion: 2022, sourceType: 'module'});"
               " console.log(version, name, 'parsed'); }\n"
               "  catch (problem) { console.log(version, name, problem.message); }\n}\n")
    result = subprocess.run(['node', '--input-type=module', '-e', program], capture_output=True, text=True, check=True)
    assert result.stdout.splitlines() == [f'8.15.0 {name} Unterminated regular expression (1:{17 + len(name)})'
                                          for name in ('return', 'typeof', 'in')]
    for name in ('return', 'typeof', 'in'):
        check = subprocess.run(['node', '--input-type=module', '--check'], input=f'const v = obj?.{name} / 2;\n',
                               capture_output=True, text=True)
        assert check.returncode == 0, check.stderr


def test_h3r5_r159_strings_and_properties_inside_substitutions_count(tmp_path):
    """Row R159, constraint 49: a string and an object property inside a template substitution count."""
    root = copy_tree(tmp_path, 'src/smi_review/api')
    path = f'{scan.CLIENT}/api.mjs'
    line = append(root, path, "const t = `x${'csrf_required'}`;\nconst e = {error: {x: f(`${{code: 'gone_code'}}`)}};")
    assert scan.client_literals(root, []) == [
        scan.Finding(path, line, "client literal 'csrf_required' of the API registry")]
    assert scan.clause_a(root, []) == [scan.Finding(path, line + 1, "unregistered API code 'gone_code'")]

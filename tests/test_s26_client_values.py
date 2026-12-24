"""S26 AC21: the recorded client stubs hold the shape of real S1 responses (E95, E97, E98, E157).

`tests/client/spending-values.mjs` holds one recorded response of each S1 read and of SC1 (each status and each reason).
This test makes the same responses from real PostgreSQL rows, written by the real producers, and compares each key, each
list shape and each JSON type. Values that change by run (UUIDs, times, correlation IDs, digests) have one type, so only the
type is compared. A difference writes the new recording to the temporary folder of the test.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import psycopg
import pytest

from smi_costs import CostScope
from smi_review import spending_reads

from s26_ledger import END, SCOPES, START, build
from s26_support import MODEL, S1, body, digest

pytestmark = pytest.mark.clock_sensitive
ROOT = Path(__file__).parents[1]
NODE = shutil.which('node') or 'node'
HEADER = '''/** One recorded real response of each S1 read and of SC1, each status and each reason (S26 AC21).
 *
 * `tests/test_s26_client_values.py` made these envelopes from real PostgreSQL rows that the real producers wrote. It makes
 * them again in each run and compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
'''


def record(ledger, monkeypatch) -> dict:
    """The named envelopes of one journey over the real ledger fixture."""
    out = {}
    db, ops = ledger.costs.db, ledger.operations
    s1, viewer = S1(db), S1(db, operator=False)

    def keep(name, reply, status):
        got, out[name] = reply
        assert got == status, (name, out[name].get('error'))
        return out[name]

    keep('overview', s1.get('/spending'), 200)
    keep('overviewViewer', viewer.get('/spending'), 200)
    first = keep('operationsFirst', s1.get('/spending/operations?limit=2'), 200)
    keep('operationsNext', s1.get('/spending/operations?limit=2&cursor=' + first['data']['next_cursor']), 200)
    keep('operationsScope', s1.get('/spending/operations?scope=fixture-oct'), 200)
    for name, key in (('operationSettled', 'settled'), ('operationReconciled', 'violated'), ('operationDeclared', 'declared'),
                      ('operationProvider', 'provider'), ('operationForecast', 'forecast'), ('operationRefused', 'refused')):
        keep(name, s1.get('/spending/operations/' + ops[key]), 200)
    keep('task', s1.get('/spending/tasks/' + ledger.task_id), 200)
    keep('operationNotFound', s1.get('/spending/operations/00000000-0000-4000-8000-000000000000'), 404)
    keep('taskNotFound', s1.get('/spending/tasks/00000000-0000-4000-8000-000000000000'), 404)
    keep('scopeNotFound', s1.get('/spending/operations?scope=missing-scope'), 404)
    keep('invalidScope', s1.get('/spending/operations?scope=' + 'x' * 201), 400)
    keep('invalidCursor', s1.get('/spending/operations?cursor=not-a-cursor'), 400)
    keep('configured', s1.post(body('MODEL', digest(MODEL), 'a6c3e8f0-5c1b-4d2a-9e7f-000000000001')), 200)
    keep('duplicate', s1.post(body('MODEL', digest(MODEL), 'a6c3e8f0-5c1b-4d2a-9e7f-000000000001')), 200)
    keep('unchanged', s1.post(body('MODEL', digest(MODEL))), 200)
    keep('operatorRequired', viewer.post(body('MODEL', digest(MODEL))), 503)
    keep('invalidPayload', s1.post({'request_id': 'a6c3e8f0-5c1b-4d2a-9e7f-000000000002', 'payload': {'definition': 'MODEL'}}), 400)
    keep('definitionNotFound', s1.post(body('MISSING', digest(MODEL))), 404)
    keep('definitionChanged', s1.post(body('MODEL', '0' * 64)), 409)
    keep('requestConflict', s1.post(body('fixture', digest(SCOPES['fixture-oct']), 'a6c3e8f0-5c1b-4d2a-9e7f-000000000001')), 409)
    keep('operationsEmpty', s1.get('/spending/operations?scope=model-usd'), 200)
    other = CostScope('model-usd', 'synthetic-local', 'model-meter', 'metered', 'USD', START, END, unit='request', rate_version='synthetic-v1',
                      unit_rate='0.5')
    keep('scopeConflict', S1(db, definitions=(('MODEL', other),)).configure('MODEL', other), 409)
    keep('csrfRequired', s1.post(body('MODEL', digest(MODEL)), csrf=()), 403)
    keep('routerRefused', s1.post(b'{'), 400)

    def broken(*args, **kwargs):
        raise psycopg.OperationalError('simulated outage')
    monkeypatch.setattr(spending_reads, 'apply_cost_definition', broken)
    keep('unavailable', s1.post(body('MODEL', digest(MODEL))), 503)
    return out


def shape(value):
    """The JSON shape of a value: the keys of an object, the shape of each list item one time, and the type of a leaf."""
    if isinstance(value, dict):
        return {name: shape(item) for name, item in sorted(value.items())}
    if isinstance(value, list):
        return sorted({json.dumps(shape(item), sort_keys=True) for item in value})
    return 'number' if type(value) in (int, float) else type(value).__name__


def recorded():
    script = "import('./tests/client/spending-values.mjs').then(m => process.stdout.write(JSON.stringify(m.RECORDED)))"
    process = subprocess.run([NODE, '-e', script], cwd=ROOT, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


@pytest.fixture
def real(stack, tmp_path, monkeypatch):
    return record(build(stack, tmp_path), monkeypatch)


def test_e95_e157_the_recorded_values_have_the_real_shape(real, tmp_path):
    document = json.dumps(real, indent=1, ensure_ascii=False)
    (tmp_path / 'spending-values.mjs').write_text(f'{HEADER}export const RECORDED = {document};\n', encoding='utf-8')
    stored = recorded()
    assert list(stored) == list(real), f'write the new recording from {tmp_path}'
    different = [name for name in real if shape(stored[name]) != shape(real[name])]
    assert different == [], f'write the new recording from {tmp_path}'


def test_e97_each_list_of_the_recording_is_not_empty_where_the_journey_writes_rows(real):
    overview = real['overview']['data']
    assert overview['definitions'] and overview['other_scopes']
    assert real['operationsFirst']['data']['operations'] and real['task']['data']['operations']
    detail = real['operationReconciled']['data']
    assert detail['entries'] and detail['reconciliations'] and detail['meter_recoveries']
    assert {real[name]['error']['reason'] for name in real if 'error' in real[name]} >= {
        'spending_operator_required', 'invalid_spending_payload', 'cost_definition_not_found', 'cost_definition_changed',
        'cost_scope_request_conflict', 'cost_operation_not_found', 'cost_task_attribution_not_found', 'cost_scope_not_found',
        'invalid_spending_scope', 'invalid_spending_cursor'}


def test_e157_the_shape_sees_a_removed_key_and_another_list_type():
    base = {'a': [{'b': 1}, {'b': 2}], 'c': None}
    assert shape(base) == shape({'a': [{'b': 7}], 'c': None})
    for changed in ({'a': [{'b': 1}]}, {'a': [{'b': '1'}], 'c': None}, {'a': {'b': 1}, 'c': None}, {'a': [{'b': True}], 'c': None}):
        assert shape(base) != shape(changed)

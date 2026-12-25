"""S26 AC7, AC8 and AC9: the scope selection SC1 and the operator setting, through the real router and real PostgreSQL."""

from __future__ import annotations

import hashlib
import json
import threading
import uuid

import psycopg
import pytest
from psycopg import sql

from smi_costs import CostScope, UsageAccounting
from smi_costs.ledger import UNREADABLE
from smi_review.configuration import PilotConfig
from smi_review.spending_reads import S1_REASONS

from s26_ledger import END, START
from s26_support import DEFINITIONS, MODEL, S1, body, digest, reason, rows
from test_tasks import HUMAN

pytestmark = pytest.mark.clock_sensitive
TABLES = ('cost_scope_requests', 'cost_scopes')


@pytest.fixture
def db(stack):
    UsageAccounting(stack[0]).migrate()
    return stack[0]


def state(db):
    return {table: rows(db, table) for table in TABLES}


def owner_digest(actor_id, definition, definition_digest, workspace='local'):
    document = {'method': 'configure_cost_scope', 'workspace_id': workspace, 'actor_id': actor_id, 'definition': definition,
                'definition_digest': definition_digest}
    return hashlib.sha256(json.dumps(document, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def test_sc1_configures_then_replays_and_the_receipt_holds_no_amount(db):
    s1 = S1(db)
    request_id = str(uuid.uuid4())
    status, envelope = s1.configure(request_id=request_id)
    assert status == 200, envelope
    receipt = envelope['data']
    assert set(receipt) == {'status', 'request_id', 'definition', 'scope_id', 'definition_digest', 'recorded_at'}
    assert receipt['status'] == 'configured' and receipt['scope_id'] == 'model-usd' and receipt['definition'] == 'MODEL'
    assert receipt['definition_digest'] == digest(MODEL) and receipt['request_id'] == request_id
    again = s1.configure(request_id=request_id)
    assert again[0] == 200 and again[1]['data']['status'] == 'duplicate'
    assert again[1]['data']['recorded_at'] == receipt['recorded_at'] and again[1]['data']['scope_id'] == 'model-usd'
    other = s1.configure()
    assert other[0] == 200 and other[1]['data']['status'] == 'unchanged'
    assert len(rows(db, 'cost_scope_requests')) == 2 and len(rows(db, 'cost_scopes')) == 1
    saved = rows(db, 'cost_scope_requests')
    assert {row['request_id'] for row in saved} >= {'s1:configure-scope:' + request_id}
    assert all(row['operator_id'] == 'local-marketer' for row in saved)
    assert UsageAccounting(db).scope('model-usd', HUMAN)['unit_rate'] == '0.125'


@pytest.mark.parametrize(('definition', 'expected'), [
    ('Cafe\u0301', 'cost_definition_not_found'),       # E01: NFD of a NFC name
    ('ＭＯＤＥＬ', 'cost_definition_not_found'),           # E02: full-width
    ('model', 'cost_definition_not_found'),             # no case fold
    ('   ', 'cost_definition_not_found'),               # E04: blank but 1-200 code points
])
def test_e01_e04_definition_names_match_exactly(db, definition, expected):
    s1 = S1(db, definitions=(*DEFINITIONS, ('Café', MODEL), ('straße', MODEL)))
    before = state(db)
    status, envelope = s1.post(body(definition, digest(MODEL)))
    assert (status, reason(envelope)) == (404, expected)
    assert envelope['error']['code'] == 'not_found'
    assert state(db) == before


def test_e03_sharp_s_is_not_folded(db):
    s1 = S1(db, definitions=(('straße', MODEL),))
    for name in ('STRASSE', 'strasse'):
        assert reason(s1.post(body(name, digest(MODEL)))[1]) == 'cost_definition_not_found'
    assert s1.post(body('straße', digest(MODEL)))[0] == 200


@pytest.mark.parametrize('payload', [
    {'definition': '', 'definition_digest': 'a' * 64},                    # E04 empty
    {'definition': 'MODEL'},                                               # E24 missing key
    {'definition': 5, 'definition_digest': 'a' * 64},                     # E24 wrong type
    {'definition': 'MODEL', 'definition_digest': '1' * 5000},             # E23
    {'definition': 'MODEL', 'definition_digest': 'A' * 64},               # E136 uppercase hex
    {'definition': 'MODEL', 'definition_digest': 'a' * 63},
    {'definition': 'MODEL', 'definition_digest': 'a' * 65},
    {'definition': 'MODEL', 'definition_digest': 'a' * 64 + '\n'},
    {'definition': 'MODEL', 'definition_digest': '１' * 64},
    {'definition': 'x' * 201, 'definition_digest': 'a' * 64},             # E26
    {'definition': {'nested': 'MODEL'}, 'definition_digest': 'a' * 64},
    {'definition': 'MODEL', 'definition_digest': 'a' * 64, 'unit_rate': '0'},  # E122 forged keys (AC9)
    {'definition': 'MODEL', 'definition_digest': 'a' * 64, 'provenance': 'x', 'measured_at': 'x', 'measurement_basis': 'x'},  # E104
])
def test_payload_rule_refuses_with_invalid_spending_payload_and_writes_nothing(db, payload):
    s1 = S1(db)
    before = state(db)
    status, envelope = s1.post({'request_id': str(uuid.uuid4()), 'payload': payload})
    assert (status, envelope['error']['code'], reason(envelope)) == (400, 'invalid_request', 'invalid_spending_payload')
    assert state(db) == before


@pytest.mark.parametrize('key', ['unit_rate', 'rate_version', 'amount', 'measured_at', 'provenance', 'measurement_basis',
                                 'ceiling_amount', 'paused', 'operator_id', 'scope_id'])
def test_ac9_each_forged_payload_key_is_refused(db, key):
    s1 = S1(db)
    payload = {'definition': 'MODEL', 'definition_digest': digest(MODEL), key: '1'}
    status, envelope = s1.post({'request_id': str(uuid.uuid4()), 'payload': payload})
    assert (status, reason(envelope)) == (400, 'invalid_spending_payload')
    assert rows(db, 'cost_scopes') == []


@pytest.mark.parametrize('key', ['actor', 'actor_id', 'workspace', 'workspace_id', 'capabilities', 'correlation_id'])
def test_ac9_authority_keys_at_any_depth_are_refused_by_the_router(db, key):
    s1 = S1(db)
    for document in ({'request_id': str(uuid.uuid4()), 'payload': {'definition': 'MODEL', 'definition_digest': digest(MODEL), key: 'x'}},
                     {'request_id': str(uuid.uuid4()), 'payload': {'definition': 'MODEL', 'definition_digest': digest(MODEL),
                                                                   'x': {'y': {key: 1}}}}):
        status, envelope = s1.post(document)
        assert (status, envelope['error']['code'], reason(envelope)) == (400, 'invalid_request', None)
    assert rows(db, 'cost_scopes') == []


def test_e22_depth_and_e24_duplicate_key_and_e136_big_integers_are_router_refusals(db):
    s1 = S1(db)
    request_id = str(uuid.uuid4())
    for depth in (33, 10_000):
        nested = '{"a":' * depth + '1' + '}' * depth
        raw = ('{"request_id":"' + request_id + '","payload":{"definition":' + nested + ',"definition_digest":"' + 'a' * 64 + '"}}').encode()
        status, envelope = s1.post(raw)
        assert (status, reason(envelope)) == (400, None), depth
    control = '{"a":' * 28 + '1' + '}' * 28
    raw = ('{"request_id":"' + request_id + '","payload":{"definition":' + control + ',"definition_digest":"' + 'a' * 64 + '"}}').encode()
    assert reason(s1.post(raw)[1]) == 'invalid_spending_payload'
    duplicate = ('{"request_id":"' + request_id + '","payload":{"definition":"MODEL","definition":"MODEL","definition_digest":"'
                 + digest(MODEL) + '"}}').encode()
    assert reason(s1.post(duplicate)[1]) is None
    for field in ('definition', 'definition_digest'):
        raw = json.dumps({'request_id': request_id, 'payload': {'definition': 'MODEL', 'definition_digest': 'a' * 64}}).replace(
            '"' + ('MODEL' if field == 'definition' else 'a' * 64) + '"', '9' * 5000).encode()
        assert reason(s1.post(raw)[1]) is None, field
    assert rows(db, 'cost_scopes') == []


def test_e27_storage_text_rule_runs_before_the_operator_check(db):
    s1 = S1(db, operator=False)
    for definition in ('MO\x00DEL',):
        status, envelope = s1.post(body(definition, digest(MODEL)))
        assert (status, reason(envelope)) == (400, 'invalid_spending_payload')
    raw = ('{"request_id":"' + str(uuid.uuid4()) + '","payload":{"definition":"\\ud800","definition_digest":"' + 'a' * 64 + '"}}').encode()
    assert reason(s1.post(raw)[1]) == 'invalid_spending_payload'
    assert rows(db, 'cost_scopes') == []


def test_e26_definition_of_200_code_points_reaches_the_existence_check(db):
    name = 'é' * 200
    s1 = S1(db, definitions=((name, MODEL),))
    status, envelope = s1.post(body(name, digest(MODEL)))
    assert status == 200 and envelope['data']['definition'] == name
    assert reason(s1.post(body('é' * 199, digest(MODEL)))[1]) == 'cost_definition_not_found'


def test_e58_e113_operator_flag_is_step_one_and_independent_of_monitoring(db):
    off = S1(db, operator=False)
    before = state(db)
    status, envelope = off.configure()
    assert (status, envelope['error']['code'], envelope['error']['retry_kind'], reason(envelope)) == (
        503, 'configuration_required', 'configuration-required', 'spending_operator_required')
    assert state(db) == before
    garbage = off.post({'request_id': str(uuid.uuid4()), 'payload': {'x': 1}})
    assert reason(garbage[1]) == 'spending_operator_required'
    from smi_review.app import ReviewApp
    monitoring_only = ReviewApp(db, spending_operator=False, monitoring_operator=True, cost_scopes=DEFINITIONS)
    response = monitoring_only.api.handle('POST', '/api/v1/spending/scopes', body=json.dumps(body('MODEL', digest(MODEL))).encode(),
                                          csrf_tokens=(monitoring_only.csrf,))
    assert json.loads(response.body)['error']['reason'] == 'spending_operator_required'
    spending_only = S1(db)
    assert spending_only.app.monitoring_operator is False
    assert spending_only.configure()[0] == 200


def test_e72_operator_check_wins_over_a_saved_request(db):
    request_id = str(uuid.uuid4())
    assert S1(db).configure(request_id=request_id)[0] == 200
    status, envelope = S1(db, operator=False).post(body('fixture', digest(DEFINITIONS[1][1]), request_id))
    assert reason(envelope) == 'spending_operator_required' and status == 503


def test_e67_e68_e74_changed_body_or_actor_with_one_request_id_is_a_request_conflict(db):
    request_id = str(uuid.uuid4())
    s1 = S1(db)
    assert s1.configure(request_id=request_id)[0] == 200
    before = state(db)
    for document in (body('fixture', digest(DEFINITIONS[1][1]), request_id), body('MODEL', 'b' * 64, request_id)):
        status, envelope = s1.post(document)
        assert (status, envelope['error']['code'], envelope['error']['retry_kind'], reason(envelope)) == (
            409, 'conflict', 'new-human-request', 'cost_scope_request_conflict')
        assert state(db) == before
    other_actor = S1(db, actor_id='another-human')
    assert reason(other_actor.configure(request_id=request_id)[1]) == 'cost_scope_request_conflict'
    assert state(db) == before


def test_e69_e70_e71_exact_replay_is_duplicate_after_the_file_or_the_stored_scope_changes(db):
    request_id = str(uuid.uuid4())
    sent = body('MODEL', digest(MODEL), request_id)
    assert S1(db).post(sent)[0] == 200
    removed = S1(db, definitions=(DEFINITIONS[1],))
    assert removed.post(sent)[1]['data'] == {**removed.post(sent)[1]['data'], 'status': 'duplicate', 'scope_id': 'model-usd'}
    changed = CostScope('model-usd', 'synthetic-local', 'model-meter', 'metered', 'USD', START, END, unit='request',
                        rate_version='synthetic-v2', unit_rate='0.25')
    assert S1(db, definitions=(('MODEL', changed),)).post(sent)[1]['data']['status'] == 'duplicate'
    with db.connect() as connection:
        connection.execute("UPDATE cost_scopes SET configuration='[]'::jsonb WHERE scope_id='model-usd'")
    assert S1(db).post(sent)[1]['data']['status'] == 'duplicate'


def test_e76_old_digest_after_a_file_change_is_a_definition_change_with_the_current_digest(db):
    changed = CostScope('model-usd', 'synthetic-local', 'model-meter', 'metered', 'USD', START, END, unit='request',
                        rate_version='synthetic-v2', unit_rate='0.25')
    s1 = S1(db, definitions=(('MODEL', changed),))
    status, envelope = s1.post(body('MODEL', digest(MODEL)))
    assert (status, envelope['error']['retry_kind'], reason(envelope)) == (409, 'new-human-request', 'cost_definition_changed')
    assert envelope['data']['current_digest'] == digest(changed) != digest(MODEL)
    assert 'current_digest' not in envelope['error']
    assert state(db) == {'cost_scope_requests': [], 'cost_scopes': []}


def test_e58_e115_stored_document_that_differs_or_is_damaged_is_a_scope_conflict(db):
    costs = UsageAccounting(db)
    other = CostScope('model-usd', 'synthetic-local', 'model-meter', 'metered', 'USD', START, END, unit='request',
                      rate_version='synthetic-v2', unit_rate='0.25')
    costs.configure_scope(other, HUMAN)
    s1 = S1(db)
    before = state(db)
    status, envelope = s1.configure()
    assert (status, envelope['error']['retry_kind'], reason(envelope)) == (409, 'operator-reconciliation', 'cost_scope_conflict')
    assert state(db) == before
    for damaged in ('9' * 5000, '[' * 10000 + ']' * 10000, '[]', '{"a":' * 5000 + '1' + '}' * 5000):
        with db.connect() as connection:
            connection.execute("UPDATE cost_scopes SET configuration=%s::jsonb WHERE scope_id='model-usd'", (damaged,))
        before = state(db)
        status, envelope = s1.configure()
        assert (status, reason(envelope)) == (409, 'cost_scope_conflict'), damaged[:10]
        assert state(db) == before


def test_e94_legacy_scope_from_the_cli_is_unchanged_and_shows_configured(db):
    UsageAccounting(db).configure_scope(MODEL, HUMAN)
    s1 = S1(db)
    assert s1.configure()[1]['data']['status'] == 'unchanged'
    model = next(row for row in s1.get('/spending')[1]['data']['definitions'] if row['definition'] == 'MODEL')
    assert model['state'] == 'configured' and model['can_configure'] is False


def test_e73_request_ids_of_other_commands_do_not_collide(db):
    request_id = str(uuid.uuid4())
    with db.connect() as connection:
        connection.execute("INSERT INTO cost_scope_requests(workspace_id,request_id,scope_id,definition,definition_digest,request_digest,"
                           "outcome,operator_id) VALUES ('local',%s,'x','x',%s,%s,'configured','x')", (request_id, 'a' * 64, 'a' * 64))
    assert S1(db).configure(request_id=request_id)[1]['data']['status'] == 'configured'


def test_e114_unreadable_claim_is_a_request_conflict_and_keeps_the_row(db):
    s1 = S1(db)
    costs = UsageAccounting(db)
    for column, value in (('request_digest', "'zz'"), ('outcome', "'x'"), ('recorded_at', "'infinity'"),
                          ('recorded_at', "'9999-12-31T23:59:59-05:00'::timestamptz"), ('recorded_at', "'0001-01-01T00:00:00+05:00'::timestamptz"),
                          ('recorded_at', "'10000-01-01 00:00:00+00'::timestamptz"), ('recorded_at', "'0001-01-01 00:00:00+00 BC'::timestamptz"),
                          ('definition', "repeat('d', 5000)")):
        request_id = str(uuid.uuid4())
        assert s1.configure(request_id=request_id)[0] == 200
        with db.connect() as connection:
            connection.execute(sql.SQL('UPDATE cost_scope_requests SET {}={} WHERE request_id=%s').format(sql.Identifier(column), sql.SQL(value)),
                               ('s1:configure-scope:' + request_id,))
        before = state(db)
        status, envelope = s1.configure(request_id=request_id)
        assert (status, reason(envelope)) == (409, 'cost_scope_request_conflict'), (column, value)
        assert state(db) == before
        assert costs.scope_request('s1:configure-scope:' + request_id, HUMAN) is UNREADABLE


def test_e129_each_reason_has_one_status_code_and_retry(db):
    assert len(S1_REASONS) == 11 and len(set(S1_REASONS)) == 11
    from smi_review.spending_reads import s1_fault
    table = {'spending_operator_required': (503, 'configuration_required', 'configuration-required'),
             'cost_definition_not_found': (404, 'not_found', 'same-read'), 'cost_operation_not_found': (404, 'not_found', 'same-read'),
             'cost_task_attribution_not_found': (404, 'not_found', 'same-read'), 'cost_scope_not_found': (404, 'not_found', 'same-read'),
             'cost_scope_request_conflict': (409, 'conflict', 'new-human-request'),
             'cost_definition_changed': (409, 'conflict', 'new-human-request'),
             'cost_scope_conflict': (409, 'conflict', 'operator-reconciliation'),
             'invalid_spending_payload': (400, 'invalid_request', None), 'invalid_spending_scope': (400, 'invalid_request', None),
             'invalid_spending_cursor': (400, 'invalid_request', None)}
    assert set(table) == set(S1_REASONS)
    for code, (status, error, retry) in table.items():
        fault = s1_fault(code)
        assert (fault.status, fault.code, fault.detail['reason']) == (status, error, code)
        if retry is not None:
            assert fault.retry_kind == retry


def test_e129_e131_owner_database_error_is_unavailable_and_sc1_before_migration_writes_nothing(stack):
    db = stack[0]
    s1 = S1(db)
    status, envelope = s1.configure()
    assert (status, envelope['error']['code'], envelope['error']['retry_kind'], reason(envelope)) == (
        503, 'unavailable', 'unknown-external-response', None)
    UsageAccounting(db).migrate()
    with db.connect() as connection:
        connection.execute('DROP TABLE cost_scope_requests')
    status, envelope = s1.configure()
    assert (status, reason(envelope)) == (503, None)
    assert rows(db, 'cost_scopes') == []
    assert s1.get('/spending')[0] == 200
    assert s1.get('/spending/operations')[0] == 200


def test_e66_database_error_after_the_claim_rolls_back_and_a_resend_configures(db, monkeypatch):
    s1 = S1(db)
    costs = s1.app.costs
    original = costs.configure_scope_request
    request_id = str(uuid.uuid4())

    def failing(scope, actor, **options):
        with db.connect() as connection:
            connection.execute("INSERT INTO cost_scope_requests(workspace_id,request_id,scope_id,definition,definition_digest,request_digest,"
                               "outcome,operator_id) VALUES ('local',%s,'x','x','x','x','configured','x')", (options['request_id'],))
            raise psycopg.OperationalError('simulated failure after the claim insert')
    monkeypatch.setattr(costs, 'configure_scope_request', failing)
    status, envelope = s1.configure(request_id=request_id)
    assert (status, envelope['error']['retry_kind']) == (503, 'unknown-external-response')
    assert rows(db, 'cost_scope_requests') == []
    monkeypatch.setattr(costs, 'configure_scope_request', original)
    assert s1.configure(request_id=request_id)[1]['data']['status'] == 'configured'


def test_e155_no_row_limit_for_claims(db):
    s1 = S1(db)
    statuses = [s1.configure()[1]['data']['status'] for _ in range(1000)]
    assert statuses[0] == 'configured' and set(statuses[1:]) == {'unchanged'}
    assert len(rows(db, 'cost_scope_requests')) == 1000


def test_e75_csrf_check_wins_over_a_forged_key(db):
    s1 = S1(db)
    document = {'request_id': str(uuid.uuid4()), 'payload': {'definition': 'MODEL', 'definition_digest': digest(MODEL), 'unit_rate': '0'}}
    status, envelope = s1.post(document, csrf=('',))
    assert (status, envelope['error']['code']) == (403, 'csrf_required')
    assert rows(db, 'cost_scopes') == []


def test_e111_review_app_without_definitions_and_compose_with_a_definition(db):
    s1 = S1(db, definitions=())
    data = s1.get('/spending')[1]['data']
    assert data['definitions'] == [] and data['definition_count'] == 0
    assert reason(s1.configure()[1]) == 'cost_definition_not_found'
    config = PilotConfig.from_document({'version': 1, 'review': {'spending_operator': True}, 'cost_scopes': {'MODEL': {
        'scope_id': 'model-usd', 'provider': 'synthetic-local', 'service': 'model-meter', 'classification': 'metered', 'currency': 'USD',
        'period_start': START, 'period_end': END, 'unit': 'request', 'rate_version': 'synthetic-v1', 'unit_rate': '0.125'}}})
    assert config.spending_operator is True and dict(config.cost_scopes)['MODEL'].document() == MODEL.document()
    composed = S1(db, definitions=config.cost_scopes)
    assert [row['definition'] for row in composed.get('/spending')[1]['data']['definitions']] == ['MODEL']


def race(db, monkeypatch, request_id, definitions):
    """Send one SC1 request for each definition name with one request ID; both pass the saved-claim check first."""
    barrier, results = threading.Barrier(2), []
    original = UsageAccounting.scope_request

    def waiting(self, owner_id, actor):
        found = original(self, owner_id, actor)
        barrier.wait(timeout=10)
        return found

    def run(definition):
        scope = dict(DEFINITIONS)[definition]
        status, envelope = S1(db).post(body(definition, digest(scope), request_id))
        results.append(envelope['data']['status'] if status == 200 else 'conflict' if reason(envelope) == 'cost_scope_request_conflict' else status)
    monkeypatch.setattr(UsageAccounting, 'scope_request', waiting)
    threads = [threading.Thread(target=run, args=(name,)) for name in definitions]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    monkeypatch.setattr(UsageAccounting, 'scope_request', original)
    return results


def test_e77_e78_concurrent_requests_with_one_request_id(db, monkeypatch):
    same = str(uuid.uuid4())
    assert sorted(race(db, monkeypatch, same, ('MODEL', 'MODEL'))) == ['configured', 'duplicate']
    changed = str(uuid.uuid4())
    results = race(db, monkeypatch, changed, ('MODEL', 'fixture'))
    # The first race configured model-usd, so a MODEL winner is `unchanged`; a fixture winner configures fixture-oct.
    assert len(results) == 2 and results.count('conflict') == 1, results
    assert set(results) - {'conflict'} <= {'configured', 'unchanged'}, results
    for request_id in (same, changed):
        claims = [row for row in rows(db, 'cost_scope_requests') if row['request_id'] == 's1:configure-scope:' + request_id]
        assert len(claims) == 1


def test_e79_two_request_ids_one_new_definition(db, monkeypatch):
    barrier, results = threading.Barrier(2), []
    original = UsageAccounting.scope_request

    def waiting(self, owner_id, actor):
        found = original(self, owner_id, actor)
        barrier.wait(timeout=10)
        return found
    monkeypatch.setattr(UsageAccounting, 'scope_request', waiting)
    threads = [threading.Thread(target=lambda: results.append(S1(db).configure()[1]['data']['status'])) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert sorted(results) == ['configured', 'unchanged']
    assert len(rows(db, 'cost_scopes')) == 1 and len(rows(db, 'cost_scope_requests')) == 2


def test_e132_two_definitions_with_one_scope_id(db, monkeypatch):
    twin = CostScope('model-usd', 'synthetic-local', 'model-meter', 'metered', 'USD', START, END, unit='request',
                     rate_version='synthetic-v9', unit_rate='0.5')
    definitions = (('A', MODEL), ('B', twin))
    barrier, results = threading.Barrier(2), {}
    original = UsageAccounting.scope_request

    def waiting(self, owner_id, actor):
        found = original(self, owner_id, actor)
        barrier.wait(timeout=10)
        return found
    monkeypatch.setattr(UsageAccounting, 'scope_request', waiting)

    def run(name, scope):
        status, envelope = S1(db, definitions=definitions).post(body(name, digest(scope)))
        results[name] = envelope['data']['status'] if status == 200 else reason(envelope)
    threads = [threading.Thread(target=run, args=pair) for pair in definitions]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert sorted(results.values()) == ['configured', 'cost_scope_conflict']
    assert len(rows(db, 'cost_scope_requests')) == 1
    monkeypatch.setattr(UsageAccounting, 'scope_request', original)
    winner = next(name for name, value in results.items() if value == 'configured')
    states = {row['definition']: row['state'] for row in S1(db, definitions=definitions).get('/spending')[1]['data']['definitions']}
    assert states[winner] == 'configured' and states[({'A', 'B'} - {winner}).pop()] == 'differs'


def test_e80_sc1_concurrent_with_the_cli_for_one_definition(db, monkeypatch, capsys):
    barrier, results = threading.Barrier(2), {}
    original = UsageAccounting.scope_request

    def waiting(self, owner_id, actor):
        found = original(self, owner_id, actor)
        barrier.wait(timeout=10)
        return found
    monkeypatch.setattr(UsageAccounting, 'scope_request', waiting)

    def cli():
        barrier.wait(timeout=10)
        UsageAccounting(db).configure_scope(MODEL, HUMAN)
        results['cli'] = 'configured'
    threads = [threading.Thread(target=lambda: results.update(s1=S1(db).configure()[1]['data']['status'])), threading.Thread(target=cli)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert results['cli'] == 'configured' and results['s1'] in {'configured', 'unchanged'}
    assert len(rows(db, 'cost_scopes')) == 1


FULL = {'version': 1, 'local': {'actor_id': 'pilot-human', 'workspace_id': 'pilot'},
        'review': {'port': 9000, 'schedule_operator': True, 'monitoring_operator': True, 'display_max_age_seconds': 60,
                   'revalidation_interval_seconds': 20},
        'cost_scopes': {'MODEL': {'scope_id': 'model-usd', 'provider': 'synthetic-local', 'service': 'model-meter', 'classification': 'metered',
                                  'currency': 'USD', 'period_start': '2026-01-01T00:00:00+00:00', 'period_end': '2027-01-01T00:00:00+00:00',
                                  'unit': 'request', 'rate_version': 'synthetic-v1', 'unit_rate': '0.125'}},
        'defaults': {'runtime_interval_seconds': 30}}
# The digests that the base code (79873741) gives for these two documents with base /s26-fixed (recorded literals).
BASE_DIGESTS = {'minimal': '3a64cc6d5f9c7b7a688d5acbc06ccd49aa5a2c8f728119bce6f62c6497501d19',
                'full': '9fb332421cb0b0bde2fb1f30d73a0847e08b29860803386dce33f374d388c971'}


def test_e25_e112_setting_type_and_digest():
    from pathlib import Path
    from smi_review.configuration.settings import ConfigurationError
    for value in ('yes', 1):
        with pytest.raises(ConfigurationError):
            PilotConfig.from_document({'version': 1, 'review': {'spending_operator': value}})
    assert PilotConfig.from_document({'version': 1}).spending_operator is False
    base = Path('/s26-fixed')
    for name, document in (('minimal', {'version': 1}), ('full', FULL)):
        assert PilotConfig.from_document(document, base=base).digest == BASE_DIGESTS[name]
        off = json.loads(json.dumps(document))
        off.setdefault('review', {})['spending_operator'] = False
        assert PilotConfig.from_document(off, base=base).digest == BASE_DIGESTS[name]
        off['review']['spending_operator'] = True
        assert PilotConfig.from_document(off, base=base).digest != BASE_DIGESTS[name]
        assert PilotConfig.from_document(off, base=base).spending_operator is True


def test_e113_flag_overrides_the_file_and_the_file_applies_without_the_flag(tmp_path):
    from smi_review.configuration.entrypoints import PilotArgumentParser, effective_config
    from pathlib import Path
    path = tmp_path / 'pilot.toml'
    path.write_text('version = 1\n[review]\nspending_operator = true\n')

    def parsed(*flags):
        parser = PilotArgumentParser(prog='smi-review')
        parser.add_argument('--config', type=Path)
        parser.add_argument('--dsn', default=None)
        import argparse
        parser.add_argument('--spending-operator', action=argparse.BooleanOptionalAction, default=False)
        return effective_config(parser.parse_args(['--config', str(path), *flags]))[0]
    assert parsed().spending_operator is True
    assert parsed('--no-spending-operator').spending_operator is False
    path.write_text('version = 1\n')
    assert parsed('--spending-operator').spending_operator is True
    assert parsed().spending_operator is False

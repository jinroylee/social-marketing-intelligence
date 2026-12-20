"""S16 D1 reads DR1-DR3 and commands DC1-DC3 under ``/api/v1`` (AC1, AC2, AC4-AC6, AC14, AC15).

The parser rows use stub owners that fail on any call, so a request error reaches no owner. The other rows use
``ReviewApp`` on real PostgreSQL with the schedule owner and the composed offline route; their schedules come only
from D1 commands. ``test_every_d1_read_fits_the_budget_for_any_size`` is the property test of the reply budget
(Hypothesis through ``edge_cases.run_property``) with a near-miss control. Expected values are literals.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest
from hypothesis import strategies as st

from edge_cases import hostile, run_property
from smi_review import ReviewApp
from smi_review.api.contracts import ApiRead, encoded, read_data_budget
from smi_review.api.router import ApiRouter
from smi_review.decisions import reply
from smi_review.schedule_reads import D1_REASONS, SHAPES, ScheduleReads
from smi_tasks.schedules import DOCUMENT_BYTES
from decisions_support import Api, served, snapshot, sql
from test_live_schedules import live_schedule
from test_schedules import Clock, config, scheduled
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive

UNREADABLE = {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
D1 = ('schedule_configuration_not_found', 'schedule_configuration_conflict', 'schedule_request_conflict', 'schedule_accounting_timezone_fixed',
      'schedule_live_activation_active', 'schedule_activation_unchanged', 'keyword_schedule_unconfigured', 'live_schedule_route_required',
      'schedule_clock_regressed', 'schedule_state_unreadable', 'invalid_schedule_request', 'invalid_schedule_head', 'invalid_keyword_schedule',
      'invalid_keyword_schedule_timezone', 'schedule_keyword_limit_exceeded', 'schedule_document_too_large',
      'schedule_activation_confirmation_required', 'invalid_schedule_configuration_version', 'schedule_operator_authority_required',
      'schedule_tick_authority_required', 'live_discovery_disabled', 'offline_task_route_unconfigured')
DR1_KEYS = {'version', 'accounting_timezone', 'cadence', 'catch_up', 'last_tick_at', 'mode', 'live_authority', 'current', 'defaults', 'keyword_limit',
            'accounting_timezones', 'allowance', 'occurrences', 'occurrence_count', 'occurrences_truncated', 'configurations',
            'configuration_count', 'configurations_truncated', 'route_basis', 'schedule_operator', 'live_discovery_enabled'}
RECEIPT_KEYS = {'status', 'version', 'mode', 'created_occurrence_ids', 'missed_days_not_replayed', 'no_occurrence_reason'}
SCHEDULE_TABLES = ('keyword_schedules', 'keyword_schedule_configurations', 'keyword_schedule_occurrences', 'scheduled_post_days', 'acquisition_tasks')


def rid() -> str:
    return str(uuid.uuid4())


def document(**changes) -> dict:
    return config(**{'timezone': 'UTC', **changes})


def keyword(index: int, query: str | None = None) -> dict:
    return {'key': f'k{index}', 'query': query or f'query {index}', 'subject_ids': ['product:sunscreen']}


# Parser rows with stub owners.

class Refuse:
    """A stub owner: every call fails the test, so a parser refusal reaches no owner."""

    route = None
    live_discovery_enabled = False

    def __getattr__(self, name):
        raise AssertionError(f'owner call {name} after a parser refusal')


def stub_router() -> ApiRouter:
    refuse: Any = Refuse()
    routes = ScheduleReads(refuse, refuse, refuse, lambda: HUMAN, schedule_operator=True).routes()
    return ApiRouter(actor=HUMAN, csrf='t', routes=routes)


def stub_post(path: str, body: dict | bytes) -> tuple[int, dict]:
    raw = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
    response = stub_router().handle('POST', '/api/v1' + path, body=raw, csrf_tokens=('t',))
    return response.status, json.loads(response.body)['error']


def stub_get(path: str) -> tuple[int, dict]:
    response = stub_router().handle('GET', '/api/v1' + path)
    return response.status, json.loads(response.body)['error']


def test_e34_every_d1_route_registers_through_the_reply_path_with_the_closed_reasons():
    refuse: Any = Refuse()
    routes = ScheduleReads(refuse, refuse, refuse, lambda: HUMAN, schedule_operator=True).routes()
    reads = {route.pattern for route in routes if route.method == 'GET'}
    commands = {route.pattern for route in routes if route.method == 'POST'}
    assert reads == {'/schedules', '/schedules/configurations/(?P<version>[^/]+)', '/runtime/health'}
    assert commands == {'/schedules/configuration', '/schedules/activation', '/schedules/tick'}
    assert all(route.reasons for route in routes)
    assert all(isinstance(route.execute, reply.Bounded) for route in routes if route.method == 'GET')
    assert all(isinstance(route.parse, reply.Admitted) for route in routes if route.method == 'POST')
    assert {route.execute.shape for route in routes if route.method == 'GET'} == set(SHAPES.values())
    assert D1_REASONS == D1 and len(D1_REASONS) == 22


def test_every_capped_d1_list_is_declared_in_its_shape():
    declared = {(name, capped.path, capped.identity, capped.count, capped.truncated) for name, shape in SHAPES.items() for capped in shape.lists}
    assert declared == {('schedules', ('occurrences',), frozenset({'occurrence_id'}), 'occurrence_count', 'occurrences_truncated'),
                        ('schedules', ('configurations',), frozenset({'version'}), 'configuration_count', 'configurations_truncated'),
                        ('runtime_health', ('instances',), frozenset({'instance_id'}), 'instance_count', 'instances_truncated')}
    assert all(shape.code == 'schedule_value_unreadable' for shape in SHAPES.values())


MISSING = object()
DC1_ERRORS = [
    # (body changes, payload, expected reason) in the order of the contract; only the first failure is returned.
    ({'target': None}, document(), 'invalid_schedule_request'),
    ({'target': 'x', 'expected_head': True}, document(), 'invalid_schedule_request'),
    ({'payload': MISSING}, None, 'invalid_schedule_request'),
    ({'payload': []}, None, 'invalid_schedule_request'),
    ({'expected_head': MISSING}, document(), 'invalid_schedule_head'),
    ({'expected_head': None}, document(), 'invalid_schedule_head'),
    ({'expected_head': True}, document(), 'invalid_schedule_head'),
    ({'expected_head': '0'}, document(), 'invalid_schedule_head'),
    ({'expected_head': 1.5}, document(), 'invalid_schedule_head'),
    ({'expected_head': -1}, document(), 'invalid_schedule_head'),
    ({'expected_head': 2_147_483_648}, document(), 'invalid_schedule_head'),
    ({'expected_head': -1}, {'timezone': 'UTC'}, 'invalid_schedule_head'),
    ({}, {k: v for k, v in document().items() if k != 'keywords'}, 'invalid_schedule_request'),
    ({}, {**document(), 'live': True}, 'invalid_schedule_request'),
    ({}, {**document(), 'route_authority': {'route': 'x'}}, 'invalid_schedule_request'),
    ({}, document(lookback_days=True), 'invalid_schedule_request'),
    ({}, document(daily_allowance='50'), 'invalid_schedule_request'),
    ({}, document(daily_allowance=50.0), 'invalid_schedule_request'),
    ({}, document(timezone=5), 'invalid_schedule_request'),
    ({}, document(daily_at=900), 'invalid_schedule_request'),
    ({}, document(keywords={}), 'invalid_schedule_request'),
    ({}, document(keywords=[keyword(i, 'q' * 30_000) for i in range(11)]), 'schedule_document_too_large'),
    ({}, document(keywords=[keyword(0, 'q' * 270_000)]), 'schedule_document_too_large'),
    ({}, document(keywords=[keyword(i) for i in range(11)], lookback_days=0), 'schedule_keyword_limit_exceeded'),
    ({}, document(keywords=[keyword(0), {'key': 'Bad', 'query': 'q', 'subject_ids': ['p']}], timezone='Mars/Base'), 'invalid_keyword_schedule'),
    ({}, document(keywords=[keyword(0), keyword(0)]), 'invalid_keyword_schedule'),
    ({}, document(keywords=[keyword(0, 'Same'), {**keyword(1), 'query': ' same '}]), 'invalid_keyword_schedule'),
    ({}, document(keywords=[{**keyword(0), 'subject_ids': []}]), 'invalid_keyword_schedule'),
    ({}, document(keywords=[{**keyword(0), 'extra': 1}]), 'invalid_keyword_schedule'),
    ({}, document(keywords=['sunscreen']), 'invalid_keyword_schedule'),
    ({}, document(lookback_days=31, timezone='Mars/Base'), 'invalid_keyword_schedule'),
    ({}, document(daily_allowance=0), 'invalid_keyword_schedule'),
    ({}, document(daily_allowance=100_001), 'invalid_keyword_schedule'),
    ({}, document(daily_at='24:00'), 'invalid_keyword_schedule'),
    ({}, document(daily_at='9:00'), 'invalid_keyword_schedule'),
    ({}, document(timezone='Mars/Base'), 'invalid_keyword_schedule_timezone'),
    ({}, document(timezone=''), 'invalid_keyword_schedule_timezone'),
]


@pytest.mark.parametrize(('changes', 'payload', 'reason'), DC1_ERRORS)
def test_e45_e46_e47_dc1_request_errors_in_the_order_of_the_contract(changes, payload, reason):
    body = {key: value for key, value in {'request_id': rid(), 'expected_head': 0, 'payload': payload, **changes}.items() if value is not MISSING}
    status, error = stub_post('/schedules/configuration', body)
    assert (status, error['code'], error['reason']) == (400, 'invalid_request', reason)


def test_e48_the_document_bound_is_exact():
    base = document(keywords=[keyword(0, 'q')])
    size = len(encoded(base))
    for extra, reason in ((DOCUMENT_BYTES - size, 'invalid_keyword_schedule'), (DOCUMENT_BYTES - size + 1, 'schedule_document_too_large')):
        payload = document(keywords=[keyword(0, 'q' * (1 + extra))])
        assert len(encoded(payload)) == DOCUMENT_BYTES + (reason == 'schedule_document_too_large')
        assert stub_post('/schedules/configuration', {'request_id': rid(), 'expected_head': 0, 'payload': payload})[1]['reason'] == reason


@pytest.mark.parametrize(('body', 'reason'), [
    ({'request_id': None, 'expected_head': 0, 'payload': document()}, None),
    ({'request_id': rid().upper(), 'expected_head': 0, 'payload': document()}, None),
    ({'request_id': rid(), 'expected_head': 0, 'payload': document(), 'extra': 1}, None),
    ({'request_id': rid(), 'expected_head': 0, 'payload': {**document(), 'actor': 'operator'}}, None),
    ({'request_id': rid(), 'expected_head': 0, 'payload': document(keywords=[{**keyword(0), 'workspace_id': 'other'}])}, None),
    ({'request_id': rid(), 'expected_head': 0, 'payload': document(keywords=[keyword(0, 'a\x00b')])}, None),
])
def test_e44_e49_router_and_writer_refusals_have_reason_null(body, reason):
    status, error = stub_post('/schedules/configuration', body)
    assert (status, error['code'], error['reason']) == (400, 'invalid_request', reason)


def test_e44_deep_and_huge_bodies_are_refused_by_the_shared_parser():
    deep = b'{"request_id":"%s","expected_head":0,"payload":%s}' % (rid().encode(), b'[' * 40 + b']' * 40)
    assert stub_post('/schedules/configuration', deep)[1]['reason'] is None


def huge_head(router, case) -> None:
    raw, digits, negative = case
    body = b'{"request_id":"%s","expected_head":%s,"payload":{"mode":"offline","confirmed":true}}' % (rid().encode(), raw)
    response = router.handle('POST', '/api/v1/schedules/activation', body=body, csrf_tokens=('t',))
    error = json.loads(response.body)['error']
    # More than 4,300 digits: the shared parser (reason null); else the head range.
    assert (response.status, error['reason']) == (400, 'invalid_schedule_head' if digits <= 4300 else None)
    del negative


def test_e23_huge_integers_as_the_head_never_reach_an_owner():
    run_property(hostile.huge_integers(), huge_head, stub_router())


def test_the_head_property_fails_for_a_parser_that_accepts_any_integer(monkeypatch):
    from smi_review import schedule_reads
    monkeypatch.setattr(schedule_reads, 'MAX_VERSION', 10 ** 5000)
    with pytest.raises(AssertionError):
        run_property(hostile.huge_integers(), huge_head, stub_router())


@pytest.mark.parametrize(('path', 'payload', 'changes', 'reason'), [
    ('/schedules/activation', {'mode': 'live'}, {}, 'invalid_schedule_request'),
    ('/schedules/activation', {'mode': 'on', 'confirmed': True}, {}, 'invalid_schedule_request'),
    ('/schedules/activation', {'mode': 'live', 'confirmed': True, 'route': 'x'}, {}, 'invalid_schedule_request'),
    ('/schedules/activation', {'mode': 'live', 'confirmed': False}, {}, 'schedule_activation_confirmation_required'),
    ('/schedules/activation', {'mode': 'live', 'confirmed': 'true'}, {}, 'schedule_activation_confirmation_required'),
    ('/schedules/activation', {'mode': 'on', 'confirmed': False}, {'expected_head': 'x'}, 'invalid_schedule_head'),
    ('/schedules/tick', {}, {'expected_head': 0}, 'invalid_schedule_request'),
    ('/schedules/tick', {'actor_kind': 'x'}, {}, 'invalid_schedule_request'),
    ('/schedules/tick', [], {}, 'invalid_schedule_request'),
])
def test_e45_dc2_and_dc3_request_errors(path, payload, changes, reason):
    body = {'request_id': rid(), 'payload': payload, **({'expected_head': 0} if path.endswith('activation') else {}), **changes}
    status, error = stub_post(path, body)
    assert (status, error['code'], error['reason']) == (400, 'invalid_request', reason)


@pytest.mark.parametrize('version', ['0', '01', '+1', '-1', '1.0', '2147483648', '12345678901', 'abc', '%31', '1%20'])
def test_e60_dr2_refuses_a_version_outside_the_domain(version):
    status, error = stub_get(f'/schedules/configurations/{version}')
    assert (status, error['code'], error['reason']) == (400, 'invalid_request', 'invalid_schedule_configuration_version')


@pytest.mark.parametrize('path', ['/schedules?x=1', '/schedules?x', '/runtime/health?now=1', '/schedules/configurations/1?full=1'])
def test_e60_reads_take_no_query_key(path):
    status, error = stub_get(path)
    assert (status, error['code'], error['reason']) == (400, 'invalid_request', None)


# Reply budget property (ticket: the reads register through the S12 reply path with unreadable values, capped lists with
# counts and truncated flags).

def read_data(name: str, header: int, size: int, items: int, extra: int) -> dict:
    if name == 'schedules':
        return {'version': items, 'note': 'h' * header,
                'occurrences': [{'occurrence_id': str(uuid.UUID(int=index + 1)), 'reason': 'r' * size} for index in range(items)],
                'occurrence_count': items + extra, 'occurrences_truncated': extra > 0,
                'configurations': [{'version': index + 1, 'digest': 'd' * size} for index in range(items)],
                'configuration_count': items + extra, 'configurations_truncated': extra > 0}
    if name == 'runtime_health':
        return {'instances': [{'instance_id': str(uuid.UUID(int=index + 1)), 'automation_id': 'a' * size} for index in range(items)],
                'instance_count': items + extra, 'instances_truncated': extra > 0, 'note': 'h' * header}
    return {'version': 1, 'document': {'keywords': [{'query': 'q' * size} for _ in range(items)]}, 'digest': 'd' * header}


CASES = st.tuples(st.sampled_from(sorted(SHAPES)), st.integers(0, 1_500_000), st.integers(0, 120_000), st.integers(1, 100), st.integers(0, 5))


def check(bounded, case) -> None:
    name, header, size, items, extra = case
    shape = SHAPES[name]
    data = read_data(name, header, size, items, extra)
    before = json.loads(json.dumps(data))
    result = bounded(ApiRead(data), shape, None).data
    assert len(encoded(result)) <= read_data_budget(None, ())
    for capped in shape.lists:
        kept = result[capped.path[-1]]
        assert isinstance(kept, list) and len(kept) <= items
        originals = {json.dumps({key: item[key] for key in capped.identity}) for item in before[capped.path[-1]]}
        assert all(json.dumps({key: item[key] for key in capped.identity}) in originals for item in kept)
        assert result[capped.count] == items + extra and result[capped.truncated] is (len(kept) < items + extra)
    for key, value in result.items():
        if key not in {capped.path[-1] for capped in shape.lists}:
            assert value in (before[key], UNREADABLE)


def test_every_d1_read_fits_the_budget_for_any_size():
    run_property(CASES, check, reply.bounded)


def test_the_budget_property_fails_for_a_reader_without_the_budget():
    with pytest.raises(AssertionError):
        run_property(CASES, check, lambda result, shape, query: result)


# Reads and commands on real PostgreSQL.

def app_for(tasks, clock, *, operator: bool = True, **options) -> ReviewApp:
    return ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, schedule_operator=operator, schedule_clock=clock, **options)


def tables(db) -> dict:
    every = snapshot(db)
    return {name: every.get(name) for name in SCHEDULE_TABLES}


def ok(client: Api, path: str) -> tuple[dict, list]:
    status, body = client.get(path)
    assert status == 200 and body['kind'] == 'read', body
    return body['data'], body['allowed_actions']


def send(client: Api, path: str, payload, head=None, request_id=None) -> tuple[int, dict]:
    body = {'request_id': request_id or rid(), 'payload': payload, **({} if head is None else {'expected_head': head})}
    return client.post(path, body)


def receipt(client: Api, path: str, payload, head=None, request_id=None) -> dict:
    status, body = send(client, path, payload, head, request_id)
    assert status == 200 and body['kind'] == 'command', body
    assert set(body['data']) == RECEIPT_KEYS and body['receipt'] == body['data']
    return body['data']


def refused(client: Api, path: str, payload, head=None, request_id=None) -> tuple[int, str, str | None]:
    status, body = send(client, path, payload, head, request_id)
    return status, body['error']['code'], body['error']['reason']


def test_ac8_unconfigured_dr1_shows_the_defaults_and_the_operator_actions(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    client = Api(app_for(tasks, Clock()))
    data, actions = ok(client, '/schedules')
    assert set(data) == DR1_KEYS
    assert (data['version'], data['current'], data['mode'], data['allowance'], data['last_tick_at'], data['accounting_timezone']) == (0, None, None, None, None, None)
    assert data['defaults'] == {'timezone': 'UTC', 'daily_at': '09:00', 'lookback_days': 7, 'daily_allowance': 50, 'keywords': []}
    assert (data['keyword_limit'], len(data['accounting_timezones']), data['accounting_timezones'][:2]) == (10, 597, ['Africa/Abidjan', 'Africa/Accra'])
    assert (data['cadence'], data['catch_up']) == ('daily-local-v1', 'current_day_only')
    assert data['live_authority'] == {'state': 'not_live', 'reason': None}
    assert (data['occurrences'], data['occurrence_count'], data['occurrences_truncated']) == ([], 0, False)
    assert (data['configurations'], data['configuration_count'], data['configurations_truncated']) == ([], 0, False)
    assert data['route_basis']['trend'] == 'unknown_no_supported_baseline' and data['route_basis']['route_version'] == tasks.route.version
    assert (data['schedule_operator'], data['live_discovery_enabled']) == (True, False)
    assert actions == ['configure_schedule']
    data, actions = ok(Api(app_for(tasks, Clock(), operator=False)), '/schedules')
    assert (data['schedule_operator'], actions) == (False, [])


def test_ac1_dc1_then_dr1_and_dr2_project_the_owner_read(stack, tmp_path):
    clock = Clock('2026-10-04T01:00:00+00:00')
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=clock)
    client = Api(app_for(tasks, clock))
    saved = receipt(client, '/schedules/configuration', config(), 0)
    assert saved == {'status': 'saved', 'version': 1, 'mode': 'offline', 'created_occurrence_ids': None, 'missed_days_not_replayed': None,
                     'no_occurrence_reason': None}
    ticked = receipt(client, '/schedules/tick', {})
    occurrence_id = owner.read(HUMAN)['occurrences'][0]['occurrence_id']
    assert ticked == {'status': 'acknowledged', 'version': 1, 'mode': 'offline', 'created_occurrence_ids': [occurrence_id],
                      'missed_days_not_replayed': 0, 'no_occurrence_reason': None}
    assert receipt(client, '/schedules/tick', {})['no_occurrence_reason'] == 'already_created_today'
    data, actions = ok(client, '/schedules')
    view = owner.read(HUMAN)
    assert actions == ['configure_schedule', 'change_activation', 'tick_schedule']
    assert (data['version'], data['mode'], data['accounting_timezone'], data['last_tick_at']) == (1, 'offline', 'Asia/Seoul', view['last_tick_at'])
    current = view['configurations'][0]
    assert data['current'] == {key: current[key] for key in ('version', 'document', 'digest', 'operator_id', 'recorded_at', 'route_authority')}
    assert data['allowance'] == view['daily_allowance'] and data['allowance']['limit'] == 50
    (item,) = data['occurrences']
    assert set(item) == {'occurrence_id', 'configuration_version', 'keyword_key', 'accounting_day', 'status', 'reason', 'recorded_at', 'task'}
    assert item['task'] == {'task_id': view['occurrences'][0]['task_id'], 'status': 'queued', 'outcome': None}
    assert (item['accounting_day'], item['keyword_key'], item['configuration_version']) == ('2026-10-04', 'sunscreen', 1)
    assert data['configurations'] == [{'version': 1, 'digest': current['digest'], 'operator_id': HUMAN.actor_id,
                                       'recorded_at': current['recorded_at'], 'mode': 'offline'}]
    found, _ = ok(client, '/schedules/configurations/1')
    assert found == {**{key: current[key] for key in ('version', 'document', 'digest', 'operator_id', 'recorded_at', 'route_authority')}, 'mode': 'offline'}
    status, body = client.get('/schedules/configurations/2')
    assert (status, body['error']['code'], body['error']['reason']) == (404, 'not_found', 'schedule_configuration_not_found')


def test_ac1_e112_twenty_one_versions_show_the_newest_twenty_with_the_count(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    client = Api(app_for(tasks, Clock()))
    for version in range(21):
        receipt(client, '/schedules/configuration', config(daily_allowance=version + 1), version)
    data, _ = ok(client, '/schedules')
    assert [item['version'] for item in data['configurations']] == list(range(21, 1, -1))
    assert (data['configuration_count'], data['configurations_truncated']) == (21, True)
    assert ok(client, '/schedules/configurations/1')[0]['document']['daily_allowance'] == 1


def test_ac4_d1_commands_without_the_operator_role_are_503_and_write_nothing(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    client = Api(app_for(tasks, Clock(), operator=False))
    before = tables(tasks.db)
    assert refused(client, '/schedules/configuration', config(), 1) == (503, 'configuration_required', 'schedule_operator_authority_required')
    assert refused(client, '/schedules/activation', {'mode': 'live', 'confirmed': True}, 1) == (
        503, 'configuration_required', 'schedule_operator_authority_required')
    assert refused(client, '/schedules/tick', {}) == (503, 'configuration_required', 'schedule_tick_authority_required')
    assert tables(tasks.db) == before


def test_ac4_e50_replay_conflict_and_head_conflict_through_the_api(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    client = Api(app_for(tasks, Clock()))
    request_id = rid()
    assert receipt(client, '/schedules/configuration', config(), 0, request_id)['status'] == 'saved'
    before = tables(tasks.db)
    assert receipt(client, '/schedules/configuration', config(), 0, request_id)['status'] == 'duplicate'
    assert refused(client, '/schedules/configuration', config(daily_allowance=3), 0, request_id) == (409, 'conflict', 'schedule_request_conflict')
    status, body = send(client, '/schedules/configuration', config(), 0)
    error = body['error']
    assert (status, error['code'], error['reason'], error['expected_head'], error['current_head'], error['retry_kind']) == (
        409, 'conflict', 'schedule_configuration_conflict', 0, 1, 'new-human-request')
    assert refused(client, '/schedules/configuration', config(timezone='UTC'), 1) == (409, 'conflict', 'schedule_accounting_timezone_fixed')
    assert refused(client, '/schedules/activation', {'mode': 'offline', 'confirmed': True}, 1) == (409, 'conflict', 'schedule_activation_unchanged')
    assert refused(client, '/schedules/activation', {'mode': 'live', 'confirmed': True}, 1) == (503, 'configuration_required', 'live_discovery_disabled')
    assert tables(tasks.db) == before


def test_ac4_unconfigured_activation_and_tick_are_conflicts(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    client = Api(app_for(tasks, Clock()))
    assert refused(client, '/schedules/activation', {'mode': 'offline', 'confirmed': True}, 0) == (409, 'conflict', 'keyword_schedule_unconfigured')
    assert refused(client, '/schedules/tick', {}) == (409, 'conflict', 'keyword_schedule_unconfigured')


def test_ac4_e16_live_activation_blocks_settings_and_deactivation_reopens_them(stack, tmp_path):
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    clock = Clock()
    client = Api(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, schedule_operator=True, schedule_clock=clock,
                           live_discovery_enabled=True))
    receipt(client, '/schedules/configuration', config(), 0)
    assert receipt(client, '/schedules/activation', {'mode': 'live', 'confirmed': True}, 1)['status'] == 'activated'
    data, actions = ok(client, '/schedules')
    assert (data['mode'], data['live_authority'], actions) == ('live', {'state': 'current', 'reason': None}, ['change_activation', 'tick_schedule'])
    assert data['current']['route_authority']['route'] == 'brightdata-tiktok-keyword'
    assert refused(client, '/schedules/configuration', config(daily_allowance=3), 2) == (409, 'conflict', 'schedule_live_activation_active')
    assert receipt(client, '/schedules/activation', {'mode': 'offline', 'confirmed': True}, 2) == {
        'status': 'deactivated', 'version': 3, 'mode': 'offline', 'created_occurrence_ids': None, 'missed_days_not_replayed': None,
        'no_occurrence_reason': None}
    assert receipt(client, '/schedules/configuration', config(daily_allowance=3), 3)['version'] == 4


def test_s16_g7_an_out_of_date_live_authority_names_its_reason(stack, tmp_path):
    from dataclasses import replace
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    owner.change_activation(HUMAN, expected_version=1, live=True, request_id=rid())
    app = ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=replace(tasks.route, version='changed'), schedule_operator=True,
                    live_discovery_enabled=True)
    data, actions = ok(Api(app), '/schedules')
    assert data['live_authority'] == {'state': 'out_of_date', 'reason': 'live_schedule_route_configuration_changed'}
    assert actions == ['change_activation', 'tick_schedule']
    data, _ = ok(Api(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, schedule_operator=True)), '/schedules')
    assert data['live_authority'] == {'state': 'out_of_date', 'reason': 'live_discovery_disabled'}


def test_ac14_e87_a_damaged_mode_reads_unreadable_and_only_offline_activation_is_offered(stack, tmp_path):
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    owner.change_activation(HUMAN, expected_version=1, live=True, request_id=rid())
    sql(tasks.db, "UPDATE keyword_schedule_configurations SET route_authority='{}'::jsonb WHERE version=2")
    client = Api(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, schedule_operator=True, live_discovery_enabled=True))
    data, actions = ok(client, '/schedules')
    assert (data['mode'], data['live_authority'], actions) == (UNREADABLE, {'state': 'unreadable', 'reason': None}, ['change_activation'])
    assert data['configurations'][0]['mode'] == UNREADABLE and ok(client, '/schedules/configurations/2')[0]['mode'] == UNREADABLE
    before = tables(tasks.db)
    for path, payload, head in (('/schedules/configuration', config(), 2), ('/schedules/activation', {'mode': 'live', 'confirmed': True}, 2),
                                ('/schedules/tick', {}, None)):
        status, code, reason = refused(client, path, payload, head)
        assert (status, code, reason) == (409, 'conflict', 'schedule_state_unreadable')
    status, body = send(client, '/schedules/tick', {})
    assert body['error']['retry_kind'] == 'operator-reconciliation'
    assert tables(tasks.db) == before
    assert receipt(client, '/schedules/activation', {'mode': 'offline', 'confirmed': True}, 2)['status'] == 'deactivated'


def test_ac14_e24_a_stored_document_above_the_bound_reads_unreadable_in_dr1_and_dr2(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    sql(tasks.db, "UPDATE keyword_schedule_configurations SET document=jsonb_set(document,'{keywords,0,query}',to_jsonb(repeat('q', 270000)))")
    client = Api(app_for(tasks, Clock()))
    assert ok(client, '/schedules')[0]['current']['document'] == UNREADABLE
    assert ok(client, '/schedules/configurations/1')[0]['document'] == UNREADABLE


def test_ac14_e25_e26_e98_damaged_schedule_values_read_200_through_loopback_http(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=Clock('2026-10-04T01:00:00+00:00'))
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    owner.tick(WORKER)
    sql(tasks.db, "UPDATE keyword_schedules SET accounting_timezone='Mars/Base', last_tick_at='infinity'")
    sql(tasks.db, "UPDATE keyword_schedule_occurrences SET recorded_at='infinity', accounting_day='infinity'")
    sql(tasks.db, "UPDATE keyword_schedule_configurations SET recorded_at='infinity', "
                  "document=jsonb_set(document,'{daily_allowance}','\"x\"'::jsonb)")
    with served(app_for(tasks, Clock('2026-10-04T01:00:00+00:00'))) as client:
        data, actions = ok(client, '/schedules')
        assert data['accounting_timezone'] == data['last_tick_at'] == data['allowance'] == UNREADABLE
        assert data['current']['document']['daily_allowance'] == UNREADABLE and data['current']['recorded_at'] == UNREADABLE
        assert data['occurrences'][0]['recorded_at'] == data['occurrences'][0]['accounting_day'] == UNREADABLE
        assert data['occurrences'][0]['keyword_key'] == 'sunscreen' and data['mode'] == 'offline'
        assert actions == ['configure_schedule', 'change_activation', 'tick_schedule']


def test_ac2_e28_dr3_without_runtime_rows_and_with_instances(stack, tmp_path):
    from runtime_support import Clock as RuntimeClock, Harness, settings
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    data, actions = ok(Api(app_for(tasks, Clock())), '/runtime/health')
    assert {key: data[key] for key in ('instances', 'maintenance', 'next_due', 'instance_count', 'instances_truncated')} == {
        'instances': [], 'maintenance': None, 'next_due': None, 'instance_count': 0, 'instances_truncated': False}
    assert data['checked_at'].endswith('+00:00') and actions == []
    h = Harness(stack, tmp_path)
    clock = RuntimeClock()
    with h.runtime(settings(), clock=clock):
        pass
    sql(h.db, "UPDATE runtime_instances SET heartbeat_at='infinity'")
    data, _ = ok(Api(ReviewApp(h.db)), '/runtime/health')
    (instance,) = data['instances']
    assert (data['instance_count'], data['instances_truncated'], instance['state'], instance['heartbeat_at']) == (1, False, 'stopped', UNREADABLE)


def test_ac15_d1_reads_write_nothing_and_commands_create_no_task_except_the_tick(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=Clock('2026-10-04T01:00:00+00:00'))
    client = Api(app_for(tasks, Clock('2026-10-04T01:00:00+00:00')))
    before = snapshot(tasks.db)
    for path in ('/schedules', '/runtime/health', '/schedules/configurations/1'):
        client.get(path)
    assert snapshot(tasks.db) == before
    receipt(client, '/schedules/configuration', config(), 0)
    assert tasks.list(HUMAN) == [] and sql(tasks.db, 'SELECT count(*) AS n FROM keyword_schedule_occurrences')[0]['n'] == 0
    receipt(client, '/schedules/tick', {})
    (task,) = tasks.list(HUMAN)
    assert task['status'] == 'queued'


# S16 sign-off: the facts of base assertions that the S16-Q10 edits of existing tests no longer check. Each test carries one group of
# them on the real server with the base values of the edited test. Expected values are literals.

def _first_save(client) -> int:
    return client.post('/schedules/configuration', {'request_id': str(uuid.uuid4()), 'expected_head': 0, 'payload': config(daily_allowance=1)})[0]


def test_s16_q10_lost_check_dr1_shows_the_installed_atomic_enforcement_with_the_base_allowance_values(stack, tmp_path):
    """Base ``tests/test_schedule_allowance.py`` lines 46-53, case ``/schedules``: status 200, "Used: 1", "Remaining: 0", "Fewer
    records can be returned", "limit_excluded_posts" and no "Atomic new-post allowance enforcement is not installed". With the base
    values (records ``one`` and ``two``, allowance 1, one tick, one worker run), DR1 answers 200 and shows the installed enforcement."""
    from a1_support import loopback
    from smi_tasks import OfflineTaskWorker
    from test_keyword_discovery import record
    from test_review import running
    from test_schedule_allowance import allowance_setup

    owner, tasks, evidence, _ = allowance_setup(stack, tmp_path, [record('one'), record('two')])
    occurrence = owner.tick(WORKER)['created_occurrences'][0]
    OfflineTaskWorker(tasks.db, evidence.root).run_one(occurrence['task_id'], WORKER)
    with running(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, schedule_clock=Clock())) as url:
        status, body = loopback(url).get('/schedules')
    assert status == 200
    allowance = body['data']['allowance']
    assert allowance['enforcement'] == 'atomic_unique_new_posts'
    assert (allowance['limit'], allowance['used'], allowance['remaining']) == (1, 1, 0)
    assert allowance['counts'] == {'new_posts': 1, 'known_refreshes': 0, 'deduplicated_posts': 0, 'limit_excluded_posts': 1, 'ineligible_posts': 0}


def test_s16_q10_lost_check_dr1_is_not_live_before_and_after_the_first_save_with_the_initial_allowance(stack, tmp_path):
    """Base ``tests/test_schedules.py``: "Offline registered keyword discovery", "Live activation is disabled" and "admission
    allowance" on the page before the first save (the page said "initially 50 total across at most 10 registered keywords")."""
    from a1_support import loopback
    from test_review import running

    clock = Clock()
    _, tasks, _, _ = scheduled(stack, tmp_path, clock=clock)
    with running(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, schedule_operator=True, schedule_clock=clock)) as url:
        client = loopback(url)
        data = client.get('/schedules')[1]['data']
        assert (data['mode'], data['live_authority']) == (None, {'state': 'not_live', 'reason': None})
        assert (data['defaults']['daily_allowance'], data['keyword_limit']) == (50, 10)
        assert _first_save(client) == 200
        data = client.get('/schedules')[1]['data']
        assert (data['mode'], data['live_authority']) == ('offline', {'state': 'not_live', 'reason': None})


def test_s16_q10_lost_check_the_first_save_on_a_live_enabled_server_is_offline_and_dispatches_nothing(stack, tmp_path, monkeypatch):
    """Base ``tests/test_live_schedules.py``: the settings form of a live-enabled server showed ``execution_mode`` ``offline`` by
    default. D1 has no mode field in the form: the first save records an offline version, and only DC2 activates live."""
    from a1_support import loopback
    from test_live_discovery import http_boundary
    from test_review import running

    owner, tasks, _ = live_schedule(stack, tmp_path)
    requests = http_boundary(monkeypatch, [])
    with running(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, schedule_operator=True, schedule_clock=Clock(),
                           live_discovery_enabled=True)) as url:
        client = loopback(url)
        assert _first_save(client) == 200
        data = client.get('/schedules')[1]['data']
        assert (data['version'], data['mode'], data['live_authority']['state'], data['current']['route_authority']) == (1, 'offline', 'not_live', None)
    assert owner.read(HUMAN)['live_activation'] is False
    assert requests == []

"""S20 M1 request rules of MR1-MR9 and MC1-MC6: registration, check order, bodies, heads and paths (AC1-AC5, AC8).

Each owner is a stub that fails on any call, so a refusal here reached no owner and no database.
"""

from __future__ import annotations

import json
import re
import uuid
from typing import Any

import pytest

from smi_review.api.router import ApiRouter
from smi_review.decisions import reply
from smi_review.monitoring_reads import DEFAULT_SETTINGS, M1_REASONS, SHAPES, MonitoringReads
from test_recent_monitoring import OPERATOR

ID = '3f2b8c1a-5d4e-4f6a-8b7c-9d0e1f2a3b4c'
R = '11111111-2222-4333-8444-555555555555'
SETTINGS = {'query': 'cushion', 'cadence_minutes': 60, 'window_minutes': 120, 'max_records': 50, 'retention_hours': 24, 'source_policy_id': 'offline-x'}
REVISIONS, ACTIVATION, PAUSE, COLLECT = (f'/monitoring/topics/cushion/{name}' for name in ('revisions', 'activation', 'pause', 'collections'))
VOLUME, CONTROVERSY = '/monitoring/assessments/volume', '/monitoring/assessments/controversy'
END = '2026-10-28T11:00:00Z'
VALID = {REVISIONS: (1, SETTINGS), ACTIVATION: (1, {'first_window_end': END, 'confirmed': True}), PAUSE: (None, {'activation_id': ID}),
         COLLECT: (1, {'window_end': END}), VOLUME: (None, {'detection_window_id': ID, 'baseline_window_id': None}), CONTROVERSY: (None, {'window_id': ID})}
ABSENT = object()


class OwnerCalled(AssertionError):
    """A stub owner was called."""


class Refuse:
    def __getattr__(self, name):
        raise OwnerCalled(name)


def router() -> ApiRouter:
    stub: Any = Refuse()
    return ApiRouter(actor=OPERATOR, csrf='t', routes=MonitoringReads(stub, stub, stub, stub, stub, lambda: OPERATOR, monitoring_operator=True).routes())


def send(method: str, path: str, raw: bytes = b'') -> tuple[int, str, str | None]:
    """Return `(status, error code, reason)`; `reason` is required in each error of an M1 route."""
    response = router().handle(method, '/api/v1' + path, body=raw, csrf_tokens=('t',))
    error = json.loads(response.body)['error']
    return response.status, error['code'], error['reason']


def get(path):
    return send('GET', path)


def post(path, head=ABSENT, payload=ABSENT, **extra):
    document = {'request_id': R, **({} if head is ABSENT else {'expected_head': head}), **({} if payload is ABSENT else {'payload': payload}), **extra}
    return send('POST', path, json.dumps(document).encode())


def valid(path, **changes):
    head, payload = VALID[path]
    return post(path, **({} if head is None else {'head': head}), payload={**payload, **changes})


def bad(reason):
    return 400, 'invalid_request', reason


# --- Registration ----------------------------------------------------------------------------

def test_each_route_registers_through_the_reply_path_with_its_shape():
    stub: Any = Refuse()
    routes = MonitoringReads(stub, stub, stub, stub, stub, lambda: OPERATOR, monitoring_operator=True).routes()
    assert [(route.method, re.sub(r'\(\?P<(\w+)>[^)]*\)', r'{\1}', route.pattern)) for route in routes] == [
        ('GET', '/monitoring/topics'), ('GET', '/monitoring/topics/{topic_key}'), ('GET', '/monitoring/topics/{topic_key}/windows'),
        ('GET', '/monitoring/topics/{topic_key}/captures'), ('GET', '/monitoring/windows/{window_id}'), ('GET', '/monitoring/captures/{observation_id}'),
        ('GET', '/monitoring/assessments'), ('GET', '/monitoring/assessments/{method}/{assessment_id}'), ('GET', '/monitoring/snapshots'),
        ('POST', '/monitoring/topics/{topic_key}/revisions'), ('POST', '/monitoring/topics/{topic_key}/activation'),
        ('POST', '/monitoring/topics/{topic_key}/pause'), ('POST', '/monitoring/topics/{topic_key}/collections'),
        ('POST', '/monitoring/assessments/volume'), ('POST', '/monitoring/assessments/controversy'), ('POST', '/monitoring/assessments/engagement'),
        ('POST', '/monitoring/assessments/semantic_shift')]
    assert all(route.reasons for route in routes)
    assert all(isinstance(route.execute, reply.Bounded) for route in routes[:9]) and all(isinstance(route.parse, reply.Admitted) for route in routes[9:])
    assert [route.execute.shape for route in routes[:9]] == list(SHAPES.values())


def test_ac8_the_paged_shapes_and_the_capped_lists():
    assert {name: shape.page for name, shape in SHAPES.items() if shape.page} == {
        'windows': 'windows', 'captures': 'captures', 'window': 'members', 'assessments': 'assessments'}
    assert {(name, capped.path[0], *capped.identity, capped.count, capped.truncated) for name, shape in SHAPES.items() for capped in shape.lists} == {
        ('topics', 'topics', 'topic_key', 'topic_count', 'topics_truncated'), ('topics', 'policies', 'context_id', 'policy_count', 'policies_truncated'),
        ('topic', 'revisions', 'version', 'revision_count', 'revisions_truncated'), ('topic', 'activations', 'activation_id', 'activation_count', 'activations_truncated'),
        ('topic', 'attempts', 'occurrence_id', 'attempt_count', 'attempts_truncated'),
        ('assessment', 'judgments', 'observation_id', 'judgment_count', 'judgments_truncated'),
        ('snapshots', 'investigations', 'investigation_id', 'investigation_count', 'investigations_truncated')}
    assert {shape.code for shape in SHAPES.values()} == {'monitoring_value_unreadable'}


def test_e55_the_closed_reason_list_has_53_codes():
    assert len(M1_REASONS) == len(set(M1_REASONS)) == 55
    assert 'invalid_recent_x_policy' not in M1_REASONS
    assert DEFAULT_SETTINGS == SETTINGS


def test_each_valid_command_reaches_its_owner_and_a_near_miss_does_not():
    for path in VALID:
        assert valid(path) == (503, 'unavailable', None), path          # the stub owner raised after the parser accepted the body
        assert valid(path, extra=1) == bad('invalid_monitoring_topic' if path == REVISIONS else 'invalid_monitoring_request')


# --- Reads -----------------------------------------------------------------------------------

@pytest.mark.parametrize('path', [
    '/monitoring/topics/cushion/windows?limit=0', '/monitoring/topics/cushion/windows?limit=101', '/monitoring/topics/cushion/windows?limit=%2B5',
    '/monitoring/topics/cushion/windows?limit=05', '/monitoring/topics/cushion/captures?limit=101', '/monitoring/assessments?method=volume&limit=51',
    f'/monitoring/windows/{ID}?limit=', '/monitoring/topics/cushion/windows?limit=%EF%BC%95'])
def test_e12_a_limit_outside_its_range_reaches_no_owner(path):
    assert get(path) == bad(None)


@pytest.mark.parametrize('path', [
    '/monitoring/topics?x=1', '/monitoring/topics/cushion?limit=5', '/monitoring/topics/cushion/windows?limit=5&limit=6',
    '/monitoring/assessments?method=volume&method=volume', f'/monitoring/windows/{ID}?topic=cushion', f'/monitoring/captures/{ID}?cursor=0',
    f'/monitoring/assessments/volume/{ID}?method=volume', '/monitoring/snapshots?limit=5', '/monitoring/assessments?method=volume&method_version=v2',
    '/monitoring/assessments?method=bad&x=1'])
def test_e139_an_unknown_or_repeated_query_key_is_the_first_error(path):
    assert get(path) == bad(None)


@pytest.mark.parametrize('path', [
    *(f'/monitoring/topics/cushion/windows?cursor={cursor}' for cursor in ('abc', '', '0001-01-01T00:00:00%2B05:00', '1.5', '1' * 21, '%2B1')),
    *(f'/monitoring/assessments?method=volume&cursor={cursor}' for cursor in ('abc', '', '0001-01-01T00:00:00%2B05:00', '1', f'1.{ID.upper()}', f'x.{ID}')),
    '/monitoring/topics/cushion/captures?cursor=20001', '/monitoring/topics/cushion/captures?cursor=01', f'/monitoring/windows/{ID}?cursor=101',
    f'/monitoring/windows/{ID}?cursor=-1', f'/monitoring/windows/{ID}?cursor='])
def test_e29_a_cursor_that_the_server_did_not_make_reaches_no_owner(path):
    assert get(path) == bad('invalid_monitoring_cursor')


@pytest.mark.parametrize('path', [
    '/monitoring/topics/cushion/windows?cursor=1761645600000000&limit=100', '/monitoring/topics/cushion/windows?cursor=-Infinity',
    f'/monitoring/assessments?method=controversy&cursor=-5.{ID}&limit=50&topic=cushion', '/monitoring/topics/cushion/captures?cursor=20000',
    f'/monitoring/windows/{ID}?cursor=100'])
def test_e29_controls_each_well_formed_page_request_reaches_the_owner(path):
    with pytest.raises(OwnerCalled):
        for route in router().routes[1:]:
            target, _, query = path.partition('?')
            match = re.fullmatch(route.pattern, target)
            if match and route.method == 'GET':
                from urllib.parse import parse_qs
                route.execute.execute(None, route.parse(parse_qs(query, keep_blank_values=True), match.groupdict()))


@pytest.mark.parametrize('path, reason', [
    *((f'/monitoring/topics/{key}{part}', 'monitoring_topic_not_found') for part in ('', '/windows', '/captures')
      for key in ('..', '%2e%2e', 'A', 'a' * 81, '%EC%BF%A0%EC%85%98')),
    ('/monitoring/windows/not-a-uuid', 'monitoring_window_not_found'), (f'/monitoring/windows/{ID.upper()}', 'monitoring_window_not_found'),
    ('/monitoring/captures/not-a-uuid', 'recent_x_observation_not_found'), (f'/monitoring/captures/{ID.upper()}', 'recent_x_observation_not_found'),
    ('/monitoring/assessments/volume/not-a-uuid', 'monitoring_assessment_not_found'), (f'/monitoring/assessments/volume/{ID.upper()}', 'monitoring_assessment_not_found'),
    ('/monitoring/assessments/controversy/not-a-uuid', 'monitoring_semantic_assessment_not_found'),
    (f'/monitoring/assessments/controversy/{ID.upper()}', 'monitoring_semantic_assessment_not_found'),
    (f'/monitoring/assessments/other/{ID}', 'monitoring_assessment_not_found'),
    ('/monitoring/assessments', 'monitoring_assessment_not_found'), ('/monitoring/assessments?method=semantic', 'monitoring_assessment_not_found'),
    ('/monitoring/assessments?method=volume&topic=Cushion', 'monitoring_topic_not_found')])
def test_e34_e140_a_bad_path_or_method_is_not_found_with_the_reason_of_the_read(path, reason):
    assert get(path) == (404, 'not_found', reason)


@pytest.mark.parametrize('path, expected', [
    ('/monitoring/topics/A/windows?limit=0&cursor=abc', (404, 'not_found', 'monitoring_topic_not_found')),
    ('/monitoring/topics/cushion/windows?limit=0&cursor=abc', bad(None)),
    ('/monitoring/assessments?method=x&limit=0', (404, 'not_found', 'monitoring_assessment_not_found')),
    ('/monitoring/assessments?method=volume&limit=0&cursor=abc&topic=A', bad(None)),
    ('/monitoring/assessments?method=volume&cursor=abc&topic=A', bad('invalid_monitoring_cursor'))])
def test_the_check_order_of_a_read(path, expected):
    assert get(path) == expected


# --- Commands --------------------------------------------------------------------------------

@pytest.mark.parametrize('path', [REVISIONS, ACTIVATION, COLLECT])
@pytest.mark.parametrize('head', [0, -1, 2_147_483_648, True, 1.0, '1', ABSENT, None])
def test_e33_a_head_outside_its_domain(path, head):
    payload = VALID[path][1]
    expected = (503, 'unavailable', None) if head is None and path == REVISIONS else bad('invalid_monitoring_head')
    assert post(path, head, payload) == expected


@pytest.mark.parametrize('path', [PAUSE, VOLUME, CONTROVERSY])
def test_a_head_in_a_command_without_one_is_refused(path):
    assert post(path, 1, VALID[path][1]) == post(path, None, VALID[path][1]) == bad('invalid_monitoring_request')


@pytest.mark.parametrize('path', list(VALID))
def test_e35_the_body_shape(path):
    head = VALID[path][0]
    known = {} if head is None else {'head': head}
    assert send('POST', path, b'') == (413, 'invalid_request', None)
    assert post(path, **known) == post(path, **known, payload=[]) == post(path, **known, payload=None) == bad('invalid_monitoring_request')
    assert post(path, **known, payload=VALID[path][1], target={}) == bad('invalid_monitoring_request')
    assert send('POST', path, b'{"request_id":"' + R.encode() + b'","payload":{},"payload":{}}') == bad(None)
    for name in VALID[path][1]:
        payload = {key: value for key, value in VALID[path][1].items() if key != name}
        assert post(path, **known, payload=payload) == bad('invalid_monitoring_topic' if path == REVISIONS else 'invalid_monitoring_request'), name


@pytest.mark.parametrize('path', list(VALID))
@pytest.mark.parametrize('key', ['workspace', 'threshold', 'campaign_id', 'route', 'clock', 'source_policy', 'search_query', 'method_version', 'actor_id'])
def test_e36_e106_a_payload_never_carries_authority_or_configuration(path, key):
    status, code, reason = valid(path, **{key: 'x'})
    generic = 'invalid_monitoring_topic' if path == REVISIONS else 'invalid_monitoring_request'
    assert (status, code, reason) == bad(None if key in ('workspace', 'actor_id') else generic)


@pytest.mark.parametrize('name, value', [('query', 1), ('query', None), ('cadence_minutes', '60'), ('cadence_minutes', 60.0), ('window_minutes', True),
                                         ('max_records', None), ('retention_hours', [24]), ('source_policy_id', {})])
def test_a_setting_of_another_json_type(name, value):
    assert valid(REVISIONS, **{name: value}) == bad('invalid_monitoring_topic')


@pytest.mark.parametrize('confirmed', ['true', 1, None, []])
def test_e147_a_confirmation_that_is_not_a_boolean(confirmed):
    assert valid(ACTIVATION, confirmed=confirmed) == bad('invalid_monitoring_request')


def test_e147_a_refused_confirmation():
    assert valid(ACTIVATION, confirmed=False) == bad('monitoring_activation_confirmation_required')
    assert valid(ACTIVATION, confirmed=False, first_window_end=1) == bad('invalid_monitoring_request')


@pytest.mark.parametrize('path, name', [(VOLUME, 'detection_window_id'), (VOLUME, 'baseline_window_id'), (CONTROVERSY, 'window_id')])
def test_a_window_id_that_is_not_canonical(path, name):
    for value in ('x', ID.upper(), ID.replace('-', ''), '', '{' + ID + '}'):
        assert valid(path, **{name: value}) == bad('invalid_monitoring_window_id')
    assert valid(path, **{name: 5}) == bad('invalid_monitoring_request')
    assert valid(PAUSE, activation_id=ID.upper()) == bad('invalid_monitoring_request')


@pytest.mark.parametrize('path', [REVISIONS, ACTIVATION, PAUSE, COLLECT])
@pytest.mark.parametrize('key', ['..', '%2e%2e', 'A', 'a' * 81, '%EC%BF%A0%EC%85%98'])
def test_e34_a_bad_topic_key_in_a_command_is_the_first_route_error(path, key):
    assert post(path.replace('cushion', key), 0, []) == bad('invalid_monitoring_topic_key')


def test_e31_e33_e37_e45_the_shared_parser_refuses_first():
    deep = b'{"request_id":"' + R.encode() + b'","expected_head":1,"payload":' + b'[' * 33 + b']' * 33 + b'}'
    assert send('POST', REVISIONS, deep) == bad(None)
    digits = json.dumps({'request_id': R, 'expected_head': 1, 'payload': SETTINGS}).replace(' 60', ' 1' + '0' * 4999).encode()
    assert send('POST', REVISIONS, digits) == bad(None)
    assert send('POST', REVISIONS, b' ' * 1_048_577)[0] == 413
    for name in ('query', 'source_policy_id'):
        assert valid(REVISIONS, **{name: 'a\x00b'}) == valid(REVISIONS, **{name: '\ud800'}) == bad(None)
    assert post(REVISIONS.replace('cushion', 'A'), 1, {**SETTINGS, 'query': '\x00'}) == bad(None)
    for request_id in ('x', ID.upper(), 1, str(uuid.UUID(R)).replace('-', '')):
        assert send('POST', PAUSE, json.dumps({'request_id': request_id, 'payload': {'activation_id': ID}}).encode()) == bad(None)

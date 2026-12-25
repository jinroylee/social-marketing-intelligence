"""S22 M2 commands IC1 and IC2 over real owners: check order, receipts, refusals, damage and retries (AC2, AC6, AC8)."""

import json
import uuid

import pytest
from psycopg import sql

from s20_support import copy_rows
from s22_support import (KB_TIMES, UNREADABLE, UNREADABLE_TIMES, OPERATOR, READER, M2, case, damage_time, execute, forbidden_ports, kb_account,
                         promotion_case, rows, tables, volume_case)
from smi_ingestion.evidence_sets import ActorContext
from test_recent_monitoring import POLICY, no_external_io as recent_no_external_io

pytestmark = pytest.mark.clock_sensitive
no_external_io = recent_no_external_io
AUTOMATION = ActorContext('local', 'monitoring-operator', 'automation')
DIGITS = '1' + '0' * 4999
DEPTH = '[' * 10000 + ']' * 10000


def ic1(method, alert_id):
    return f'/alerts/{method}/{alert_id}/investigations'


def ic2(window_id):
    return f'/windows/{window_id}/promotions'


def count(db, table):
    return rows(db, sql.SQL('SELECT count(*) AS n FROM {}').format(sql.Identifier(table)))[0]['n']


# --- IC1 -------------------------------------------------------------------------------------

@pytest.mark.parametrize('method', ['volume', 'controversy'])
def test_ac2_e98_a_new_investigation_and_its_replay(stack, tmp_path, monkeypatch, method):
    m2, alert, windows = case(method, stack, tmp_path)
    kb_account(stack, 'ac2')
    request = str(uuid.uuid4())
    before = {table: count(m2.db, table) for table in ('monitoring_windows', 'monitoring_topics', 'monitoring_topic_revisions', 'recent_x_observations')}
    with forbidden_ports(monkeypatch):
        first = m2.investigate(method, alert['alert_id'], request_id=request)
        assert tuple(first) == ('status', 'method', 'alert_id', 'investigation_id', 'include_synthetic')
        assert (first['status'], first['method'], first['alert_id'], first['include_synthetic']) == ('recorded', method, alert['alert_id'], False)
        results = count(m2.db, 'knowledge_query_results')
        again = m2.investigate(method, alert['alert_id'], request_id=request)
    assert again == {**first, 'status': 'duplicate'} and count(m2.db, 'knowledge_query_results') == results
    [row] = rows(m2.db, 'SELECT request_id,recent_dependencies FROM monitoring_alert_investigations')
    assert row['request_id'] == 'm2:investigation:' + request
    assert [entry['window_id'] for entry in row['recent_dependencies']] == windows
    assert before == {table: count(m2.db, table) for table in before}


def test_e09_the_investigation_limit_and_a_replay(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    request = str(uuid.uuid4())
    first = m2.investigate('volume', alert['alert_id'], request_id=request)
    copy_rows(m2.db, 'monitoring_alert_investigations', 4999, "jsonb_build_object('id',gen_random_uuid(),'request_id','bulk-'||n)")
    assert m2.refusal(ic1('volume', alert['alert_id']), {'include_synthetic': False}) == (409, 'alert_investigation_limit', 'new-human-request')
    assert m2.investigate('volume', alert['alert_id'], request_id=request) == {**first, 'status': 'duplicate'}


@pytest.mark.parametrize('payload', [{}, {'include_synthetic': 1}, {'include_synthetic': False, 'query': 'x'}, [], None])
def test_e20_wrong_ic1_payloads(stack, tmp_path, payload):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    assert m2.refusal(ic1('volume', alert['alert_id']), payload)[:2] == (400, 'invalid_monitoring_request')


@pytest.mark.parametrize('envelope', [{'expected_head': 1}, {'target': 'x'}])
def test_e20_envelope_keys_of_ic1_and_ic2(stack, tmp_path, envelope):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    assert m2.refusal(ic1('volume', alert['alert_id']), {'include_synthetic': False}, envelope=envelope)[:2] == (400, 'invalid_monitoring_request')
    assert m2.refusal(ic2(detection), {'observation_ids': [str(uuid.uuid4())]}, envelope=envelope)[:2] == (400, 'invalid_monitoring_request')


@pytest.mark.parametrize('request_id', ['a\x00b', '\ud800', str(uuid.UUID(int=0xabc)).upper()])
def test_e34_e127c_request_ids_that_the_router_refuses(stack, tmp_path, request_id):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    before = tables(m2.db)
    for path, payload in ((ic1('volume', alert['alert_id']), {'include_synthetic': False}), (ic2(detection), {'observation_ids': [str(uuid.uuid4())]})):
        raw = json.dumps({'request_id': request_id, 'payload': payload}).encode()
        status, body = m2.send('POST', path, raw)
        assert (status, body['error']['code'], body['error']['reason']) == (400, 'invalid_request', None)
    assert tables(m2.db) == before


def test_e29_a_damaged_configuration(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    results = count(m2.db, 'knowledge_query_results')
    # The topic owner wrote the revision; the test writes a configuration that cannot be read.
    execute(m2.db, 'UPDATE monitoring_topic_revisions SET document=%s::jsonb', (DIGITS,))
    assert m2.data(ic1('volume', alert['alert_id']))['alert']['query'] == UNREADABLE
    assert m2.refusal(ic1('volume', alert['alert_id']), {'include_synthetic': False}) == (409, 'monitoring_state_unreadable', 'operator-reconciliation')
    assert count(m2.db, 'knowledge_query_results') == results


@pytest.mark.parametrize('method', ['volume', 'controversy'])
@pytest.mark.parametrize('damage', ['body', 'captured_at', 'configuration', 'policy'])
def test_e135_e136_damaged_alert_windows(stack, tmp_path, method, damage):
    m2, alert, windows = case(method, stack, tmp_path)
    request = str(uuid.uuid4())
    saved = m2.investigate(method, alert['alert_id'], request_id=request)
    member = m2.recent.read_window(windows[-1], OPERATOR)['observations'][-1]['observation_id']
    # The owners wrote the rows; the test writes one damaged value of an alert window.
    statement = {'body': ("UPDATE recent_x_observations SET body='5'::jsonb WHERE id=%s", (member,)),
                 'captured_at': ("UPDATE recent_x_observations SET captured_at='9999-12-31T23:59:59-05:00' WHERE id=%s", (member,)),
                 'configuration': ("UPDATE monitoring_topic_revisions SET document='[]'::jsonb", ()),
                 'policy': ("UPDATE monitoring_source_policies SET document=jsonb_set(document,'{expires_at}',repeat('9',5000)::jsonb)", ())}[damage]
    execute(m2.db, *statement)
    # E136: the exact replay does not read the window.
    assert m2.investigate(method, alert['alert_id'], request_id=request) == {**saved, 'status': 'duplicate'}
    # E135: a new request is refused and writes no row; IR1 and IR2 stay readable.
    assert m2.refusal(ic1(method, alert['alert_id']), {'include_synthetic': False}) == (409, 'monitoring_state_unreadable', 'operator-reconciliation')
    assert len(m2.data(ic1(method, alert['alert_id']))['investigations']) == 1
    assert m2.investigation(saved['investigation_id'])['explanation_state'] == 'unreadable'
    assert rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld'] is False


def test_e125_a_source_withdrawn_during_the_search(stack, tmp_path, monkeypatch):
    from smi_knowledge import KnowledgePublications
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e125')
    original = KnowledgePublications.read_members

    def withdrawn(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        return {**result, 'members': [{**member, 'availability': 'unavailable'} for member in result['members']]}
    monkeypatch.setattr(KnowledgePublications, 'read_members', withdrawn)
    request = str(uuid.uuid4())
    assert m2.refusal(ic1('volume', alert['alert_id']), {'include_synthetic': False}, request_id=request) == (409, 'retrieval_support_changed', 'new-human-request')
    monkeypatch.setattr(KnowledgePublications, 'read_members', original)
    assert m2.investigate('volume', alert['alert_id'], request_id=request)['status'] == 'recorded'


def test_e58_e59_changed_requests_and_exact_replays(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e59')
    request = str(uuid.uuid4())
    saved = m2.investigate('volume', alert['alert_id'], request_id=request)
    pinned = m2.investigation(saved['investigation_id'])['knowledge']['members']
    assert m2.refusal(ic1('volume', alert['alert_id']), {'include_synthetic': True}, request_id=request)[:2] == (409, 'alert_investigation_request_conflict')
    m2.recent.withdraw(m2.recent.read_window(detection, OPERATOR)['observations'][0]['native_id'], OPERATOR)
    assert m2.refusal(ic1('volume', alert['alert_id']), {'include_synthetic': True}, request_id=request)[:2] == (409, 'alert_investigation_request_conflict')
    kb_account(stack, 'e59-newer', native_id='cushion-newer')
    assert m2.investigate('volume', alert['alert_id'], request_id=request) == {**saved, 'status': 'duplicate'}
    assert m2.investigation(saved['investigation_id'])['knowledge']['members'][0]['observation_id'] == pinned[0]['observation_id']
    assert m2.refusal(ic1('volume', alert['alert_id']), {'include_synthetic': False})[:2] == (409, 'alert_context_support_unavailable')


def test_e126_e127_request_identity(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    request = str(uuid.uuid4())
    m2.investigate('volume', alert['alert_id'], request_id=request)
    other = M2(m2.recent, actor=READER)
    assert other.refusal(ic1('volume', alert['alert_id']), {'include_synthetic': False}, request_id=request)[:2] == (409, 'alert_investigation_request_conflict')
    from smi_ingestion.evidence import EvidenceError
    with pytest.raises(EvidenceError, match='alert_investigation_request_conflict'):
        m2.investigations.save('quantitative', alert['alert_id'], AUTOMATION, request_id='m2:investigation:' + request)
    # E127 (a): one UUID names one command of each kind.
    assert m2.promote(detection, [str(uuid.uuid4())], request_id=request)['status'] == 'recorded'
    automation = M2(m2.recent, actor=AUTOMATION)
    assert automation.refusal(ic2(detection), {'observation_ids': [str(uuid.uuid4())]})[:2] == (503, 'monitoring_operator_required')


def test_e63_the_payload_check_comes_first(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    reader = M2(m2.recent, actor=READER, operator=False)
    assert reader.refusal(ic2(detection), {'observation_ids': 'x'})[:2] == (400, 'invalid_monitoring_request')
    assert m2.refusal(ic1('volume', str(uuid.uuid4())), {'include_synthetic': 'no'})[:2] == (400, 'invalid_monitoring_request')
    assert m2.refusal(ic1('volume', str(uuid.uuid4())), {'include_synthetic': False})[:2] == (404, 'monitoring_alert_not_found')


# --- IC2 -------------------------------------------------------------------------------------

def test_ac6_e44_e45_promotion_states(stack, tmp_path):
    m2, window = promotion_case(stack, tmp_path)
    first, second = [row['observation_id'] for row in window['observations']]
    m2.recent.set_policy({**POLICY, 'context_id': 'denied-x', 'can_process': False, 'can_display': False}, OPERATOR, expected_version=0)
    # The recent owner wrote the capture; the test points it to a readable policy that denies process and display.
    execute(m2.db, "UPDATE recent_x_observations SET policy_context_id='denied-x' WHERE id=%s", (second,))
    members = m2.data('/windows/' + window['window_id'])['members']
    assert [member['state'] for member in members] == ['available', 'permission_denied']
    missing = str(uuid.uuid4())
    saved = m2.promote(window['window_id'], [first, second, missing])
    assert (saved['status'], saved['outcome']) == ('recorded', 'partial')
    items = m2.data('/promotions/' + saved['promotion_id'])['items']
    assert [item['state'] for item in items] == ['published', 'source_unavailable', 'not_in_window']
    reused = m2.promote(window['window_id'], [first])
    assert [item['state'] for item in m2.data('/promotions/' + reused['promotion_id'])['items']] == ['publication_reused']
    m2.recent.withdraw('11', OPERATOR)
    again = m2.promote(window['window_id'], [first])
    assert [item['state'] for item in m2.data('/promotions/' + again['promotion_id'])['items']] == ['publication_unavailable']
    assert again['outcome'] == 'unavailable'


def test_e07_twenty_and_twenty_one_ids(stack, tmp_path):
    m2, window = promotion_case(stack, tmp_path)
    ids = [str(uuid.uuid4()) for _ in range(21)]
    saved = m2.promote(window['window_id'], ids[:20])
    assert m2.data('/promotions/' + saved['promotion_id'])['item_count'] == 20
    assert m2.refusal(ic2(window['window_id']), {'observation_ids': ids})[:2] == (400, 'invalid_promotion_selection')


def test_e128_selections_that_all_fail_are_saved_and_counted(stack, tmp_path):
    from datetime import timedelta
    m2, window = promotion_case(stack, tmp_path)
    ids, request = [str(uuid.uuid4()) for _ in range(3)], str(uuid.uuid4())
    first = m2.promote(window['window_id'], ids, request_id=request)
    assert (first['status'], first['outcome']) == ('recorded', 'unavailable')
    assert [item['state'] for item in m2.data('/promotions/' + first['promotion_id'])['items']] == ['not_in_window'] * 3
    assert m2.promote(window['window_id'], ids, request_id=request) == {**first, 'status': 'duplicate'}
    ended = (m2.recent.clock() - timedelta(minutes=1)).isoformat()
    m2.recent.set_policy({**POLICY, 'expires_at': ended}, OPERATOR, expected_version=1)
    capture, other = window['observations'][0]['observation_id'], str(uuid.uuid4())
    expired = m2.promote(window['window_id'], [capture], request_id=other)
    assert expired['outcome'] == 'unavailable' and [item['state'] for item in m2.data('/promotions/' + expired['promotion_id'])['items']] == ['source_unavailable']
    assert m2.promote(window['window_id'], [capture], request_id=other) == {**expired, 'status': 'duplicate'}
    copy_rows(m2.db, 'monitoring_promotions', 4997, "jsonb_build_object('id',gen_random_uuid(),'request_id','bulk-'||n)")
    assert m2.promote(window['window_id'], [str(uuid.uuid4())])['status'] == 'recorded'
    assert count(m2.db, 'monitoring_promotions') == 5000
    assert m2.refusal(ic2(window['window_id']), {'observation_ids': [str(uuid.uuid4())]})[:2] == (409, 'monitoring_promotion_limit')


def test_e10_an_exact_replay_at_the_limit(stack, tmp_path):
    m2, window = promotion_case(stack, tmp_path)
    request, ids = str(uuid.uuid4()), [str(uuid.uuid4())]
    first = m2.promote(window['window_id'], ids, request_id=request)
    copy_rows(m2.db, 'monitoring_promotions', 4999, "jsonb_build_object('id',gen_random_uuid(),'request_id','bulk-'||n)")
    assert m2.refusal(ic2(window['window_id']), {'observation_ids': [str(uuid.uuid4())]})[:2] == (409, 'monitoring_promotion_limit')
    assert m2.promote(window['window_id'], ids, request_id=request) == {**first, 'status': 'duplicate'}


@pytest.mark.parametrize('raw', [b'{"request_id":"%s","payload":' + b'[' * 10000 + b']' * 10000 + b'}',
                                 b'{"request_id":"%s","payload":{"observation_ids":[' + b'1' * 5000 + b']}}'])
def test_e19_bodies_that_the_router_refuses(stack, tmp_path, raw):
    m2, window = promotion_case(stack, tmp_path)
    before = tables(m2.db)
    status, body = m2.send('POST', ic2(window['window_id']), raw.replace(b'%s', str(uuid.uuid4()).encode()))
    assert (status, body['error']['code']) == (400, 'invalid_request') and tables(m2.db) == before


@pytest.mark.parametrize('key', ['actor_id', 'source_policy', 'route', 'clock', 'campaign_id'])
def test_e21_added_payload_keys(stack, tmp_path, key):
    m2, window = promotion_case(stack, tmp_path)
    ids = [window['observations'][0]['observation_id']]
    # The shared router refuses an actor key in any body before the parser, with reason null (as S20 MC1-MC6).
    assert m2.refusal(ic2(window['window_id']), {'observation_ids': ids, key: 'x'})[:2] == (400, None if key == 'actor_id' else 'invalid_monitoring_request')


@pytest.mark.parametrize('selection, reason', [([], 'invalid_promotion_selection'), ('x', 'invalid_monitoring_request'), ([1], 'invalid_promotion_selection'),
                                               (['R', 'R'], 'invalid_promotion_selection'), (['U'], 'invalid_promotion_selection')])
def test_e22_selections(stack, tmp_path, selection, reason):
    m2, window = promotion_case(stack, tmp_path)
    one = window['observations'][0]['observation_id']
    value = [one, one] if selection == ['R', 'R'] else [str(uuid.UUID(int=0xabc)).upper()] if selection == ['U'] else selection
    assert m2.refusal(ic2(window['window_id']), {'observation_ids': value})[:2] == (400, reason)


def _capture_damage(m2, capture, damage):
    """Write one damaged stored value of a capture that the recent owner wrote (E130-E132, E134)."""
    field, value = damage
    if field in ('captured_at', 'published_at', 'metric_measured_at', 'imported_at', 'retain_until'):
        execute(m2.db, sql.SQL('UPDATE recent_x_observations SET {}=%s::timestamptz WHERE id=%s').format(sql.Identifier(field)), (value, capture))
    elif field in ('native_id', 'source_reference'):
        execute(m2.db, sql.SQL('UPDATE recent_x_observations SET {}=%s WHERE id=%s').format(sql.Identifier(field)), (value, capture))
    elif field == 'policy':
        execute(m2.db, "UPDATE monitoring_source_policies SET document=jsonb_set(document,'{expires_at}',%s::jsonb)", (value,))
    elif field in ('body', 'missing_fields'):
        execute(m2.db, sql.SQL('UPDATE recent_x_observations SET {}=%s::jsonb WHERE id=%s').format(sql.Identifier(field)), (value, capture))
    else:
        column, path = field.split('.', 1)
        statement = sql.SQL('UPDATE recent_x_observations SET {0}=jsonb_set({0},%s,%s::jsonb) WHERE id=%s').format(sql.Identifier(column))
        execute(m2.db, statement, ('{' + path.replace('.', ',') + '}', value, capture))


DAMAGES = [(field, value) for field in ('body.text', 'body.metrics.like_count', 'body.metrics.repost_count', 'acquisition.route', 'acquisition.synthetic',
                                        'missing_fields', 'policy') for value in (DIGITS, '1e400', DEPTH, 'true' if field != 'acquisition.synthetic' else '5')]
DAMAGES += [('body.metrics.like_count', '"5"'), ('body.text', '5'), ('acquisition.route', '5')]
DAMAGES += [(field, '9999-12-31T23:59:59-05:00') for field in ('retain_until', 'captured_at', 'published_at', 'metric_measured_at', 'imported_at')]
DAMAGES += [('native_id', 'true'), ('source_reference', '5'), ('body', '5')]


@pytest.mark.parametrize('damage', DAMAGES, ids=[f'{field}-{value[:12]}' for field, value in DAMAGES])
def test_e130_e131_e132_e137_a_damaged_capture(stack, tmp_path, damage):
    m2, window = promotion_case(stack, tmp_path)
    first, second = [row['observation_id'] for row in window['observations']]
    request = str(uuid.uuid4())
    saved = m2.promote(window['window_id'], [str(uuid.uuid4())], request_id=request)
    _capture_damage(m2, second, damage)
    assert m2.refusal(ic2(window['window_id']), {'observation_ids': [second]}) == (409, 'monitoring_state_unreadable', 'operator-reconciliation')
    # E30, E134: the damaged capture need not be selected.
    assert m2.refusal(ic2(window['window_id']), {'observation_ids': [first]})[:2] == (409, 'monitoring_state_unreadable')
    # E137: the exact replay reads no capture.
    replay = [m2.data('/promotions/' + saved['promotion_id'])['items'][0]['monitoring_observation_id']]
    assert m2.promote(window['window_id'], replay, request_id=request) == {**saved, 'status': 'duplicate'}


def test_e133_a_damaged_earlier_publication(stack, tmp_path):
    m2, window = promotion_case(stack, tmp_path)
    first, second = [row['observation_id'] for row in window['observations']]
    m2.promote(window['window_id'], [first])
    # The publication owner wrote the row; the test writes an integer of 5,000 digits that its read decodes.
    execute(m2.db, "UPDATE knowledge_publications SET coverage=jsonb_set(coverage,'{x}',repeat('9',5000)::jsonb)")
    assert m2.refusal(ic2(window['window_id']), {'observation_ids': [second, first]})[:2] == (409, 'monitoring_state_unreadable')
    assert count(m2.db, 'monitoring_promoted_captures') == 1


def test_e138_a_damaged_saved_row_still_replays(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    request_1, request_2, ids = str(uuid.uuid4()), str(uuid.uuid4()), [str(uuid.uuid4())]
    investigation = m2.investigate('volume', alert['alert_id'], request_id=request_1)
    promotion = m2.promote(detection, ids, request_id=request_2)
    # The owners wrote the rows; the test writes an integer of 5,000 digits into each saved document.
    execute(m2.db, "UPDATE monitoring_alert_investigations SET recent_dependencies=repeat('9',5000)::jsonb")
    execute(m2.db, "UPDATE monitoring_promotions SET items=repeat('9',5000)::jsonb")
    assert m2.investigate('volume', alert['alert_id'], request_id=request_1) == {**investigation, 'status': 'duplicate'}
    assert m2.promote(detection, ids, request_id=request_2) == {**promotion, 'status': 'duplicate'}


def test_e60_e61_e62_promotion_identity(stack, tmp_path):
    m2, window = promotion_case(stack, tmp_path)
    first, second = [row['observation_id'] for row in window['observations']]
    request = str(uuid.uuid4())
    saved = m2.promote(window['window_id'], [first, second], request_id=request)
    items = m2.data('/promotions/' + saved['promotion_id'])['items']
    for payload in ([second, first], [first]):
        assert m2.refusal(ic2(window['window_id']), {'observation_ids': payload}, request_id=request)[:2] == (409, 'promotion_request_conflict')
    m2.recent.withdraw('11', OPERATOR)
    assert m2.promote(window['window_id'], [first, second], request_id=request) == {**saved, 'status': 'duplicate'}
    assert m2.data('/promotions/' + saved['promotion_id'])['items'] == items
    reader = M2(m2.recent, actor=READER, operator=False)
    for path, payload, rid in ((ic2(window['window_id']), [first], str(uuid.uuid4())), (ic2(window['window_id']), [first, second], request),
                               (ic2(str(uuid.uuid4())), [first], str(uuid.uuid4()))):
        assert reader.refusal(path, {'observation_ids': payload}, request_id=rid) == (503, 'monitoring_operator_required', 'configuration-required')


def test_e129_display_denied_still_publishes(stack, tmp_path):
    from smi_knowledge import KnowledgePublications
    m2, window = promotion_case(stack, tmp_path)
    m2.recent.set_policy({**POLICY, 'can_display': False}, OPERATOR, expected_version=1)
    assert m2.get(ic2(window['window_id']))['allowed_actions'] == []
    saved = m2.promote(window['window_id'], [window['observations'][0]['observation_id']])
    assert (saved['status'], saved['outcome']) == ('recorded', 'published')
    publication = m2.data('/promotions/' + saved['promotion_id'])['items'][0]['publication_id']
    read = KnowledgePublications(m2.db).read(publication, OPERATOR, purpose='display', include_synthetic=True)
    assert read['members'][0]['availability'] == 'unavailable'


# --- S22-R1 C2: a stored policy reference of a wrong type ----------------------------------------------------------

WRONG_REFERENCES = ['{}', '[]', '{"a":1}', '["x"]']


@pytest.mark.parametrize('reference', WRONG_REFERENCES)
@pytest.mark.parametrize('method', ['volume', 'controversy'])
def test_s22_r1_c2_a_policy_reference_of_a_wrong_type(stack, tmp_path, method, reference):
    m2, alert, windows = case(method, stack, tmp_path)
    saved = m2.investigate(method, alert['alert_id'])['investigation_id']
    capture = m2.recent.read_window(windows[-1], OPERATOR)['observations'][0]['observation_id']
    # The recent owner wrote the revision; the test writes a reference that its configuration writer refuses.
    execute(m2.db, "UPDATE monitoring_topic_revisions SET document=jsonb_set(document,'{source_policy_id}',%s::jsonb)", (reference,))
    assert len(m2.data(ic1(method, alert['alert_id']))['investigations']) == 1
    assert m2.investigation(saved)['explanation_state'] == 'unreadable'
    assert rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld'] is False
    assert m2.refusal(ic1(method, alert['alert_id']), {'include_synthetic': False}) == (409, 'monitoring_state_unreadable', 'operator-reconciliation')
    assert m2.refusal(ic2(windows[-1]), {'observation_ids': [capture]})[:2] == (409, 'monitoring_state_unreadable')


# --- S22-R1 C1: a stored time that the knowledge owner cannot decode ------------------------------------------------

IC2_TIMES = [name for name in KB_TIMES if name != 'knowledge_query_results.queried_at']


@pytest.mark.parametrize('value', UNREADABLE_TIMES, ids=['infinity', 'year-10000'])
@pytest.mark.parametrize('name', IC2_TIMES)
def test_s22_r1_c1_a_promoted_capture_with_an_unreadable_time(stack, tmp_path, name, value):
    m2, window = promotion_case(stack, tmp_path)
    first = window['observations'][0]['observation_id']
    saved = m2.promote(window['window_id'], [first])
    [item] = m2.data('/promotions/' + saved['promotion_id'])['items']
    repair = damage_time(m2.db, name, item['observation_id'], value)
    assert m2.refusal(ic2(window['window_id']), {'observation_ids': [first]}) == (409, 'monitoring_state_unreadable', 'operator-reconciliation')
    repair()
    assert m2.promote(window['window_id'], [first])['status'] == 'recorded'


# --- S22-R1 D2 (decision S22-R1D2): a new investigation whose KB search meets a damaged row -------------------------

@pytest.mark.parametrize('damage', ['time', 'policy-true', 'policy-long-number'])
def test_s22_r1_d2_a_new_investigation_over_a_damaged_kb_row(stack, tmp_path, damage):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    _, account = kb_account(stack, 'r1-d2')
    if damage == 'time':
        damage_time(m2.db, 'source_observations.captured_at', account.id, 'infinity')
    else:
        # The ingestion owner wrote the policy; the test writes a value that its decoder refuses.
        stored = 'true' if damage == 'policy-true' else '9' * 5000
        assert execute(m2.db, 'UPDATE source_observations SET policy=%s::jsonb WHERE id=%s', (stored, account.id)) == 1
    assert m2.refusal(ic1('volume', alert['alert_id']), {'include_synthetic': False}) == (409, 'monitoring_state_unreadable', 'operator-reconciliation')
    assert m2.data(ic1('volume', alert['alert_id']))['investigations'] == []

"""S22 owner interfaces: the readable-capture and damaged-window predicates, the alert existence reads, the context and
promotion owner operations, and the installed callers that keep their results (AC2, AC4, AC6, AC17, E48, E96)."""

import copy
import uuid

import pytest

from s22_support import OPERATOR, READER, execute, kb_account, promotion_case, rows, volume_case
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.stored_json import DAMAGED
from smi_monitoring.context.store import explanation_state
from smi_monitoring.recent.documents import capture_readable, window_damaged
from smi_monitoring.recent.rules import StateUnreadable
from test_recent_monitoring import POLICY, no_external_io as recent_no_external_io

pytestmark = pytest.mark.clock_sensitive
no_external_io = recent_no_external_io

CAPTURE: dict = {'observation_id': 'o1', 'capture_id': 'c1', 'native_id': '123', 'source_reference': 'https://x.com/i/status/123',
           'captured_at': '2026-10-28T10:00:00+00:00', 'published_at': None, 'metric_measured_at': None, 'imported_at': '2026-10-28T10:01:00+00:00',
           'retain_until': '2026-10-29T10:01:00+00:00', 'policy_context_id': 'offline-x', 'body': {'text': 'cushion', 'metrics': {'like_count': 1}},
           'state': 'available', 'missing_fields': [], 'metric_definitions': {}, 'acquisition': {'route': 'offline-file', 'synthetic': True}}
POLICY_ROW = {'context_id': 'offline-x', 'version': 1, 'document': {**POLICY}}
WINDOW = {'window_id': 'w1', 'configuration': {'query': 'cushion', 'cadence_minutes': 60, 'max_records': 50, 'source_policy_id': 'offline-x'},
          'coverage': {'collection_status': 'complete'}, 'acquisition': {'route': 'offline-file'}, 'window_start': '2026-10-28T08:00:00+00:00',
          'window_end': '2026-10-28T10:00:00+00:00', 'imported_at': '2026-10-28T10:01:00+00:00', 'observations': [CAPTURE]}


def changed(document, path, value):
    result = copy.deepcopy(document)
    holder = result
    for key in path[:-1]:
        holder = holder[key]
    holder[path[-1]] = value
    return result


# --- Recent owner predicates (S22-D2) -------------------------------------------------------

def test_a_capture_of_the_owner_form_is_readable():
    assert capture_readable(CAPTURE)
    assert capture_readable({**CAPTURE, 'body': None, 'captured_at': None})
    assert capture_readable(changed(CAPTURE, ('body', 'metrics'), {'like_count': 0, 'repost_count': 10**15, 'reply_count': 2, 'view_count': 3}))


@pytest.mark.parametrize('path, value', [
    (('native_id',), 'true'), (('native_id',), '1' * 25), (('native_id',), ''), (('source_reference',), '5'),
    (('source_reference',), 'https://x.com/i/status/124'), (('body',), 5), (('body',), {'text': 5, 'metrics': {}}),
    (('body', 'text'), DAMAGED), (('body', 'metrics'), None), (('body', 'metrics', 'like_count'), '5'), (('body', 'metrics', 'like_count'), True),
    (('body', 'metrics', 'like_count'), 10**15 + 1), (('body', 'metrics', 'like_count'), -1), (('body', 'metrics', 'like_count'), 1.5),
    (('body', 'metrics', 'other_count'), 1), (('acquisition',), DAMAGED), (('acquisition', 'route'), 5), (('acquisition', 'synthetic'), 5),
    (('acquisition', 'synthetic'), None), (('missing_fields',), DAMAGED), (('missing_fields',), [5]), (('retain_until',), DAMAGED),
    (('retain_until',), None), (('imported_at',), None), (('captured_at',), DAMAGED), (('metric_measured_at',), DAMAGED), (('published_at',), DAMAGED)])
def test_e130_e131_e132_each_field_of_a_readable_capture(path, value):
    assert not capture_readable(changed(CAPTURE, path, value))


def test_a_damaged_number_inside_capture_acquisition_does_not_count():
    assert capture_readable(changed(CAPTURE, ('acquisition', 'bytes_read'), DAMAGED))


@pytest.mark.parametrize('path, value', [
    (('configuration',), DAMAGED), (('configuration',), []), (('configuration', 'query'), None), (('coverage',), DAMAGED),
    (('coverage', 'collection_status'), DAMAGED), (('acquisition',), DAMAGED), (('window_start',), DAMAGED), (('window_end',), DAMAGED),
    (('imported_at',), DAMAGED), (('observations',), [changed(CAPTURE, ('body',), 5)])])
def test_s22_d2_each_case_of_a_damaged_window(path, value):
    def policy(context):
        return POLICY_ROW if context == 'offline-x' else None
    assert not window_damaged(WINDOW, policy)
    damaged = changed(WINDOW, path, value)
    if path == ('configuration', 'query'):
        del damaged['configuration']['query']
    assert window_damaged(damaged, policy)


def test_s22_d2_a_damaged_policy_and_a_damaged_number_of_the_window():
    assert window_damaged(WINDOW, lambda context: {**POLICY_ROW, 'document': {**POLICY, 'expires_at': DAMAGED}})
    assert window_damaged(WINDOW, lambda context: None)
    good = {'offline-x': POLICY_ROW}
    assert not window_damaged(changed(WINDOW, ('coverage', 'scanned_records'), DAMAGED), good.get)
    assert not window_damaged(changed(WINDOW, ('acquisition', 'bytes_read'), DAMAGED), good.get)


@pytest.mark.parametrize('reference', [{}, [], {'a': 1}, ['x']], ids=['object', 'list', 'object-a', 'list-x'])
def test_s22_r1_c2_a_policy_reference_of_a_wrong_type_makes_the_window_damaged(reference):
    def policy(context):
        return POLICY_ROW if context == 'offline-x' else None
    assert not window_damaged(WINDOW, policy)
    assert window_damaged(changed(WINDOW, ('configuration', 'source_policy_id'), reference), policy)


def test_ac4_the_one_order_of_the_explanation_state():
    assert [explanation_state(*case) for case in [(False, False, False), (True, False, False), (False, True, False), (False, False, True),
                                                  (True, False, True), (False, True, True)]] == ['shown', 'withheld', 'withheld', 'unreadable', 'withheld', 'withheld']


# --- Alert owners ---------------------------------------------------------------------------

def test_the_alert_existence_reads_need_no_window(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    with m2.db.connect() as connection:
        assert m2.volume.alert_assessment(connection, alert['alert_id']) == alert['assessment_id']
        assert m2.volume.alert_assessment(connection, str(uuid.uuid4())) is None
        assert m2.investigations.semantic.alert_assessment(connection, alert['alert_id']) is None
    # The topic owner wrote the revision; the test makes it unreadable. The existence read does not read it.
    execute(m2.db, "UPDATE monitoring_topic_revisions SET document='[]'::jsonb")
    execute(m2.db, 'UPDATE recent_x_observations SET body=%s::jsonb', ('5',))
    with m2.db.connect() as connection:
        assert m2.volume.alert_assessment(connection, alert['alert_id']) == alert['assessment_id']


# --- Context owner --------------------------------------------------------------------------

def test_save_page_and_record(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'owner')
    owner = m2.investigations
    identity, new = owner.save('quantitative', alert['alert_id'], READER, request_id='owner-save')
    assert new is True and owner.save('quantitative', alert['alert_id'], READER, request_id='owner-save') == (identity, False)
    with m2.recent.moment(READER) as moment:
        page, total = owner.page(moment, 'quantitative', alert['alert_id'], None, 5)
        record = owner.record(moment, identity, READER, False)
    assert total == 1 and [row['investigation_id'] for row in page] == [identity] and page[0]['explanation_withheld'] is False
    assert record['explanation_state'] == 'shown' and record['alert']['damaged'] is False and record['knowledge']['result_id']
    assert record['permitted'] == {record['knowledge']['members'][0]['observation_id']: True}
    with pytest.raises(EvidenceError, match='alert_investigation_not_found'), m2.recent.moment(READER) as moment:
        owner.record(moment, str(uuid.uuid4()), READER, False)


def test_e48_investigate_and_read_keep_their_results_codes_and_order(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    publication, account = kb_account(stack, 'e48')
    owner = m2.investigations
    saved = owner.investigate('quantitative', alert['alert_id'], READER, request_id='e48')
    assert tuple(saved) == ('investigation_id', 'alert_kind', 'alert_id', 'recent_evidence', 'recent_dependencies', 'knowledge_context', 'explanation',
                            'explanation_withheld', 'gaps', 'uncertainty', 'method_version', 'recorded_by', 'actor_kind', 'recorded_at')
    assert saved['recent_evidence'] == m2.volume.read_alert(alert['alert_id'], READER)
    assert saved['explanation']['finding'] == ('Existing permitted KB support matches the frozen topic wording; inspect its independent source dates '
                                               'and claims below.')
    assert owner.investigate('quantitative', alert['alert_id'], READER, request_id='e48') == saved == owner.read(saved['investigation_id'], READER)
    for call, code in ((lambda: owner.investigate('other', alert['alert_id'], READER, request_id='x'), 'invalid_alert_kind'),
                       (lambda: owner.investigate('quantitative', 'x', READER, request_id='x'), 'invalid_monitoring_alert_id'),
                       (lambda: owner.investigate('quantitative', alert['alert_id'], READER, request_id=''), 'invalid_alert_investigation_request'),
                       (lambda: owner.investigate('quantitative', alert['alert_id'], READER, request_id='x', include_synthetic=1), 'invalid_synthetic_selection'),
                       (lambda: owner.investigate('semantic', alert['alert_id'], READER, request_id='x'), 'monitoring_semantic_alert_not_found'),
                       (lambda: owner.investigate('quantitative', alert['alert_id'], READER, request_id='e48', include_synthetic=True),
                        'alert_investigation_request_conflict'),
                       (lambda: owner.read(str(uuid.uuid4()), READER), 'alert_investigation_not_found')):
        with pytest.raises(EvidenceError) as refused:
            call()
        assert str(refused.value) == code
    m2.recent.withdraw(m2.recent.read_window(detection, OPERATOR)['observations'][0]['native_id'], OPERATOR)
    with pytest.raises(EvidenceError, match='alert_context_support_unavailable'):
        owner.investigate('quantitative', alert['alert_id'], READER, request_id='after-loss')
    withheld = owner.read(saved['investigation_id'], READER)
    assert withheld['explanation'] is None and withheld['explanation_withheld'] is True
    assert withheld['knowledge_context']['members'] == saved['knowledge_context']['members']


def test_risk_flags_damage_refuses_new_work_keeps_replays_and_stores_no_flag(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    owner = m2.investigations
    saved = owner.investigate('quantitative', alert['alert_id'], READER, request_id='risk')
    capture = m2.recent.read_window(detection, OPERATOR)['observations'][0]['observation_id']
    execute(m2.db, "UPDATE recent_x_observations SET captured_at='infinity' WHERE id=%s", (capture,))
    with pytest.raises(StateUnreadable):
        owner.investigate('quantitative', alert['alert_id'], READER, request_id='risk-new')
    replay = owner.investigate('quantitative', alert['alert_id'], READER, request_id='risk')
    assert replay['investigation_id'] == saved['investigation_id'] and replay['explanation'] is None and replay['explanation_withheld'] is False
    assert owner.read(saved['investigation_id'], READER)['explanation_withheld'] is False
    assert rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld'] is False


# --- Promotion owner ------------------------------------------------------------------------

def test_promote_with_disposition_page_and_record(stack, tmp_path):
    m2, window = promotion_case(stack, tmp_path)
    owner, first = m2.promotions, window['observations'][0]['observation_id']
    receipt = owner.promote_with_disposition(window['window_id'], (first,), OPERATOR, request_id='owner')
    assert receipt == {'status': 'recorded', 'promotion_id': receipt['promotion_id'], 'window_id': window['window_id'], 'outcome': 'published'}
    assert owner.promote_with_disposition(window['window_id'], (first,), OPERATOR, request_id='owner') == {**receipt, 'status': 'duplicate'}
    with m2.recent.moment(READER) as moment:
        page, total = owner.page(moment, window['window_id'], None, 5)
        record = owner.record(moment.connection, receipt['promotion_id'])
    assert total == 1 and page[0]['promotion_id'] == receipt['promotion_id'] and page[0]['item_count'] == 1
    assert record['items'] == owner.read(receipt['promotion_id'], READER)['items'] and record['status'] == 'published'


def test_e48_promote_and_read_keep_their_results_codes_and_order(stack, tmp_path):
    m2, window = promotion_case(stack, tmp_path)
    owner, first = m2.promotions, window['observations'][0]['observation_id']
    result = owner.promote(window['window_id'], (first,), OPERATOR, request_id='e48')
    assert tuple(result) == ('promotion_id', 'window_id', 'status', 'items', 'recorded_by', 'recorded_at')
    assert set(result['items'][0]) == {'monitoring_observation_id', 'state', 'run_id', 'observation_id', 'publication_id'}
    assert owner.promote(window['window_id'], (first,), OPERATOR, request_id='e48') == result == owner.read(result['promotion_id'], READER)
    for call, code in ((lambda: owner.promote(window['window_id'], (first,), READER, request_id='x'), 'monitoring_operator_required'),
                       (lambda: owner.promote(window['window_id'], (first,), OPERATOR, request_id=' '), 'invalid_promotion_request'),
                       (lambda: owner.promote(window['window_id'], (), OPERATOR, request_id='x'), 'invalid_promotion_selection'),
                       (lambda: owner.promote(window['window_id'], (first.upper(),), OPERATOR, request_id='x'), 'invalid_promotion_selection'),
                       (lambda: owner.promote(str(uuid.uuid4()), (first,), OPERATOR, request_id='x'), 'monitoring_window_not_found'),
                       (lambda: owner.promote(window['window_id'], (str(uuid.uuid4()),), OPERATOR, request_id='e48'), 'promotion_request_conflict'),
                       (lambda: owner.read(str(uuid.uuid4()), READER), 'monitoring_promotion_not_found')):
        with pytest.raises(EvidenceError) as refused:
            call()
        assert str(refused.value) == code


def test_e96_each_read_key_has_a_value_for_one_state(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e96')
    saved = m2.investigate('volume', alert['alert_id'])
    data = m2.investigation(saved['investigation_id'])
    nulls = [key for key, value in data['alert'].items() if value is None]
    assert nulls == [] and all(value is not None for key, value in data['knowledge']['members'][0].items() if key not in ('source_as_of',))
    assert data['knowledge']['members'][0]['freshness']['state'] == 'not_assessed'

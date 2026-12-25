"""S19 live-page controversy method, version pinning and v1 preservation (real PostgreSQL).

Model I/O is the counted local simulation from the semantic suite; source I/O is
simulated HTTPS. W02 is accepted (S20): `ReviewApp` selects the live-page version.
The owners in this file are trusted test construction.
"""

import json

import pytest
from psycopg.types.json import Jsonb

from smi_campaigns.responses import ResponsesRoute
from smi_costs import CostScope, UsageAccounting
from smi_ingestion.evidence import EvidenceError
from smi_monitoring.recent import live_page_sample
from smi_monitoring.semantic import ControversyThreshold, SemanticAlerts
from live_x_support import BASELINE_END, DETECTION_END, live_reply, posts_in, save_live_window, x_post
from test_recent_monitoring import OPERATOR, READER, no_external_io as recent_no_external_io
from test_s19_live_windows import cost_period, live_store, poll_live, polling, table_text
from test_s19_live_volume import NoDatabase, Unconnected, offline_window, review_app
from test_semantic_alerts import Model

no_external_io = recent_no_external_io
V1 = 'bounded-quality-controversy-v1'
LIVE = 'bounded-quality-controversy-live-page-v1'
THRESHOLD = ControversyThreshold(minimum_concern_posts=2, minimum_counterposition_posts=2)
V1_METHOD = {'name': 'possible_quality_controversy', 'version': V1, 'schema_version': 'exact-post-quality-position-v1',
             'configuration': {'minimum_concern_posts': 2, 'minimum_counterposition_posts': 2},
             'significance': 'configured_mixed_position_sample_signal', 'input_limit': 20, 'context_byte_limit': 131072,
             'uncertainty': 'Provisional model positions, not verified sentiment, controversy, statistical significance or market change.'}
MESSAGE = 'Provisional automated possible quality-controversy signal in the supplied X sample. No verified controversy or change-over-time claim.'
LOWER = MESSAGE + ' Counts are lower bounds; more provider results were not collected.'
FALLBACK = 'Retained semantic X alert. Current derived finding unavailable; original input support was lost.'
INPUT_KEYS = {'window_id', 'topic_key', 'topic_revision_id', 'configuration', 'window_start', 'window_end', 'coverage',
              'acquisition', 'imported_at', 'comparison', 'observations'}


def semantic(recent, version=None, *, threshold=THRESHOLD, routed=True):
    costs = UsageAccounting(recent.db)
    costs.migrate()
    start, end = cost_period()
    if not costs_configured(recent):
        costs.configure_scope(CostScope('semantic-model', 'synthetic-openai', 'responses-simulation', 'metered', 'USD',
            start, end, unit='weighted_token', rate_version='synthetic-rates-v1', unit_rate='0.001'), OPERATOR)
        costs.configure_ceiling('semantic-model', OPERATOR, amount='10000', currency='USD', period_start=start, period_end=end)
    route = ResponsesRoute('synthetic-responses-model-v1', 'synthetic-model-revision-v1', 'semantic-model',
        'synthetic-rates-v1', '1', '0.5', '1.5', '2', 4000, 500, 100000, 20000, 2, 'synthetic-transport-input-bound-v1')
    model = Model()
    kwargs = {} if version is None else {'method_version': version}
    owner = SemanticAlerts(recent, threshold=threshold, model_route=route if routed else None, model_transport=model,
                           model_credential='synthetic-test-key', clock=recent.clock, **kwargs)
    owner.migrate()
    return owner, costs, model


def costs_configured(recent):
    with recent.db.connect() as connection:
        if connection.execute("SELECT to_regclass('cost_scopes') AS r").fetchone()['r'] is None:
            return False
        return connection.execute("SELECT 1 FROM cost_scopes WHERE scope_id='semantic-model'").fetchone() is not None


def positions(concern, counter):
    """Model output: the first `concern` posts concern, the next `counter` counter, others unresolved."""
    def output(posts):
        judgments = []
        for index, post in enumerate(posts):
            position = 'quality_concern' if index < concern else 'quality_counterposition' if index < concern + counter else 'unresolved'
            span = position != 'unresolved'
            judgments.append({'observation_id': post['observation_id'], 'position': position,
                              'start': 0 if span else None, 'end': len(post['text']) if span else None})
        return {'judgments': judgments}
    return output


def window(recent, count=4, *, saturated=False, end=DETECTION_END, first=1, records=None):
    return save_live_window(recent, OPERATOR, end, posts_in(end, count, first=first) if records is None else records,
                            pagination_remaining=saturated)


def detect(owner, window_id, request_id):
    return owner.detect(window_id, OPERATOR, request_id=request_id)


# --- AC8 ---------------------------------------------------------------------------------------

@pytest.mark.parametrize('concern, counter, outcome', [(2, 2, 'possible_controversy'), (1, 2, 'no_signal'),
                                                       (2, 1, 'no_signal'), (3, 3, 'possible_controversy'), (0, 0, 'no_signal')])
def test_r55_r56_complete_live_window_is_assessed(stack, tmp_path, concern, counter, outcome):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    model.output = positions(concern, counter)
    result = detect(owner, window(recent, 6), 'complete')
    assert (result['status'], result['outcome'], result['reason']) == ('succeeded', outcome, None)
    assert 'collection_saturated' not in result['limitations'] and 'collection_incomplete' not in result['limitations']
    assert bool(result['alert_id']) is (outcome == 'possible_controversy')
    assert result['method']['version'] == LIVE and len(model.calls) == 1


@pytest.mark.parametrize('concern, counter', [(2, 2), (3, 2), (2, 4)])
def test_r57_r66_saturated_crossing_is_a_lower_bound_signal(stack, tmp_path, concern, counter):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    model.output = positions(concern, counter)
    result = detect(owner, window(recent, 6, saturated=True), 'saturated-crossing')
    assert (result['status'], result['outcome'], result['reason']) == ('succeeded', 'possible_controversy', None)
    assert 'collection_saturated' in result['limitations'] and result['alert_id']
    assert len(model.calls) == 1
    assert [n['message'] for n in owner.notifications(READER)] == [LOWER]


@pytest.mark.parametrize('concern, counter', [(1, 2), (2, 1), (0, 0), (1, 1)])
def test_r58_r71_saturated_non_crossing_is_not_assessable_and_retains_judgments(stack, tmp_path, concern, counter):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    model.output = positions(concern, counter)
    window_id = window(recent, 4, saturated=True)
    result = detect(owner, window_id, 'saturated-quiet')
    assert (result['status'], result['outcome'], result['reason']) == ('succeeded', 'not_assessable', 'collection_saturated')
    assert result['alert_id'] is None and result['usable'] is True and 'collection_saturated' in result['limitations']
    reread = owner.read_assessment(result['assessment_id'], READER)
    assert reread['outcome'] == 'not_assessable' and reread['outcome'] != 'no_signal'
    assert len(reread['judgments']) == 4 and all(j['excerpt'] for j in reread['judgments'] if j['position'] != 'unresolved')
    assert detect(owner, window_id, 'saturated-quiet')['assessment_id'] == result['assessment_id']
    assert detect(owner, window_id, 'saturated-quiet-again')['assessment_id'] == result['assessment_id']
    assert len(model.calls) == 1 and owner.notifications(READER) == []


def test_r55_r66_unsaturated_live_and_v1_messages_are_unchanged(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    model.output = positions(2, 2)
    detect(owner, window(recent, 4), 'live-message')
    offline = offline_window(recent, tmp_path, BASELINE_END, 4, 500)
    v1_owner, _, v1_model = semantic(recent)
    v1_model.output = positions(2, 2)
    assert detect(v1_owner, offline, 'v1-message')['outcome'] == 'possible_controversy'
    assert [n['message'] for n in owner.notifications(READER)] == [MESSAGE, MESSAGE]


def test_r59_r84_v1_owner_makes_no_call_for_any_live_window(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent)
    for saturated, end in ((False, BASELINE_END), (True, DETECTION_END)):
        result = detect(owner, window(recent, 4, saturated=saturated, end=end, first=100 if saturated else 1), f'v1-{saturated}')
        assert (result['status'], result['outcome'], result['reason']) == ('not_assessable', 'not_assessable', 'collection_incomplete')
        assert 'collection_saturated' not in result['limitations']
        assert result['method'] == V1_METHOD
    assert model.calls == []


def test_r60_r75_incomplete_live_window_is_a_no_call_assessment(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    withheld = posts_in(DETECTION_END, 9) + [x_post(99, '2026-10-28T09:31:00Z', 'cushion withheld', withheld={'copyright': True})]
    saturated_incomplete = window(recent, records=withheld, saturated=True)
    recent.withdraw('51', OPERATOR)
    incomplete = window(recent, 3, end=BASELINE_END, first=50)
    for window_id in (saturated_incomplete, incomplete):
        assert live_page_sample(recent.read_window(window_id, READER)) == 'incomplete'
        result = detect(owner, window_id, 'incomplete-' + window_id)
        assert (result['status'], result['reason']) == ('not_assessable', 'collection_incomplete')
        assert 'collection_saturated' not in result['limitations']
    assert model.calls == []


def test_r23_r81_windows_without_members_make_no_call(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    outside = [x_post(9001, '2026-10-28T05:00:00Z', 'cushion old')]
    empty = detect(owner, window(recent, records=[], end=BASELINE_END), 'empty')
    saturated_empty_id = window(recent, records=outside, saturated=True)
    assert live_page_sample(recent.read_window(saturated_empty_id, READER)) == 'saturated_sample'
    saturated_empty = detect(owner, saturated_empty_id, 'saturated-empty')
    assert (empty['status'], empty['outcome'], empty['reason']) == ('not_assessable', 'not_assessable', 'no_recent_text')
    assert 'collection_saturated' not in empty['limitations']
    assert (saturated_empty['status'], saturated_empty['outcome'], saturated_empty['reason']) == ('not_assessable', 'not_assessable', 'no_recent_text')
    assert 'collection_saturated' in saturated_empty['limitations']
    assert model.calls == []


def test_r82_r89_withdrawn_member_after_save_has_source_support_precedence(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    saturated = window(recent, 3, saturated=True)
    complete = window(recent, 5, end=BASELINE_END, first=100)
    recent.withdraw('2', OPERATOR)
    recent.withdraw('101', OPERATOR)
    first = detect(owner, saturated, 'withdrawn-saturated')
    assert live_page_sample(recent.read_window(saturated, READER)) == 'saturated_sample'
    assert (first['status'], first['reason']) == ('not_assessable', 'source_support_unavailable')
    assert {'collection_saturated', 'source_support_unavailable'} <= set(first['limitations'])
    second = detect(owner, complete, 'withdrawn-complete')
    assert (second['status'], second['reason']) == ('not_assessable', 'source_support_unavailable')
    assert 'collection_saturated' not in second['limitations']
    assert model.calls == []


def test_r25_route_maximum_page_has_no_capture_limit(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    model.output = positions(2, 2)
    result = detect(owner, window(recent, 10, saturated=True), 'ten')
    assert 'model_input_capture_limit_exceeded' not in result['limitations']
    assert result['outcome'] == 'possible_controversy' and len(model.calls) == 1


@pytest.mark.parametrize('saturated', [True, False])
def test_r12_r83_failure_outcomes_keep_installed_status_and_reason(stack, tmp_path, saturated):
    recent = live_store(stack, tmp_path)
    expect_mark = (lambda limits: 'collection_saturated' in limits) if saturated else (lambda limits: 'collection_saturated' not in limits)
    ends = ['2026-10-28T02:00:00+00:00', '2026-10-28T04:00:00+00:00', '2026-10-28T06:00:00+00:00', BASELINE_END]
    windows = [window(recent, 4, saturated=saturated, end=end, first=10 * i + 1) for i, end in enumerate(ends)]
    quiet, _, quiet_model = semantic(recent, LIVE)
    quiet_model.output = positions(1, 2)
    unrouted, _, unrouted_model = semantic(recent, LIVE, routed=False)
    invalid, _, invalid_model = semantic(recent, LIVE)
    invalid_model.output = {'judgments': []}
    lost, _, lost_model = semantic(recent, LIVE)

    def fail():
        raise TimeoutError('simulated transport loss')
    lost_model.on_call = fail
    results = [detect(quiet, windows[0], 'quiet'), detect(unrouted, windows[1], 'unrouted'),
               detect(invalid, windows[2], 'invalid'), detect(lost, windows[3], 'lost')]
    expected = [('succeeded', 'collection_saturated' if saturated else None), ('blocked', 'model_route_unavailable'),
                ('invalid', 'model_output_invalid_or_unsupported'), ('transport_uncertain', 'model_transport_outcome_unknown')]
    for result, (status, reason) in zip(results, expected):
        assert (result['status'], result['reason']) == (status, reason)
        assert result['alert_id'] is None
        assert expect_mark(result['limitations'])
        reread = quiet.read_assessment(result['assessment_id'], READER)
        assert (reread['status'], reread['reason']) == (status, reason) and expect_mark(reread['limitations'])
    for result in results[1:]:
        assert result['outcome'] == 'not_assessable'
    assert results[0]['outcome'] == ('not_assessable' if saturated else 'no_signal')
    assert detect(lost, windows[3], 'lost-again')['status'] == 'transport_uncertain'
    assert (len(quiet_model.calls), len(unrouted_model.calls), len(invalid_model.calls), len(lost_model.calls)) == (1, 0, 1, 1)


def test_r70_offline_windows_under_live_version_use_v1_eligibility(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    model.output = positions(2, 2)
    complete = offline_window(recent, tmp_path, BASELINE_END, 4, 1)
    partial = offline_window(recent, tmp_path, DETECTION_END, 4, 100, coverage='partial')
    first = detect(owner, complete, 'offline-complete')
    assert first['outcome'] == 'possible_controversy' and first['method']['version'] == LIVE
    assert 'collection_saturated' not in first['limitations']
    second = detect(owner, partial, 'offline-partial')
    assert (second['outcome'], second['reason']) == ('not_assessable', 'collection_incomplete')
    assert len(model.calls) == 1


# --- AC6 v1 preservation ---------------------------------------------------------------------

def test_r42_r43_v1_model_input_keys_and_method_literal(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent)
    model.output = positions(2, 2)
    offline = offline_window(recent, tmp_path, BASELINE_END, 4, 1)
    result = detect(owner, offline, 'v1-input')
    inputs = json.loads(model.calls[0]['input'][0]['content'][0]['text'])
    assert set(inputs) == INPUT_KEYS
    assert not {'collection_saturated', 'metrics_retrieved_at', 'retrieval_bound_seconds'} & set(inputs)
    assert result['method'] == V1_METHOD
    reread = owner.read_assessment(result['assessment_id'], READER)
    assert reread['current_support'] == 'available' and reread['support_purged'] is False
    assert detect(owner, offline, 'v1-input')['assessment_id'] == result['assessment_id']
    assert detect(owner, offline, 'v1-input-new')['assessment_id'] == result['assessment_id']
    assert len(model.calls) == 1


def test_live_version_model_input_has_the_same_keys(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    model.output = positions(2, 2)
    detect(owner, window(recent, 4, saturated=True), 'live-input')
    inputs = json.loads(model.calls[0]['input'][0]['content'][0]['text'])
    assert set(inputs) == INPUT_KEYS
    assert inputs['acquisition']['retrieved_at'] == '2026-10-28T10:01:00+00:00'
    assert all(o['captured_at'] is None for o in inputs['observations'])


# --- AC9 selection and pinning ----------------------------------------------------------------

@pytest.mark.parametrize('value', ['distinct-post-volume-v1', 'distinct-post-volume-live-page-v1', None, '',
    ' bounded-quality-controversy-v1', 'BOUNDED-QUALITY-CONTROVERSY-V1', 'bounded-quality-controversy-live-page-v1\n',
    'bounded-quality-controversy-v2', 1, {'v': LIVE}, (LIVE,), False])
def test_r91_unsupported_controversy_versions_raise_in_the_constructor(value):
    with pytest.raises(EvidenceError) as error:
        SemanticAlerts(Unconnected(), threshold=THRESHOLD, method_version=value)
    assert str(error.value) == 'unsupported_controversy_method_version'


def test_r91_semantic_default_and_exact_versions_open_no_connection():
    assert isinstance(Unconnected.db, NoDatabase)
    assert SemanticAlerts(Unconnected()).method_version == V1
    assert SemanticAlerts(Unconnected(), method_version=V1).method_version == V1
    assert SemanticAlerts(Unconnected(), method_version=LIVE).method_version == LIVE


def test_r34_r44_cost_operation_records_version_and_requests_conflict_across_versions(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    live_owner, costs, model = semantic(recent, LIVE)
    model.output = positions(2, 2)
    v1_owner, _, _ = semantic(recent)
    offline = offline_window(recent, tmp_path, BASELINE_END, 4, 1)
    live_result = detect(live_owner, offline, 'cost-live')
    assert live_result['operation_id']
    assert LIVE in json.dumps(costs.read(live_result['operation_id'], OPERATOR), default=str)
    with recent.db.connect() as connection:
        method = connection.execute('SELECT method FROM cost_operations WHERE id=%s', (live_result['operation_id'],)).fetchone()['method']
    assert method == LIVE
    with pytest.raises(EvidenceError) as error:
        detect(v1_owner, offline, 'cost-live')
    assert str(error.value) == 'semantic_request_conflict'


def test_r85_v1_owner_reads_live_rows_by_their_stored_version(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    live_owner, _, model = semantic(recent, LIVE)
    model.output = positions(2, 2)
    lower = detect(live_owner, window(recent, 4, saturated=True), 'r85-live')
    offline = offline_window(recent, tmp_path, BASELINE_END, 4, 500)
    v1_owner, _, v1_model = semantic(recent)
    v1_model.output = positions(1, 1)
    old = detect(v1_owner, offline, 'r85-v1')
    reader = SemanticAlerts(recent, clock=recent.clock)
    for record in (reader.read_assessment(lower['assessment_id'], READER), reader.read_alert(lower['alert_id'], READER)):
        assert 'collection_saturated' in record['limitations'] and record['method']['version'] == LIVE
        assert record['outcome'] == 'possible_controversy' and record['usable'] is True
    assert reader.read_assessment(old['assessment_id'], READER)['method'] == V1_METHOD
    assert {r['method']['version'] for r in reader.history(READER)} == {V1, LIVE}
    assert [n['message'] for n in reader.notifications(READER)] == [LOWER]


def test_r40_r90_unknown_stored_version_uses_fallback_and_clears_nothing(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    model.output = positions(2, 2)
    result = detect(owner, window(recent, 4, saturated=True), 'r90')
    with recent.db.connect() as connection:
        connection.execute("UPDATE monitoring_semantic_assessments SET method=jsonb_set(method, '{version}', '\"bounded-quality-controversy-v9\"') WHERE id=%s", (result['assessment_id'],))
    tables = ('monitoring_semantic_assessments', 'monitoring_semantic_alerts', 'monitoring_semantic_requests')
    before = table_text(recent, tables)
    for reader in (owner, SemanticAlerts(recent, clock=recent.clock)):
        record = reader.read_assessment(result['assessment_id'], READER)
        assert (record['status'], record['outcome']) == ('succeeded', 'possible_controversy')
        assert record['usable'] is False and record['judgments'] == [] and 'method_version_unsupported' in record['limitations']
        assert reader.read_alert(result['alert_id'], READER)['usable'] is False
        assert [n['message'] for n in reader.notifications(READER)] == [FALLBACK]
        assert len(reader.history(READER)) == 1
    assert table_text(recent, tables) == before
    with recent.db.connect() as connection:
        connection.execute("UPDATE monitoring_semantic_assessments SET method=jsonb_set(method, '{version}', %s) WHERE id=%s", (Jsonb(LIVE), result['assessment_id']))
    restored = owner.read_assessment(result['assessment_id'], READER)
    assert restored['usable'] is True and len(restored['judgments']) == 4
    assert [n['message'] for n in owner.notifications(READER)] == [LOWER]


# --- R33 consumers, R62 token -------------------------------------------------------------------

def test_r33_semantic_consumers_show_collection_saturated(stack, tmp_path):
    from decisions_support import api
    from smi_review.quality.store import OperationalReviews
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE)
    model.output = positions(2, 2)
    result = detect(owner, window(recent, 4, saturated=True), 'r33')
    app = review_app(stack, recent)
    # S22 AC15: the retired alert page showed the limitations of the assessment; MR8 gives them to the alert view.
    status, read = api(app).get('/monitoring/assessments/controversy/' + result['assessment_id'])
    assert status == 200 and 'collection_saturated' in read['data']['limitations']
    reviews = OperationalReviews(stack[0], recent=recent)
    reviews.migrate()
    packet = reviews.export('semantic_alert', result['alert_id'], OPERATOR, request_id='r33-packet')
    assert 'collection_saturated' in json.dumps(packet, default=str)


def test_r62_token_is_absent_from_semantic_rows_and_reads(stack, tmp_path, monkeypatch):
    recent = live_store(stack, tmp_path)
    poller = polling(recent)
    token = 'opaque-token-S19'
    window_id, sent = poll_live(poller, monkeypatch, DETECTION_END,
        live_reply(posts_in(DETECTION_END, 4), pagination_remaining=True, next_token=token), 'semantic-token')
    assert len(sent) == 1
    owner, _, model = semantic(recent, LIVE)
    model.output = positions(2, 2)
    result = detect(owner, window_id, 'semantic-token')
    assert result['outcome'] == 'possible_controversy'
    assert token not in json.dumps(model.calls)
    outputs = [owner.read_assessment(result['assessment_id'], READER), owner.history(READER), owner.notifications(READER)]
    assert token not in json.dumps(outputs, default=str)
    tables = ('monitoring_windows', 'monitoring_poll_occurrences', 'recent_x_observations', 'monitoring_semantic_assessments')
    assert token not in json.dumps(table_text(recent, tables))

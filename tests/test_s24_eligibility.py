"""S24 semantic shift owner: eligibility before the call (AC4) and the shared rules with the volume and controversy owners (real PostgreSQL).

A test that changes a stored row with SQL names the producer of that row in a comment. A window
limitation gives a saved `not_assessable` assessment with no model call and no cost operation.
"""

import json
import unicodedata
from dataclasses import replace
from datetime import timedelta

import pytest

from s24_support import D, G_BASELINE, G_DETECTION, Post, Shift, controversy, route, shift, text
from smi_ingestion.evidence import EvidenceError
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.alerts import codes as alert_codes, store as volume_store
from smi_costs import CostScope, UsageAccounting
from smi_monitoring.recent.documents import recorded_window
from smi_monitoring.recent.rules import StateUnreadable
from smi_monitoring.semantic import ControversyThreshold, SemanticAlerts
from smi_monitoring.semantic.shift import LIVE_PAGE, V1, SemanticShift
from smi_monitoring.semantic.method import eligible
from smi_monitoring.semantic.shift import method as shift_method
from support.clock import BASE
from test_recent_monitoring import OPERATOR, POLICY, no_external_io as recent_no_external_io
from test_semantic_alerts import Model

no_external_io = recent_no_external_io


@pytest.fixture
def env(stack, tmp_path):
    return Shift(stack, tmp_path)


def run(env, detection, baseline, *, request_id='r1', **options):
    owner, _, model = env.owner(**options)
    model.output = env.output()
    return owner.assess(detection, baseline, OPERATOR, request_id=request_id), model


def no_call(env, result, model, expected):
    """Assert a saved `not_assessable` assessment with exactly the `expected` AC4 limitations, no call and no cost operation."""
    method = {'language_and_usefulness_not_human_validated', 'not_complete_market_coverage', 'provisional_automated_interpretation',
              'semantic_entailment_not_verified', 'source_claims_not_independent_verification'}
    assert (result['status'], result['outcome'], result['reason']) == ('not_assessable', 'not_assessable', None)
    assert result['limitations'] == sorted([*method, *expected])
    assert len(model.calls) == 0 and env.operations() == 0 and result['operation_id'] is None
    assert result['validation']['checks']['bounds'] == result['validation']['checks']['spans'] == 'not_run'


def test_e14_no_baseline_is_a_snapshot_with_one_call(env):
    b, w = env.fixture_g()
    result, model = run(env, w, None)
    assert len(model.calls) == 1
    assert len(json.loads(model.calls[0]['input'][0]['content'][0]['text'])['observations']) == 10
    assert (result['status'], result['outcome']) == ('succeeded', 'snapshot_only')
    assert 'baseline_missing' in result['limitations']
    assert result['comparison'] == {'state': 'not_assessed', 'baseline_window_id': None, 'change_points': None, 'direction': None}
    assert result['coding']['baseline'] is None and result['coding']['detection']['negative_share'] == 62.5
    assert result['input_observation_ids']['baseline'] is None and len(result['input_observation_ids']['detection']) == 10
    assert result['validation']['checks']['baseline'] == 'not_run' and result['alert_id'] is None
    assert env.table_rows()['monitoring_semantic_shift_alerts'] == 0


def test_e14_a_snapshot_with_a_result_limitation_stays_a_snapshot(env):
    w = env.coded('07:00', ('negative', 'negative', 'positive', 'neutral'), first=101)
    result, _ = run(env, w, None)
    assert result['outcome'] == 'snapshot_only' and 'coded_sample_below_minimum' in result['limitations']


def test_e15_an_incomplete_window_without_baseline_makes_no_call(env):
    w = env.coded('07:00', G_DETECTION, first=101, coverage='partial')
    result, model = run(env, w, None)
    no_call(env, result, model, ['baseline_missing', 'collection_incomplete'])
    assert result['validation']['checks']['baseline'] == 'not_run'


def test_e15_a_saturated_window_without_baseline_makes_no_call(env):
    w = env.live('07:00', G_DETECTION, first=101, pagination_remaining=True)
    result, model = run(env, w, None, version=LIVE_PAGE)
    no_call(env, result, model, ['baseline_missing', 'collection_saturated'])


def test_e16_one_native_id_in_both_windows(env):
    b = env.coded('06:00', G_BASELINE, first=1)
    # W has native 10 of B and nine new natives; the windows do not overlap and have one length.
    w = env.window('07:00', [Post('10'), *[Post(str(n)) for n in range(102, 111)]])
    for native, code in zip(range(102, 111), G_DETECTION[1:], strict=True):
        env.plan[text(str(native))] = code
    result, model = run(env, w, b)
    no_call(env, result, model, ['native_publication_incomparable'])


def test_e17_another_topic(env):
    b = env.coded('06:00', G_BASELINE, first=1)
    env.add_topic('pillow', dict(env.topics['cushion']))
    w = env.coded('07:00', G_DETECTION, first=101, topic='pillow')
    result, model = run(env, w, b)
    no_call(env, result, model, ['topic_incomparable'])


def test_e17_unequal_lengths(env):
    b = env.coded('06:00', G_BASELINE, first=1)
    env.reconfigure(1, window_minutes=120)
    w = env.coded('08:00', G_DETECTION, first=101)
    result, model = run(env, w, b)
    no_call(env, result, model, ['windows_incomparable'])


def test_e17_reversed_and_self_pairs(env):
    b, w = env.fixture_g()
    reversed_pair, model = run(env, b, w)
    no_call(env, reversed_pair, model, ['windows_incomparable'])
    assert reversed_pair['windows']['detection']['window_id'] == b
    owner, _, model = env.owner()
    same = owner.assess(w, w, OPERATOR, request_id='self')
    assert len(model.calls) == 0
    assert {'native_publication_incomparable', 'windows_incomparable'} <= set(same['limitations']) and same['outcome'] == 'not_assessable'


def test_e18_an_offline_baseline_and_a_live_detection(env):
    b = env.coded('06:00', G_BASELINE, first=1)
    w = env.live('07:00', G_DETECTION, first=101)
    result, model = run(env, w, b, version=LIVE_PAGE)
    assert 'route_incomparable' in result['limitations'] and result['outcome'] == 'not_assessable' and len(model.calls) == 0


@pytest.mark.parametrize('count, called', [(20, True), (21, False)])
def test_e19_the_capture_limit(env, count, called):
    w = env.coded('07:00', ('neutral',) * count, first=101)
    result, model = run(env, w, None)
    if called:
        assert result['status'] == 'succeeded' and len(model.calls) == 1
        assert len(json.loads(model.calls[0]['input'][0]['content'][0]['text'])['observations']) == 20
    else:
        no_call(env, result, model, ['baseline_missing', 'model_input_capture_limit_exceeded'])


@pytest.mark.parametrize('empty', ['detection', 'baseline'])
def test_e20_a_window_with_no_capture(env, empty):
    b = env.window('06:00', []) if empty == 'baseline' else env.coded('06:00', G_BASELINE, first=1)
    w = env.window('07:00', []) if empty == 'detection' else env.coded('07:00', G_DETECTION, first=101)
    result, model = run(env, w, b)
    no_call(env, result, model, ['no_recent_text'])


def test_e21_live_pair_under_the_live_page_version(env):
    b, w = env.live_pair()
    owner, _, model = env.owner(version=LIVE_PAGE)
    model.output = env.output()
    result = owner.assess(w, b, OPERATOR, request_id='live')
    assert (result['status'], result['outcome']) == ('succeeded', 'possible_semantic_shift')
    assert result['comparison']['change_points'] == 37.5 and result['comparison']['direction'] == 'increase'
    assert (result['coding']['baseline']['negative_share'], result['coding']['detection']['negative_share']) == (25, 62.5)
    assert len(model.calls) == 1 and len(result['judgments']) == 20 and result['alert_id'] is not None
    assert env.table_rows()['monitoring_semantic_shift_alerts'] == 1
    notices = owner.notifications(OPERATOR)
    assert len(notices) == 1
    assert notices[0]['message'] == ('Supplied X sample: provisional coded negative share increased from 25% (2/8 posts) to 62.5% (5/8 posts). '
                                     'Not verified public opinion. Market coverage is unknown.')


@pytest.mark.parametrize('side', ['baseline', 'detection'])
def test_e22_e23_a_next_token_on_either_window(env, side):
    b, w = env.live_pair(b_pagination=side == 'baseline', w_pagination=side == 'detection')
    result, model = run(env, w, b, version=LIVE_PAGE)
    no_call(env, result, model, ['collection_saturated'])
    assert result['validation']['checks']['baseline'] == 'failed'


def test_e24_live_pair_under_v1(env):
    b, w = env.live_pair()
    result, model = run(env, w, b, version=V1)
    no_call(env, result, model, ['collection_incomplete'])


def test_e24_fixture_g_under_the_live_page_version(env):
    b, w = env.fixture_g()
    result, _ = run(env, w, b, version=LIVE_PAGE)
    assert result['outcome'] == 'possible_semantic_shift' and result['comparison']['change_points'] == 37.5


def test_e130_readiness_comes_before_the_limitations(env):
    b, w = env.fixture_g()
    owner = SemanticShift(env.recent, definition=D)
    owner.migrate()
    env.recent.set_policy({**POLICY, 'can_display': False}, OPERATOR, expected_version=1)
    with pytest.raises(EvidenceError) as raised:
        owner.assess(w, b, OPERATOR, request_id='r')
    assert raised.value.code == 'model_route_unavailable'
    assert env.table_rows() == {'monitoring_semantic_shift_assessments': 0, 'monitoring_semantic_shift_requests': 0, 'monitoring_semantic_shift_alerts': 0}


def test_e133_posts_are_exact_native_id_strings(env):
    b = env.window('06:00', [Post('0000123'), *[Post(str(n)) for n in range(2, 11)]])
    w = env.window('07:00', [Post('123'), *[Post(str(n)) for n in range(102, 111)]])
    for native, code in zip(['0000123', *map(str, range(2, 11))], G_BASELINE, strict=True):
        env.plan[text(native)] = code
    for native, code in zip(['123', *map(str, range(102, 111))], G_DETECTION, strict=True):
        env.plan[text(native)] = code
    result, model = run(env, w, b)
    assert 'native_publication_incomparable' not in result['limitations']
    assert result['outcome'] == 'possible_semantic_shift' and len(model.calls) == 1


# S24-G21: the damage rule of the shift owner.

def saved_pair(env):
    b, w = env.fixture_g()
    owner, _, model = env.owner()
    model.output = env.output()
    return owner, model, b, w, owner.assess(w, b, OPERATOR, request_id='saved')


def damaged_claim_and_read(env, owner, saved):
    """A new claim of the damaged pair raises `StateUnreadable` and writes nothing; the read of the saved pair is not usable and purges nothing."""
    other, _, model = env.owner(max_output_tokens=9999)
    model.output = env.output()
    before = env.table_rows()
    with pytest.raises(StateUnreadable):
        other.assess(saved['windows']['detection']['window_id'], saved['windows']['baseline']['window_id'], OPERATOR, request_id='new')
    assert env.table_rows() == before and len(model.calls) == 0
    reread = env.read(owner, saved['assessment_id'])
    assert reread['usable'] is False and reread['support_purged'] is False
    assert len(env.stored(saved['assessment_id'])['judgments']) == 20
    return reread


@pytest.mark.parametrize('value', ['[]', '5'])
def test_e134_a_query_that_is_not_a_string(env, value):
    owner, _, b, w, saved = saved_pair(env)
    # The producer of the revision row is `RecentMonitoring.configure`; both windows pin revision 1.
    env.sql("UPDATE monitoring_topic_revisions SET document=jsonb_set(document,'{query}',%s::jsonb)", value)
    damaged_claim_and_read(env, owner, saved)


@pytest.mark.parametrize('side', ['detection', 'baseline'])
@pytest.mark.parametrize('case', ['synthetic', 'native_id', 'body', 'source_reference'])
def test_e134_damaged_window_values(env, side, case):
    owner, _, b, w, saved = saved_pair(env)
    window = w if side == 'detection' else b
    member = env.members(window)[0]['observation_id']
    if case == 'synthetic':
        # The producer of the window row is `RecentMonitoring.poll`.
        env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}','\"false\"') WHERE id=%s", window)
    elif case == 'native_id':
        # The producer of the capture row is `RecentMonitoring.poll`.
        env.sql("UPDATE recent_x_observations SET native_id='abc' WHERE id=%s", member)
    elif case == 'body':
        env.sql("UPDATE recent_x_observations SET body=jsonb_set(body,'{text}','{}') WHERE id=%s", member)
    else:
        env.sql("UPDATE recent_x_observations SET source_reference='https://x.com/i/status/999999' WHERE id=%s", member)  # 999999 is the native ID of no fixture post.
    damaged_claim_and_read(env, owner, saved)


def test_e134_the_controversy_owner_keeps_its_rule(env):
    b, w = env.fixture_g()
    # The producer of the window row is `RecentMonitoring.poll`.
    env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}','\"false\"') WHERE id=%s", w)
    costs = UsageAccounting(env.db)
    costs.migrate()
    start, end = (BASE - timedelta(days=1)).isoformat(), (BASE + timedelta(days=1)).isoformat()
    costs.configure_scope(CostScope('semantic-model', 'synthetic-openai', 'responses-simulation', 'metered', 'USD', start, end, unit='weighted_token',
                                    rate_version='synthetic-rates-v1', unit_rate='0.001'), OPERATOR)
    costs.configure_ceiling('semantic-model', OPERATOR, amount='10000', currency='USD', period_start=start, period_end=end)
    controversy = SemanticAlerts(env.recent, threshold=ControversyThreshold(1, 1), model_route=replace(route(), scope_id='semantic-model'), model_transport=Model(),
                                 model_credential='synthetic-test-key', clock=env.clock)
    controversy.migrate()
    # The installed rule reads `window_readable` only, so the controversy claim is saved (no `StateUnreadable`).
    assert controversy.detect(w, OPERATOR, request_id='c')['assessment_id']


@pytest.mark.parametrize('case', ['query_list', 'query_number', 'native_id', 'body', 'source_reference'])
def test_e134_variant_the_controversy_owner_keeps_its_installed_rule_for_each_damaged_value(env, case):
    """The installed controversy rule reads `window_readable` only: of the values of E134, only a body text that is not a string stops its claim."""
    b, w = env.fixture_g()
    member = env.members(w)[0]['observation_id']
    if case.startswith('query'):
        # The producer of the revision row is `RecentMonitoring.configure`; both windows pin revision 1.
        env.sql("UPDATE monitoring_topic_revisions SET document=jsonb_set(document,'{query}',%s::jsonb)", '[]' if case == 'query_list' else '5')
    elif case == 'native_id':
        # The producer of the capture row is `RecentMonitoring.poll`.
        env.sql("UPDATE recent_x_observations SET native_id='abc' WHERE id=%s", member)
    elif case == 'body':
        env.sql("UPDATE recent_x_observations SET body=jsonb_set(body,'{text}','{}') WHERE id=%s", member)
    else:
        env.sql("UPDATE recent_x_observations SET source_reference='https://x.com/i/status/999999' WHERE id=%s", member)  # 999999 is the native ID of no fixture post.
    owner = controversy(env.recent)
    count = 'SELECT count(*) AS n FROM monitoring_semantic_assessments'
    if case == 'body':
        with pytest.raises(StateUnreadable):
            owner.detect(w, OPERATOR, request_id='c')
        assert env.rows(count)[0]['n'] == 0
    else:
        assert owner.detect(w, OPERATOR, request_id='c')['assessment_id']
        assert env.rows(count)[0]['n'] == 1
    # The shift owner refuses each of these windows (S24-G21).
    shift_owner, _, model = env.owner()
    model.output = env.output()
    with pytest.raises(StateUnreadable):
        shift_owner.assess(w, b, OPERATOR, request_id='s')
    assert env.table_rows()['monitoring_semantic_shift_assessments'] == 0 and len(model.calls) == 0


def test_e134_a_long_query_is_a_string_and_incomparable(env):
    b = env.coded('06:00', G_BASELINE, first=1)
    env.reconfigure(1, query='cushion two')
    w = env.coded('07:00', G_DETECTION, first=101, words='cushion two')
    # The producer of the revision row is `RecentMonitoring.configure`; only revision 2 (of W) changes.
    env.sql("UPDATE monitoring_topic_revisions SET document=jsonb_set(document,'{query}',to_jsonb(repeat('q',5000))) WHERE version=2")
    result, model = run(env, w, b)
    no_call(env, result, model, ['query_incomparable'])


@pytest.mark.parametrize('case', ['overlap', 'nfc_nfd', 'case', 'policy', 'max_records'])
def test_e135_exact_comparison_of_each_field(env, case):
    if case == 'overlap':
        env.reconfigure(1, window_minutes=120)
        b, w = env.fixture_g()
        expected = ['windows_incomparable']
    else:
        if case == 'nfc_nfd':
            env.reconfigure(1, query=unicodedata.normalize('NFC', 'Café'))
            second = {'query': unicodedata.normalize('NFD', 'Café')}
            expected = ['query_incomparable']
        elif case == 'case':
            second, expected = {'query': 'Cushion'}, ['query_incomparable']
        elif case == 'policy':
            env.recent.set_policy({**POLICY, 'context_id': 'offline-y'}, OPERATOR, expected_version=0)
            second, expected = {'source_policy_id': 'offline-y'}, ['source_policy_id_incomparable']
        else:
            second, expected = {'max_records': 50}, ['max_records_incomparable']
        version = 2 if case == 'nfc_nfd' else 1
        # Each text contains the query of its own revision, so the recent owner keeps every post.
        words = (env.topics['cushion']['query'], second['query']) if case == 'nfc_nfd' else (None, None)
        b = env.coded('06:00', G_BASELINE, first=1, words=words[0])
        env.reconfigure(version, **second)
        w = env.coded('07:00', G_DETECTION, first=101, words=words[1])
    result, model = run(env, w, b)
    no_call(env, result, model, expected)


def test_e136_the_baseline_check_of_saturated_windows(env):
    b, w = env.live_pair(w_pagination=True)
    saturated, _ = run(env, w, b, version=LIVE_PAGE)
    assert saturated['validation']['checks']['baseline'] == 'failed'
    snapshot, _ = run(env, w, None, request_id='snapshot', version=LIVE_PAGE)
    assert snapshot['validation']['checks']['baseline'] == 'not_run' and snapshot['outcome'] == 'not_assessable'


def test_e136_the_baseline_check_of_result_limitations(env):
    b, w = env.fixture_g(w_languages=['ko'] * 8 + ['en'] * 2)
    language, _ = run(env, w, b)
    assert language['validation']['checks']['baseline'] == 'passed' and language['outcome'] == 'not_assessable'
    assert 'language_mix_incomparable' in language['limitations']
    b2 = env.coded('08:00', G_BASELINE, first=201)
    w2 = env.coded('09:00', ('negative', 'negative', 'positive', 'neutral', 'ambiguous'), first=301)
    small, _ = run(env, w2, b2, request_id='small')
    assert small['validation']['checks']['baseline'] == 'passed' and 'coded_sample_below_minimum' in small['limitations']


@pytest.mark.parametrize('changes', [{'can_process': False}, {'can_display': False}, {'can_retain': False}, {'revoked': True},
                                     {'expires_at': '2026-10-28T06:30:00+00:00'}])
def test_e138_each_denied_purpose_revoked_or_expired_policy(env, changes):
    b, w = env.fixture_g()
    env.recent.set_policy({**POLICY, **changes}, OPERATOR, expected_version=1)
    result, model = run(env, w, b)
    # The saved row has the one AC4 reason; the read of the same row under the denied policy also reports the lost input (AC8).
    no_call(env, result, model, ['semantic_input_support_unavailable', 'source_support_unavailable'])
    assert [code for code in env.stored(result['assessment_id'])['limitations'] if code.endswith('_unavailable')] == ['source_support_unavailable']
    assert result['validation']['checks']['baseline'] == 'failed' and result['usable'] is False


@pytest.mark.parametrize('side', ['baseline', 'detection'])
@pytest.mark.parametrize('case', ['unassessable', 'record_limit', 'returned', 'retrieved_at', 'withdrawn'])
def test_e150_an_incomplete_live_window_is_not_saturated(env, side, case):
    b, w = env.live_pair(b_pagination=side == 'baseline', w_pagination=side == 'detection')
    window = b if side == 'baseline' else w
    # The producer of the window row is `save_live_window` (the recent owner); each statement makes the receipt incomplete.
    statement = {'unassessable': "UPDATE monitoring_windows SET coverage=jsonb_set(coverage,'{unassessable_records}','1') WHERE id=%s",
                 'record_limit': "UPDATE monitoring_windows SET coverage=jsonb_set(coverage,'{record_limit_reached}','true') WHERE id=%s",
                 'returned': "UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{returned_records}',to_jsonb((acquisition->>'returned_records')::int+1)) WHERE id=%s",
                 'retrieved_at': "UPDATE monitoring_windows SET acquisition=acquisition-'retrieved_at' WHERE id=%s",
                 'withdrawn': "UPDATE monitoring_windows SET coverage=jsonb_set(coverage,'{withdrawn_records}','1') WHERE id=%s"}[case]
    assert env.sql(statement, window) == 1
    result, model = run(env, w, b, version=LIVE_PAGE)
    no_call(env, result, model, ['collection_incomplete'])


# E91, E151: one shared rule for the volume, controversy and shift owners.

def test_e91_the_volume_and_shift_owners_share_the_comparability_function(env, monkeypatch):
    b = env.coded('06:00', G_BASELINE, first=1)
    env.reconfigure(1, max_records=50)
    w = env.coded('07:00', G_DETECTION, first=101)
    shifted, _ = run(env, w, b)
    volume = QuantitativeAlerts(env.recent, threshold=VolumeThreshold(1, 1, 2), clock=env.clock)
    volume.migrate()
    detected = volume.detect(w, b, OPERATOR, request_id='v1')
    pair = {'max_records_incomparable'}
    assert pair <= set(shifted['limitations']) and pair <= set(detected['limitations'])
    overlap, _ = run(env, b, w, request_id='reversed')
    reversed_volume = volume.detect(b, w, OPERATOR, request_id='v2')
    assert 'windows_incomparable' in overlap['limitations'] and 'windows_incomparable' in reversed_volume['limitations']
    # The two owners give the same codes of the comparability rule for each pair.
    pair_codes = {alert_codes.BASELINE_MISSING, alert_codes.NATIVE_PUBLICATION_INCOMPARABLE, alert_codes.TOPIC_INCOMPARABLE, alert_codes.WINDOWS_INCOMPARABLE,
                  *alert_codes.CONFIGURATION_INCOMPARABLE.values(), *alert_codes.ACQUISITION_INCOMPARABLE.values(), *alert_codes.ACQUISITION_UNRECORDED.values()}
    for shift_result, volume_result, expected in ((shifted, detected, {'max_records_incomparable'}),
                                                  (overlap, reversed_volume, {'max_records_incomparable', 'windows_incomparable'})):
        assert set(shift_result['limitations']) & pair_codes == set(volume_result['limitations']) & pair_codes == expected
    calls = []
    original = volume_store.comparability

    def spy(baseline, detection):
        calls.append((baseline and baseline['window_id'], detection['window_id']))
        return [*original(baseline, detection), 'query_incomparable']

    monkeypatch.setattr(volume_store, 'comparability', spy)
    changed, _ = run(env, w, b, request_id='spied', max_output_tokens=9000)
    assert calls == [(b, w)] and 'query_incomparable' in changed['limitations']
    assert shift_method.volume_store is volume_store


def test_e151_the_controversy_and_shift_owners_share_readiness_and_window_rules(env):
    b, w = env.fixture_g()
    big = env.coded('09:00', ('neutral',) * 21, first=201)
    shift_owner, _, _ = shift(env.recent)
    codes_of = {}
    for name, changes in (('route', {'model_route': None}), ('credential', {'model_credential': '  '})):
        controversy = SemanticAlerts(env.recent, threshold=ControversyThreshold(1, 1), clock=env.clock,
                                     **{'model_route': route(), 'model_transport': Model(), 'model_credential': 'k', **changes})
        controversy.migrate()
        shifted = SemanticShift(env.recent, definition=D, **{'model_route': route(), 'model_transport': Model(), 'model_credential': 'k', **changes})
        found = []
        for owner, call in ((controversy, lambda o: o.detect_with_disposition(w, OPERATOR, request_id='x')),
                            (shifted, lambda o: o.assess(w, None, OPERATOR, request_id='x'))):
            with pytest.raises(EvidenceError) as raised:
                call(owner)
            found.append(raised.value.code)
        codes_of[name] = found
    assert codes_of == {'route': ['model_route_unavailable'] * 2, 'credential': ['model_credential_unavailable'] * 2}
    with env.db.connect() as connection:
        moment = env.recent.snapshot(connection)
        large = recorded_window(moment.window(big, 'process'))
        assert eligible(large) == ['model_input_capture_limit_exceeded']
        assert shift_method.eligibility(large, None, V1) == ['baseline_missing', 'model_input_capture_limit_exceeded']
    env.recent.set_policy({**POLICY, 'can_display': False}, OPERATOR, expected_version=1)
    with env.db.connect() as connection:
        moment = env.recent.snapshot(connection)
        denied = recorded_window(moment.window(w, 'process'))
        assert eligible(denied) == ['source_support_unavailable']
        assert shift_method.eligibility(denied, None, V1) == ['baseline_missing', 'source_support_unavailable']
    assert shift_owner.model_ready is True

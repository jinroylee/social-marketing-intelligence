"""S20 volume and controversy owners: pages, dispositions, readiness, damaged rows and code registries."""

import json

import pytest
from psycopg import sql

from edge_cases.hostile import TAMPER_VALUES
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.stored_json import DAMAGED
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.alerts import codes as volume_codes
from smi_monitoring.semantic import codes as controversy_codes
from live_x_support import BASELINE_END, DETECTION_END, posts_in, save_live_window
from s20_support import copy_rows, digest, live_topic, set_stored
from test_recent_monitoring import OPERATOR, POLICY, READER, SETTINGS, no_external_io as recent_no_external_io
from test_s19_live_semantic import LIVE as LIVE_CONTROVERSY, positions, semantic

no_external_io = recent_no_external_io
LIVE_VOLUME = 'distinct-post-volume-live-page-v1'
DEEP = '[' * 33 + ']' * 33
DAMAGES = ['[]', 'null', '"x"', DEEP, TAMPER_VALUES['digits_5000'], TAMPER_VALUES['depth_5000'], TAMPER_VALUES['float_1e400']]
NAMES = ['list', 'null', 'string', 'depth_33', 'digits_5000', 'depth_5000', 'digits_401']


THRESHOLD = VolumeThreshold(1, 3, 3)


def volume(recent, threshold=THRESHOLD):
    owner = QuantitativeAlerts(recent, threshold=threshold, clock=recent.clock, method_version=LIVE_VOLUME)
    owner.migrate()
    return owner


def refused(call):
    with pytest.raises(EvidenceError) as raised:
        call()
    return str(raised.value)


@pytest.fixture
def recent(stack, tmp_path):
    return live_topic(stack, tmp_path)


@pytest.fixture
def pair(recent):
    """A baseline page of 2 posts and a saturated detection page of 10 posts."""
    return (save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2)),
            save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=100), pagination_remaining=True))


def reopen(owner, assessment_id):
    """Return the assessment and its validity at one moment."""
    with owner.recent.moment(READER) as moment:
        return owner.assessment(moment, assessment_id), moment.validity()


# --- Disposition and replay ------------------------------------------------------------------

def test_ac5_volume_disposition_separates_a_new_assessment_from_a_saved_one(recent, pair):
    owner = volume(recent)
    first = owner.detect_with_disposition(pair[1], pair[0], OPERATOR, request_id='one')
    assert first['status'] == 'assessed' and first['assessment']['outcome'] == 'significant_change'
    assert first['assessment']['comparison'] == {'baseline_posts': 2, 'detection_posts': 10, 'increase_posts': 8, 'ratio': 5.0,
                                                 'detection_count_bound': 'lower_bound'}
    before = digest(recent.db)
    assert owner.detect_with_disposition(pair[1], pair[0], OPERATOR, request_id='one') == {**first, 'status': 'duplicate'}
    assert digest(recent.db) == before
    assert owner.detect_with_disposition(pair[1], pair[0], OPERATOR, request_id='two') == {**first, 'status': 'duplicate'}
    assert owner.detect(pair[1], pair[0], OPERATOR, request_id='one') == first['assessment']


def test_e137_a_request_after_a_threshold_change_conflicts(recent, pair):
    volume(recent).detect(pair[1], pair[0], OPERATOR, request_id='R')
    before = digest(recent.db)
    changed = volume(recent, VolumeThreshold(2, 3, 3))
    assert refused(lambda: changed.detect_with_disposition(pair[1], pair[0], OPERATOR, request_id='R')) == 'detection_request_conflict'
    assert digest(recent.db) == before


def test_ac5_controversy_disposition_makes_one_model_call(recent, pair):
    owner, _, model = semantic(recent, LIVE_CONTROVERSY)
    model.output = positions(2, 2)
    first = owner.detect_with_disposition(pair[1], OPERATOR, request_id='one')
    assert first['status'] == 'assessed' and first['assessment']['outcome'] == 'possible_controversy'
    assert owner.detect_with_disposition(pair[1], OPERATOR, request_id='one') == {**first, 'status': 'duplicate'}
    assert owner.detect_with_disposition(pair[1], OPERATOR, request_id='two') == {**first, 'status': 'duplicate'}
    recent.withdraw('100', OPERATOR)
    lost = owner.detect_with_disposition(pair[1], OPERATOR, request_id='one')
    assert (lost['status'], lost['assessment']['outcome'], lost['assessment']['usable']) == ('duplicate', 'possible_controversy', False)
    assert len(model.calls) == 1


# --- Model readiness -------------------------------------------------------------------------

UNREADY = [({'model_route': None}, 'model_route_unavailable'), ({'model_transport': None}, 'model_route_unavailable'),
           ({'model_credential': None}, 'model_credential_unavailable'), ({'model_credential': '  '}, 'model_credential_unavailable'),
           ({'execution_mode': 'provider'}, 'model_transport_classification_mismatch')]


@pytest.mark.parametrize('change, reason', UNREADY)
def test_e135_an_unready_model_refuses_before_the_claim_and_the_same_request_runs_later(recent, pair, change, reason):
    owner, _, model = semantic(recent, LIVE_CONTROVERSY)
    model.output = positions(2, 2)
    ready = {name: getattr(owner, name) for name in ('model_route', 'model_transport', 'model_credential')}
    assert owner.model_ready
    if 'execution_mode' in change:
        model.execution_mode = change['execution_mode']
    else:
        for name, value in change.items():
            setattr(owner, name, value)
    before = digest(recent.db)
    assert not owner.model_ready
    assert refused(lambda: owner.detect_with_disposition(pair[1], OPERATOR, request_id='one')) == reason
    assert digest(recent.db) == before and model.calls == []
    with recent.moment(READER) as moment:
        assert not owner.accepts_assessment(moment)
    for name, value in ready.items():
        setattr(owner, name, value)
    model.execution_mode = 'simulated'
    with recent.moment(READER) as moment:
        assert owner.accepts_assessment(moment)
    assert owner.detect_with_disposition(pair[1], OPERATOR, request_id='one')['status'] == 'assessed' and len(model.calls) == 1


def test_e136_detect_keeps_the_blocked_claim_for_the_installed_callers(recent, pair):
    owner, _, model = semantic(recent, LIVE_CONTROVERSY)
    owner.model_credential = None
    saved = owner.detect(pair[1], OPERATOR, request_id='one')
    assert (saved['status'], saved['reason'], saved['outcome']) == ('blocked', 'model_credential_unavailable', 'not_assessable')
    assert model.calls == [] and saved['alert_id'] is None


# --- The row limits --------------------------------------------------------------------------

@pytest.mark.parametrize('table, fill, one, reason', [
    ('monitoring_volume_assessments', 4998, "jsonb_build_object('id',gen_random_uuid(),'pair_digest',gen_random_uuid()::text)", 'monitoring_assessment_limit'),
    ('monitoring_detection_requests', 19_998, "jsonb_build_object('request_id',gen_random_uuid()::text)", 'monitoring_detection_request_limit')])
def test_e134_the_volume_limits_stop_the_offer_and_the_command_together(recent, pair, table, fill, one, reason):
    owner = volume(recent)
    owner.detect(pair[1], None, OPERATOR, request_id='first')
    copy_rows(recent.db, table, fill, one)
    with recent.moment(READER) as moment:
        assert owner.accepts_assessment(moment)
    copy_rows(recent.db, table, 1, one)
    with recent.moment(READER) as moment:
        assert not owner.accepts_assessment(moment)
    assert refused(lambda: owner.detect_with_disposition(pair[1], pair[0], OPERATOR, request_id='next')) == reason


@pytest.mark.parametrize('table, fill, one, reason', [
    ('monitoring_semantic_assessments', 4998, "jsonb_build_object('id',gen_random_uuid(),'assessment_digest',gen_random_uuid()::text,'operation_id',NULL)",
     'monitoring_semantic_assessment_limit'),
    ('monitoring_semantic_requests', 19_998, "jsonb_build_object('request_id',gen_random_uuid()::text)", 'monitoring_semantic_request_limit')])
def test_e134_the_controversy_limits_stop_the_offer_and_the_command_together(recent, pair, table, fill, one, reason):
    owner, _, model = semantic(recent, LIVE_CONTROVERSY)
    owner.detect(pair[1], OPERATOR, request_id='first')
    copy_rows(recent.db, table, fill, one)
    with recent.moment(READER) as moment:
        assert owner.accepts_assessment(moment)
    copy_rows(recent.db, table, 1, one)
    with recent.moment(READER) as moment:
        assert not owner.accepts_assessment(moment)
    calls = len(model.calls)
    assert refused(lambda: owner.detect_with_disposition(pair[0], OPERATOR, request_id='next')) == reason and len(model.calls) == calls


# --- History pages ---------------------------------------------------------------------------

def follow(owner, *, topic=None, limit=50):
    ids, sizes, counts, before = [], [], set(), None
    with owner.recent.moment(READER) as moment:
        key = topic and moment.topic(topic)['id']
        while True:
            rows, count = owner.page(moment, topic=key, before=before, limit=limit)
            counts.add(count)
            if not rows:
                return ids, sizes, counts
            ids += [row['assessment_id'] for row in rows]
            sizes.append(len(rows))
            before = (rows[-1]['position'], rows[-1]['assessment_id'])


def test_e19_e156_the_history_pages_hold_each_assessment_one_time_in_descending_id_order(recent, pair):
    owner = volume(recent)
    owner.detect(pair[1], pair[0], OPERATOR, request_id='first')
    copy_rows(recent.db, 'monitoring_volume_assessments', 119, "jsonb_build_object('id',gen_random_uuid(),'pair_digest',gen_random_uuid()::text)")
    ids, sizes, counts = follow(owner)
    assert sizes == [50, 50, 20] and counts == {120}
    assert ids == sorted(ids, reverse=True) and len(set(ids)) == 120
    assert len(owner.history(READER)) == 100


def test_e138_the_topic_filter_reads_the_topic_of_the_detection_window(recent, pair):
    recent.configure('serum', SETTINGS, OPERATOR, expected_version=0, request_id='serum')
    serum = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2, first=500), topic_key='serum')
    owner = volume(recent)
    crossed = owner.detect(pair[1], serum, OPERATOR, request_id='a')
    same = owner.detect(pair[1], pair[1], OPERATOR, request_id='b')
    later = owner.detect(pair[0], pair[1], OPERATOR, request_id='c')
    assert crossed['limitations'] == ['collection_saturated', 'topic_incomparable']
    assert same['limitations'] == ['collection_saturated', 'native_publication_incomparable', 'windows_incomparable']
    assert later['limitations'] == ['collection_saturated', 'windows_incomparable']
    assert [row['outcome'] for row in (crossed, same, later)] == ['not_assessable'] * 3
    ids, _, counts = follow(owner, topic='cushion', limit=2)
    assert set(ids) == {row['assessment_id'] for row in (crossed, same, later)} and len(ids) == 3 and counts == {3}
    assert follow(owner, topic='serum') == ([], [], {0})


def test_e10_the_filter_applies_before_the_page_limit(recent, pair):
    recent.configure('serum', SETTINGS, OPERATOR, expected_version=0, request_id='serum')
    owner, _, _ = semantic(recent, LIVE_CONTROVERSY)
    third = save_live_window(recent, OPERATOR, '2026-10-28T09:00:00Z')
    old = [owner.detect(window, OPERATOR, request_id=window)['assessment_id'] for window in (*pair, third)]
    recent.clock.advance(minutes=1)
    for end in ('2026-10-28T07:00:00Z', '2026-10-28T08:00:00Z', '2026-10-28T09:00:00Z'):
        window = save_live_window(recent, OPERATOR, end, topic_key='serum')
        owner.detect(window, OPERATOR, request_id=window)
    ids, sizes, counts = follow(owner, topic='cushion', limit=2)
    assert sizes == [2, 1] and counts == {3} and set(ids) == set(old)
    assert follow(owner)[2] == {6}


# --- Damaged stored values -------------------------------------------------------------------

@pytest.mark.parametrize('damage', DAMAGES, ids=NAMES)
def test_e38_a_damaged_volume_method_is_an_unsupported_version(recent, pair, damage):
    owner = volume(recent)
    saved = owner.detect(pair[1], pair[0], OPERATOR, request_id='one')
    set_stored(recent.db, 'monitoring_volume_assessments', 'method', damage, {'id': saved['assessment_id']})
    row, _ = reopen(owner, saved['assessment_id'])
    assert (row['outcome'], row['comparison'], row['current_support']) == ('significant_change', None, 'unavailable')
    assert row['limitations'] == ['collection_saturated', 'method_version_unsupported']
    assert (row['alert_id'], row['notification_id'], row['recorded_at']) == (saved['alert_id'], saved['notification_id'], saved['recorded_at'])


@pytest.mark.parametrize('damage', DAMAGES[1:] + ['{}', '[1]'], ids=[*NAMES[1:], 'object', 'number_item'])
def test_e38_damaged_volume_limitations_damage_only_their_field(recent, pair, damage):
    owner = volume(recent)
    saved = owner.detect(pair[1], pair[0], OPERATOR, request_id='one')
    assert saved['limitations'] == ['collection_saturated']
    set_stored(recent.db, 'monitoring_volume_assessments', 'limitations', damage, {'id': saved['assessment_id']})
    row, _ = reopen(owner, saved['assessment_id'])
    assert row['limitations'] is DAMAGED
    assert {k: v for k, v in row.items() if k != 'limitations'} == {k: v for k, v in saved.items() if k != 'limitations'}


@pytest.mark.parametrize('column', ['coverage', 'acquisition'])
@pytest.mark.parametrize('damage', DAMAGES, ids=NAMES)
def test_e38_a_damaged_window_withholds_the_counts_and_adds_no_false_limitation(recent, pair, column, damage):
    owner = volume(recent)
    saved = owner.detect(pair[1], pair[0], OPERATOR, request_id='one')
    set_stored(recent.db, 'monitoring_windows', column, damage, {'id': pair[1]})
    row, _ = reopen(owner, saved['assessment_id'])
    assert row['comparison'] is None and row['limitations'] == ['collection_saturated'] and row['current_support'] == 'available'
    before = digest(recent.db)
    with pytest.raises(Exception) as raised:
        owner.detect_with_disposition(pair[1], None, OPERATOR, request_id='new')
    assert type(raised.value).__name__ == 'StateUnreadable' and digest(recent.db) == before


@pytest.fixture
def finding(recent, pair):
    owner, _, model = semantic(recent, LIVE_CONTROVERSY)
    model.output = positions(2, 2)
    return owner, owner.detect(pair[1], OPERATOR, request_id='one')


@pytest.mark.parametrize('column', ['coverage', 'acquisition'])
@pytest.mark.parametrize('damage', DAMAGES, ids=NAMES)
def test_e38_a_damaged_window_never_purges_the_judgments(recent, pair, finding, column, damage):
    owner, saved = finding
    with recent.db.connect() as connection:
        stored = connection.execute(sql.SQL('SELECT {}::text AS t FROM monitoring_windows WHERE id=%s').format(sql.Identifier(column)), (pair[1],)).fetchone()['t']
    before = digest(recent.db, without=('monitoring_windows',))
    set_stored(recent.db, 'monitoring_windows', column, damage, {'id': pair[1]})
    row, _ = reopen(owner, saved['assessment_id'])
    assert (row['usable'], row['judgments'], row['current_support'], row['support_purged']) == (False, [], 'unavailable', False)
    assert digest(recent.db, without=('monitoring_windows',)) == before
    set_stored(recent.db, 'monitoring_windows', column, stored, {'id': pair[1]})
    assert reopen(owner, saved['assessment_id'])[0] == saved


def test_e40_a_damaged_policy_withholds_and_a_revoked_policy_purges(recent, finding):
    owner, saved = finding
    set_stored(recent.db, 'monitoring_source_policies', 'document', '["damaged"]', {'context_id': 'offline-x'})
    row, _ = reopen(owner, saved['assessment_id'])
    assert (row['usable'], row['judgments'], row['support_purged']) == (False, [], False)
    set_stored(recent.db, 'monitoring_source_policies', 'document', json.dumps(POLICY), {'context_id': 'offline-x'})
    assert reopen(owner, saved['assessment_id'])[0] == saved
    recent.set_policy({**POLICY, 'can_process': False}, OPERATOR, expected_version=1)
    row, _ = reopen(owner, saved['assessment_id'])
    assert (row['usable'], row['judgments'], row['support_purged']) == (False, [], True)


def test_e41_a_judgment_that_does_not_fit_the_inputs_damages_only_itself(recent, finding):
    owner, saved = finding
    with recent.db.connect() as connection:
        stored = connection.execute('SELECT judgments FROM monitoring_semantic_assessments').fetchone()['judgments']
    assert len(stored) == 10
    stored[0]['observation_id'] = '11111111-1111-4111-8111-111111111111'
    stored[1]['end'] = 10_000
    stored[2] = 'x'
    set_stored(recent.db, 'monitoring_semantic_assessments', 'judgments', json.dumps(stored), {'id': saved['assessment_id']})
    row, _ = reopen(owner, saved['assessment_id'])
    assert row['judgments'][:3] == [DAMAGED, DAMAGED, DAMAGED] and row['judgments'][3:] == saved['judgments'][3:]


@pytest.mark.parametrize('column, field', [('configuration', 'configuration'), ('usage', 'usage'), ('limitations', 'limitations'), ('judgments', 'judgments')])
def test_e38_a_damaged_controversy_document_damages_only_its_field(recent, finding, column, field):
    owner, saved = finding
    set_stored(recent.db, 'monitoring_semantic_assessments', column, TAMPER_VALUES['depth_5000'], {'id': saved['assessment_id']})
    row, _ = reopen(owner, saved['assessment_id'])
    assert row[field] is DAMAGED or row[field] != saved[field]
    assert {k: v for k, v in row.items() if k != field} == {k: v for k, v in saved.items() if k != field}


# --- Validity and registries -----------------------------------------------------------------

def test_ac6_the_validity_covers_each_capture_of_each_window_of_the_assessment(recent, pair):
    owner = volume(recent)
    saved = owner.detect(pair[1], pair[0], OPERATOR, request_id='one')
    _, first = reopen(owner, saved['assessment_id'])
    assert len(first['expiries']) == 12
    recent.withdraw('1', OPERATOR)
    row, second = reopen(owner, saved['assessment_id'])
    assert row['current_support'] == 'unavailable' and row['comparison'] is None
    assert len(second['expiries']) == 11 and second['frontier'] != first['frontier']


def test_ac16_the_registries_hold_the_installed_strings():
    assert {'significant_change', 'no_change', 'not_assessable'} == volume_codes.VOLUME_OUTCOMES
    assert {
        'baseline_below_minimum', 'baseline_missing', 'cadence_minutes_incomparable', 'collection_incomplete', 'collection_saturated',
        'max_records_incomparable', 'max_records_unrecorded', 'method_version_unsupported', 'native_publication_incomparable',
        'query_incomparable', 'route_incomparable', 'route_unrecorded', 'sampling_incomparable', 'sampling_unrecorded',
        'source_policy_id_incomparable', 'source_support_unavailable', 'synthetic_incomparable', 'synthetic_unrecorded',
        'topic_incomparable', 'version_incomparable', 'version_unrecorded', 'windows_incomparable'} == volume_codes.VOLUME_LIMITATIONS
    assert {'possible_controversy', 'no_signal', 'not_assessable'} == controversy_codes.CONTROVERSY_OUTCOMES
    assert {'blocked', 'in_progress', 'incomplete', 'invalid', 'meter_failure', 'not_assessable',
                                                      'stale', 'succeeded', 'transport_uncertain'} == controversy_codes.CONTROVERSY_STATUSES
    assert len(controversy_codes.CONTROVERSY_LIMITATIONS) == 15


# --- One damaged receipt number (S19 rule: unrecorded) ----------------------------------------

@pytest.mark.parametrize('name, number', [('elapsed_seconds', TAMPER_VALUES['digits_5000']), ('elapsed_seconds', '1e400'), ('returned_records', TAMPER_VALUES['digits_5000'])])
def test_ac5_one_damaged_receipt_number_is_unrecorded_and_does_not_stop_an_assessment(recent, pair, name, number):
    with recent.db.connect() as connection:
        # The producer of the window is `save_live_window` (`pair`); the damaged number is made by the test.
        connection.execute('UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,%s,%s::jsonb) WHERE id=%s', ([name], number, pair[1]))
    saved = volume(recent).detect(pair[1], pair[0], OPERATOR, request_id='one')
    assert (saved['outcome'], saved['limitations'], saved['comparison']) == ('not_assessable', ['collection_incomplete'], None)
    owner, _, model = semantic(recent, LIVE_CONTROVERSY)
    judged = owner.detect(pair[1], OPERATOR, request_id='one')
    assert (judged['status'], judged['outcome'], judged['reason']) == ('not_assessable', 'not_assessable', 'collection_incomplete')
    assert model.calls == [] and judged['current_support'] == 'available' and judged['support_purged'] is False


def test_ac7_a_receipt_number_damaged_after_a_finding_purges_no_judgment(recent, pair):
    owner, _, model = semantic(recent, LIVE_CONTROVERSY)
    model.output = positions(2, 2)
    saved = owner.detect(pair[1], OPERATOR, request_id='one')
    receipt = json.dumps(recent.read_window(pair[1], READER)['acquisition'])
    with recent.db.connect() as connection:
        # The producer of the window is `save_live_window` (`pair`); the damaged number is made by the test.
        connection.execute("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{elapsed_seconds}',%s::jsonb) WHERE id=%s", (TAMPER_VALUES['digits_5000'], pair[1]))
    found = owner.read_assessment(saved['assessment_id'], READER)
    assert (found['usable'], found['judgments'], found['support_purged']) == (False, [], False)
    set_stored(recent.db, 'monitoring_windows', 'acquisition', receipt, {'id': pair[1]})
    assert owner.read_assessment(saved['assessment_id'], READER) == saved

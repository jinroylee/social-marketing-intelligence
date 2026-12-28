"""S24 semantic shift owner: requests, limits, reads, loss, damage, history points and notifications (AC2, AC3, AC7 to AC9, AC12).

Real PostgreSQL and the counted local `Model`. A test that changes a stored row with SQL names the
producer of that row in a comment; the read is the public owner read in a recent snapshot.
"""

from dataclasses import replace

import json
from datetime import timedelta

import pytest
from psycopg import sql

from s24_support import (AUTOMATION, Post, text, D, G_BASELINE, G_DETECTION, SECOND_OPERATOR, TABLES, Shift, controversy, digest_tables, route,
                         seed_assessments, seed_requests, shift)
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.stored_json import DAMAGED
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.recent.rules import StateUnreadable
from smi_monitoring.semantic.shift import LIVE_PAGE, V1, SemanticShift, SemanticShiftDefinition
from edge_cases.hostile import TAMPER_VALUES
from smi_runtime import codes as runtime_codes
from test_recent_monitoring import OPERATOR, POLICY, READER, campaigns, monitoring, no_external_io as recent_no_external_io
from test_semantic_alerts import Model

no_external_io = recent_no_external_io
__all__ = ['campaigns', 'monitoring']
LOST = 'Retained semantic shift X alert. Current derived finding unavailable; original input support was lost.'
UNREADABLE = 'Retained semantic shift X alert. Current derived finding cannot be read.'
SYNTHETIC = ('Synthetic sample: provisional coded negative share increased from 25% (2/8 posts) to 62.5% (5/8 posts). '
             'Not verified public opinion. Market coverage is unknown.')


@pytest.fixture
def env(stack, tmp_path):
    return Shift(stack, tmp_path)


def saved(env, **options):
    """Fixture G assessed with request `r1`; return `(owner, model, B, W, result)`."""
    b, w = env.fixture_g()
    owner, _, model = env.owner(**options)
    model.output = env.output()
    return owner, model, b, w, owner.assess(w, b, OPERATOR, request_id='r1')


def refused(call, code):
    with pytest.raises(EvidenceError) as raised:
        call()
    assert raised.value.code == code


# AC2 and AC3: actor, requests, duplicates and limits.

@pytest.mark.parametrize('actor', [READER, AUTOMATION, SECOND_OPERATOR.__class__('local', 'not-an-operator', 'human')])
def test_e56_only_an_operator_assesses(env, actor):
    b, w = env.fixture_g()
    owner, _, model = env.owner()
    before = digest_tables(env.db)
    refused(lambda: owner.assess(w, b, actor, request_id='r'), 'monitoring_operator_required')
    assert digest_tables(env.db) == before and len(model.calls) == 0


def test_e113_each_refusal_keeps_every_table(env):
    b, w = env.fixture_g()
    owner, _, model = env.owner()
    unconfigured = SemanticShift(env.recent)
    before = digest_tables(env.db)
    assert set(TABLES) <= set(before) and 'cost_operations' in before and 'recent_x_observations' in before
    refused(lambda: unconfigured.assess(w, b, OPERATOR, request_id='r'), 'semantic_shift_definition_unconfigured')
    refused(lambda: owner.assess(w, b, OPERATOR, request_id=''), 'invalid_semantic_request')
    refused(lambda: owner.assess('not-a-uuid', b, OPERATOR, request_id='r'), 'invalid_monitoring_window_id')
    refused(lambda: owner.assess('00000000-0000-4000-8000-000000000000', b, OPERATOR, request_id='r'), 'monitoring_window_not_found')
    refused(lambda: SemanticShift(env.recent, definition=D).assess(w, b, OPERATOR, request_id='r'), 'model_route_unavailable')
    assert digest_tables(env.db) == before and len(model.calls) == 0


def test_e51_request_conflicts(env):
    owner, model, b, w, first = saved(env)
    again = owner.assess_with_disposition(w, b, OPERATOR, request_id='r1')
    assert again['status'] == 'duplicate' and again['assessment']['assessment_id'] == first['assessment_id']
    changed, _, other = env.owner(definition=replace(D, minimum_change_points=38))
    before = env.table_rows()
    for call in (lambda: owner.assess(w, None, OPERATOR, request_id='r1'),
                 lambda: owner.assess(w, b, SECOND_OPERATOR, request_id='r1'),
                 lambda: changed.assess(w, b, OPERATOR, request_id='r1')):
        refused(call, 'semantic_request_conflict')
    assert env.table_rows() == before and len(model.calls) == 1 and len(other.calls) == 0


@pytest.mark.parametrize('change', ['withdrawn', 'damaged', 'no model'])
def test_e52_a_repeated_request_returns_the_saved_assessment(env, change):
    owner, model, b, w, first = saved(env)
    if change == 'withdrawn':
        env.recent.withdraw('101', OPERATOR)
    elif change == 'damaged':
        # The producer of the capture row is `RecentMonitoring.poll`.
        env.sql("UPDATE recent_x_observations SET native_id='abc' WHERE id=%s", env.members(w)[0]['observation_id'])
    else:
        owner.model_transport = None
    again = owner.assess_with_disposition(w, b, OPERATOR, request_id='r1')
    assert again['status'] == 'duplicate' and again['assessment']['assessment_id'] == first['assessment_id'] and len(model.calls) == 1


def test_e52_a_new_request_for_a_saved_pair_runs_after_the_model_is_gone(env):
    owner, model, b, w, first = saved(env)
    owner.model_transport = None
    again = owner.assess_with_disposition(w, b, OPERATOR, request_id='r2')
    assert again['status'] == 'duplicate' and again['assessment']['assessment_id'] == first['assessment_id']
    assert env.table_rows()['monitoring_semantic_shift_requests'] == 2


def test_e55_the_assessment_limit(env):
    owner, model, b, w, first = saved(env)
    # The producer of the copied row is `SemanticShift.assess`; 4,999 copies make 5,000 rows.
    seed_assessments(env.db, 4999)
    with env.db.connect() as connection:
        assert owner.accepts_assessment(env.recent.snapshot(connection)) is False
    before = env.table_rows()
    refused(lambda: owner.assess(w, None, OPERATOR, request_id='new'), 'monitoring_semantic_assessment_limit')
    assert env.table_rows() == before and before['monitoring_semantic_shift_assessments'] == 5000 and len(model.calls) == 1


def test_e55_the_request_limit(env):
    owner, model, b, w, first = saved(env)
    # The producer of the copied row is `SemanticShift.assess`; 19,999 copies make 20,000 rows.
    seed_requests(env.db, 19999)
    with env.db.connect() as connection:
        assert owner.accepts_assessment(env.recent.snapshot(connection)) is False
    before = env.table_rows()
    refused(lambda: owner.assess(w, None, OPERATOR, request_id='new'), 'monitoring_semantic_request_limit')
    assert env.table_rows() == before and before['monitoring_semantic_shift_requests'] == 20000 and len(model.calls) == 1


def test_e55_the_rows_of_the_controversy_owner_do_not_count(env):
    owner, model, b, w, first = saved(env)
    # The producer of the copied row is `SemanticShift.assess`; 4,998 copies make 4,999 rows.
    seed_assessments(env.db, 4998)
    controversy(env.recent).detect(w, OPERATOR, request_id='controversy')
    assert env.rows('SELECT count(*) AS n FROM monitoring_semantic_assessments')[0]['n'] == 1
    with env.db.connect() as connection:
        assert owner.accepts_assessment(env.recent.snapshot(connection)) is True
    assert owner.assess(w, None, OPERATOR, request_id='new')['status'] == 'succeeded'
    assert env.table_rows()['monitoring_semantic_shift_assessments'] == 5000


# AC3: schema and absent tables.

def test_migrate_twice_keeps_rows(env):
    owner, _, b, w, first = saved(env)
    owner.migrate()
    owner.migrate()
    assert env.table_rows() == {'monitoring_semantic_shift_assessments': 1, 'monitoring_semantic_shift_requests': 1, 'monitoring_semantic_shift_alerts': 1}
    assert env.read(owner, first['assessment_id']) == first


def test_monitoring_store_migrate_installs_the_tables(monitoring):
    """The shared fixture runs `MonitoringStore.migrate` twice; the three shift tables exist and are empty."""
    store, _ = monitoring
    with store.db.connect() as connection:
        counts = [connection.execute(sql.SQL('SELECT count(*) AS n FROM {}').format(sql.Identifier(table))).fetchone()['n'] for table in TABLES]
    assert counts == [0, 0, 0]


def test_absent_tables_read_as_empty_and_no_read_runs_ddl(env):
    b, w = env.fixture_g()
    owner = SemanticShift(env.recent, definition=D, model_route=route(), model_transport=Model(), model_credential='k')
    with env.db.connect() as connection:
        moment = env.recent.snapshot(connection)
        assert owner.accepts_assessment(moment) is False
        assert owner.newest_for_windows(moment, [w]) == {}
        points = owner.points(moment, moment.topic('cushion'), (w,))
        assert len(points) == 1 and points[w]['reason'] == 'not_assessed'
        assert owner.page(moment) == ([], 0)
        assert owner.alert_assessment(connection, '00000000-0000-4000-8000-000000000000') is None
        refused(lambda: owner.assessment(moment, '00000000-0000-4000-8000-000000000000'), 'monitoring_semantic_assessment_not_found')
    assert owner.notifications(READER) == []
    refused(lambda: owner.read_alert('00000000-0000-4000-8000-000000000000', READER), 'monitoring_semantic_alert_not_found')
    assert env.table_rows() == {}


@pytest.mark.parametrize('version', [None, 'v9', 'coded-negative-share-shift-v2', 1])
def test_the_version_rule_raises_before_any_database_use(env, version):
    refused(lambda: SemanticShift(RecentMonitoring(None, 'local'), method_version=version), 'unsupported_semantic_shift_method_version')


def test_an_omitted_version_is_v1_and_a_definition_must_be_the_dataclass(env):
    assert SemanticShift(env.recent).method_version == V1
    assert SemanticShift(env.recent, method_version=LIVE_PAGE).method_version == LIVE_PAGE
    refused(lambda: SemanticShift(env.recent, definition={'minimum_resolved_posts': 5}), 'invalid_semantic_shift_definition')


def test_e57_the_runtime_components_are_the_base_components():
    assert runtime_codes.COMPONENTS == ('schedule', 'tasks', 'polling', 'volume', 'engagement', 'notifications', 'maintenance')


def test_e58_reads_make_no_call_and_no_operation(env):
    owner, model, b, w, first = saved(env)
    operations = env.operations()
    with env.db.connect() as connection:
        moment = env.recent.snapshot(connection)
        owner.assessment(moment, first['assessment_id'])
        owner.newest_for_windows(moment, [w, b])
        owner.points(moment, moment.topic('cushion'), (b, w))
        owner.page(moment)
        owner.accepts_assessment(moment)
    owner.notifications(READER)
    owner.read_alert(first['alert_id'], READER)
    assert len(model.calls) == 1 and env.operations() == operations


# AC7 to AC9: the read, the alert and the notification.

def test_reads_of_the_saved_pair(env):
    owner, _, b, w, first = saved(env)
    assert env.read(owner, first['assessment_id']) == first
    assert owner.read_alert(first['alert_id'], READER) == first
    with env.db.connect() as connection:
        assert owner.alert_assessment(connection, first['alert_id']) == first['assessment_id']
        assert owner.alert_assessment(connection, first['assessment_id']) is None
        moment = env.recent.snapshot(connection)
        rows, count = owner.page(moment)
        assert count == 1 and len(rows) == 1 and rows[0]['assessment_id'] == first['assessment_id']
    notices = owner.notifications(READER)
    assert len(notices) == 1
    assert notices[0] == {'notification_id': first['notification_id'], 'alert_id': first['alert_id'], 'kind': 'semantic_shift',
                          'created_at': '2026-10-28T07:00:01+00:00', 'href': '/monitoring/semantic-shift-alerts/' + first['alert_id'],
                          'message': SYNTHETIC, 'direction': 'increase', 'current_support': 'available'}
    refused(lambda: owner.read_alert('not-a-uuid', READER), 'monitoring_semantic_alert_not_found')
    other = SemanticShift(RecentMonitoring(env.db, 'other-workspace'))
    refused(lambda: other.read_alert(first['alert_id'], READER.__class__('other-workspace', 'reader', 'human')), 'monitoring_semantic_alert_not_found')


def test_a_decrease_uses_the_word_decreased(env):
    b, w = env.fixture_g(baseline=G_DETECTION, detection=G_BASELINE)
    owner, _, model = env.owner()
    model.output = env.output()
    owner.assess(w, b, OPERATOR, request_id='r')
    notices = owner.notifications(READER)
    assert len(notices) == 1
    assert notices[0]['message'] == ('Synthetic sample: provisional coded negative share decreased from 62.5% (5/8 posts) to 25% (2/8 posts). '
                                     'Not verified public opinion. Market coverage is unknown.')
    assert notices[0]['direction'] == 'decrease'


@pytest.mark.parametrize('withdrawn', ['110', '10'])
def test_e59_e60_a_withdrawn_post_clears_the_judgments(env, withdrawn):
    owner, model, b, w, first = saved(env)
    env.recent.withdraw(withdrawn, OPERATOR)  # Post 110 of W and post 10 of B are `unresolved`.
    read = env.read(owner, first['assessment_id'])
    assert (read['usable'], read['judgments'], read['coding'], read['support_purged']) == (False, [], {'baseline': None, 'detection': None}, True)
    assert (read['outcome'], read['current_support'], read['comparison']['state']) == ('possible_semantic_shift', 'unavailable', 'withheld')
    assert 'semantic_input_support_unavailable' in read['limitations']
    assert env.stored(first['assessment_id'])['judgments'] == [] and env.stored(first['assessment_id'])['support_purged'] is True
    notices = owner.notifications(READER)
    assert len(notices) == 1 and (notices[0]['message'], notices[0]['direction']) == (LOST, None)
    point = env.points(owner, [w])[w]
    assert (point['value'], point['reason'], point['assessment_id']) == (None, 'support_unavailable', first['assessment_id'])


@pytest.mark.parametrize('change', ['display', 'retention'])
def test_e61_judgments_stay_cleared_after_the_permission_returns(env, change):
    owner, model, b, w, first = saved(env)
    if change == 'display':
        env.recent.set_policy({**POLICY, 'can_display': False}, OPERATOR, expected_version=1)
        assert env.read(owner, first['assessment_id'])['support_purged'] is True
        env.recent.set_policy(POLICY, OPERATOR, expected_version=2)
    else:
        env.clock.at += timedelta(hours=721)
        assert env.read(owner, first['assessment_id'])['support_purged'] is True
    read = env.read(owner, first['assessment_id'])
    assert (read['judgments'], read['support_purged'], read['usable']) == ([], True, False)


@pytest.mark.parametrize('value', ['7', '{}', '[true]', 'angry', 'digits', 'depth'])
def test_e63_damaged_stored_judgments(env, value):
    owner, model, b, w, first = saved(env)
    stored = env.stored(first['assessment_id'])['judgments']
    if value == 'angry':
        text = json.dumps([{**stored[0], 'code': 'angry'}, *stored[1:]])
    elif value == 'digits':
        text = json.dumps([{**stored[0], 'end': 0}, *stored[1:]]).replace('"end": 0', '"end": ' + TAMPER_VALUES['digits_5000'], 1)
    elif value == 'depth':
        text = TAMPER_VALUES['depth_5000']
    else:
        text = value
    # The producer of the `judgments` value is `SemanticShift` finalization.
    env.sql('UPDATE monitoring_semantic_shift_assessments SET judgments=%s::jsonb WHERE id=%s', text, first['assessment_id'])
    read = env.read(owner, first['assessment_id'])
    assert read['usable'] is False and read['coding'] == {'baseline': None, 'detection': None}
    assert read['support_purged'] is False and read['comparison']['state'] == 'withheld'
    # A 5,000-digit integer fails the decoding of the whole stored value, so the marker takes the place of the list.
    if value in ('7', '{}', 'depth', 'digits'):
        assert read['judgments'] is DAMAGED
    else:
        assert isinstance(read['judgments'], list) and len(read['judgments']) == (1 if value == '[true]' else 20) and value in ('[true]', 'angry')
        assert DAMAGED in read['judgments']
    assert env.rows('SELECT judgments::text AS t FROM monitoring_semantic_shift_assessments')[0]['t'] != '[]'
    notices = owner.notifications(READER)
    assert len(notices) == 1 and notices[0]['message'] == UNREADABLE and notices[0]['direction'] is None


@pytest.mark.parametrize('column', ['method', 'configuration', 'validation', 'limitations', 'usage'])
@pytest.mark.parametrize('value', ['true', '"x"', '1e400', 'digits_5000', 'depth_5000'])
def test_e64_damaged_stored_documents(env, column, value):
    owner, model, b, w, first = saved(env)
    text = TAMPER_VALUES.get(value, value)
    # The producer of the column is `SemanticShift.assess` or its finalization.
    env.sql(sql.SQL('UPDATE monitoring_semantic_shift_assessments SET {}=%s::jsonb WHERE id=%s').format(sql.Identifier(column)), text, first['assessment_id'])
    read = env.read(owner, first['assessment_id'])
    assert read[column] is DAMAGED or (column == 'method' and read['method'] is DAMAGED)
    point = env.points(owner, [w])[w]
    assert point['reason'] in (None, 'assessment_not_usable')
    if column == 'method':
        assert read['usable'] is False and point['reason'] == 'assessment_not_usable'


def test_e65_unreadable_time_outcome_version_and_definition(env):
    owner, model, b, w, first = saved(env)
    identity = first['assessment_id']
    # The producer of each value is `SemanticShift.assess` or its finalization.
    env.sql("UPDATE monitoring_semantic_shift_assessments SET recorded_at='infinity' WHERE id=%s", identity)
    read = env.read(owner, identity)
    assert read['recorded_at'] is DAMAGED or isinstance(read['recorded_at'], str) and 'unreadable' in read['recorded_at']
    env.sql("UPDATE monitoring_semantic_shift_assessments SET recorded_at=now(),outcome='future' WHERE id=%s", identity)
    read = env.read(owner, identity)
    assert read['comparison']['state'] == 'withheld'
    assert owner.notifications(READER)[0]['message'] == UNREADABLE
    env.sql("UPDATE monitoring_semantic_shift_assessments SET outcome='possible_semantic_shift',method=jsonb_set(method,'{version}','\"v9\"') WHERE id=%s", identity)
    read = env.read(owner, identity)
    assert read['usable'] is False and 'method_version_unsupported' in read['limitations'] and read['comparison']['state'] == 'withheld'
    assert env.points(owner, [w])[w]['reason'] == 'not_assessed'
    env.sql("UPDATE monitoring_semantic_shift_assessments SET method=jsonb_set(jsonb_set(method,'{version}','\"coded-negative-share-shift-v1\"'),"
            "'{definition,minimum_change_points}','\"20\"') WHERE id=%s", identity)
    assert env.read(owner, identity)['usable'] is False
    assert env.points(owner, [w])[w]['reason'] == 'assessment_not_usable'


def test_e66_a_damaged_member_time_refuses_a_new_claim_and_purges_nothing(env):
    owner, model, b, w, first = saved(env)
    # The producer of the capture row is `RecentMonitoring.poll`.
    env.sql("UPDATE recent_x_observations SET published_at='9999-12-31T23:59:59-05:00' WHERE id=%s", env.members(b)[0]['observation_id'])
    other, _, other_model = env.owner(max_output_tokens=9000)
    before = env.table_rows()
    with pytest.raises(StateUnreadable):
        other.assess(w, b, OPERATOR, request_id='new')
    assert env.table_rows() == before and len(other_model.calls) == 0
    read = env.read(owner, first['assessment_id'])
    assert (read['usable'], read['support_purged']) == (False, False)
    assert len(env.stored(first['assessment_id'])['judgments']) == 20


# AC12: the history point.

def test_e139a_a_newer_pair_with_lost_support_gives_the_point(env):
    b, w = env.fixture_g()
    owner, _, model = env.owner()
    model.output = env.output()
    snapshot = owner.assess(w, None, OPERATOR, request_id='a0')
    env.clock.at += timedelta(seconds=5)  # A1 is newer than A0; with one time the greatest ID decides.
    pair = owner.assess(w, b, OPERATOR, request_id='a1')
    env.recent.withdraw('10', OPERATOR)
    point = env.points(owner, [w])[w]
    assert snapshot['usable'] is True
    assert (point['value'], point['reason'], point['assessment_id']) == (None, 'support_unavailable', pair['assessment_id'])


def test_e139b_an_older_pair_with_lost_support_does_not_hide_a_newer_snapshot(env):
    b, w = env.fixture_g()
    owner, _, model = env.owner()
    model.output = env.output()
    owner.assess(w, b, OPERATOR, request_id='a1')
    env.clock.at += timedelta(seconds=5)
    snapshot = owner.assess(w, None, OPERATOR, request_id='a0')
    env.recent.withdraw('10', OPERATOR)
    point = env.points(owner, [w])[w]
    assert (point['value'], point['numerator'], point['denominator'], point['assessment_id']) == (62.5, 5, 8, snapshot['assessment_id'])
    assert point['comparison'] == {'state': 'not_assessed', 'outcome': None, 'assessment_id': snapshot['assessment_id'], 'baseline_window_id': None}


def test_e139c_a_newer_blocked_assessment_does_not_hide_a_usable_one(env):
    b, w = env.fixture_g()
    owner, _, model = env.owner()
    model.output = env.output()
    snapshot = owner.assess(w, None, OPERATOR, request_id='a0')
    env.clock.at += timedelta(seconds=5)
    blocked = SemanticShift(env.recent, definition=D, model_route=replace(route(), scope_id='no-such-scope'), model_transport=Model(),
                            model_credential='k').assess(w, None, OPERATOR, request_id='a2')
    assert blocked['status'] == 'blocked'
    point = env.points(owner, [w])[w]
    assert (point['value'], point['assessment_id']) == (62.5, snapshot['assessment_id'])
    assert len(point['support_ids']) == 10


def test_points_of_a_pair_and_of_an_unassessed_window(env):
    owner, _, b, w, first = saved(env)
    points = env.points(owner, [b, w])
    assert len(points) == 2
    assert points[b] == {'value': None, 'unit': 'percent', 'bound': None, 'numerator': None, 'denominator': None, 'support_ids': [],
                         'measurement_age_seconds': None, 'reason': 'not_assessed', 'assessment_id': None,
                         'comparison': {'state': 'not_assessed', 'outcome': None, 'assessment_id': None, 'baseline_window_id': None}}
    assert points[w] == {'value': 62.5, 'unit': 'percent', 'bound': 'exact', 'numerator': 5, 'denominator': 8,
                         'support_ids': [m['observation_id'] for m in env.members(w)], 'measurement_age_seconds': None, 'reason': None,
                         'assessment_id': first['assessment_id'],
                         'comparison': {'state': 'available', 'outcome': 'possible_semantic_shift', 'assessment_id': first['assessment_id'], 'baseline_window_id': b}}
    assert len(points[w]['support_ids']) == 10
    assert SemanticShift(env.recent).points is not None
    with env.db.connect() as connection:
        moment = env.recent.snapshot(connection)
        assert SemanticShift(env.recent).points(moment, moment.topic('cushion'), (w,)) == {}


def test_e140_each_owner_reads_the_points_of_its_version(env):
    b, w = env.fixture_g()
    first, _, model = env.owner(version=V1)
    model.output = env.output()
    v1 = first.assess(w, b, OPERATOR, request_id='v1')
    live_owner, _, _ = env.owner(version=LIVE_PAGE)
    assert env.points(live_owner, [w])[w]['reason'] == 'not_assessed'
    live_owner.model_transport = model
    live = live_owner.assess(w, b, OPERATOR, request_id='live')
    assert env.points(first, [w])[w]['assessment_id'] == v1['assessment_id']
    assert env.points(live_owner, [w])[w]['assessment_id'] == live['assessment_id']


def test_e140_a_v1_owner_with_only_a_live_page_assessment_reads_not_assessed(env):
    b, w = env.fixture_g()
    live_owner, _, model = env.owner(version=LIVE_PAGE)
    model.output = env.output()
    live = live_owner.assess(w, b, OPERATOR, request_id='live')
    assert live['status'] == 'succeeded'
    v1_owner, _, _ = env.owner(version=V1)
    points = env.points(v1_owner, [b, w])
    assert len(points) == 2
    assert (points[w]['value'], points[w]['reason'], points[w]['assessment_id']) == (None, 'not_assessed', None)
    assert env.points(live_owner, [w])[w]['value'] == 62.5


@pytest.mark.parametrize('statement, reason', [
    ("method='true'::jsonb", 'assessment_not_usable'),
    ("method=jsonb_set(method,'{definition}','{}')", 'assessment_not_usable'),
    ("method=jsonb_set(method,'{definition,minimum_change_points}','\"20\"')", 'assessment_not_usable'),
    ("method=jsonb_set(method,'{definition,minimum_change_points}','21')", 'not_assessed'),
])
def test_e141_points_of_damaged_or_other_definitions(env, statement, reason):
    owner, _, b, w, first = saved(env)
    # The producer of the method document is `SemanticShift.assess`.
    env.sql(sql.SQL('UPDATE monitoring_semantic_shift_assessments SET ' + statement + ' WHERE id=%s'), first['assessment_id'])  # noqa: S608 - fixed test statements
    point = env.points(owner, [w])[w]
    assert (point['value'], point['reason']) == (None, reason)


@pytest.mark.parametrize('statement', [
    "detection_input_ids='{}'",
    "input_digest=NULL",
    "recorded_by=NULL",
    "status=NULL",
])
def test_e142_damaged_columns_give_markers_and_purge_nothing(env, statement):
    owner, _, b, w, first = saved(env)
    # The producer of the row is `SemanticShift.assess`; the test schema drops the NOT NULL constraint of the changed column.
    column = statement.split('=')[0]
    env.sql(sql.SQL('ALTER TABLE monitoring_semantic_shift_assessments ALTER COLUMN {} DROP NOT NULL').format(sql.Identifier(column)))
    env.sql(sql.SQL('UPDATE monitoring_semantic_shift_assessments SET ' + statement + ' WHERE id=%s'), first['assessment_id'])  # noqa: S608 - fixed test statements
    read = env.read(owner, first['assessment_id'])
    assert read['support_purged'] is False
    if column == 'recorded_by':
        assert read['recorded_by'] is None and read['usable'] is True
    else:
        assert read['usable'] is False
    assert len(env.stored(first['assessment_id'])['judgments']) == 20
    assert len(owner.notifications(READER)) == 1
    point = env.points(owner, [w])[w]
    # AC8 and AC12: a NULL `recorded_by` does not change the usable result; each other value is damage.
    assert (point['value'], point['reason']) == ((62.5, None) if column == 'recorded_by' else (None, 'assessment_not_usable'))


@pytest.mark.parametrize('zone, value', [('Asia/Seoul', '0001-01-01T00:00:00+05:00'), ('America/New_York', '9999-12-31T23:59:59-05:00')])
def test_e142_extreme_recorded_times(env, zone, value):
    owner, _, b, w, first = saved(env)
    # The session zone of the test connection does not change the stored instant; each read gives text or the marker.
    env.sql(f"SET TIME ZONE '{zone}'")
    # The producer of `recorded_at` is `SemanticShift.assess`.
    env.sql('UPDATE monitoring_semantic_shift_assessments SET recorded_at=%s WHERE id=%s', value, first['assessment_id'])
    read = env.read(owner, first['assessment_id'])
    assert read['support_purged'] is False
    # The instant is outside the range of a Python time, so the key holds the unreadable marker; the other values stay.
    assert read['recorded_at'] is DAMAGED and read['usable'] is True and len(read['judgments']) == 20
    assert len(owner.notifications(READER)) == 1
    assert env.points(owner, [w])[w]['value'] == 62.5


def stored_change(name, stored, inputs):
    if name == '19 of 20':
        return stored[1:]
    if name == 'one id two times':
        return [stored[0], stored[0], *stored[2:]]
    if name == 'w item in place of b item':
        baseline = {m['observation_id'] for m in inputs['baseline']}
        index = next(i for i, item in enumerate(stored) if item['observation_id'] in baseline)
        detection = next(item for item in stored if item['observation_id'] not in baseline)
        return [*stored[:index], detection, *stored[index + 1:]]
    raise AssertionError(name)


@pytest.mark.parametrize('name', ['19 of 20', 'one id two times', 'w item in place of b item'])
def test_e143_a_stored_list_that_fails_the_member_check(env, name):
    owner, _, b, w, first = saved(env)
    stored = env.stored(first['assessment_id'])['judgments']
    assert len(stored) == 20
    changed = stored_change(name, stored, {'baseline': env.members(b)})
    # The producer of the `judgments` value is `SemanticShift` finalization.
    env.sql('UPDATE monitoring_semantic_shift_assessments SET judgments=%s::jsonb WHERE id=%s', json.dumps(changed), first['assessment_id'])
    read = env.read(owner, first['assessment_id'])
    assert (read['judgments'], read['coding'], read['comparison']['state'], read['support_purged']) == (DAMAGED, {'baseline': None, 'detection': None}, 'withheld', False)
    assert owner.notifications(READER)[0]['message'] == UNREADABLE
    assert env.points(owner, [w])[w]['reason'] == 'assessment_not_usable'


def test_e143_two_captures_of_one_post_with_two_codes_or_languages(env):
    b = env.coded('06:00', G_BASELINE, first=1)
    w = env.window('07:00', [Post('101', capture='c-a'), Post('101', capture='c-b'), *[Post(str(n)) for n in range(102, 110)]])
    for native, code in zip(range(101, 110), G_DETECTION[:9], strict=True):
        env.plan[text(str(native))] = code
    owner, _, model = env.owner()
    model.output = env.output()
    first = owner.assess(w, b, OPERATOR, request_id='r')
    assert first['status'] == 'succeeded'
    captures = {m['observation_id'] for m in env.members(w) if m['native_id'] == '101'}
    assert len(captures) == 2
    stored = env.stored(first['assessment_id'])['judgments']
    assert len(stored) == 20
    index = max(i for i, item in enumerate(stored) if item['observation_id'] in captures)
    for change in ({'code': 'neutral', 'start': None, 'end': None}, {'language': 'ja'}):
        changed = [*stored[:index], {**stored[index], **change}, *stored[index + 1:]]
        # The producer of the `judgments` value is `SemanticShift` finalization.
        env.sql('UPDATE monitoring_semantic_shift_assessments SET judgments=%s::jsonb WHERE id=%s', json.dumps(changed), first['assessment_id'])
        read = env.read(owner, first['assessment_id'])
        assert (read['judgments'], read['coding'], read['support_purged']) == (DAMAGED, {'baseline': None, 'detection': None}, False)
        assert (read['comparison']['state'], read['usable']) == ('withheld', False)
        assert [notice['message'] for notice in owner.notifications(READER)] == [UNREADABLE]
        assert env.points(owner, [w])[w]['reason'] == 'assessment_not_usable'


@pytest.mark.parametrize('change, sentence', [
    ('v9', UNREADABLE), ('judgments', UNREADABLE), ('synthetic', UNREADABLE), ('member', UNREADABLE), ('withdrawn', LOST)])
def test_e144_the_inbox_sentence_of_each_state(env, change, sentence):
    owner, _, b, w, first = saved(env)
    if change == 'v9':
        env.sql("UPDATE monitoring_semantic_shift_assessments SET method=jsonb_set(method,'{version}','\"v9\"')")
    elif change == 'judgments':
        env.sql("UPDATE monitoring_semantic_shift_assessments SET judgments='7'::jsonb")
    elif change == 'synthetic':
        env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}','\"false\"') WHERE id=%s", w)
    elif change == 'member':
        env.sql("UPDATE recent_x_observations SET native_id='abc' WHERE id=%s", env.members(b)[0]['observation_id'])
    else:
        env.recent.withdraw('101', OPERATOR)
    # Each producer: the assessment row of `SemanticShift`, the window and capture rows of `RecentMonitoring.poll`.
    notices = owner.notifications(READER)
    assert len(notices) == 1 and (notices[0]['message'], notices[0]['direction']) == (sentence, None)


def test_e62_owner_part_the_withheld_state_is_stable_on_each_read(env):
    owner, _, b, w, first = saved(env)
    env.recent.withdraw('110', OPERATOR)
    reads = [env.read(owner, first['assessment_id']) for _ in range(3)]
    assert len(reads) == 3 and all(read['comparison']['state'] == 'withheld' and read['judgments'] == [] for read in reads)


def test_the_shift_factory_reuses_one_cost_scope(env):
    first = shift(env.recent)
    second = shift(env.recent)
    assert first[0].model_ready and second[0].model_ready


# S24-r1 C1: judgment damage of a pair gives `withheld` for every stored outcome (AC8, S24-G30).

NOT_ASSESSABLE_PAIRS = {
    'language_mix_incomparable': {'w_languages': ['ko'] * 8 + ['en'] * 2},
    'coded_sample_below_minimum': {'detection': ('negative', 'negative', 'positive', 'neutral', 'ambiguous')},
    'coding_unresolved_limit_exceeded': {'detection': ('negative',) * 5 + ('positive', 'neutral', 'ambiguous', 'unresolved', 'unresolved')},
}


def damaged_judgments(stored):
    """Each AC8 judgment damage of one stored list: one item missing, one ID two times, one code outside the set, and an object."""
    return {'missing': stored[1:], 'twice': [stored[0], stored[0], *stored[2:]], 'angry': [{**stored[0], 'code': 'angry'}, *stored[1:]], 'object': {}}


@pytest.mark.parametrize('limitation', list(NOT_ASSESSABLE_PAIRS))
def test_e143_damaged_judgments_of_a_not_assessable_pair_are_withheld(env, limitation):
    b, w = env.fixture_g(**NOT_ASSESSABLE_PAIRS[limitation])
    owner, _, model = env.owner()
    model.output = env.output()
    pair = owner.assess(w, b, OPERATOR, request_id='pair')
    assert (pair['status'], pair['outcome'], pair['usable']) == ('succeeded', 'not_assessable', True)
    assert limitation in pair['limitations'] and pair['comparison']['state'] == 'not_assessable'
    identity = pair['assessment_id']
    stored = env.stored(identity)['judgments']
    assert len(stored) == (15 if limitation == 'coded_sample_below_minimum' else 20)
    damages = damaged_judgments(stored)
    assert len(damages) == 4
    for name, value in damages.items():
        # The producer of the `judgments` value is `SemanticShift` finalization.
        env.sql('UPDATE monitoring_semantic_shift_assessments SET judgments=%s::jsonb WHERE id=%s', json.dumps(value), identity)
        read = env.read(owner, identity)
        assert (read['usable'], read['coding'], read['support_purged'], read['outcome'], read['status']) == (
            False, {'baseline': None, 'detection': None}, False, 'not_assessable', 'succeeded'), name
        assert read['comparison'] == {'state': 'withheld', 'baseline_window_id': b, 'change_points': None, 'direction': None}, name
        point = env.points(owner, [w])[w]
        assert (point['value'], point['reason']) == (None, 'assessment_not_usable'), name
        assert point['comparison'] == {'state': 'withheld', 'outcome': None, 'assessment_id': identity, 'baseline_window_id': b}, name
        assert owner.notifications(READER) == [], name
    # Control: the intact pair stays `not_assessable` (AC7).
    env.sql('UPDATE monitoring_semantic_shift_assessments SET judgments=%s::jsonb WHERE id=%s', json.dumps(stored), identity)
    read = env.read(owner, identity)
    assert (read['usable'], read['comparison']['state']) == (True, 'not_assessable')
    assert env.points(owner, [w])[w]['comparison'] == {'state': 'not_assessable', 'outcome': 'not_assessable', 'assessment_id': identity, 'baseline_window_id': b}
    # Control: an assessment with no baseline stays `not_assessed`, also with damaged judgments.
    snapshot = owner.assess(w, None, OPERATOR, request_id='snapshot')
    for value in damaged_judgments(env.stored(snapshot['assessment_id'])['judgments']).values():
        # The producer of the `judgments` value is `SemanticShift` finalization.
        env.sql('UPDATE monitoring_semantic_shift_assessments SET judgments=%s::jsonb WHERE id=%s', json.dumps(value), snapshot['assessment_id'])
        read = env.read(owner, snapshot['assessment_id'])
        assert (read['usable'], read['comparison']) == (False, {'state': 'not_assessed', 'baseline_window_id': None, 'change_points': None, 'direction': None})


# S24-r1 C2 (S24-D8): a damaged method field makes the assessment a candidate of every owner.

METHOD_DAMAGES = {
    'name removed': "method=method - 'name'",
    'prompt_digest 7': "method=jsonb_set(method,'{prompt_digest}','7')",
    'extra key': "method=method || '{\"extra\": 1}'::jsonb",
    'input_limit text': "method=jsonb_set(method,'{input_limit}','\"20\"')",
}


@pytest.mark.parametrize('damage', list(METHOD_DAMAGES))
def test_e141_a_damaged_method_field_of_another_version_or_definition(env, damage):
    b, w = env.fixture_g()
    live_owner, _, model = env.owner(version=LIVE_PAGE)
    model.output = env.output()
    stricter, _, _ = env.owner(definition=SemanticShiftDefinition(5, 25, 38, 10))
    v1_owner, _, v1_model = env.owner(version=V1)
    v1_model.output = env.output()
    first = v1_owner.assess(w, b, OPERATOR, request_id='v1')
    # Control: an intact V1 assessment under definition D is no candidate of another version or definition (E84, E140, E141 case 4).
    for owner in (live_owner, stricter):
        assert env.points(owner, [w])[w]['reason'] == 'not_assessed'
    # The producer of the method document is `SemanticShift.assess`.
    env.sql(sql.SQL('UPDATE monitoring_semantic_shift_assessments SET ' + METHOD_DAMAGES[damage] + ' WHERE id=%s'), first['assessment_id'])  # noqa: S608 - fixed test statements
    assert env.read(v1_owner, first['assessment_id'])['usable'] is False
    for owner in (live_owner, stricter, v1_owner):
        point = env.points(owner, [w])[w]
        assert (point['value'], point['reason'], point['assessment_id']) == (None, 'assessment_not_usable', first['assessment_id'])


def test_e141_an_older_usable_candidate_wins_over_a_newer_damaged_method(env):
    b, w = env.fixture_g()
    live_owner, _, model = env.owner(version=LIVE_PAGE)
    model.output = env.output()
    live = live_owner.assess(w, b, OPERATOR, request_id='live')
    env.clock.at += timedelta(seconds=5)
    v1_owner, _, v1_model = env.owner(version=V1)
    v1_model.output = env.output()
    newer = v1_owner.assess(w, b, OPERATOR, request_id='v1')
    # The producer of the method document is `SemanticShift.assess`.
    env.sql("UPDATE monitoring_semantic_shift_assessments SET method=method - 'name' WHERE id=%s", newer['assessment_id'])
    point = env.points(live_owner, [w])[w]
    assert (point['value'], point['assessment_id']) == (62.5, live['assessment_id'])
    # Control: the unknown version `v9` with an intact definition stays `not_assessed` (E65).
    env.sql("UPDATE monitoring_semantic_shift_assessments SET method=jsonb_set(method,'{version}','\"v9\"') WHERE id=%s", live['assessment_id'])
    assert env.points(live_owner, [w])[w]['reason'] == 'assessment_not_usable'
    env.sql("UPDATE monitoring_semantic_shift_assessments SET method=jsonb_set(method,'{name}','\"coded_negative_share_shift\"') WHERE id=%s",
            newer['assessment_id'])
    assert env.points(live_owner, [w])[w]['reason'] == 'not_assessed'

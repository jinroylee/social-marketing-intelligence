"""S21 metrics of MR10: the controversy inputs, registered series and damaged stored values (AC6, AC7, AC8)."""

import json
import uuid

import pytest
from psycopg import sql

from edge_cases.hostile import TAMPER_VALUES
from live_x_support import live_reply, posts_in
from s20_support import digest, set_stored
from s21_support import (H1_TABLE, HOUR, NO_COMPARISON, History, at, brief, h1, moment_of, only_row, stub_point, topic)
from smi_monitoring.history import codes
from smi_monitoring.recent.documents import window_readable
from smi_monitoring.recent.store import settings_readable
from smi_monitoring.semantic import ControversyThreshold
from smi_monitoring.semantic.codes import CONTROVERSY_STATUSES
from test_recent_monitoring import OPERATOR, POLICY, READER, no_external_io as recent_no_external_io
from test_s19_live_semantic import semantic

no_external_io = recent_no_external_io
INPUTS = 'controversy_inputs'
UNREADABLE_ROW = ('unavailable', 'window_unreadable')
KEYS = ['posts', 'matched_age_likes', 'coded_negative_share', INPUTS]


@pytest.fixture
def history(stack, tmp_path):
    return History(topic(stack, tmp_path))


@pytest.fixture
def filled(stack, tmp_path):
    return h1(stack, tmp_path)


def eight(history, **query):
    """The row of the 08:00 window."""
    return only_row(history.rows(**query), 'interval_end', at('08:00'))


def judge(history, window, *pair):
    """Save one more usable assessment of a window: another threshold is another configuration."""
    owner, _, model = semantic(history.recent, history.controversy.method_version, threshold=ControversyThreshold(*pair))
    model.output = history.model.output
    saved = owner.detect(window, OPERATOR, request_id=f'again-{pair}')
    assert saved['status'] == 'succeeded', saved
    return saved['assessment_id']


def state(point):
    return point['value'], point['reason'], point['assessment_id'], point['method_version']


# --- Controversy inputs -----------------------------------------------------------------------------------

def test_e26_the_posts_that_the_model_read(history, tmp_path):
    post = {'text': 'cushion one', 'published_at': at('08:30'), 'metric_measured_at': None, 'metrics': {}}
    records = [{**post, 'native_id': native, 'capture_id': f'capture-{index}', 'captured_at': at(f'08:4{index}')} for index, native in enumerate(('1', '1', '2', '3'))]
    window = history.offline(tmp_path, '09:00', 0, 0, records=records)
    saved = history.judge(window)['assessment_id']
    [row] = history.rows(metric=INPUTS)
    point = row['point']
    assert (point['value'], point['numerator'], point['denominator'], len(point['support_ids']), point['bound']) == (3, 3, 3, 4, 'exact')
    assert state(point) == (3, None, saved, history.controversy.method_version) and point['comparison'] == NO_COMPARISON
    assert history.page(metric=INPUTS)['data']['metric'] == {'metric_key': INPUTS, 'version': 'controversy-input-posts-v1', 'unit': 'posts', 'state': 'available', 'reason': None}


def test_e27_blocked_and_failed_assessments_have_no_value(history, tmp_path):
    window = history.offline(tmp_path, '09:00', 4, 1)
    blocked, _, _ = semantic(history.recent, history.controversy.method_version, threshold=ControversyThreshold(2, 3), routed=False)
    first = blocked.detect(window, OPERATOR, request_id='blocked')
    assert first['status'] == 'blocked'
    version = history.controversy.method_version
    assert state(history.rows(metric=INPUTS)[0]['point']) == (None, 'assessment_not_usable', first['assessment_id'], version)
    history.recent.clock.advance(seconds=5)
    history.model.output = {'judgments': []}
    second = history.judge(window)['assessment_id']
    assert state(history.rows(metric=INPUTS)[0]['point']) == (None, 'assessment_not_usable', second, version)


def test_e28_e146_the_newest_usable_assessment(filled):
    window = eight(filled)['window_id']
    older = filled.judge(window)['assessment_id']
    filled.recent.clock.advance(seconds=5)
    newer = judge(filled, window, 2, 3)
    assert eight(filled, metric=INPUTS)['point']['assessment_id'] == newer != older
    # The producer of each row is `SemanticAlerts`; the test sets the states of a running and of a failed one.
    for status in ('in_progress', 'invalid'):
        filled.sql('UPDATE monitoring_semantic_assessments SET status=%s WHERE id=%s', status, newer)
        assert state(eight(filled, metric=INPUTS)['point'])[:3] == (10, None, older)


@pytest.mark.parametrize('status', sorted(CONTROVERSY_STATUSES - {'succeeded'}))
def test_e144_each_other_status(filled, status):
    saved = filled.judge(eight(filled)['window_id'])['assessment_id']
    # The producer of the row is `SemanticAlerts`; the status is one of its closed set.
    filled.sql('UPDATE monitoring_semantic_assessments SET status=%s', status)
    expected = (None, 'not_assessed', None, None) if status == 'in_progress' else (None, 'assessment_not_usable', saved, filled.controversy.method_version)
    assert state(eight(filled, metric=INPUTS)['point']) == expected and eight(filled, metric=INPUTS)['status'] == 'collected'


def test_e147_a_result_that_is_not_assessable_and_purged_judgments(filled):
    window = eight(filled)['window_id']
    saved = filled.judge(window)['assessment_id']
    # The producer of the row is `SemanticAlerts`, which writes this outcome for a succeeded record of a saturated window.
    filled.sql("UPDATE monitoring_semantic_assessments SET outcome='not_assessable'")
    assert state(eight(filled, metric=INPUTS)['point'])[:3] == (10, None, saved)
    filled.recent.set_policy({**POLICY, 'can_process': False}, OPERATOR, expected_version=1)
    lost = eight(filled, metric=INPUTS)
    assert (lost['reason'], lost['point']['value'], lost['point']['reason'], lost['point']['assessment_id']) == ('support_unavailable', None, 'support_unavailable', saved)
    filled.recent.set_policy(POLICY, OPERATOR, expected_version=2)
    row = eight(filled, metric=INPUTS)
    assert row['status'] == 'collected' and state(row['point'])[:3] == (None, 'assessment_not_usable', saved)


def test_e11_e49_a_stored_version_and_an_app_with_no_threshold(filled):
    window, posts = eight(filled)['window_id'], filled.rows()
    saved = filled.judge(window)['assessment_id']
    other = History(filled.recent, controversy=None)
    assert eight(other, metric=INPUTS)['point']['value'] == 10 and other.page(metric=INPUTS)['data']['metric']['state'] == 'available'
    # The producer of the method is `SemanticAlerts`; the version is made by the test.
    filled.sql("UPDATE monitoring_semantic_assessments SET method=jsonb_set(method,'{version}','\"future-v9\"')")
    assert state(eight(filled, metric=INPUTS)['point']) == (None, 'method_version_unsupported', saved, 'future-v9')
    assert filled.rows() == posts and len(filled.data('/windows/' + window)['members']) == 10


# --- Registered series ------------------------------------------------------------------------------------

def stub(history, points, *, key='stub_metric', unit='percent', version='stub-v1'):
    """Register a series; `points` is the result, or a function of `(moment, topic, window_ids)`."""
    history.history.register(key, version, points if callable(points) else lambda *_: points, unit=unit)


def test_e16_e17_registered_metrics(filled):
    assert [item['metric_key'] for item in filled.page()['data']['metrics']] == KEYS
    window = eight(filled)['window_id']
    members = eight(filled)['point']['support_ids']
    stub(filled, {window: stub_point(25, support_ids=members[:1], measurement_age_seconds=600)})
    stub(filled, {window: stub_point(4.5, 'likes', numerator=None)}, key='matched_age_likes', unit='likes', version='likes-v1')
    metrics = filled.page()['data']['metrics']
    assert [item['metric_key'] for item in metrics] == [*KEYS, 'stub_metric']
    assert metrics[1] == {'metric_key': 'matched_age_likes', 'version': 'likes-v1', 'unit': 'likes', 'state': 'available', 'reason': None}
    assert metrics[2] == {'metric_key': 'coded_negative_share', 'version': None, 'unit': 'percent', 'state': 'unavailable', 'reason': 'method_not_installed'}
    point = eight(filled, metric='stub_metric')['point']
    assert point == {**stub_point(25, support_ids=members[:1], measurement_age_seconds=600), 'method_version': 'stub-v1'}
    assert eight(filled, metric='matched_age_likes')['point']['value'] == 4.5


def test_e18_a_metric_with_no_method(filled):
    data = filled.page(metric='coded_negative_share')['data']
    assert len(data['intervals']) == 8 and [row['point'] for row in data['intervals']] == [None] * 8 and data['metric']['reason'] == 'method_not_installed'
    assert set(data) == set(filled.page()['data'])
    assert [{**row, 'point': None} for row in filled.rows()] == data['intervals']


@pytest.mark.parametrize('arguments', [
    ('Bad', 'v1', 'percent'), ('', 'v1', 'percent'), ('a' * 81, 'v1', 'percent'), ('stub\n', 'v1', 'percent'), (None, 'v1', 'percent'), ('stub', 'V1', 'percent'), ('stub', '', 'percent'),
    ('stub', 'a' * 81, 'percent'), ('stub', 1, 'percent'), ('stub', 'v1', 'usd'), ('stub', 'v1', None), ('stub', 'v1', []), ('posts', 'v1', 'posts'), (INPUTS, 'v1', 'posts'),
    ('coded_negative_share', 'v1', 'posts'), ('matched_age_likes', 'v1', 'percent')])
def test_e114_a_bad_registration_changes_nothing(history, arguments):
    before = history.history.metrics()
    key, version, unit = arguments
    with pytest.raises(ValueError):
        history.history.register(key, version, lambda *_: {}, unit=unit)
    with pytest.raises(ValueError):
        history.history.register('stub', 'v1', None, unit='percent')
    assert history.history.metrics() == before and len(before) == 4


def test_a_key_registers_one_time(history):
    stub(history, {})
    with pytest.raises(ValueError):
        stub(history, {})


GOOD = str(uuid.uuid4())
BAD_POINTS = {
    'negative': stub_point(-1), 'nan': stub_point(float('nan')), 'infinite': stub_point(float('inf')), 'boolean': stub_point(True), 'huge': stub_point(10**400), 'text': stub_point('1'),
    'unit': stub_point(1, 'posts'), 'unit type': stub_point(1, []), 'above the denominator': stub_point(numerator=5), 'numerator boolean': stub_point(numerator=True), 'numerator null': stub_point(numerator=None),
    'denominator null': stub_point(denominator=None), 'denominator': stub_point(denominator=2**53), 'age': stub_point(measurement_age_seconds=-1), 'age type': stub_point(measurement_age_seconds='1'),
    'age nan': stub_point(measurement_age_seconds=float('nan')), 'support count': stub_point(support_ids=[GOOD] * 201), 'support': stub_point(support_ids=['x']), 'support case': stub_point(support_ids=[GOOD.upper()]),
    'support type': stub_point(support_ids=None), 'extra key': {**stub_point(), 'more': 1}, 'no comparison': {key: value for key, value in stub_point().items() if key != 'comparison'},
    'null with no reason': stub_point(None, bound=None, numerator=None, denominator=None), 'null with a bound': stub_point(None, reason='not_assessed', numerator=None, denominator=None),
    'null reason': stub_point(None, bound=None, numerator=None, denominator=None, reason='future'), 'reason with value': stub_point(reason='not_assessed'), 'bound': stub_point(bound='about'), 'bound type': stub_point(bound=[]),
    'assessment': stub_point(assessment_id='x'), 'comparison state': stub_point(comparison={**NO_COMPARISON, 'state': 'future'}), 'comparison key': stub_point(comparison={'state': 'not_assessed'}),
    'comparison type': stub_point(comparison=[]), 'outcome length': stub_point(comparison={**NO_COMPARISON, 'outcome': 'x' * 81}), 'outcome text': stub_point(comparison={**NO_COMPARISON, 'outcome': '\ud800'}),
    'baseline': stub_point(comparison={**NO_COMPARISON, 'baseline_window_id': 1}), 'list': [], 'null': None}


def test_e115_a_bad_point_is_unreadable_and_the_others_stay(filled):
    windows = [row['window_id'] for row in filled.rows() if row['window_id']]
    chosen = {}
    stub(filled, lambda *_: chosen)
    assert len(BAD_POINTS) == 37
    for name, bad in BAD_POINTS.items():
        chosen = {windows[0]: bad, windows[1]: stub_point(25)}
        points = [row['point'] for row in filled.rows(metric='stub_metric') if row['window_id']]
        assert (points[0]['value'], points[0]['reason'], points[0]['support_ids'], points[0]['comparison']) == (None, 'point_unreadable', [], NO_COMPARISON), name
        assert points[1]['value'] == 25, name


@pytest.mark.parametrize('unit, value, valid', [('posts', 1, True), ('posts', 1.0, False), ('posts', 2**53, True), ('likes', 0.5, True), ('percent', 1.7e308, True), ('percent', 0, True)])
def test_a_value_obeys_the_rule_of_its_unit(filled, unit, value, valid):
    window = eight(filled)['window_id']
    stub(filled, {window: stub_point(value, unit)}, unit=unit)
    assert eight(filled, metric='stub_metric')['point']['value'] == (value if valid else None)


def test_e116_a_window_that_the_series_leaves_out(filled):
    windows = [row['window_id'] for row in filled.rows() if row['window_id']]
    stub(filled, {window: stub_point(25) for window in windows[:3]})
    points = [row['point'] for row in filled.rows(metric='stub_metric') if row['window_id']]
    assert [point['value'] for point in points] == [25, 25, 25, None]
    assert state(points[3]) == (None, 'not_assessed', None, 'stub-v1') and points[3]['comparison'] == NO_COMPARISON


def fails(moment, topic, window_ids):
    raise RuntimeError('stub')


def fails_after_a_write(moment, topic, window_ids):
    moment.connection.execute("UPDATE monitoring_topics SET topic_key='changed'")
    raise RuntimeError('stub')


def fails_in_sql(moment, topic, window_ids):
    moment.connection.execute('SELECT * FROM absent_table')


def writes_and_returns_a_list(moment, topic, window_ids):
    moment.connection.execute("UPDATE monitoring_topics SET topic_key='changed'")
    return []


def outside_window(moment, topic, window_ids):
    return {**{window: stub_point() for window in window_ids}, GOOD: stub_point()}


FAILURES = {'raises': fails, 'raises after a write': fails_after_a_write, 'raises in SQL': fails_in_sql, 'list after a write': writes_and_returns_a_list, 'null': lambda *_: None,
            'text': lambda *_: 'x', 'key x': lambda moment, topic, window_ids: {**{window: stub_point() for window in window_ids}, 'x': stub_point()}, 'outside': outside_window}


@pytest.mark.parametrize('name', FAILURES)
def test_e152_e153_e154_a_series_that_fails(filled, name):
    posts, before = filled.rows(), digest(filled.db)
    stub(filled, FAILURES[name])
    body = filled.page(metric='stub_metric')
    points = [row['point'] for row in body['data']['intervals'] if row['window_id']]
    assert len(points) == 4 and {(point['value'], point['reason']) for point in points} == {(None, 'point_unreadable')}
    assert GOOD not in json.dumps(body) and digest(filled.db) == before and filled.rows() == posts and 'changed' not in json.dumps(before)


def test_e152_a_write_with_an_invalid_point_rolls_back(filled):
    """S21-R1-C4: a point that `valid_point` refuses is a failure of the series, so its write does not stay; the valid points do."""
    windows = [row['window_id'] for row in filled.rows() if row['window_id']]
    before, chosen = digest(filled.db), {}

    def writes(moment, topic, window_ids):
        moment.connection.execute("UPDATE monitoring_topics SET topic_key='changed'")
        return chosen

    stub(filled, writes)
    results = [('each point a list', {window: [] for window in windows}, [None] * 4),
               *((name, {windows[0]: bad, windows[1]: stub_point(25)}, [None, 25, None, None]) for name, bad in BAD_POINTS.items())]
    assert len(results) == 38 and 'changed' not in json.dumps(before)
    for name, given, values in results:
        chosen = given
        points = [row['point'] for row in filled.rows(metric='stub_metric') if row['window_id']]
        assert ([point['value'] for point in points], points[0]['reason']) == (values, 'point_unreadable'), name
        assert digest(filled.db) == before, name


def test_a_lost_connection_in_a_series_is_unavailable(filled):
    stub(filled, lambda moment, topic, window_ids: moment.connection.close())
    assert filled.error(filled.path(metric='stub_metric')) == (503, None)
    assert [brief(row) for row in filled.rows()] == H1_TABLE


def test_e155_a_series_gives_no_value_for_a_row_that_blocks_it(history, tmp_path):
    history.offline(tmp_path, '07:00', 0, 0, 'missing')
    lost = history.live('08:00', 2)
    kept = history.live('09:00', 3, first=10)
    members = only_row(history.rows(), 'window_id', kept)['point']['support_ids']
    assert len(members) == 3
    history.recent.withdraw('1', OPERATOR)
    comparison = {'state': 'available', 'outcome': 'significant_change', 'assessment_id': GOOD, 'baseline_window_id': GOOD}
    stub(history, lambda moment, topic, ids: {window: stub_point(25, support_ids=[*members[:2], GOOD], comparison=comparison) for window in ids})
    rows = history.rows(metric='stub_metric')
    assert [(row['point']['value'], row['point']['reason'], row['point']['support_ids']) for row in rows] == [
        (25, None, members[:2]), (None, 'support_unavailable', []), (None, 'collection_missing', [])]
    assert rows[1]['window_id'] == lost and [row['point']['comparison'] for row in rows[1:]] == [{**NO_COMPARISON, 'state': 'withheld', 'assessment_id': GOOD}] * 2


# --- Damage ----------------------------------------------------------------------------------------------------

HARD = {'digits_5000', 'digits_5000_negative', 'depth_10000', 'depth_5000'}
SOFT = {'collected': ('collected', None, 10, 'lower_bound'), 'partial': ('partial', 'partial_collection', 10, 'lower_bound')}
FIELDS = {'coverage.scanned_records': ('monitoring_windows', 'coverage', ('scanned_records',), 'partial'),
          'acquisition.elapsed_seconds': ('monitoring_windows', 'acquisition', ('elapsed_seconds',), 'partial'),
          'body.metrics.like_count': ('recent_x_observations', 'body', ('metrics', 'like_count'), 'collected')}


def with_value(document, path, text):
    """Return the JSON text of `document` with the JSON text `text` at `path`."""
    changed = json.loads(json.dumps(document))
    place = changed
    for name in path[:-1]:
        place = place[name]
    assert path[-1] in place
    place[path[-1]] = '@'
    return json.dumps(changed).replace('"@"', text)


def stored(history, table, column, identity, name='id'):
    with history.db.connect() as connection:
        query = sql.SQL('SELECT {} FROM {} WHERE {}=%s').format(*map(sql.Identifier, (column, table, name)))
        return connection.execute(query, (identity,)).fetchone()[column]


@pytest.mark.parametrize('field', FIELDS)
def test_e62_a_damaged_value_of_one_window(filled, field):
    table, column, path, soft = FIELDS[field]
    before = filled.rows()
    row = before[5]
    identity = row['window_id'] if table == 'monitoring_windows' else row['point']['support_ids'][0]
    document = stored(filled, table, column, identity)
    assert len(TAMPER_VALUES) == 13
    for name, text in TAMPER_VALUES.items():
        set_stored(filled.db, table, column, with_value(document, path, text), {'id': identity})
        rows = filled.rows()
        expected = (*UNREADABLE_ROW, None, None) if name in HARD else SOFT[soft]
        assert (rows[5]['status'], rows[5]['reason'], rows[5]['point']['value'], rows[5]['point']['bound']) == expected, name
        assert rows[:5] + rows[6:] == before[:5] + before[6:], name


@pytest.mark.parametrize('name', TAMPER_VALUES)
def test_e62_a_damaged_revision_and_policy(filled, name):
    before = filled.rows()
    revision = stored(filled, 'monitoring_topic_revisions', 'document', 1, 'version')
    set_stored(filled.db, 'monitoring_topic_revisions', 'document', with_value(revision, ('cadence_minutes',), TAMPER_VALUES[name]), {'version': 1})
    rows = [row for row in filled.rows() if row['window_id']]
    assert len(rows) == 4 and {(row['status'], row['reason'], row['point']['value'], row['joins_previous']) for row in rows} == {(*UNREADABLE_ROW, None, False)}
    set_stored(filled.db, 'monitoring_topic_revisions', 'document', json.dumps(revision), {'version': 1})
    assert filled.rows() == before
    policy = stored(filled, 'monitoring_source_policies', 'document', 'offline-x', 'context_id')
    set_stored(filled.db, 'monitoring_source_policies', 'document', with_value(policy, ('can_process',), TAMPER_VALUES[name]), {'context_id': 'offline-x'})
    rows = filled.rows()
    if name == 'boolean':
        assert rows == before
    else:
        assert {(row['status'], row['reason'], row['point']['value']) for row in rows if row['window_id']} == {(*UNREADABLE_ROW, None)}
        assert [row for row in rows if not row['window_id']] == [row for row in before if not row['window_id']]


def test_e62_a_damaged_assessment(filled):
    window, posts = eight(filled)['window_id'], filled.rows()
    for index, (name, text) in enumerate(TAMPER_VALUES.items()):
        for column, path, reason in (('method', ('version',), 'method_version_unsupported'), ('judgments', (0, 'start'), 'assessment_not_usable')):
            filled.recent.clock.advance(seconds=1)
            saved = judge(filled, window, 3 + index, 3 + (column == 'judgments'))
            assert eight(filled, metric=INPUTS)['point']['assessment_id'] == saved
            # A record that stays usable would be chosen in place of the damaged one, so it is removed from the choice.
            filled.sql("UPDATE monitoring_semantic_assessments SET status='in_progress' WHERE id<>%s", saved)
            set_stored(filled.db, 'monitoring_semantic_assessments', column, with_value(stored(filled, 'monitoring_semantic_assessments', column, saved), path, text), {'id': saved})
            row = eight(filled, metric=INPUTS)
            assert (row['status'], row['point']['value'], row['point']['reason'], row['point']['assessment_id']) == ('collected', None, reason, saved), (name, column)
    assert filled.rows() == posts


@pytest.mark.parametrize('value', ['0', 'true', '"60"', '1441', '1' + '0' * 13])
def test_e63_a_cadence_that_cannot_be_used(filled, value):
    revision = stored(filled, 'monitoring_topic_revisions', 'document', 1, 'version')
    set_stored(filled.db, 'monitoring_topic_revisions', 'document', with_value(revision, ('cadence_minutes',), value), {'version': 1})
    rows = filled.rows()
    assert not any(row['reason'] == 'due_not_attempted' or row['joins_previous'] for row in rows)
    windows = [row for row in rows if row['window_id']]
    assert len(windows) == 4 and {(row['status'], row['reason']) for row in windows} == {UNREADABLE_ROW}


@pytest.mark.parametrize('value', ['0', 'true', '"60"', '1' + '0' * 400, '1e400', '1' + '0' * 13])
def test_e129_a_window_length_that_cannot_be_used(history, value):
    history.recent.configure('cushion', HOUR, OPERATOR, expected_version=1, request_id='two')
    history.activate(at('08:00'), 'one', version=2)
    history.recent.clock.at = history.recent.clock.at.replace(hour=8, minute=0, second=40)
    assert history.run((500, b'{}', {}))['status'] == 'uncertain'
    history.recent.configure('cushion', {**HOUR, 'max_records': 9}, OPERATOR, expected_version=2, request_id='three')
    window = history.live('10:00', 1)
    history.recent.clock.at = history.recent.clock.at.replace(hour=11, minute=5)
    revision = stored(history, 'monitoring_topic_revisions', 'document', 2, 'version')
    assert not settings_readable({**revision, 'window_minutes': json.loads(value) if value != '1e400' else 10**400})
    set_stored(history.db, 'monitoring_topic_revisions', 'document', with_value(revision, ('window_minutes',), value), {'version': 2})
    data = history.page()['data']
    found = [(row['interval_start'], row['interval_end'], row['reason']) for row in data['intervals']]
    assert found == [(None, at('11:00'), 'due_not_attempted'), (at('09:00'), at('10:00'), None), (None, at('09:00'), 'due_not_attempted'), (None, at('08:00'), 'attempt_uncertain')]
    assert (data['loaded_from'], data['loaded_to'], data['latest_window_id']) == (at('09:00'), at('11:00'), window)


def test_e132_settings_that_only_the_history_read_refuses(history):
    history.activate(at('06:00'), 'one')
    for end, reply in (('06:00', live_reply(posts_in(at('06:00'), 1))), ('07:00', live_reply(posts_in(at('07:00'), 1, first=5))), ('08:00', (500, b'{}', {}))):
        history.recent.clock.at = moment_of(end + ':40')
        history.run(reply)
    history.recent.configure('cushion', {**HOUR, 'max_records': 9}, OPERATOR, expected_version=1, request_id='two')
    history.live('10:00', 1, first=99)
    history.recent.clock.at = moment_of('11:30')
    before = history.rows()
    assert [row['reason'] for row in before] == ['due_not_attempted', None, 'due_not_attempted', 'attempt_uncertain', None, None] and before[4]['joins_previous']
    set_stored(history.db, 'monitoring_topic_revisions', 'document',
               with_value(stored(history, 'monitoring_topic_revisions', 'document', 1, 'version'), ('cadence_minutes',), '1e400'), {'version': 1})
    with history.recent.moment(READER) as moment:
        document = moment.window(before[4]['window_id'])
    assert window_readable(document) and not settings_readable(document['configuration'])
    rows = history.rows()
    assert rows[:2] == [before[1], before[3]] and len(rows) == 4
    assert [(row['status'], row['reason'], row['point']['value'], row['joins_previous']) for row in rows[2:]] == [(*UNREADABLE_ROW, None, False)] * 2


def test_e133_lost_support_comes_before_an_unreadable_document(history):
    def row_after(end, first, change):
        window = history.live(end, 2, first=first)
        change(window, only_row(history.rows(), 'window_id', window)['point']['support_ids'][0], str(first))
        return only_row(history.rows(), 'window_id', window)['reason']

    def damage_coverage(window):
        set_stored(history.db, 'monitoring_windows', 'coverage', 'null', {'id': window})
    lost = row_after('06:00', 1, lambda window, _, native: (history.recent.withdraw(native, OPERATOR), damage_coverage(window)))
    no_text = row_after('07:00', 10, lambda window, capture, _: set_stored(history.db, 'recent_x_observations', 'body', '{}', {'id': capture}))
    assert (lost, no_text) == ('support_unavailable', 'window_unreadable')
    window = history.live('08:00', 2, first=20)
    policy = stored(history, 'monitoring_source_policies', 'document', 'offline-x', 'context_id')
    set_stored(history.db, 'monitoring_source_policies', 'document', '[]', {'context_id': 'offline-x'})
    reasons = {row['window_id']: row['reason'] for row in history.rows()}
    assert reasons[window] == 'window_unreadable' and sorted(reasons.values()) == ['support_unavailable', 'window_unreadable', 'window_unreadable']
    set_stored(history.db, 'monitoring_source_policies', 'document', json.dumps(policy), {'context_id': 'offline-x'})
    assert only_row(history.rows(), 'window_id', window)['reason'] is None
    history.recent.set_policy({**POLICY, 'revoked': True}, OPERATOR, expected_version=1)
    damage_coverage(window)
    assert only_row(history.rows(), 'window_id', window)['reason'] == 'support_unavailable'


@pytest.mark.parametrize('column', ['captured_at', 'published_at', 'imported_at'])
@pytest.mark.parametrize('value', ['infinity', '-infinity'])
def test_e172_a_member_time_that_is_not_finite(filled, column, value):
    window = eight(filled)['window_id']
    filled.judge(window)
    before = {metric: filled.page(metric=metric)['data'] for metric in ('posts', INPUTS)}
    judgments = digest(filled.db)['monitoring_semantic_assessments']
    # The producer of the capture is the collection of H1; the time is made by the test.
    statement = sql.SQL('UPDATE recent_x_observations SET {}=%s::timestamptz WHERE native_id=%s').format(sql.Identifier(column))
    assert filled.sql(statement, value, '101') == 1
    for metric, old in before.items():
        data = filled.page(metric=metric)['data']
        row, prior = data['intervals'][5], old['intervals'][5]
        assert (row['status'], row['reason'], row['point']['value'], row['point']['support_ids'], row['point']['reason']) == (*UNREADABLE_ROW, None, [], 'window_unreadable')
        assert [row[name] for name in ('interval_start', 'interval_end', 'joins_previous')] == [prior[name] for name in ('interval_start', 'interval_end', 'joins_previous')]
        assert data['intervals'][:5] + data['intervals'][6:] == old['intervals'][:5] + old['intervals'][6:] and data['latest_window_id'] == old['latest_window_id']
    assert digest(filled.db)['monitoring_semantic_assessments'] == judgments
    filled.recent.withdraw('102', OPERATOR)
    for metric in before:
        assert eight(filled, metric=metric)['reason'] == 'support_unavailable'


def test_each_closed_set_has_its_producer_values():
    sizes = {name: len(getattr(codes, name)) for name in ('HISTORY_STATUSES', 'HISTORY_REASONS', 'POINT_REASONS', 'COMPARISON_STATES', 'METRIC_STATES', 'BOUNDS', 'UNITS', 'SAMPLE_KINDS')}
    assert sizes == {'HISTORY_STATUSES': 5, 'HISTORY_REASONS': 12, 'POINT_REASONS': 7, 'COMPARISON_STATES': 4, 'METRIC_STATES': 2, 'BOUNDS': 2, 'UNITS': 3, 'SAMPLE_KINDS': 2}

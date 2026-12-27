"""S24 AC1, AC2, AC9, AC10, AC11 and AC12: the installed application wires the semantic shift owner into M1, MR10, `/inbox` and the shell.

Each test builds `ReviewApp` over real PostgreSQL and calls its real routes: the `/api/v1` router in
process for reads and commands, and the loopback HTTP server for the pages. Windows come from
`RecentMonitoring.poll` (offline). The model is the counted local fake `Model`. Each SQL change names
the producer of the row that it changes.
"""

import re
import uuid
from dataclasses import replace
from datetime import timedelta
from urllib.parse import urlencode

import pytest

from decisions_support import Api, served
from s20_support import M1
from s21_support import NO_COMPARISON, POINT_KEYS
from s23_support import D as ENGAGEMENT_D, Engagement
from s24_support import D, G_BASELINE, G_DETECTION, TABLES, Shift, coder, route, shift
from smi_campaigns import CampaignStore
from smi_knowledge import KnowledgeStore
from smi_monitoring import MonitoringStore
from smi_monitoring.semantic.shift import LIVE_PAGE, V1
from smi_review import ReviewApp
from smi_tasks import AcquisitionTasks
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io
from test_review import request
from test_semantic_alerts import Model

no_external_io = recent_no_external_io
MISSING = '00000000-0000-4000-8000-000000000001'
D_FIELDS = {'minimum_resolved_posts': 5, 'maximum_unresolved_percent': 25, 'minimum_change_points': 20, 'maximum_language_difference_points': 10}
E1_SENTENCE = ('Synthetic sample: provisional coded negative share increased from 25% (2/8 posts) to 62.5% (5/8 posts). '
               'Not verified public opinion. Market coverage is unknown.')
E5_SENTENCE = ('Synthetic sample: provisional coded negative share decreased from 62.5% (5/8 posts) to 25% (2/8 posts). '
               'Not verified public opinion. Market coverage is unknown.')
LOST = 'Retained semantic shift X alert. Current derived finding unavailable; original input support was lost.'
UNREADABLE_TEXT = 'Retained semantic shift X alert. Current derived finding cannot be read.'


def app_of(env, definition=D, *, model=None, **options):
    """The installed application over the database and the clock of `env` with a ready simulated model; `definition` None leaves the method unconfigured."""
    env.owner()  # The cost scope `shift-model` of the route and the shift tables.
    model = model or Model()
    model.output = env.output()
    app = ReviewApp(env.db, OPERATOR.actor_id, monitoring_operator=True, monitoring_clock=env.clock, monitoring_semantic_shift_definition=definition,
                    model_route=route(), model_transport=model, model_credential='synthetic-test-key', **options)
    app.test_model = model
    return app


def migrate_pages(stack, *, monitoring=False):
    """Install the tables that the pages of the application read; `monitoring` adds every monitoring table."""
    KnowledgeStore(stack[0]).migrate()
    CampaignStore(stack[0]).migrate()
    AcquisitionTasks(stack[0]).migrate()
    if monitoring:
        MonitoringStore(stack[0]).migrate()


def mc8(app, detection, baseline, *, request_id=None, status=200):
    reply_status, body = Api(app).post('/monitoring/assessments/semantic_shift', {
        'request_id': request_id or str(uuid.uuid4()), 'payload': {'detection_window_id': detection, 'baseline_window_id': baseline}})
    assert reply_status == status, body
    return body['data'] if status == 200 else body['error']['reason']


def read(app, path):
    status, body = Api(app).get(path)
    assert status == 200, body
    return body


def history(app, metric='coded_negative_share', **query):
    return read(app, '/monitoring/topics/cushion/history?' + urlencode({'metric': metric, **query}))['data']


def points(app, **query):
    """Return `{window_id: point}` of the newest page of MR10 `coded_negative_share`."""
    return {row['window_id']: row['point'] for row in history(app, **query)['intervals'] if row['window_id']}


def operations(env):
    return env.rows('SELECT count(*) AS n FROM cost_operations')[0]['n']


def inbox(app):
    with served(app) as client:
        status, _, page = request(client.url, path='/inbox')
    assert status == 200
    return page


@pytest.fixture
def env(stack, tmp_path):
    env = Shift(stack, tmp_path)
    env.b, env.w = env.fixture_g()
    return env


# AC1 and AC10: the composition passes the one owner to M1 and to the history owner.

def test_ac1_ac10_review_app_passes_its_shift_owner(env):
    app = app_of(env)
    assert read(app, '/monitoring/topics')['data']['methods']['semantic_shift'] == {'version': LIVE_PAGE, 'definition': D_FIELDS, 'model_ready': True}
    assert 'assess_semantic_shift' in read(app, '/monitoring/topics/cushion')['allowed_actions']
    saved = mc8(app, env.w, env.b)
    assert (saved['status'], saved['outcome']) == ('assessed', 'possible_semantic_shift')
    assert read(app, '/monitoring/assessments/semantic_shift/' + saved['assessment_id'])['data']['coding']['detection']['negative_share'] == 62.5
    assert {row['metric_key']: row['state'] for row in app.history.metrics()}['coded_negative_share'] == 'available'
    assert len(app.test_model.calls) == 1


def test_e129_b_the_composed_simulated_pilot_has_no_model_route(env, tmp_path, stack):
    from smi_review.configuration import PilotConfig, compose
    from test_pilot_configuration import config_document, write_config
    env.owner()
    document = config_document(env.db)
    document['review'] = {'port': 0, 'monitoring_operator': True}
    document['monitoring'] = {'semantic_shift': D_FIELDS}
    app = compose(PilotConfig.load(write_config(tmp_path, document)), environ={'PILOT_TEST_DATABASE': env.db.dsn}, dsn=env.db.dsn).app
    app.recent.clock = env.clock
    methods = read(app, '/monitoring/topics')['data']['methods']
    assert methods['semantic_shift'] == {'version': LIVE_PAGE, 'definition': D_FIELDS, 'model_ready': False}
    assert methods['controversy']['model_ready'] is False
    assert 'assess_semantic_shift' not in read(app, '/monitoring/topics/cushion')['allowed_actions']
    before = env.table_rows()
    assert mc8(app, env.w, env.b, status=503) == 'model_route_unavailable'
    assert env.table_rows() == before == {TABLES[0]: 0, TABLES[1]: 0, TABLES[2]: 0}


def test_e149_a_definition_with_the_model_off_keeps_the_series_and_refuses_mc8(env):
    on = app_of(env)
    saved = mc8(on, env.w, env.b)
    app = app_of(env, semantic_model_enabled=False)
    assert read(app, '/monitoring/topics')['data']['methods']['semantic_shift'] == {'version': LIVE_PAGE, 'definition': D_FIELDS, 'model_ready': False}
    assert 'assess_semantic_shift' not in read(app, '/monitoring/topics/cushion')['allowed_actions']
    before = env.table_rows()
    assert mc8(app, env.w, None, status=503) == 'model_route_unavailable'
    assert env.table_rows() == before
    point = points(app)[env.w]
    assert (point['value'], point['assessment_id'], point['comparison']['state']) == (62.5, saved['assessment_id'], 'available')
    assert app.test_model.calls == []


# AC12: the series `coded_negative_share` (E82 to E85, E108, E139 to E141).

def test_e82_the_series_after_e1(env):
    app = app_of(env)
    saved = mc8(app, env.w, env.b)
    data = history(app)
    assert {'metric_key': 'coded_negative_share', 'version': LIVE_PAGE, 'unit': 'percent', 'state': 'available', 'reason': None} in data['metrics']
    found = points(app)
    w, b = found[env.w], found[env.b]
    assert set(w) == POINT_KEYS
    assert (w['value'], w['numerator'], w['denominator'], w['bound'], w['unit'], w['reason'], w['assessment_id'], w['method_version']) == (
        62.5, 5, 8, 'exact', 'percent', None, saved['assessment_id'], LIVE_PAGE)
    assert w['measurement_age_seconds'] is None
    assert sorted(w['support_ids']) == sorted(member['observation_id'] for member in env.members(env.w)) and len(w['support_ids']) == 10
    assert w['comparison'] == {'state': 'available', 'outcome': 'possible_semantic_shift', 'assessment_id': saved['assessment_id'], 'baseline_window_id': env.b}
    assert (b['value'], b['reason'], b['comparison']) == (None, 'not_assessed', NO_COMPARISON)


def test_e108_the_coding_of_mr8_and_the_point_of_mr10_agree(env):
    app = app_of(env)
    saved = mc8(app, env.w, env.b)
    data = read(app, '/monitoring/assessments/semantic_shift/' + saved['assessment_id'])['data']
    point = points(app)[env.w]
    detection = data['coding']['detection']
    assert (point['numerator'], point['denominator'], point['value']) == (detection['negative'], detection['resolved'], detection['negative_share']) == (5, 8, 62.5)


def test_e83_the_points_of_e11_e8_and_e14(stack, tmp_path):
    env = Shift(stack, tmp_path)
    b = env.coded('06:00', G_BASELINE, first=1)
    # E11 (second case): W with 8 `ko` and 2 `en`; the language difference is 20 points.
    w = env.coded('07:00', G_DETECTION, first=101, languages=['ko'] * 8 + ['en'] * 2)
    app = app_of(env)
    saved = mc8(app, w, b)
    assert saved['outcome'] == 'not_assessable'
    point = points(app)[w]
    assert point['value'] == 62.5 and point['comparison']['state'] == 'not_assessable'
    # E8: 4 resolved posts of 5.
    small = env.coded('08:00', ('negative', 'negative', 'positive', 'neutral', 'unresolved'), first=201)
    mc8(app_of(env), small, None)
    point = points(app_of(env))[small]
    assert (point['value'], point['reason']) == (None, 'assessment_not_usable')
    # E14: a snapshot.
    alone = env.coded('09:00', G_DETECTION, first=301)
    mc8(app_of(env), alone, None)
    point = points(app_of(env))[alone]
    assert point['value'] == 62.5 and (point['comparison']['state'], point['comparison']['outcome'], point['comparison']['baseline_window_id']) == (
        'not_assessed', None, None)


def test_e84_equal_recorded_times_name_the_greater_id_then_a_changed_definition(env):
    app = app_of(env)
    first = mc8(app, env.w, env.b)['assessment_id']
    second = mc8(app, env.w, None)['assessment_id']
    # The producer of both rows is `SemanticShift.assess`; the test gives them one recorded time.
    env.sql('UPDATE monitoring_semantic_shift_assessments SET recorded_at=%s::timestamptz', '2026-10-28T08:00:00Z')
    assert points(app)[env.w]['assessment_id'] == max(first, second)
    changed = app_of(env, definition=replace(D, minimum_change_points=21))
    point = points(changed)[env.w]
    assert (point['value'], point['reason'], point['assessment_id']) == (None, 'not_assessed', None)


def test_e85_no_definition_leaves_the_series_not_installed(env):
    app = app_of(env, definition=None)
    data = history(app)
    assert {'metric_key': 'coded_negative_share', 'version': None, 'unit': 'percent', 'state': 'unavailable', 'reason': 'method_not_installed'} in data['metrics']
    assert all(row['point'] is None for row in data['intervals'])
    assert {row['metric_key']: row['state'] for row in data['metrics']}['posts'] == 'available'


def test_e60_e139_a_withdrawn_baseline_post_withholds_the_newer_point(env):
    app = app_of(env)
    mc8(app, env.w, None)
    env.clock.at += timedelta(seconds=5)  # A1 is newer than A0; with one time the greatest ID decides.
    newer = mc8(app, env.w, env.b)['assessment_id']
    env.recent.withdraw('1', OPERATOR)
    point = points(app)[env.w]
    assert (point['value'], point['reason'], point['assessment_id']) == (None, 'support_unavailable', newer)


def test_e140_each_point_comes_from_the_version_of_its_owner(env):
    v1, _, model = env.owner(version=V1)
    model.output = env.output()
    v1.assess(env.w, env.b, OPERATOR, request_id='e140-v1')
    app = app_of(env)
    point = points(app)[env.w]
    assert (point['value'], point['reason']) == (None, 'not_assessed')
    saved = mc8(app, env.w, env.b)
    point = points(app)[env.w]
    assert (point['assessment_id'], point['method_version']) == (saved['assessment_id'], LIVE_PAGE)


@pytest.mark.parametrize('statement,reason', [
    ("method='true'::jsonb", 'assessment_not_usable'),
    ("method=jsonb_set(method,'{definition}','{}')", 'assessment_not_usable'),
    ("method=jsonb_set(method,'{definition,minimum_change_points}','\"20\"')", 'assessment_not_usable'),
    ("method=jsonb_set(method,'{definition,minimum_change_points}','21')", 'not_assessed'),
], ids=['method_true', 'definition_empty', 'definition_text', 'definition_other'])
def test_e141_a_damaged_or_other_stored_definition(env, statement, reason):
    app = app_of(env)
    mc8(app, env.w, env.b)
    # The producer of the method document is `SemanticShift.assess`.
    env.sql('UPDATE monitoring_semantic_shift_assessments SET ' + statement)  # noqa: S608 - fixed test statements
    point = points(app)[env.w]
    assert (point['value'], point['reason']) == (None, reason)


# AC9: `/inbox` (E88, E114, E144, E155).

def test_e88_e155_the_inbox_lists_the_shift_alert_after_the_other_three(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts((1, 2, 3), first=1))
    w = env.window('07:00', env.posts(range(10, 20), first=101))
    m1 = M1(env.recent)
    migrate_pages(stack, monitoring=True)
    assert m1.assess(w, b)['outcome'] == 'significant_change'
    assert m1.judge(w)['outcome'] == 'possible_controversy'
    plan = {'cushion 1': 'negative', 'cushion 2': 'positive', 'cushion 3': 'positive',
            **{f'cushion {native}': 'negative' if native < 109 else 'positive' for native in range(101, 111)}}
    model = Model()
    model.output = coder(plan)
    shift(env.recent)  # The cost scope `shift-model` of the route and the shift tables.
    app = ReviewApp(env.db, OPERATOR.actor_id, monitoring_operator=True, monitoring_clock=env.clock, monitoring_engagement_definition=ENGAGEMENT_D,
                    monitoring_semantic_shift_definition=replace(D, minimum_resolved_posts=1), model_route=route(), model_transport=model,
                    model_credential='synthetic-test-key')
    status, body = Api(app).post('/monitoring/assessments/engagement', {'request_id': str(uuid.uuid4()),
                                                                         'payload': {'detection_window_id': w, 'baseline_window_id': b}})
    assert status == 200 and body['data']['outcome'] == 'significant_change', body
    saved = mc8(app, w, b)
    assert saved['outcome'] == 'possible_semantic_shift'
    page = inbox(app)
    labels = re.findall(r'<a href="([^"]*)">(X volume alert|Semantic X alert|X engagement alert|Semantic shift X alert) ', page)
    assert [label for _, label in labels] == ['X volume alert', 'Semantic X alert', 'X engagement alert', 'Semantic shift X alert']
    # E155: the label and the address of AC9.
    assert labels[3][0] == '/monitoring/semantic-shift-alerts/' + saved['alert_id']


def test_e114_the_sentences_of_e1_and_e5(stack, tmp_path):
    env = Shift(stack, tmp_path)
    b, w = env.fixture_g()
    migrate_pages(stack)
    app = app_of(env)
    saved = mc8(app, w, b)
    [notice] = app.semantic_shift.notifications(OPERATOR)
    assert (notice['message'], notice['direction'], notice['kind']) == (E1_SENTENCE, 'increase', 'semantic_shift')
    page = inbox(app)
    assert page.count('Semantic shift X alert ') == 1 and E1_SENTENCE in page and saved['alert_id'] in page
    # E5: the two codings exchanged.
    b5, w5 = env.fixture_g(G_DETECTION, G_BASELINE, ends=('09:00', '10:00'))
    app = app_of(env)
    mc8(app, w5, b5)
    messages = [entry['message'] for entry in app.semantic_shift.notifications(OPERATOR)]
    assert E5_SENTENCE in messages and len(messages) == 2
    assert E5_SENTENCE in inbox(app)


@pytest.mark.parametrize('case', ['version', 'judgments', 'synthetic', 'member', 'withdrawn'])
def test_e144_the_inbox_sentence_of_an_alert_that_is_not_usable(env, stack, case):
    migrate_pages(stack)
    app = app_of(env)
    mc8(app, env.w, env.b)
    if case == 'version':
        # The producer of the method document is `SemanticShift.assess`.
        env.sql("UPDATE monitoring_semantic_shift_assessments SET method=jsonb_set(method,'{version}','\"v9\"')")
    elif case == 'judgments':
        env.sql("UPDATE monitoring_semantic_shift_assessments SET judgments='[true]'::jsonb")
    elif case == 'synthetic':
        # The producer of the window row is `RecentMonitoring.poll`.
        env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}','\"false\"') WHERE id=%s", env.w)
    elif case == 'member':
        # The producer of the capture row is `RecentMonitoring.poll`.
        env.sql("UPDATE recent_x_observations SET native_id='abc' WHERE id=%s", env.members(env.b)[0]['observation_id'])
    else:
        env.recent.withdraw('101', OPERATOR)
    expected = LOST if case == 'withdrawn' else UNREADABLE_TEXT
    [notice] = app.semantic_shift.notifications(OPERATOR)
    assert (notice['message'], notice['direction']) == (expected, None)
    page = inbox(app)
    assert page.count('Semantic shift X alert ') == 1 and expected in page


# AC2 (E58): no read, page or investigation calls the model or starts a cost operation.

def test_e58_reads_pages_and_the_inbox_make_no_call_and_no_operation(env, stack):
    migrate_pages(stack, monitoring=True)
    app = app_of(env)
    saved = mc8(app, env.w, env.b)
    calls, count = len(app.test_model.calls), operations(env)
    assert calls == 1
    investigation = Api(app).post(f'/monitoring/alerts/semantic_shift/{saved["alert_id"]}/investigations',
                                  {'request_id': str(uuid.uuid4()), 'payload': {'include_synthetic': False}})
    assert investigation[0] == 200, investigation[1]
    investigation_id = investigation[1]['data']['investigation_id']
    for path in ('/monitoring/topics', '/monitoring/topics/cushion', '/monitoring/assessments?method=semantic_shift',
                 '/monitoring/assessments/semantic_shift/' + saved['assessment_id'], '/monitoring/topics/cushion/history?metric=coded_negative_share',
                 f'/monitoring/alerts/semantic_shift/{saved["alert_id"]}/investigations', '/monitoring/alert-investigations/' + investigation_id):
        read(app, path)
    shells = ('/monitoring/semantic-shift-assessments', '/monitoring/semantic-shift-assessments/' + saved['assessment_id'],
              '/monitoring/semantic-shift-alerts/' + saved['alert_id'], '/inbox')
    with served(app) as client:
        for path in shells:
            assert request(client.url, path=path)[0] == 200, path
    assert (len(app.test_model.calls), operations(env)) == (calls, count)
    # IR2 of E2: the alert summary gives the outcome and both window IDs.
    summary = read(app, '/monitoring/alert-investigations/' + investigation_id)['data']['alert']
    assert (summary['method'], summary['outcome'], summary['detection_window_id'], summary['baseline_window_id']) == (
        'semantic_shift', 'possible_semantic_shift', env.w, env.b)


# AC11 and AC13: the shell addresses (E97) and the retired form routes (E152); E77 on the application.

def test_e97_the_shift_addresses_serve_the_monitoring_shell(env, stack):
    migrate_pages(stack)
    app = app_of(env)
    saved = mc8(app, env.w, env.b)
    shells = ('/monitoring/semantic-shift-assessments', '/monitoring/semantic-shift-assessments/x', '/monitoring/semantic-shift-assessments/' + MISSING,
              '/monitoring/semantic-shift-assessments/' + saved['assessment_id'], '/monitoring/semantic-shift-alerts/x',
              '/monitoring/semantic-shift-alerts/' + saved['alert_id'])
    with served(app) as client:
        for path in shells:
            status, _, page = request(client.url, path=path)
            assert status == 200 and page.count('<section data-monitoring ') == 1, path
        for path in ('/monitoring/semantic-shift-assessments/a/b', '/monitoring/semantic-shift-alerts/a/b', '/monitoring/semantic-shift-alerts',
                     '/monitoring/semantic-shift-alerts/', '/monitoring/semantic-shift-assessment'):
            assert request(client.url, path=path)[0] == 404, path


def test_e152_posts_to_the_shift_addresses_are_404_and_write_no_row(env, stack):
    migrate_pages(stack, monitoring=True)
    app = app_of(env)
    saved = mc8(app, env.w, env.b)
    before = (env.table_rows(), env.rows('SELECT count(*) AS n FROM monitoring_alert_investigations')[0]['n'])
    paths = {'/monitoring/semantic-shift-assessments': {'csrf': app.csrf, 'request_id': 'old', 'detection_window_id': env.w},
             f'/monitoring/semantic-shift-alerts/{saved["alert_id"]}/investigations': {'csrf': app.csrf, 'request_id': 'old'}}
    with served(app) as client:
        for path, fields in paths.items():
            status, headers, _ = request(client.url, 'POST', path, fields)
            assert status == 404 and 'Location' not in headers, path
    assert (env.table_rows(), env.rows('SELECT count(*) AS n FROM monitoring_alert_investigations')[0]['n']) == before


def test_e77_the_application_without_the_shift_tables(stack, tmp_path):
    env = Shift(stack, tmp_path)
    b, w = env.fixture_g()
    migrate_pages(stack)
    app = ReviewApp(env.db, OPERATOR.actor_id, monitoring_operator=True, monitoring_clock=env.clock, monitoring_semantic_shift_definition=D)
    listed = read(app, '/monitoring/assessments?method=semantic_shift')['data']
    assert (listed['assessments'], listed['assessment_count']) == ([], 0)
    assert Api(app).get('/monitoring/assessments/semantic_shift/' + MISSING)[1]['error']['reason'] == 'monitoring_semantic_assessment_not_found'
    point = points(app)[w]
    assert (point['value'], point['reason']) == (None, 'not_assessed')
    assert Api(app).get(f'/monitoring/alerts/semantic_shift/{MISSING}/investigations')[1]['error']['reason'] == 'monitoring_semantic_alert_not_found'
    assert 'Semantic shift X alert' not in inbox(app)
    assert env.table_rows() == {}

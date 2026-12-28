"""S23 AC7, AC10, AC11 and AC15: the installed application wires the engagement owner into M1, MR10, `/inbox` and the shell.

Each test builds `ReviewApp` over real PostgreSQL and calls its real routes: the `/api/v1` router in
process for reads and commands, and the loopback HTTP server for the pages. Windows come from
`RecentMonitoring.poll` (offline) and from the S19 shared live-shaped builder. Each SQL change
names the producer of the row that it changes.
"""

import re
import uuid
from dataclasses import replace
from datetime import datetime, timedelta
from urllib.parse import urlencode

import pytest

from decisions_support import Api, served
from s20_support import M1
from s21_support import NO_COMPARISON, POINT_KEYS
from s23_support import D, D_FIELDS, F_DETECTION, Engagement, Post, support_ids_of
from smi_campaigns import CampaignStore
from smi_ingestion.adapters import capabilities
from smi_ingestion.stored_json import UNREADABLE as STORED_UNREADABLE
from smi_knowledge import KnowledgeStore
from smi_monitoring import MonitoringStore
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.engagement import LIVE_PAGE, V1
from smi_monitoring.semantic import SemanticAlerts
from smi_review import ReviewApp
from smi_tasks import AcquisitionTasks
from test_recent_monitoring import OPERATOR, POLICY, no_external_io as recent_no_external_io
from test_review import request

no_external_io = recent_no_external_io
MISSING = '00000000-0000-4000-8000-000000000001'
TABLES = ('monitoring_engagement_assessments', 'monitoring_engagement_requests', 'monitoring_engagement_alerts')


def app_of(env, definition=D, **options):
    """The installed application over the database and the clock of `env`; `definition` None leaves engagement unconfigured."""
    return ReviewApp(env.db, OPERATOR.actor_id, monitoring_operator=True, monitoring_clock=env.clock, monitoring_engagement_definition=definition,
                     **options)


def migrate_pages(stack, *, monitoring=False):
    """Install the tables that the pages of the application read (as `review_app` of S19); `monitoring` adds every monitoring table."""
    KnowledgeStore(stack[0]).migrate()
    CampaignStore(stack[0]).migrate()
    AcquisitionTasks(stack[0]).migrate()
    if monitoring:
        MonitoringStore(stack[0]).migrate()


def mc7(app, detection, baseline, *, request_id=None, status=200):
    reply_status, body = Api(app).post('/monitoring/assessments/engagement', {
        'request_id': request_id or str(uuid.uuid4()), 'payload': {'detection_window_id': detection, 'baseline_window_id': baseline}})
    assert reply_status == status, body
    return body['data'] if status == 200 else body['error']['reason']


def read(app, path):
    status, body = Api(app).get(path)
    assert status == 200, body
    return body


def history(app, metric='matched_age_likes', **query):
    return read(app, '/monitoring/topics/cushion/history?' + urlencode({'metric': metric, **query}))['data']


def points(app, **query):
    """Return `{window_id: point}` of the newest page of MR10 `matched_age_likes`."""
    return {row['window_id']: row['point'] for row in history(app, **query)['intervals'] if row['window_id']}


@pytest.fixture
def env(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    env.b, env.w = env.fixture_f()
    env.owner()  # The tables of the engagement owner (`MonitoringStore.migrate` calls the same migration).
    return env


# AC9 and AC10: the composition passes the one owner to M1 and to the history owner.

def test_ac9_ac10_review_app_passes_its_engagement_owner(env):
    app = app_of(env)
    assert read(app, '/monitoring/topics')['data']['methods']['engagement'] == {
        'version': LIVE_PAGE, 'definition': D_FIELDS, 'state': 'ready', 'reason': None}
    saved = mc7(app, env.w, env.b)
    assert saved['outcome'] == 'significant_change' and {row['metric_key']: row['state'] for row in app.history.metrics()}['matched_age_likes'] == 'available'
    assert read(app, '/monitoring/assessments/engagement/' + saved['assessment_id'])['data']['comparison']['detection']['value'] == 15
    assert 'assess_engagement' in read(app, '/monitoring/topics/cushion')['allowed_actions']


def test_e87_the_series_of_fixture_f(env):
    app = app_of(env)
    saved = mc7(app, env.w, env.b)
    data = history(app)
    assert {'metric_key': 'matched_age_likes', 'version': LIVE_PAGE, 'unit': 'likes', 'state': 'available', 'reason': None} in data['metrics']
    found = points(app)
    b, w = found[env.b], found[env.w]
    assert set(b) == POINT_KEYS
    assert {key: b[key] for key in ('value', 'unit', 'bound', 'numerator', 'denominator', 'measurement_age_seconds', 'reason', 'assessment_id',
                                    'method_version', 'comparison')} == {
        'value': 3, 'unit': 'likes', 'bound': 'exact', 'numerator': None, 'denominator': 5, 'measurement_age_seconds': 3600, 'reason': None,
        'assessment_id': None, 'method_version': LIVE_PAGE, 'comparison': NO_COMPARISON}
    support_ids_of(env, env.b, {'support_ids': b['support_ids'], 'sample': 5})
    assert (w['value'], w['denominator'], w['assessment_id']) == (15, 5, saved['assessment_id'])
    assert w['comparison'] == {'state': 'available', 'outcome': 'significant_change', 'assessment_id': saved['assessment_id'], 'baseline_window_id': env.b}


def test_e89_an_unconfigured_owner_leaves_the_series_not_installed(env):
    app = app_of(env, definition=None)
    data = history(app)
    assert {'metric_key': 'matched_age_likes', 'version': None, 'unit': 'likes', 'state': 'unavailable', 'reason': 'method_not_installed'} in data['metrics']
    assert all(row['point'] is None for row in data['intervals'])
    # The installed series stay available.
    assert {row['metric_key']: row['state'] for row in data['metrics']}['posts'] == 'available'


def test_e86_the_point_of_a_withdrawn_window_is_withheld(env):
    app = app_of(env)
    saved = mc7(app, env.w, env.b)
    env.recent.withdraw('101', OPERATOR)
    w = points(app)[env.w]
    assert (w['value'], w['reason'], w['assessment_id']) == (None, 'support_unavailable', saved['assessment_id'])
    assert w['comparison']['state'] == 'withheld'


def test_e88_a_window_below_the_minimum_sample_is_not_usable(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    small = env.window('06:00', env.posts((1, 2), first=1))
    env.owner()
    point = points(app_of(env))[small]
    assert (point['value'], point['reason'], point['bound'], point['comparison']) == (None, 'assessment_not_usable', None, NO_COMPARISON)


def test_e91_the_cursor_reaches_every_window(env):
    more = [env.window(end, env.posts((1, 2, 3), first=first)) for end, first in (('08:00', 301), ('09:00', 401))]
    app = app_of(env)
    seen, cursor, pages = set(), None, 0
    while True:
        data = history(app, limit=1, **({'cursor': cursor} if cursor else {}))
        pages += 1
        seen |= {row['window_id'] for row in data['intervals'] if row['window_id']}
        cursor = data['next_cursor']
        if cursor is None:
            break
        assert pages < 50
    assert {env.b, env.w, *more} <= seen and pages >= 4


@pytest.mark.parametrize('cadence', ['"60"', 'true', '60.0', '0', '1441', '1e400'])
def test_e120_a_damaged_cadence_gives_window_unreadable(env, cadence):
    app = app_of(env)
    saved = mc7(app, env.w, env.b)
    # The producer of the revision is `RecentMonitoring.configure`; the test writes `cadence_minutes`.
    env.sql("UPDATE monitoring_topic_revisions SET document=jsonb_set(document,'{cadence_minutes}',%s::jsonb)", cadence)
    status, body = Api(app).get('/monitoring/topics/cushion/history?metric=matched_age_likes')
    assert status == 200, body
    w = {row['window_id']: row['point'] for row in body['data']['intervals'] if row['window_id']}[env.w]
    assert (w['value'], w['reason']) == (None, 'window_unreadable')
    assert mc7(app, env.w, None, status=409) == 'monitoring_state_unreadable'
    assert read(app, '/monitoring/assessments/engagement/' + saved['assessment_id'])['data']['comparison'] is None


def test_e127_the_number_form_in_mr10(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts((2, 3), first=1))
    w = env.window('07:00', env.posts((4, 6), first=101))
    env.owner()
    found = points(app_of(env, definition=replace(D, minimum_sample_posts=2)))
    assert (found[b]['value'], found[b]['reason']) == (2.5, None) and type(found[b]['value']) is float
    assert (found[w]['value'], found[w]['reason']) == (5, None) and type(found[w]['value']) is int


def test_e137_a_withdrawn_out_of_band_post_withholds_the_point(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts((1, 2, 3, 4, 100), first=1))
    w = env.window('07:00', [*env.posts(F_DETECTION, first=101), Post('201', 50, age=5000), Post('202', 60, age=5000)])
    env.owner()
    app = app_of(env)
    mc7(app, w, b)
    assert points(app)[w]['value'] == 15
    env.recent.withdraw('201', OPERATOR)
    assert (points(app)[w]['value'], points(app)[w]['reason']) == (None, 'support_unavailable')


def test_e139_equal_recorded_times_name_the_greater_id(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    other = env.window('05:00', env.posts((1, 2, 3), first=501))
    b, w = env.fixture_f()
    env.owner()
    app = app_of(env)
    first, second = mc7(app, w, b), mc7(app, w, other)
    times = {read(app, '/monitoring/assessments/engagement/' + saved['assessment_id'])['data']['recorded_at'] for saved in (first, second)}
    assert len(times) == 1
    newest = max(first['assessment_id'], second['assessment_id'])
    point = points(app)[w]
    assert point['assessment_id'] == newest == point['comparison']['assessment_id']
    assert point['comparison']['baseline_window_id'] == (b if newest == first['assessment_id'] else other)


def test_e140_a_changed_configured_definition_is_not_assessed(env):
    mc7(app_of(env), env.w, env.b)
    point = points(app_of(env, definition=replace(D, minimum_increase=6)))[env.w]
    assert (point['value'], point['assessment_id'], point['comparison']) == (15, None, NO_COMPARISON)


@pytest.mark.parametrize('key, value', [('reference_age_seconds', '0'), ('age_tolerance_seconds', '3601'), ('minimum_ratio', '1'),
                                        ('metric', '"view_count"'), ('missing_value_policy', '"drop"'), ('minimum_sample_posts', '0')])
def test_e154_a_refused_stored_definition_keeps_the_point_value(env, key, value):
    app = app_of(env)
    saved = mc7(app, env.w, env.b)
    # The producer of the row is `EngagementAlerts.assess`; the test writes one field of the pinned definition.
    env.sql("UPDATE monitoring_engagement_assessments SET method=jsonb_set(method,ARRAY['definition',%s],%s::jsonb)", key, value)
    point = points(app)[env.w]
    assert (point['value'], point['assessment_id'], point['comparison']) == (15, None, NO_COMPARISON)
    assert Api(app).get('/monitoring/assessments/engagement/' + saved['assessment_id'])[0] == 200
    assert Api(app).get('/monitoring/assessments?method=engagement')[0] == 200


def test_e149_a_policy_expiry_withholds_the_point(env):
    env.recent.set_policy({**POLICY, 'expires_at': (env.clock.at + timedelta(seconds=1)).isoformat()}, OPERATOR, expected_version=1)
    app = app_of(env)
    mc7(app, env.w, env.b)
    assert points(app)[env.w]['value'] == 15
    env.clock.advance(seconds=2)
    assert (points(app)[env.w]['value'], points(app)[env.w]['reason']) == (None, 'support_unavailable')


def _saturated(env):
    return env.live('07:00', (20, 30, 40), first=101, pagination_remaining=True), D


def _incomplete(env):
    window = env.live('07:00', (20, 30, 40), first=101)
    # The producer of the window is `save_collection_in_transaction` (S19 builder); the test changes its receipt count.
    env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{returned_records}','4') WHERE id=%s", window)
    return window, D


def _partial(env):
    return env.window('07:00', env.posts(F_DETECTION, first=101), coverage='partial'), D


def _withhold(env):
    return env.window('07:00', [*env.posts((10, 12, 15), first=101), Post('199', None)]), replace(D, missing_value_policy='withhold')


def _capability(env):
    return env.window('07:00', env.posts(F_DETECTION, first=101)), D


def _tolerance(env):
    env.add_topic('fast', {**env.settings, 'cadence_minutes': 10})
    return env.window('07:00', env.posts(F_DETECTION, first=101), topic='fast'), replace(D, indexing_delay_seconds=0)


@pytest.mark.parametrize('build', [_saturated, _incomplete, _partial, _withhold, _capability, _tolerance],
                         ids=['next-token', 'live-incomplete', 'offline-partial', 'withhold-missing', 'capability-absent', 'tolerance-above-cadence'])
def test_e141_each_window_limitation_gives_a_null_point(stack, tmp_path, monkeypatch, build):
    env = Engagement(stack, tmp_path)
    env.owner()
    window, definition = build(env)
    if build is _capability:
        entry = capabilities.replace_entry(capabilities.entry('x-recent-search'), route_id='offline-x-json', metrics=('x_public_reply_count',))
        monkeypatch.setitem(capabilities._BY_ID, 'offline-x-json', entry)
    topic = 'fast' if build is _tolerance else 'cushion'
    data = read(app_of(env, definition=definition), f'/monitoring/topics/{topic}/history?metric=matched_age_likes')['data']
    found = {row['window_id']: row['point'] for row in data['intervals'] if row['window_id']}
    assert (found[window]['value'], found[window]['reason'], found[window]['bound']) == (None, 'assessment_not_usable', None)
    assert all(point['bound'] in (None, 'exact') for point in found.values())


def test_e145_a_database_without_the_engagement_tables(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b, w = env.fixture_f()
    QuantitativeAlerts(env.recent).migrate()
    SemanticAlerts(env.recent).migrate()
    migrate_pages(stack)
    app = app_of(env)
    listed = read(app, '/monitoring/assessments?method=engagement')['data']
    assert (listed['assessments'], listed['assessment_count'], listed['next_cursor']) == ([], 0, None)
    assert Api(app).get('/monitoring/assessments/engagement/' + MISSING)[1]['error']['reason'] == 'monitoring_assessment_not_found'
    found = points(app)
    assert (found[b]['value'], found[w]['value']) == (3, 15) and found[w]['comparison'] == NO_COMPARISON
    assert 'assess_engagement' not in read(app, '/monitoring/topics/cushion')['allowed_actions']
    with served(app) as client:
        from s29_support import open_inbox
        inbox = open_inbox(client.url)
    assert inbox.status == 200 and inbox.items == [] and 'X engagement alert' not in inbox.everything
    assert env.rows('SELECT count(*) AS n FROM unnest(%s::text[]) t WHERE to_regclass(t) IS NOT NULL', list(TABLES))[0]['n'] == 0


# AC7: `/inbox` (E94, E151).

def test_e94_the_inbox_lists_engagement_after_volume_and_semantic(stack, tmp_path):
    env = Engagement(stack, tmp_path)
    b = env.window('06:00', env.posts((1, 2, 3), first=1))
    w = env.window('07:00', env.posts(range(10, 20), first=101))
    m1 = M1(env.recent)
    env.owner()
    migrate_pages(stack)
    assert m1.assess(w, b)['outcome'] == 'significant_change'
    assert m1.judge(w)['outcome'] == 'possible_controversy'
    app = app_of(env)
    saved = mc7(app, w, b)
    with served(app) as client:
        from s29_support import open_inbox
        inbox = open_inbox(client.url)
    assert inbox.status == 200
    # S29 AC13: one list of all kinds, newest first, then the greatest event ID (the clock of this fixture gives equal times).
    assert [item['event_id'] for item in inbox.items] == [item['event_id'] for item in
        sorted(inbox.items, key=lambda item: (item['created_at'], item['event_id']), reverse=True)]
    labels = [(href, label) for href, text in inbox.page['links'] for label in re.findall(r'^(X volume alert|Semantic X alert|X engagement alert) ', text)]
    assert sorted(label for _, label in labels) == ['Semantic X alert', 'X engagement alert', 'X volume alert']
    assert [href for href, label in labels if label == 'X engagement alert'] == ['/monitoring/engagement-assessments/' + saved['assessment_id']]


SENTENCES = {
    'v1': 'Synthetic sample matched-age engagement threshold crossed: median likes 3 → 15. Market coverage is unknown.',
    'synthetic': 'Synthetic sample engagement threshold crossed: median likes 3 → 15. Market coverage is unknown.',
    'live': ('X recent-search sample young-age engagement threshold crossed: median likes 3 → 30 '
             '(age is an upper bound from the receipt time). Market coverage is unknown.'),
    'half': 'Synthetic sample engagement threshold crossed: median likes 2.5 → 10.5. Market coverage is unknown.',
    'withdrawn': 'Retained X engagement alert. Current support unavailable; no current engagement claim.',
}


# S29 AC20: the facts that each sentence states: the sample, the post age and the two medians.
FACTS = {
    'v1': ('Synthetic sample', 'Measured post age', '3', '15'), 'synthetic': ('Synthetic sample', 'Measured post age', '3', '15'),
    'live': ('Supplied X sample', 'Young posts; the age is an upper bound from the receipt time', '3', '30'),
    'half': ('Synthetic sample', 'Measured post age', '2.5', '10.5'), 'withdrawn': None,
}


@pytest.mark.parametrize('case', list(SENTENCES))
def test_e151_the_four_sentences_on_the_inbox(stack, tmp_path, case):
    env = Engagement(stack, tmp_path)
    migrate_pages(stack)
    definition = replace(D, minimum_sample_posts=2) if case == 'half' else D
    if case == 'live':
        b, w = env.live_pair()
    elif case == 'half':
        b, w = env.window('06:00', env.posts((2, 3), first=1)), env.window('07:00', env.posts((10, 11), first=101))
    else:
        b, w = env.fixture_f()
    owner = env.owner(definition=definition, version=V1 if case == 'v1' else LIVE_PAGE)
    assert owner.assess(w, b, OPERATOR, request_id='e151')['outcome'] == 'significant_change'
    if case == 'withdrawn':
        env.recent.withdraw('101', OPERATOR)
    app = app_of(env, definition=definition)
    [notice] = app.engagement_alerts.notifications(OPERATOR)
    assert notice['message'] == SENTENCES[case]
    with served(app) as client:
        from s29_support import open_inbox
        inbox = open_inbox(client.url)
    assert inbox.status == 200 and sum(label.startswith('X engagement alert ') for _, label in inbox.page['links']) == 1
    shown = [inbox.value(label) for label in ('Sample', 'Post age', 'Baseline window, median likes', 'Detection window, median likes')]
    if case == 'withdrawn':
        assert shown == [[]] * 4 and 'Current support unavailable; no current claim' in inbox.page['text']
    else:
        assert shown == [[value] for value in FACTS[case]] and 'Market coverage is unknown.' in inbox.page['text']


@pytest.mark.parametrize('created_at', ['10000-01-01T00:00:00Z', '0001-01-01T00:00:00+05:00', '9999-12-31T23:59:59-05:00', 'infinity'])
def test_ac7_a_damaged_alert_time_keeps_the_inbox(stack, tmp_path, created_at):
    # S23-r1 C3: a stored alert time that Python cannot hold is unreadable text in its entry; the inbox stays (AC7, C3.7).
    env = Engagement(stack, tmp_path)
    b, w = env.fixture_f()
    migrate_pages(stack)
    owner = env.owner(definition=D, version=LIVE_PAGE)
    assert owner.assess(w, b, OPERATOR, request_id='c3')['outcome'] == 'significant_change'
    app = app_of(env)
    [control] = app.engagement_alerts.notifications(OPERATOR)
    assert datetime.fromisoformat(control['created_at']).tzinfo is not None
    # The producer of the row is `EngagementAlerts.assess`; the test writes the stored alert time.
    env.sql('UPDATE monitoring_engagement_alerts SET created_at=%s::timestamptz', created_at)
    [notice] = app.engagement_alerts.notifications(OPERATOR)
    assert notice == {**control, 'created_at': STORED_UNREADABLE}
    with served(app) as client:
        from s29_support import open_inbox
        inbox = open_inbox(client.url)
    assert inbox.status == 200 and sum(label.startswith('X engagement alert ') for _, label in inbox.page['links']) == 1 and control['href'] in inbox.hrefs


# AC11: the shell addresses (E95); AC15: the installed M2 refusal (E93) and the volume answers (E122).

def test_e95_the_engagement_addresses_serve_the_monitoring_shell(env, stack):
    migrate_pages(stack)
    app = app_of(env)
    saved = mc7(app, env.w, env.b)
    shells = ('/monitoring/engagement-assessments', '/monitoring/engagement-assessments/not-a-uuid',
              '/monitoring/engagement-assessments/' + MISSING, '/monitoring/engagement-assessments/' + saved['assessment_id'])
    with served(app) as client:
        for path in shells:
            status, _, page = request(client.url, path=path)
            assert status == 200 and page.count('<section data-monitoring ') == 1, path
        for path in ('/monitoring/engagement-assessments/a/b', '/monitoring/engagement-assessments/', '/monitoring/engagement-assessment'):
            assert request(client.url, path=path)[0] == 404, path


def test_e93_m2_keeps_two_methods(env, stack):
    migrate_pages(stack, monitoring=True)
    app = app_of(env)
    saved = mc7(app, env.w, env.b)
    for method in ('engagement', 'volume'):
        status, body = Api(app).get(f'/monitoring/alerts/{method}/{saved["alert_id"]}/investigations')
        assert (status, body['error']['reason']) == (404, 'monitoring_alert_not_found'), method


def test_e122_a_damaged_measurement_time_leaves_the_volume_answers(env, stack):
    migrate_pages(stack, monitoring=True)
    app = app_of(env, monitoring_threshold=VolumeThreshold(1, 1, 2))
    status, body = Api(app).post('/monitoring/assessments/volume', {'request_id': str(uuid.uuid4()),
                                                                     'payload': {'detection_window_id': env.w, 'baseline_window_id': env.b}})
    assert status == 200, body
    volume = body['data']['assessment_id']
    before = (read(app, '/monitoring/assessments/volume/' + volume)['data'], history(app, metric='posts'))
    # The producer of the capture is `RecentMonitoring.poll`; the test writes a time that Python cannot hold.
    env.sql("UPDATE recent_x_observations SET metric_measured_at='9999-12-31T23:59:59-05:00'::timestamptz WHERE native_id='101'")
    after = (read(app, '/monitoring/assessments/volume/' + volume)['data'], history(app, metric='posts'))
    assert after == before and before[0]['comparison'] is not None
    assert mc7(app, env.w, env.b, status=409) == 'monitoring_state_unreadable'

"""S20 AC11 and AC18 over HTTP: the M1 shell addresses, the retired form routes and the kept English pages (rows E62, E93, E94, E115, E155)."""

import json
import re

import pytest

from decisions_support import served
from live_x_support import BASELINE_END, DETECTION_END, posts_in, save_live_window
from s20_support import M1, digest, live_topic
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.recent.rules import StateUnreadable
from test_recent_monitoring import OPERATOR, SETTINGS, no_external_io as recent_no_external_io
from test_monitoring_promotion import prepared
from test_review import request
from test_s19_live_volume import offline_window, review_app
from test_s19_r2_fixes import tamper_sql

no_external_io = recent_no_external_io
MISSING = '00000000-0000-4000-8000-000000000007'
SHELLS = ('/monitoring/topics', '/monitoring/topics/cushion', '/monitoring/observations/' + MISSING, '/monitoring/assessments',
          '/monitoring/assessments/' + MISSING, '/monitoring/semantic-assessments', '/monitoring/semantic-assessments/' + MISSING)
MALFORMED = ('/monitoring/topics/A', '/monitoring/topics/a%2Fb', '/monitoring/topics/' + 'a' * 81, '/monitoring/observations/NOT-A-UUID',
             '/monitoring/assessments/x', '/monitoring/semantic-assessments/x')
ABSENT = ('/monitoring/topics/a/b', '/monitoring/observations/x/y', '/monitoring/topics/', '/monitoring/observations', '/monitoring/observations/')


@pytest.fixture
def served_app(stack, tmp_path):
    recent = live_topic(stack, tmp_path)
    app = review_app(stack, recent, monitoring_operator=True, monitoring_threshold=VolumeThreshold(1, 3, 3))
    with served(app) as client:
        yield recent, app, client


def test_ac11_e155_each_shell_address_serves_m1_and_an_empty_or_extra_segment_is_404(served_app):
    recent, _, client = served_app
    assert len(SHELLS) == 7 and len(MALFORMED) == 6
    before = digest(recent.db)
    for path in SHELLS + MALFORMED:
        status, _, page = request(client.url, path=path)
        assert status == 200, path
        assert page.count('<section data-monitoring ') == 1 and page.count('data-workspace-detail') == 1, path
        assert re.search(r'data-monitoring data-runtime-interval-seconds="\d+" data-revalidation-interval-seconds="\d+"', page), path
        assert '<form method="post" action="/monitoring' not in page, path
    for path in ABSENT:
        assert request(client.url, path=path)[0] == 404, path
    assert digest(recent.db) == before


def test_ac18_the_five_form_routes_answer_404_after_the_shared_checks_and_write_no_row(served_app):
    recent, app, client = served_app
    settings = json.dumps(SETTINGS)
    forms = {'/monitoring/topics': {'topic_key': 'toner', 'settings': settings, 'request_id': 'old', 'expected_version': '0'},
             '/monitoring/topics/cushion': {'topic_key': 'cushion', 'settings': settings, 'request_id': 'old', 'expected_version': '1'},
             '/monitoring/topics/cushion/poll': {'window_end': '2026-10-28T09:00:00Z'},
             '/monitoring/assessments': {'request_id': 'old', 'detection_window_id': MISSING, 'baseline_window_id': ''},
             '/monitoring/semantic-assessments': {'request_id': 'old', 'window_id': MISSING}}
    assert len(forms) == 5
    before = digest(recent.db)
    for path, fields in forms.items():
        assert request(client.url, 'POST', path, {'csrf': app.csrf, **fields})[0] == 404, path
        assert request(client.url, 'POST', path, {'csrf': 'forged', **fields})[0] == 422, path
        assert request(client.url, 'POST', path, {'csrf': app.csrf, **fields}, headers={'Origin': 'https://example.invalid'})[0] == 403, path
    assert digest(recent.db) == before


def test_ac18_the_retired_view_functions_are_gone_and_the_kept_functions_stay():
    from smi_review import alert_views, recent_views, semantic_views
    assert [name for name in ('configuration', 'index', 'topic') if hasattr(recent_views, name)] == []
    assert not hasattr(alert_views, 'index') and not hasattr(semantic_views, 'index')
    kept = (recent_views.observation, recent_views.window, recent_views.promotion_result, alert_views.detail, semantic_views.detail)
    assert len(kept) == 5 and all(callable(function) for function in kept)


def test_e62_the_inbox_and_the_alert_page_name_the_lower_bound(served_app, tmp_path):
    recent, app, client = served_app
    old = QuantitativeAlerts(recent, threshold=VolumeThreshold(1, 3, 3), clock=recent.clock)
    baseline, detection = offline_window(recent, tmp_path, '2026-10-28T07:00:00Z', 2, 1), offline_window(recent, tmp_path, '2026-10-28T09:00:00Z', 8, 100)
    exact = old.detect(detection, baseline, OPERATOR, request_id='e62-exact')
    live = QuantitativeAlerts(recent, threshold=VolumeThreshold(1, 3, 3), clock=recent.clock, method_version='distinct-post-volume-live-page-v1')
    first = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2, first=1000))
    second = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=2000), pagination_remaining=True)
    lower = live.detect(second, first, OPERATOR, request_id='e62-lower')
    assert (exact['outcome'], lower['outcome']) == ('significant_change', 'significant_change')
    status, _, inbox = request(client.url, path='/inbox')
    assert status == 200 and inbox.count('X volume alert') == 2
    assert 'Synthetic sample volume threshold crossed: 2 → 8 distinct X posts. Market coverage is unknown.' in inbox
    assert '2 → at least 10 distinct X posts (lower bound; more provider results were not collected)' in inbox
    pages = {name: request(client.url, path='/monitoring/alerts/' + record['alert_id'])[2] for name, record in (('exact', exact), ('lower', lower))}
    assert '<p>Scoped sample: 2 → 8 distinct X posts; increase 6; ratio 4.0.</p>' in pages['exact']
    assert '<p>Scoped sample: 2 → at least 10 distinct X posts; increase at least 8; ratio at least 5.0.</p>' in pages['lower']
    assert 'at least' not in pages['exact']


def test_ac18_the_kept_window_page_still_opens(served_app):
    recent, _, client = served_app
    window = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    status, _, page = request(client.url, path='/monitoring/windows/' + window)
    assert status == 200 and page.count('Capture detail') == 2 and 'Promote selected observations' in page


@pytest.fixture
def alerts(served_app):
    """The two kept alert pages of one saturated live page: `(m1, paths, detection window ID)`."""
    recent, _, _ = served_app
    m1 = M1(recent)
    first = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2, first=1000))
    second = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=2000), pagination_remaining=True)
    return m1, {'volume': '/monitoring/alerts/' + m1.assess(second, first)['alert_id'],
                'controversy': '/monitoring/semantic-alerts/' + m1.judge(second)['alert_id']}, second


def test_s20_r1_c3_the_assess_volume_link_of_each_kept_page_opens_the_topic_view(served_app, alerts):
    _, app, client = served_app
    _, paths, window = alerts
    investigation = app.alert_investigations.investigate('quantitative', paths['volume'].rsplit('/', 1)[1], OPERATOR, request_id='c3')['investigation_id']
    # The volume pages embed the baseline and the detection window, each other page one window.
    for path, windows in (('/monitoring/windows/' + window, 1), (paths['volume'], 2), (paths['controversy'], 1), ('/monitoring/alert-investigations/' + investigation, 2)):
        status, _, page = request(client.url, path=path)
        assert status == 200
        assert re.findall(r'<a href="([^"]*)">Assess volume</a>', page) == ['/monitoring/topics/cushion'] * windows, path


def test_s20_r1_c4_the_kept_alert_pages_render_damaged_values(served_app, alerts):
    recent, app, client = served_app
    _, paths, window = alerts
    investigation = app.alert_investigations.investigate('quantitative', paths['volume'].rsplit('/', 1)[1], OPERATOR, request_id='c4')['investigation_id']
    pages = [*paths.values(), '/monitoring/alert-investigations/' + investigation, '/inbox']
    tamper_sql(recent, window, "repeat('9',5000)")
    for path in pages:
        status, _, page = request(client.url, path=path)
        assert status == 200 and ('9' * 5000 in page) is (path != '/inbox'), path
    with recent.db.connect() as connection:
        # The rows are made by `save_live_window` and the two owners; the test writes values that the readers refuse.
        connection.execute("UPDATE recent_x_observations SET captured_at='infinity'")
        connection.execute("UPDATE monitoring_volume_assessments SET recorded_at='infinity',limitations='7'")
        connection.execute("UPDATE monitoring_semantic_assessments SET recorded_at='infinity',limitations='7',judgments='7'")
    for path in pages:
        status, _, page = request(client.url, path=path)
        assert status == 200 and 'DAMAGED' not in page, path
        assert ('infinity' if path != '/inbox' else '&lt;unreadable stored json&gt;') in page, path


@pytest.mark.clock_sensitive
def test_s20_r1_c4_a_promotion_keeps_the_digits_and_refuses_an_unreadable_time(stack, tmp_path):
    recent, promotion, window = prepared(stack, tmp_path)
    first, second = [row['observation_id'] for row in window['observations']]
    with recent.db.connect() as connection:
        # The rows are made by `RecentMonitoring.poll`; the test writes values that the readers refuse.
        connection.execute("UPDATE recent_x_observations SET acquisition=jsonb_set(acquisition,'{bytes_read}',repeat('9',5000)::jsonb) WHERE id=%s", (first,))
    assert promotion.promote(window['window_id'], (first,), OPERATOR, request_id='digits')['status'] == 'published'
    with recent.db.connect() as connection:
        # After this time the window is damaged (S22-G6).
        connection.execute("UPDATE recent_x_observations SET captured_at='infinity' WHERE id=%s", (second,))
    before = digest(recent.db)
    with pytest.raises(StateUnreadable) as refused:
        promotion.promote(window['window_id'], (second,), OPERATOR, request_id='time')
    assert type(refused.value) is StateUnreadable and digest(recent.db) == before

"""S20 AC11 and AC18 over HTTP: the M1 shell addresses, the retired form routes and the kept English pages (rows E62, E93, E94, E115, E155).

S22 AC15 retired the kept English pages: their addresses serve the shell, and the assertions of their pages read MR5, MR8, IR1 and IR2.
"""

import importlib.util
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
    """S22 AC15 retired the functions that S20 kept: the four view modules do not exist."""
    for name in ('context_views', 'recent_views', 'alert_views', 'semantic_views'):
        assert importlib.util.find_spec(f'smi_review.{name}') is None, name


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
    # S29 AC20: the inbox address serves the shell; NR1 and the N1 render hold the facts of the two retired sentences.
    from s29_support import open_inbox
    inbox = open_inbox(client.url)
    assert inbox.status == 200 and sum(label.startswith('X volume alert ') for _, label in inbox.page['links']) == 2
    facts = {item['href']: item['availability']['facts'] for item in inbox.items}
    assert facts == {'/monitoring/alerts/' + exact['alert_id']: {'sample': 'synthetic', 'baseline_posts': 2, 'detection_posts': 8, 'count_bound': 'exact'},
                     '/monitoring/alerts/' + lower['alert_id']: {'sample': 'supplied', 'baseline_posts': 2, 'detection_posts': 10, 'count_bound': 'lower_bound'}}
    assert sorted(inbox.value('Detection window, distinct X posts')) == ['10', '8'] and inbox.page['text'].count('Market coverage is unknown.') == 2
    assert 'At least this number (lower bound); more provider results were not collected' in inbox.page['text']
    # S22 AC15: the alert address serves the shell; MR8 gives the counts and their bound to the alert view.
    for record in (exact, lower):
        status, _, page = request(client.url, path='/monitoring/alerts/' + record['alert_id'])
        assert status == 200 and '<section data-monitoring ' in page and 'distinct X posts' not in page
    comparisons = {name: client.get('/monitoring/assessments/volume/' + record['assessment_id'])[1]['data']['comparison']
                   for name, record in (('exact', exact), ('lower', lower))}
    assert comparisons['exact'] == {'baseline_posts': 2, 'detection_posts': 8, 'increase_posts': 6, 'ratio': 4.0, 'count_bound': 'exact'}
    assert comparisons['lower'] == {'baseline_posts': 2, 'detection_posts': 10, 'increase_posts': 8, 'ratio': 5.0, 'count_bound': 'lower_bound'}


def test_ac18_the_kept_window_page_still_opens(served_app):
    recent, _, client = served_app
    window = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 2))
    # S22 AC15: the address serves the shell; MR5 has the two captures and IR3 offers the promotion to the operator.
    status, _, page = request(client.url, path='/monitoring/windows/' + window)
    assert status == 200 and '<section data-monitoring ' in page
    status, read = client.get('/monitoring/windows/' + window)
    assert status == 200 and [member['body']['text'] for member in read['data']['members']] == ['cushion sample 1', 'cushion sample 2']
    status, offer = client.get(f'/monitoring/windows/{window}/promotions')
    assert status == 200 and offer['allowed_actions'] == ['promote_captures']


@pytest.fixture
def alerts(served_app):
    """The two alert addresses of one saturated live page: `(m1, paths, detection window ID, receipts)`.

    S22 AC15: the addresses serve the shell. `receipts` has the MC4 and MC5 receipt (alert and assessment IDs) of each method.
    """
    recent, _, _ = served_app
    m1 = M1(recent)
    first = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2, first=1000))
    second = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=2000), pagination_remaining=True)
    receipts = {'volume': m1.assess(second, first), 'controversy': m1.judge(second)}
    return m1, {'volume': '/monitoring/alerts/' + receipts['volume']['alert_id'],
                'controversy': '/monitoring/semantic-alerts/' + receipts['controversy']['alert_id']}, second, receipts


UNREADABLE = {'state': 'unreadable', 'code': 'monitoring_value_unreadable'}


def reads(client, window, receipts, investigation):
    """The M2 and M1 reads of the retired pages (S22 AC15): MR5 of the window, MR8 and IR1 of each method, IR2 of the investigation."""
    paths = {'window': '/monitoring/windows/' + window,
             'volume': '/monitoring/assessments/volume/' + receipts['volume']['assessment_id'],
             'controversy': '/monitoring/assessments/controversy/' + receipts['controversy']['assessment_id'],
             'volume-alert': f"/monitoring/alerts/volume/{receipts['volume']['alert_id']}/investigations",
             'controversy-alert': f"/monitoring/alerts/controversy/{receipts['controversy']['alert_id']}/investigations",
             'investigation': '/monitoring/alert-investigations/' + investigation}
    found = {}
    for name, path in paths.items():
        status, body = client.get(path)
        assert status == 200, (name, body)
        found[name] = body['data']
    return found


def test_s20_r1_c3_the_assess_volume_link_of_each_kept_page_opens_the_topic_view(served_app, alerts):
    _, app, client = served_app
    _, paths, window, receipts = alerts
    investigation = app.alert_investigations.investigate('quantitative', receipts['volume']['alert_id'], OPERATOR, request_id='c3')['investigation_id']
    for path in ('/monitoring/windows/' + window, paths['volume'], paths['controversy'], '/monitoring/alert-investigations/' + investigation):
        status, _, page = request(client.url, path=path)
        assert status == 200 and '<section data-monitoring ' in page, path
    # The window and alert views link each shown window to `/monitoring/topics/<topic_key>` (`window-topic`). The volume views show
    # the baseline and the detection window, each other view one window; the investigation view shows the MR8 of its alert.
    found = reads(client, window, receipts, investigation)
    links = {'window': [found['window']['topic_key']],
             'volume': [item['topic_key'] for item in found['volume']['windows'].values() if item],
             'controversy': [item['topic_key'] for item in found['controversy']['windows'].values() if item]}
    assert links == {'window': ['cushion'], 'volume': ['cushion'] * 2, 'controversy': ['cushion']}
    assert found['investigation']['alert']['assessment_id'] == receipts['volume']['assessment_id']
    assert found['investigation']['alert']['topic_key'] == 'cushion' and len(found['investigation']['recent_dependencies']) == 2


def test_s20_r1_c4_the_kept_alert_pages_render_damaged_values(served_app, alerts):
    recent, app, client = served_app
    _, paths, window, receipts = alerts
    investigation = app.alert_investigations.investigate('quantitative', receipts['volume']['alert_id'], OPERATOR, request_id='c4')['investigation_id']
    pages = [*paths.values(), '/monitoring/alert-investigations/' + investigation, '/inbox']
    tamper_sql(recent, window, "repeat('9',5000)")
    for path in pages:
        status, _, page = request(client.url, path=path)
        assert status == 200 and '9' * 5000 not in page, path
    from s29_support import open_inbox
    shown = open_inbox(client.url)
    assert len(shown.items) == 2 and '9' * 5000 not in shown.everything
    # S22 AC15: the M1 and M2 reads give the integer that the reader cannot hold as the unreadable value and keep the other values.
    found = reads(client, window, receipts, investigation)
    shown = [found['window'], found['volume']['windows']['detection'], found['controversy']['windows']['window']]
    assert [item['acquisition']['elapsed_seconds'] for item in shown] == [UNREADABLE] * 3
    assert [item['acquisition']['requests'] for item in shown] == [1] * 3 and '9' * 5000 not in json.dumps(found)
    assert found['investigation']['alert']['alert_id'] == receipts['volume']['alert_id']
    with recent.db.connect() as connection:
        # The rows are made by `save_live_window` and the two owners; the test writes values that the readers refuse.
        connection.execute("UPDATE recent_x_observations SET captured_at='infinity'")
        connection.execute("UPDATE monitoring_volume_assessments SET recorded_at='infinity',limitations='7'")
        connection.execute("UPDATE monitoring_semantic_assessments SET recorded_at='infinity',limitations='7',judgments='7'")
    for path in pages:
        status, _, page = request(client.url, path=path)
        assert status == 200 and 'DAMAGED' not in page, path
    # S29 AC13: both alerts stay in NR1. The damaged assessments give no fact, and the screen shows the named texts.
    inbox = open_inbox(client.url)
    assert inbox.status == 200 and 'DAMAGED' not in inbox.everything
    assert {item['owner_kind']: item['availability'] for item in inbox.items} == {
        'volume': {'current_support': 'available', 'facts': None}, 'controversy': {'current_support': 'unavailable', 'facts': None}}
    assert {'Current support unavailable; no current claim', 'The current finding of this alert cannot be read.'} <= set(inbox.page['text'])
    found = reads(client, window, receipts, investigation)
    assert 'DAMAGED' not in json.dumps(found)
    assert [member['captured_at'] for member in found['window']['members']] == [UNREADABLE] * 10
    for method in ('volume', 'controversy'):
        assert (found[method]['recorded_at'], found[method]['limitations']) == (UNREADABLE, UNREADABLE), method
        assert found[f'{method}-alert']['alert']['recorded_at'] == UNREADABLE, method
    assert found['investigation']['alert']['recorded_at'] == UNREADABLE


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

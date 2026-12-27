"""S21 composition: the installed application serves MR10 beside the unchanged M1 routes and pages (AC1, AC17)."""

from decisions_support import exchange, served
from s21_support import DATA_KEYS, H1_TABLE, brief, h1
from smi_review.history_reads import HistoryReads
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io
from test_s19_live_volume import review_app

no_external_io = recent_no_external_io


def test_e01_e76_the_application_serves_mr10_and_keeps_the_installed_pages(stack, tmp_path):
    history = h1(stack, tmp_path)
    app = review_app(stack, history.recent, monitoring_operator=True)
    assert app.history.recent is app.recent and app.history.polling is app.recent_polling and app.history.volume is app.alerts and app.history.controversy is app.semantic_alerts
    routes = [(route.method, route.pattern) for route in app.api.routes]
    [added] = HistoryReads(app.history, lambda: OPERATOR).routes()
    assert routes.count((added.method, added.pattern)) == 1 and added.method == 'GET' and added.reasons
    assert len([pattern for _, pattern in routes if pattern.startswith('/monitoring')]) == 24
    window = history.rows()[5]['window_id']
    with served(app) as client:
        status, body = client.get('/monitoring/topics/cushion/history')
        assert status == 200 and set(body['data']) == DATA_KEYS and [brief(row) for row in body['data']['intervals']] == H1_TABLE
        status, _, raw = exchange(client.url, 'GET', '/monitoring/windows/' + window)
        page = raw.decode()
        read_status, read = client.get('/monitoring/windows/' + window)
    assert status == 200 and '<section data-monitoring ' in page
    assert read_status == 200 and read['data']['topic_key'] == 'cushion'


def test_a_withheld_answer_names_the_topic_only(stack, tmp_path, monkeypatch):
    history = h1(stack, tmp_path)
    read = history.history.read
    monkeypatch.setattr(history.history, 'read', lambda *args, **options: (read(*args, **options)[0], {'checked_at': None, 'frontier': None, 'expiries': ()}))
    status, body = history._send('GET', history.path())
    assert status == 200 and body['content_state'] != 'governed' and body['data'] == {'selection': {'kind': 'monitoring_history', 'topic_key': 'cushion'}, 'reason': 'unavailable'}

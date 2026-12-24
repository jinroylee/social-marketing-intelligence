"""Checks of retired monitoring page assertions that the S20 edits of older tests left without an equal check.

Real PostgreSQL and loopback HTTP; the X and model answers are local simulations.
"""

import json
import uuid
from datetime import timedelta
from urllib.request import OpenerDirector

from decisions_support import served
from smi_review import ReviewApp
from test_live_recent import WORKER, boundary, enabled, response, setup_polling
from test_recent_monitoring import NOW, READER, no_external_io as recent_no_external_io
from test_review import request
from test_s19_live_semantic import THRESHOLD, semantic, window
from test_s19_live_volume import review_app
from test_s19_live_windows import live_store

no_external_io = recent_no_external_io
VERSION, VERSION_1 = 'bounded-quality-controversy-live-page-v1', 'bounded-quality-controversy-v1'


def test_the_product_records_a_controversy_assessment_only_with_its_own_version(stack, tmp_path):
    """`test_r69_semantic_form_and_query_method_version_are_rejected` now ends with no record, so its two checks of the history see nothing."""
    recent = live_store(stack, tmp_path)
    window_id = window(recent, 4, saturated=True)
    owner, _, model = semantic(recent)
    app = review_app(stack, recent, monitoring_operator=True, monitoring_controversy_threshold=THRESHOLD,
                     model_route=owner.model_route, model_transport=model, model_credential=owner.model_credential)
    action = '/monitoring/assessments/controversy'
    with served(app) as client:
        refused = client.post(action + '?method_version=' + VERSION_1, {'request_id': str(uuid.UUID(int=1)), 'payload': {'window_id': window_id}})
        assert refused[0] == 400 and owner.history(READER) == []
        status, saved = client.post(action, {'request_id': str(uuid.UUID(int=2)), 'payload': {'window_id': window_id}})
        assert status == 200, saved
    history = owner.history(READER)
    assert [(record['assessment_id'], record['method']['version']) for record in history] == [(saved['receipt']['assessment_id'], VERSION)]
    assert VERSION_1 not in json.dumps(history)


def test_no_topic_or_window_response_holds_the_provider_credential(stack, tmp_path, monkeypatch):
    """The old topic page was one response; M1 has a shell and four reads, and the window page stays."""
    config = enabled()
    secret = config.bearer_token
    _, poller, _ = setup_polling(stack, tmp_path, config=config)
    original_open = OpenerDirector.open
    boundary(monkeypatch, [(200, response())])
    collected = poller.run_due(WORKER)
    monkeypatch.setattr(OpenerDirector, 'open', original_open)
    assert collected['status'] == 'collected' and secret
    topic, window_path = '/monitoring/topics/cushion', '/monitoring/windows/' + collected['window_id']
    paths = [topic, window_path, *('/api/v1' + path for path in ('/monitoring/topics', topic, topic + '/windows', topic + '/captures', window_path))]
    with served(ReviewApp(stack[0], monitoring_clock=lambda: NOW + timedelta(minutes=1))) as client:
        for path in paths:
            status, headers, body = request(client.url, path=path)
            assert status == 200, path
            assert secret not in body and secret not in str(headers), path

"""M2 AC8 and AC11, part B: the browser reads that the client shows for a row with the two stored values (E55) and with a refused HTTP status (E70)."""

from __future__ import annotations

import uuid

import pytest
from psycopg import sql

from a1_support import loopback
from m2_support import FEATURES, N, V, EndpointConnection, Features, file_f, file_g
from test_recent_monitoring import no_external_io as recent_no_external_io
from test_review import running

pytestmark = pytest.mark.clock_sensitive

no_external_io = recent_no_external_io
REASON = 'model_http_status_429'
METHODS = {'controversy': 'controversy', 'shift': 'semantic_shift'}
CONVERSATIONS = {'enabled': True, 'retention_days': 30, 'draft_retention_days': 7, 'max_context_turns': 10, 'max_context_bytes': 16384}


@pytest.fixture
def features(stack, tmp_path):
    return Features(stack, tmp_path)


def read(api, path):
    status, body = api.get(path)
    assert status == 200, body
    return body['data']


@pytest.mark.parametrize(('feature', 'method'), METHODS.items())
def test_e55_mr8_gives_the_two_values_and_an_unreadable_mark(features, feature, method):
    app = features.app(file_g(features.db), EndpointConnection(features.answer), V)
    attempt = features.run(app, feature)
    assert attempt.outcome == ('succeeded', None)
    with running(app) as url:
        path = f'/monitoring/assessments/{method}/{attempt.row["id"]}'
        shown = read(loopback(url), path)['configuration']
        assert (shown['endpoint'], shown['model_contract'], shown['model']) == (N, 'operator_declared', 'gpt-5.5')
        with features.db.connect() as connection:
            connection.execute(sql.SQL("UPDATE {} SET configuration=jsonb_set(configuration, '{{model_contract}}', '\"x\"')").format(sql.Identifier(FEATURES[feature])))
        shown = read(loopback(url), path)['configuration']
        assert shown['model_contract'] == {'state': 'unreadable', 'code': 'monitoring_value_unreadable'} and shown['endpoint'] == N


@pytest.mark.parametrize(('feature', 'method'), METHODS.items())
def test_e70_mr7_and_mr8_give_the_reason_with_the_number(features, feature, method):
    app = features.app(file_f(features.db), EndpointConnection(features.answer, status=429))
    attempt = features.run(app, feature)
    with running(app) as url:
        api = loopback(url)
        (row,) = read(api, f'/monitoring/assessments?method={method}')['assessments']
        one = read(api, f'/monitoring/assessments/{method}/{attempt.row["id"]}')
    assert (row['assessment_id'], row['status'], row['reason']) == (str(attempt.row['id']), 'transport_uncertain', REASON)
    assert (one['status'], one['reason']) == ('transport_uncertain', REASON)


def test_e70_the_answer_of_a_conversation_gives_the_reason_with_the_number(features):
    connection = EndpointConnection(features.answer, status=429)
    app = features.app(file_f(features.db, conversations=CONVERSATIONS), connection)
    app.conversations.migrate()
    with running(app) as url:
        api = loopback(url)

        def command(path, payload, **head):
            status, body = api.post(path, {'request_id': str(uuid.uuid4()), 'payload': payload, **head})
            assert status == 200, body
            return body['data']
        conversation = command('/conversations', {})['conversation_id']
        turn = command(f'/conversations/{conversation}/turns', {'input': 'What skincare account is in our knowledge?', 'draft_version': None}, expected_head=0)['turn_id']
        command(f'/conversation-turns/{turn}/answer', {})
        answer = read(api, f'/conversation-turns/{turn}')['answer']
    assert (answer['status'], answer['reason'], len(connection.calls)) == ('transport_uncertain', REASON, 1)

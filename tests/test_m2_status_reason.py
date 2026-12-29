"""M2 AC11: an attempt keeps the number of a refused HTTP status and nothing else of the reply (E69), and a complete reply settles (E71)."""

from __future__ import annotations

import json
import logging

import pytest

from m2_support import CREDENTIAL, FEATURES, Features, Loopback, file_f, http_reply
from smi_campaigns.responses import ResponsesHTTPTransport
from test_recent_monitoring import no_external_io as recent_no_external_io

pytestmark = pytest.mark.clock_sensitive

no_external_io = recent_no_external_io
STATUSES = [101, 204, 302, 400, 401, 404, 429, 500, 599]


@pytest.fixture
def features(stack, tmp_path):
    return Features(stack, tmp_path)


def refusal(status):
    return http_reply(b'SENSITIVE-BODY', 'X-Test: SENSITIVE-HEADER', 'Location: http://sensitive.example.com/SENSITIVE-PLACE', 'Connection: close',
                      status=f'{status} SENSITIVE-PHRASE')


def private(features, *texts) -> bool:
    """Whether no text and no row of a model or cost table holds a part of the reply or the credential."""
    rows = features.texts()
    assert rows
    return not any(secret in text for text in (*rows, *texts) for secret in ('SENSITIVE', 'sensitive.example', CREDENTIAL))


def test_e69_each_status_other_than_200_keeps_its_number(features, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    for status in STATUSES:
        with Loopback(refusal(status)) as server:
            app = features.app(file_f(features.db), server.connect)
            attempt = features.run(app, 'criteria', f'status-{status}')
            assert attempt.outcome == ('transport_uncertain', f'model_http_status_{status}')
            assert features.admission(attempt) == 'dispatched' and attempt.row['usage'] is None
            assert (server.connections, len(server.requests)) == (1, 1)
            again = features.run(app, 'criteria', f'status-{status}')
            assert again.row == attempt.row and server.connections == 1
            assert private(features, json.dumps(attempt.result, default=str))
    captured = capsys.readouterr()
    assert private(features, caplog.text, captured.out, captured.err)


@pytest.mark.parametrize('feature', FEATURES)
def test_e69_each_feature_keeps_the_number(features, feature):
    with Loopback(refusal(429)) as server:
        app = features.app(file_f(features.db), server.connect)
        attempt = features.run(app, feature)
        assert attempt.outcome == ('transport_uncertain', 'model_http_status_429')
        assert attempt.result['reason'] == 'model_http_status_429' and features.admission(attempt) == 'dispatched'
        assert features.run(app, feature).row == attempt.row
        assert (server.connections, len(server.requests)) == (1, 1)
        assert private(features, json.dumps(attempt.result, default=str))


def test_e69_the_exception_holds_the_number_and_no_part_of_the_reply():
    with Loopback(refusal(429)) as server, pytest.raises(RuntimeError) as caught:
        ResponsesHTTPTransport(enabled=True, connection_factory=server.connect).create({}, credential=CREDENTIAL, timeout_seconds=5, max_response_bytes=1000)
    error = caught.value
    assert error.status == 429 and error.__cause__ is None and error.__context__ is None
    assert not any(secret in repr(error) + str(error) + repr(vars(error)) for secret in ('SENSITIVE', CREDENTIAL))


@pytest.mark.parametrize('feature', FEATURES)
def test_e71_a_reply_that_closes_the_connection_settles_each_feature(features, feature):
    with Loopback(lambda request: http_reply(features.answer(request), 'Connection: close')) as server:
        attempt = features.run(features.app(file_f(features.db), server.connect), feature)
        assert attempt.outcome == ('succeeded', None) and features.admission(attempt) == 'settled'
        assert (server.connections, len(server.requests)) == (1, 1)
        line, headers, _ = server.requests[0]
        assert line == 'POST /v1/responses HTTP/1.1' and headers['authorization'] == f'Bearer {CREDENTIAL}'
        assert server.addresses == [('api.openai.com', None)]

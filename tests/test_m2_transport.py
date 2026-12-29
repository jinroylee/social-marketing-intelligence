"""M2 AC11: the transport returns each complete reply and refuses an incomplete one (E65 to E68), against a real loopback server."""

from __future__ import annotations

from dataclasses import replace
from time import monotonic

import pytest

from m2_support import CREDENTIAL, Loopback, chunked_reply, http_reply, provider_scope, responses_body, route_f
from smi_campaigns import CampaignStore
from smi_campaigns.responses import ResponsesHTTPTransport
from smi_campaigns.responses.http import ResponseBoundExceeded
from test_current_comparisons import current_campaign
from test_publications import HUMAN

pytestmark = pytest.mark.clock_sensitive

BODY = responses_body(size=3010)
CLOSE = 'Connection: close'
COMPLETE = {
    'length, server closes': (http_reply(BODY, CLOSE), False),
    'length, connection stays': (http_reply(BODY), True),
    'chunked, server closes': (chunked_reply(BODY[:1000], BODY[1000:], headers=(CLOSE,)), False),
    'chunked, connection stays': (chunked_reply(BODY[:1000], BODY[1000:]), True),
    'no length, server closes': (b'HTTP/1.1 200 OK\r\n\r\n' + BODY, False),
}
INCOMPLETE = {
    'short length': http_reply(BODY[:100], length=3010),
    'short length with close': http_reply(BODY[:100], CLOSE, length=3010),
    'no last chunk': chunked_reply(BODY, last=False),
    'part of a chunk': chunked_reply(BODY, last=False)[:-500],
    'no reply': b'',
}


def create(server, *, timeout_seconds=5, max_response_bytes=100000):
    transport = ResponsesHTTPTransport(enabled=True, connection_factory=server.connect)
    return transport.create({'model': 'x'}, credential=CREDENTIAL, timeout_seconds=timeout_seconds, max_response_bytes=max_response_bytes)


def attempt(stack, server, **bounds):
    """One criteria interpretation of the route of file F through `server`: its result and the admission state of its operation."""
    base, campaign = current_campaign(stack, original_input='Prefer skincare')
    costs = provider_scope(base.db)
    store = CampaignStore(base.db, model_route=replace(route_f(), **bounds), model_credential=CREDENTIAL,
                          model_transport=ResponsesHTTPTransport(enabled=True, connection_factory=server.connect))
    result = store.interpret_criteria(campaign['campaign_id'], campaign['brief_id'], HUMAN, expected_version=1, request_id='m2')
    return result, costs.read(result['operation_id'], HUMAN)


def outcome(result, cost):
    return result['status'], result['reason'], cost['admission']['state']


@pytest.mark.parametrize('name', COMPLETE)
def test_e65_a_complete_reply_is_returned(name):
    reply, hold = COMPLETE[name]
    with Loopback(reply, hold=hold) as server:
        assert create(server) == BODY
        assert (server.connections, len(server.requests)) == (1, 1)
        assert server.clients[0].sock is None


@pytest.mark.parametrize('name', ['length, server closes', 'chunked, server closes'])
def test_e65_a_complete_reply_settles_an_attempt(stack, name):
    with Loopback(COMPLETE[name][0]) as server:
        assert outcome(*attempt(stack, server)) == ('succeeded', None, 'settled')
        assert len(server.requests) == 1


@pytest.mark.parametrize('name', INCOMPLETE)
def test_e66_an_incomplete_reply_gives_no_bytes(name):
    with Loopback(INCOMPLETE[name]) as server:
        with pytest.raises(Exception) as caught:
            create(server)
        assert not isinstance(caught.value, ResponseBoundExceeded)
        # A closed socket is no reason to refuse: the transport must see the end of the reply.
        assert getattr(caught.value, 'errno', None) != 9 and CREDENTIAL not in str(caught.value)
        assert (server.connections, len(server.requests)) == (1, 1)


@pytest.mark.parametrize('name', ['short length', 'no last chunk', 'no reply'])
def test_e66_an_incomplete_reply_keeps_the_liability(stack, name):
    with Loopback(INCOMPLETE[name]) as server:
        result, cost = attempt(stack, server)
        assert outcome(result, cost) == ('transport_uncertain', 'model_transport_outcome_unknown', 'dispatched')
        assert cost['actuals']['amount'] is None and result['usage'] is None and server.connections == 1


@pytest.mark.parametrize('name', COMPLETE)
def test_e67_the_byte_limit_is_the_length_of_the_reply(name):
    reply, hold = COMPLETE[name]
    with Loopback(reply, hold=hold) as server:
        assert create(server, max_response_bytes=len(BODY)) == BODY
        with pytest.raises(ResponseBoundExceeded):
            create(server, max_response_bytes=len(BODY) - 1)


def test_e67_a_reply_above_the_limit_is_a_meter_failure(stack):
    with Loopback(http_reply(BODY, CLOSE)) as server:
        result, cost = attempt(stack, server, max_response_bytes=len(BODY) - 1)
    assert (result['status'], cost['admission']['state'], server.connections) == ('meter_failure', 'dispatched', 1)


PARTS = [BODY[at:at + 300] for at in range(0, len(BODY), 300)]
SLOW = {
    'a part each half second': [http_reply(b'', length=len(BODY)), *(item for part in PARTS for item in (0.5, part))],
    'a chunk each half second': [chunked_reply(last=False), *(item for part in PARTS for item in (0.5, b'%x\r\n%s\r\n' % (len(part), part)))],
    'headers and no byte': [http_reply(b'', length=len(BODY)), 3],
}


@pytest.mark.parametrize('name', SLOW)
def test_e68_the_deadline_applies_to_the_full_reply(stack, name):
    with Loopback(*SLOW[name]) as server:
        started = monotonic()
        result = attempt(stack, server, timeout_seconds=2)
        assert 2 <= monotonic() - started < 3.5
        assert outcome(*result) == ('transport_uncertain', 'model_transport_outcome_unknown', 'dispatched')
        assert server.connections == 1

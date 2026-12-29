"""M2 AC11: the transport returns each complete reply and refuses an incomplete one (E65 to E68), against a real loopback server."""

from __future__ import annotations

from dataclasses import replace
from http.client import HTTPSConnection
import socket
import ssl
from time import monotonic, sleep

import pytest

from m2_support import CREDENTIAL, Loopback, chunked_reply, http_reply, provider_scope, responses_body, route_f
from smi_campaigns import CampaignStore
from smi_campaigns.responses import ResponsesHTTPTransport
from smi_campaigns.responses.http import ResponseBoundExceeded
from s29_support import make_certificate, trusting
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
    # C2: each receive of these replies is in one call of `http.client`, which does many of them.
    'a part of the status line': [b'HTTP/1.1 200 O', *[0.5, b'K'] * 11],
    'a part of one header line': [b'HTTP/1.1 200 OK\r\nX-A: ', *[0.5, b'a'] * 11],
    'a header line each half second': [b'HTTP/1.1 200 OK\r\n', *[0.5, b'X-A: a\r\n'] * 11],
    'a 100 Continue each half second': [b'HTTP/1.1 100 Continue\r\n\r\n', *[0.5, b'HTTP/1.1 100 Continue\r\n\r\n'] * 11],
    'the headers of a 429': [b'HTTP/1.1 429 Too Many Requests\r\n', *[0.5, b'X-A: a\r\n'] * 11],
    'a part of a chunk size line': [chunked_reply(last=False) + b'2;', *[0.5, b'a'] * 11],
    'a trailer line each half second': [chunked_reply(BODY, last=False) + b'0\r\n', *[0.5, b'X-A: a\r\n'] * 11],
}


@pytest.mark.parametrize('name', SLOW)
def test_e68_the_deadline_applies_to_the_full_reply(stack, name):
    with Loopback(*SLOW[name]) as server:
        started = monotonic()
        result = attempt(stack, server, timeout_seconds=2)
        # The time includes the database setup. Code without the total deadline takes more than 5.5 s.
        assert 2 <= monotonic() - started < 5
        assert outcome(*result) == ('transport_uncertain', 'model_transport_outcome_unknown', 'dispatched')
        assert server.connections == 1


class TLSLoopback(Loopback):
    """The loopback server with TLS and a certificate that the test makes. The client checks the certificate and the host name."""

    def __init__(self, certificate, *reply, hold=False):
        super().__init__(*reply, hold=hold)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certificate)
        self._listener = context.wrap_socket(self._listener, server_side=True)
        self._trust = trusting(certificate)

    def connect(self, host, port=None, *, timeout):
        self.addresses.append((host, port))
        self.clients.append(HTTPSConnection('127.0.0.1', self._listener.getsockname()[1], timeout=timeout, context=self._trust))
        return self.clients[-1]


class SlowReader(TLSLoopback):
    """A TLS server that takes one record of the request each quarter second, and closes after 4 seconds with no reply."""

    def __init__(self, certificate):
        super().__init__(certificate)
        self._listener.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8192)

    def _answer(self, client, stream):
        started = monotonic()
        while monotonic() - started < 4 and client.recv(16384):
            sleep(0.25)


@pytest.fixture(scope='module')
def certificate(tmp_path_factory):
    return make_certificate(tmp_path_factory.mktemp('certificate'))


@pytest.mark.parametrize('name', COMPLETE)
def test_e65_a_complete_reply_is_returned_with_tls(certificate, name):
    reply, hold = COMPLETE[name]
    with TLSLoopback(certificate, reply, hold=hold) as server:
        assert create(server) == BODY
        assert (server.connections, len(server.requests)) == (1, 1)
        assert server.clients[0].sock is None


@pytest.mark.parametrize('name', SLOW)
def test_e68_the_deadline_applies_to_the_full_reply_with_tls(certificate, name):
    """M2-C8: the socket of the product is a TLS socket."""
    with TLSLoopback(certificate, *SLOW[name]) as server:
        started = monotonic()
        with pytest.raises(TimeoutError):
            create(server, timeout_seconds=1)
        assert 1 <= monotonic() - started < 2.5
        assert (server.connections, len(server.requests), server.clients[0].sock) == (1, 1, None)


def test_e68_the_deadline_applies_to_the_request_with_tls(certificate):
    """M2-C8: the limit includes the send of the request. Its clock starts before the connect, as installed."""
    with SlowReader(certificate) as server:
        transport = ResponsesHTTPTransport(enabled=True, connection_factory=server.connect)
        started = monotonic()
        with pytest.raises(TimeoutError):
            transport.create({'model': 'x', 'input': 'a' * 900000}, credential=CREDENTIAL, timeout_seconds=1, max_response_bytes=100000)
        assert 1 <= monotonic() - started < 2.5
        assert (server.connections, server.clients[0].sock) == (1, None)

"""Shared builders of the M2 tests: a loopback HTTP server, provider bodies and the provider route of file F.

Nothing here opens a connection to a host other than 127.0.0.1. Each credential is synthetic.
"""

from __future__ import annotations

import json
import socket
import threading
import time
from contextlib import suppress
from datetime import timedelta
from http.client import HTTPConnection

from smi_campaigns.responses import ResponsesRoute
from smi_costs import CostScope, UsageAccounting
from support.clock import BASE
from test_publications import HUMAN

CREDENTIAL = 'synthetic-test-key-not-a-real-credential'
INSTALLED = 'gpt-5.4-mini-2026-03-17'
INSTALLED_VERSION = 'openai-gpt-5.4-mini-2026-03-17:2026-10-20'
CRITERIA = {'criteria': [{'id': 'topic', 'label': 'Prefer skincare', 'kind': 'topic_mention', 'value': 'skincare', 'required': False,
                          'operator': 'include', 'unknown_handling': 'acknowledge'}]}
USAGE = {'input_tokens': 100, 'output_tokens': 40, 'total_tokens': 140, 'input_tokens_details': {'cached_tokens': 20, 'cache_write_tokens': 10},
         'output_tokens_details': {'reasoning_tokens': 12}}


def responses_body(output=CRITERIA, *, size: int = 0, **changes) -> bytes:
    """One completed Responses body with `output` as the generated JSON, at least `size` bytes long; `changes` replaces its keys."""
    document = {'model': INSTALLED, 'service_tier': 'default', 'status': 'completed', 'usage': USAGE, 'output': [
        {'type': 'message', 'role': 'assistant', 'status': 'completed', 'content': [{'type': 'output_text', 'text': json.dumps(output)}]}], **changes}
    body = json.dumps(document).encode()
    return body + b' ' * (size - len(body))


def http_reply(body: bytes, *headers: str, status: str = '200 OK', length: int | None = None) -> bytes:
    """An HTTP/1.1 reply with a `Content-Length` (that of `body`, or `length`) and the other headers."""
    head = [f'HTTP/1.1 {status}', f'Content-Length: {len(body) if length is None else length}', *headers]
    return '\r\n'.join(head).encode() + b'\r\n\r\n' + body


def chunked_reply(*chunks: bytes, headers: tuple[str, ...] = (), last: bool = True) -> bytes:
    """An HTTP/1.1 reply with chunked encoding; `last` False leaves out the last chunk."""
    head = '\r\n'.join(['HTTP/1.1 200 OK', 'Transfer-Encoding: chunked', *headers]).encode() + b'\r\n\r\n'
    return head + b''.join(b'%x\r\n%s\r\n' % (len(chunk), chunk) for chunk in chunks) + (b'0\r\n\r\n' if last else b'')


class Loopback:
    """A real HTTP server on 127.0.0.1 that answers each request with `reply`, and the factory of the connections to it.

    `reply` holds bytes to send and numbers of seconds to wait. After a reply the server closes the connection, or with
    `hold` it waits for the next request until the client closes. `connections` and `requests` count what arrives.
    """

    def __init__(self, *reply, hold: bool = False):
        self.reply, self.hold = reply, hold
        self.connections, self.requests, self.addresses, self.clients = 0, [], [], []
        self._listener = socket.create_server(('127.0.0.1', 0))
        self._listener.settimeout(0.05)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._stop.set()
        self._thread.join(timeout=10)
        self._listener.close()

    def connect(self, host, port=None, *, timeout):
        """The connection factory: record the address that the transport asked for, and connect to this server."""
        self.addresses.append((host, port))
        self.clients.append(HTTPConnection('127.0.0.1', self._listener.getsockname()[1], timeout=timeout))
        return self.clients[-1]

    def _serve(self):
        while not self._stop.is_set():
            try:
                client, _ = self._listener.accept()
            except TimeoutError:
                continue
            self.connections += 1
            client.settimeout(10)
            # An OSError here means that the client closed the connection first.
            with suppress(OSError), client, client.makefile('rb') as stream:
                self._answer(client, stream)

    def _answer(self, client, stream):
        while line := stream.readline():
            headers = {}
            while (header := stream.readline()) not in (b'\r\n', b''):
                name, _, value = header.decode().partition(':')
                headers[name.lower()] = value.strip()
            self.requests.append((line.decode().strip(), headers, stream.read(int(headers['content-length']))))
            for part in self.reply:
                if isinstance(part, bytes):
                    client.sendall(part)
                else:
                    time.sleep(part)
            if not self.hold:
                return


def route_f(**changes) -> ResponsesRoute:
    """The provider route of file F of the M2 contract."""
    return ResponsesRoute(**{'model': INSTALLED, 'model_version': INSTALLED, 'model_contract_version': INSTALLED_VERSION, 'scope_id': 'pilot-model',
                             'rate_version': 'operator-rates-v1', 'input_weight': '1', 'cached_weight': '0.5', 'cache_write_weight': '1',
                             'output_weight': '2', 'max_input_tokens': 272000, 'max_output_tokens': 10000, 'max_request_bytes': 1000000,
                             'max_response_bytes': 1000000, 'timeout_seconds': 30, 'measurement_policy': 'verified-model-context-v1',
                             'execution_mode': 'provider', **changes})


def provider_scope(db, **changes) -> UsageAccounting:
    """Install the cost scope of file F with a ceiling, and return its accounting owner."""
    costs = UsageAccounting(db)
    costs.migrate()
    start, end = (BASE - timedelta(days=1)).isoformat(), (BASE + timedelta(days=1)).isoformat()
    scope = {'scope_id': 'pilot-model', 'provider': 'openai', 'service': 'responses', 'classification': 'metered', 'currency': 'USD', 'period_start': start,
             'period_end': end, 'unit': 'weighted_token', 'rate_version': 'operator-rates-v1', 'unit_rate': '0.001',
             'measurement_basis': 'provider_reported', **changes}
    costs.configure_scope(CostScope(**scope), HUMAN)
    costs.configure_ceiling(scope['scope_id'], HUMAN, amount='100000', currency='USD', period_start=start, period_end=end)
    return costs

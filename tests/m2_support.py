"""Shared builders of the M2 tests: a loopback HTTP server, a fake connection, provider bodies, files F and G, and the five features.

Nothing here opens a connection to a host other than 127.0.0.1. Each credential is synthetic.
"""

from __future__ import annotations

import json
import re
import socket
import threading
import time
from contextlib import suppress
from dataclasses import dataclass
from datetime import timedelta
from http.client import HTTPConnection
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

from psycopg import sql

from smi_campaigns.responses import ResponsesRoute
from smi_costs import CostScope, UsageAccounting
from smi_review.configuration import PilotConfig, compose
from smi_review.quality import OperationalReviews
from s24_support import Shift
from support.clock import BASE
from test_assistant import publish
from test_current_comparisons import current_campaign
from test_publications import HUMAN

CREDENTIAL = 'synthetic-test-key-not-a-real-credential'
INSTALLED = 'gpt-5.4-mini-2026-03-17'
INSTALLED_VERSION = 'openai-gpt-5.4-mini-2026-03-17:2026-10-20'
CRITERIA = {'criteria': [{'id': 'topic', 'label': 'Prefer skincare', 'kind': 'topic_mention', 'value': 'skincare', 'required': False,
                          'operator': 'include', 'unknown_handling': 'acknowledge'}]}
N = 'https://gateway.example.com:8443/openai/v1'
# Rows E20 to E28: each value breaks only the rule of its row.
_AFTER_HOST = ['/v1?x=1', '/v1?', '/v1#a', '/v1//', '//v1', '/v1/../v2', '/./v1', '/v1/..', '/%761']
_PORTS = [':0', ':65536', ':', ':0443', ':٤٤٣', ':' + '9' * 5000]
_HOSTS = ['API.openai.com', 'api.openai.com.', 'api..com', 'a_b.com', '-a.com', 'a-.com', 'a' * 64 + '.com', '[::1]', '쿠션.example']
REFUSED_ENDPOINTS = [
    'https://api.openai.com/v1/responses', 'https://api.openai.com/v1/responses/', 'https://gateway.example.com/responses',
    'https://api.openai.com', 'https://api.openai.com/', 'https://gateway.example.com:8443',
    'http://api.openai.com/v1', 'HTTPS://api.openai.com/v1', 'api.openai.com/v1',
    'https://user:pass@api.openai.com/v1', 'https://user@api.openai.com/v1', 'https://api.openai.com\\@evil.example/v1',
    *(f'https://api.openai.com{end}' for end in _AFTER_HOST), *(f'https://api.openai.com{port}/v1' for port in _PORTS),
    *(f'https://{host}/v1' for host in _HOSTS),
    ' https://api.openai.com/v1', 'https://api.openai.com/v1\n', 'https://api.openai.com/v1\r\nX: y', 'https://api.openai.com/\0v1', 'https://api.openai.com/v1\udcff',
    'https://gateway.example.com/' + 'a' * (201 - len('https://gateway.example.com/')), '',
]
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

    `reply` holds bytes to send, numbers of seconds to wait and functions of the request document that give the bytes. After a reply the server closes the connection, or with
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
                if isinstance(part, (int, float)):
                    time.sleep(part)
                else:
                    client.sendall(part if isinstance(part, bytes) else part(json.loads(self.requests[-1][2])))
            if not self.hold:
                return


class EndpointConnection:
    """A connection factory that opens no socket: it records each request and answers with status 200 and the bytes of `answer(request)`.

    `calls` holds one record for each connection. `status` replaces the status, and an exception in `failure` is raised by `connect`.
    """

    def __init__(self, answer, *, status: int = 200, failure: Exception | None = None):
        self.answer, self.status, self.failure = answer, status, failure
        self.calls, self.options = [], []

    def __call__(self, host, **options):
        self.options.append(options)
        self.calls.append({'host': host, 'port': options.get('port'), 'timeout': options['timeout']})
        return _Connection(self, self.calls[-1])


class _Connection:
    sock = None

    def __init__(self, fake, call):
        self.fake, self.call = fake, call

    def connect(self):
        if self.fake.failure is not None:
            raise self.fake.failure

    def request(self, method, path, body, headers):
        self.call.update(method=method, path=path, body=json.loads(body), headers=headers)

    def getresponse(self):
        response = BytesIO(self.fake.answer(self.call['body']))
        return SimpleNamespace(status=self.fake.status, read1=response.read1)

    def close(self):
        self.call['closed'] = True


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


def file_f(db=None, *, reference='LLM_API_KEY', route=None, contract=None, without=(), **sections) -> dict:
    """The document of file F of the M2 contract; `route` and `contract` replace keys, and `without` removes contract keys.

    With `db` the file also has the database, the monitoring definitions and the monitoring operator of the feature tests.
    """
    values = {name: value for name, value in {**CONTRACT_F, **(contract or {})}.items() if name not in without}
    document = {'version': 1, 'local': {'actor_id': HUMAN.actor_id},
                'routes': {'model': {'mode': 'provider', 'enabled': True, 'credential_env': reference, 'contract': values, **(route or {})}}, **sections}
    if db is not None:
        document |= {'database': {'url_env': 'M2_DATABASE', 'schema': db.schema}, 'review': {'monitoring_operator': True}, 'monitoring': {
            'controversy': {'minimum_concern_posts': 1, 'minimum_counterposition_posts': 1},
            'semantic_shift': {'minimum_resolved_posts': 5, 'maximum_unresolved_percent': 25, 'minimum_change_points': 20,
                               'maximum_language_difference_points': 10}}}
    return document


def file_g(db=None, *, references=('model_env', 'endpoint_env'), route=None, without=(), **options) -> dict:
    """File F with the named model references; with `model_env` the contract has no model name and no version."""
    names = {name: {'model_env': 'LLM_MODEL', 'endpoint_env': 'LLM_ENDPOINT'}[name] for name in references}
    absent = ('model', 'model_version', 'model_contract_version') if 'model_env' in references else ()
    return file_f(db, route={**names, **(route or {})}, without=(*absent, *without), **options)


V = {'LLM_API_KEY': CREDENTIAL, 'LLM_MODEL': 'gpt-5.5', 'LLM_ENDPOINT': N}
W = {**V, 'LLM_MODEL': INSTALLED, 'LLM_ENDPOINT': 'https://api.openai.com/v1'}
CONTRACT_F = {name: getattr(route_f(), name) for name in (
    'model', 'model_version', 'model_contract_version', 'scope_id', 'rate_version', 'input_weight', 'cached_weight', 'cache_write_weight', 'output_weight',
    'max_input_tokens', 'max_output_tokens', 'max_request_bytes', 'max_response_bytes', 'timeout_seconds', 'measurement_policy')}
FEATURES = {'criteria': 'campaign_criteria_interpretations', 'ranking': 'campaign_ranking_assessments', 'answer': 'knowledge_answers',
            'controversy': 'monitoring_semantic_assessments', 'shift': 'monitoring_semantic_shift_assessments'}


@dataclass
class Attempt:
    """The stored row of one attempt and the document that the feature returned."""

    row: dict
    result: dict

    @property
    def outcome(self):
        return self.row['status'], self.row['reason']


def stable(value: str) -> str:
    """The text with a mark in place of each UUID, digest and time of day, which differ between two runs."""
    value = re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', '<uuid>', value)
    return re.sub(r'\d{4}-\d\d-\d\d[T ][0-9:.]+(?:\+[0-9:]+|Z)?', '<time>', re.sub(r'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])', '<digest>', value))


def ordered(value: dict) -> str:
    """The stable text of a reply. A list of records is in text order, because the owner orders some of them by a random ID."""
    def walk(item):
        if isinstance(item, dict):
            return {name: walk(part) for name, part in item.items()}
        if isinstance(item, list):
            return sorted((walk(part) for part in item), key=lambda part: json.dumps(part, sort_keys=True))
        return item
    return json.dumps(walk(json.loads(stable(json.dumps(value)))), sort_keys=True)


class Features:
    """The five model features of one composed application, over one database with a campaign, one published account and two X windows."""

    def __init__(self, stack, tmp_path):
        store, self.campaign = current_campaign(stack, original_input='Prefer skincare')
        publish(stack, 'account-1', 'Aster skincare', captured_at=BASE - timedelta(days=1))
        self.db, self.env = store.db, Shift(stack, tmp_path)
        self.baseline, self.window = self.env.fixture_g()
        self.costs = provider_scope(self.db)

    def app(self, document: dict, connect, environ: dict | None = None):
        """Compose `document` with `connect` as the connection factory of its transport."""
        environ = {'LLM_API_KEY': CREDENTIAL, **(environ or {}), 'M2_DATABASE': self.db.dsn}
        app = compose(PilotConfig.from_document(document, base=Path('/m2')), environ=environ).app
        app.campaigns.model_transport.connection_factory = connect
        for owner in (app.recent, app.semantic_alerts, app.semantic_shift):
            owner.clock = self.env.clock
        for owner in (app.assistant, app.semantic_alerts, app.semantic_shift):
            owner.migrate()
        return app

    def run(self, app, feature: str, request_id: str = 'm2', *, window: str | None = None) -> Attempt:
        """Run one feature with the request ID, and return its stored row."""
        campaign, actor, window = self.campaign, app.actor, window or self.window
        if feature == 'criteria':
            result = app.campaigns.interpret_criteria(campaign['campaign_id'], campaign['brief_id'], actor, expected_version=1, request_id=request_id)
        elif feature == 'ranking':
            saved = self.rows('SELECT expected_shortlist_version AS v FROM campaign_ranking_assessments WHERE request_id=%s '
                              'UNION ALL SELECT shortlist_version FROM campaigns WHERE id=%s', request_id, campaign['campaign_id'])
            result = app.campaigns.recommend_ranked(campaign['campaign_id'], campaign['brief_id'], app.worker, expected_brief_version=1,
                                                    expected_shortlist_version=saved[0]['v'], request_id=request_id)
        elif feature == 'answer':
            result = app.assistant.ask('What skincare account is in our knowledge?', actor, request_id=request_id)
        elif feature == 'controversy':
            result = app.semantic_alerts.detect(window, actor, request_id=request_id)
        else:
            result = app.semantic_shift.assess(window, self.baseline, actor, request_id=request_id)
        key = {'criteria': 'interpretation_id', 'answer': 'answer_id'}.get(feature, 'assessment_id')
        return Attempt(self.rows(sql.SQL('SELECT * FROM {} WHERE id=%s').format(sql.Identifier(FEATURES[feature])), result[key])[0], result)

    def rows(self, statement, *values) -> list[dict]:
        return self.env.rows(statement, *values)

    def newest(self, feature: str) -> dict:
        """The one row of the feature that is `in_progress`."""
        (row,) = self.rows(sql.SQL("SELECT * FROM {} WHERE status='in_progress'").format(sql.Identifier(FEATURES[feature])))
        return row

    def texts(self) -> list[str]:
        """The text of each row of the feature tables and the cost tables."""
        return [row['t'] for table in (*FEATURES.values(), 'cost_operations', 'cost_admissions', 'cost_entries')
                for row in self.rows(sql.SQL('SELECT t::text AS t FROM {} t').format(sql.Identifier(table)))]

    def packet(self, attempts: dict[str, Attempt]) -> dict:
        """The quality packet of the answer."""
        owner = OperationalReviews(self.db)
        owner.migrate()
        return owner.export('answer', str(attempts['answer'].row['id']), HUMAN, request_id='m2-answer')

    def record(self, app) -> dict:
        """Run the five features, and give the stored configurations, the reads and the quality packet with no value that differs between two runs."""
        attempts = {feature: self.run(app, feature) for feature in FEATURES}
        assert {attempt.outcome for attempt in attempts.values()} == {('succeeded', None)}
        rows = {name: row['t'] for name, table in FEATURES.items()
                for row in self.rows(sql.SQL('SELECT configuration::text AS t FROM {}').format(sql.Identifier(table)))}
        return {'rows': {name: stable(value) for name, value in rows.items()},
                'reads': {name: ordered(value) for name, value in self.reads(app, attempts).items()},
                'packet': ordered(self.packet(attempts))}

    def reads(self, app, attempts: dict[str, Attempt]) -> dict[str, dict]:
        """The data of each API read that shows one of the five attempts."""
        ids = {feature: str(attempt.row['id']) for feature, attempt in attempts.items()}
        paths = {'campaign': f'/campaigns/{self.campaign["campaign_id"]}', 'answer': f'/answers/{ids["answer"]}',
                 'interpretation': f'/interpretations/{ids["criteria"]}',
                 'comparisons': f'/campaigns/{self.campaign["campaign_id"]}/comparisons', 'comparison': f'/comparisons/{attempts["ranking"].row["comparison_id"]}',
                 'shortlist': f'/shortlists/{attempts["ranking"].row["shortlist_id"]}',
                 'controversy': f'/monitoring/assessments/controversy/{ids["controversy"]}', 'shift': f'/monitoring/assessments/semantic_shift/{ids["shift"]}'}
        found = {}
        for name, path in paths.items():
            response = app.api.handle('GET', '/api/v1' + path)
            found[name] = json.loads(response.body)
            assert response.status == 200, (path, found[name])
        return found

    def admission(self, attempt: Attempt) -> str:
        return self.costs.read(str(attempt.row['operation_id']), HUMAN)['admission']['state']

    def generated(self, request: dict) -> dict:
        """The valid generated output for the request of each feature."""
        name, data = request['text']['format']['name'], request['input'][0]['content'][0]['text']
        if name == 'campaign_criteria':
            return CRITERIA
        data = json.loads(data)
        if name == 'campaign_supported_ranking':
            fit = {'satisfied': 'supported_fit', 'not_satisfied_on_evidence': 'contradicted_preference', 'unknown': 'limited_evidence'}
            return {'candidates': [{'candidate_id': candidate['candidate_id'], 'reasons': [
                {'criterion_id': item['criterion_id'], 'judgment': fit[item['state']], 'support_ids': item['support_ids'] if item['state'] != 'unknown' else []}
                for item in candidate['judgments']]} for candidate in data['candidates']]}
        if name == 'knowledge_answer':
            return {'support_ids': [data['support'][0]['support_id']], 'limitation': 'bounded_support'}
        if name == 'quality_positions':
            places = ['quality_concern', 'quality_counterposition'] + ['unresolved'] * len(data['observations'])
            return {'judgments': [{'observation_id': post['observation_id'], 'position': place, 'start': None if place == 'unresolved' else 0,
                                   'end': None if place == 'unresolved' else len(post['text'])}
                                  for post, place in zip(data['observations'], places, strict=False)]}
        return self.env.output()(data['observations'])

    def answer(self, request: dict, **changes) -> bytes:
        """The completed Responses body for the request of each feature; it names the model of the request."""
        return responses_body(self.generated(request), **{'model': request['model'], **changes})

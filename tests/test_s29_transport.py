"""The SMTP submission adapter against a stub server on 127.0.0.1 (S29 AC8): E60 to E71, E174 to E182, E184, E187, E214."""

from __future__ import annotations

import base64
import pickle
import smtplib
import socket
import ssl
import time
import traceback

import pytest

from smi_notifications import SimulatedTransport, SmtpTransport, transport
from smi_notifications.transport import Endpoint, Envelope
from s29_support import CHANNEL, CLOSE, CREDENTIAL, SILENT, Drip, StubSmtpServer, make_certificate, trusting

MESSAGE = Envelope(CHANNEL['sender'], CHANNEL['recipient'], b'Subject: stub\r\n\r\nfirst\r\n.dot\r\nlast\r\n')
NO_CONTENT = 'no content'


@pytest.fixture(scope='module')
def certificate(tmp_path_factory):
    return make_certificate(tmp_path_factory.mktemp('stub'))


class Dispatch:
    def __init__(self, error: BaseException | None = None):
        self.calls, self.error = 0, error

    def __call__(self):
        self.calls += 1
        if self.error:
            raise self.error


def submit(server, certificate, *, dispatch=None, **endpoint):
    return SmtpTransport(ssl_context=trusting(certificate)).send(MESSAGE, endpoint=server.endpoint(**endpoint), credential=CREDENTIAL,
                                                                 on_dispatch=dispatch or Dispatch())


@pytest.mark.parametrize('security', ['starttls', 'implicit_tls'])
def test_e60_an_accepted_message_arrives_one_time_with_its_bytes(security, certificate):
    dispatch = Dispatch()
    with StubSmtpServer(security=security, certificate=certificate) as server:
        result = submit(server, certificate, dispatch=dispatch)
    assert (result.code, result.result_class, result.receipt) == ('accepted', 'accepted', {'point': 'content', 'reply_code': 250, 'simulated': False})
    assert server.contents == [MESSAGE.content.replace(b'\r\n.dot', b'\r\n..dot')] and dispatch.calls == 1 and server.connections == 1
    assert [line for line in server.lines if line.startswith((b'MAIL', b'RCPT'))] == [
        b'MAIL FROM:<alerts@sender.example.invalid>', b'RCPT TO:<Reader.One@Example.invalid>']
    assert server.commands[-1] == b'QUIT'
    [login] = [line for line in server.lines if line.startswith(b'AUTH')]
    assert base64.b64decode(login.split()[2]).decode() == f"\0{CHANNEL['username']}\0{CREDENTIAL}"


# One case for each row of the result table and each reply that is not the expected one: the replies, code, class and reply code.
CASES = {
    'greeting 4xx': ({'greeting': b'421 busy\r\n'}, 'server_deferred', 'retry', 421),
    'greeting 5xx': ({'greeting': b'554 no\r\n'}, 'protocol_unsupported', 'final', 554),
    'greeting 3xx': ({'greeting': b'354 odd\r\n'}, 'connection_failed', 'retry', 354),
    'greeting closed': ({'greeting': CLOSE}, 'connection_failed', 'retry', None),
    'ehlo 4xx': ({'EHLO': b'421 busy\r\n'}, 'server_deferred', 'retry', 421),
    'ehlo 5xx': ({'EHLO': b'502 no\r\n'}, 'protocol_unsupported', 'final', 502),
    'ehlo 3xx': ({'EHLO': b'354 odd\r\n'}, 'connection_failed', 'retry', 354),
    'starttls 4xx': ({'STARTTLS': b'454 later\r\n'}, 'server_deferred', 'retry', 454),
    'starttls 5xx': ({'STARTTLS': b'500 no\r\n'}, 'connection_failed', 'retry', 500),
    'starttls 3xx': ({'STARTTLS': b'354 odd\r\n'}, 'connection_failed', 'retry', 354),
    'auth 4xx': ({'AUTH': b'454 later\r\n'}, 'server_deferred', 'retry', 454),
    'auth 5xx': ({'AUTH': b'535 no\r\n'}, 'authentication_refused', 'retry', 535),
    'auth 503': ({'AUTH': b'503 no\r\n'}, 'authentication_refused', 'retry', 503),
    'auth 334 again': ({'AUTH': b'334 \r\n'}, 'connection_failed', 'retry', 334),
    'auth 250': ({'AUTH': b'250 ok\r\n'}, 'connection_failed', 'retry', 250),
    'mail 4xx': ({'MAIL': b'451 later\r\n'}, 'server_deferred', 'retry', 451),
    'mail 5xx': ({'MAIL': b'550 no\r\n'}, 'sender_refused', 'final', 550),
    'mail 3xx': ({'MAIL': b'354 odd\r\n'}, 'connection_failed', 'retry', 354),
    'mail 1xx': ({'MAIL': b'150 odd\r\n'}, 'connection_failed', 'retry', None),
    'mail two codes': ({'MAIL': b'250-ok\r\n550 no\r\n'}, 'connection_failed', 'retry', None),
    'rcpt 4xx': ({'RCPT': b'450 later\r\n'}, 'server_deferred', 'retry', 450),
    'rcpt 5xx': ({'RCPT': b'550 no\r\n'}, 'recipient_refused', 'final', 550),
    'rcpt 252': ({'RCPT': b'252 maybe\r\n'}, 'connection_failed', 'retry', 252),
    'rcpt 3xx': ({'RCPT': b'354 odd\r\n'}, 'connection_failed', 'retry', 354),
    'data 4xx': ({'DATA': b'451 later\r\n'}, 'server_deferred', 'retry', 451),
    'data 5xx': ({'DATA': b'554 no\r\n'}, 'message_refused', 'final', 554),
    'data 250': ({'DATA': b'250 odd\r\n'}, 'connection_failed', 'retry', 250),
    'data closed': ({'DATA': CLOSE}, 'acceptance_unknown', 'uncertain', None),
    'data not smtp': ({'DATA': b'banana\r\n'}, 'acceptance_unknown', 'uncertain', None),
    'content 4xx': ({'content': b'451 later\r\n'}, 'server_deferred', 'retry', 451),
    'content 5xx': ({'content': b'554 no\r\n'}, 'message_refused', 'final', 554),
    'content 3xx': ({'content': b'354 odd\r\n'}, 'acceptance_unknown', 'uncertain', 354),
    'content 2xx': ({'content': b'252 ok\r\n'}, 'accepted', 'accepted', 252),
    'content closed': ({'content': CLOSE}, 'acceptance_unknown', 'uncertain', None),
    'content not smtp': ({'content': b'banana\r\n'}, 'acceptance_unknown', 'uncertain', None),
    'content 1xx': ({'content': b'150 odd\r\n'}, 'acceptance_unknown', 'uncertain', None),
    'content two codes': ({'content': b'250-ok\r\n550 no\r\n'}, 'acceptance_unknown', 'uncertain', None),
    'quit closed': ({'QUIT': CLOSE}, 'accepted', 'accepted', 250),
    'rcpt 251': ({'RCPT': b'251 forward\r\n'}, 'accepted', 'accepted', 250),
}


POINTS = {'auth': 'authentication', 'mail': 'sender', 'rcpt': 'recipient', 'quit': 'content'}


@pytest.mark.parametrize(('security', 'case'), [(security, case) for security in ('starttls', 'implicit_tls') for case in CASES
                                                if security == 'starttls' or not case.startswith('starttls')])
def test_e61_e63_e175_to_e181_the_result_of_each_reply(security, case, certificate):
    replies, code, result_class, reply_code = CASES[case]
    dispatch = Dispatch()
    with StubSmtpServer(security=security, certificate=certificate, **replies) as server:
        result = submit(server, certificate, dispatch=dispatch)
    step = case.split()[0]
    point = 'content' if case == 'rcpt 251' else POINTS.get(step, step)
    assert (result.code, result.result_class, result.receipt) == (code, result_class, {'point': point, 'reply_code': reply_code, 'simulated': False})
    reached = step in ('data', 'content', 'quit') or case == 'rcpt 251'
    assert dispatch.calls == int(reached) and (b'DATA' in server.commands) == reached
    assert bool(server.contents) == (step in ('content', 'quit') or case == 'rcpt 251')
    if step in ('greeting', 'ehlo', 'starttls'):
        assert b'AUTH' not in server.commands


@pytest.mark.parametrize('security', ['starttls', 'implicit_tls'])
def test_e61_a_refused_connection_and_a_name_with_no_address(security, certificate, monkeypatch):
    with socket.create_server(('127.0.0.1', 0)) as free:
        port = free.getsockname()[1]
    endpoint = Endpoint('127.0.0.1', port, security, 'user', 2)
    result = SmtpTransport().send(MESSAGE, endpoint=endpoint, credential=CREDENTIAL, on_dispatch=Dispatch())
    assert (result.code, result.result_class, result.receipt) == ('connection_failed', 'retry', {'point': 'connection', 'reply_code': None, 'simulated': False})

    def unknown(*_args, **_options):
        raise socket.gaierror('secret-host')
    monkeypatch.setattr(transport.socket, 'getaddrinfo', unknown)
    assert SmtpTransport().send(MESSAGE, endpoint=endpoint, credential=CREDENTIAL, on_dispatch=Dispatch()).code == 'connection_failed'


@pytest.mark.parametrize(('reply', 'text'), [(b'199 x\r\n', '199'), (b'600 x\r\n', '600'), (b'2xx x\r\n', '2xx'), (b'99999\r\n', '99999'), (b'25\r\n', '25'),
                                             (b'\xff50 x\r\n', 'not ASCII'), (b'\r\n', 'empty')])
def test_e70_a_reply_code_out_of_the_range_is_not_smtp(reply, text, certificate):
    for step, code in (('MAIL', 'connection_failed'), ('content', 'acceptance_unknown')):
        with StubSmtpServer(certificate=certificate, **{step: reply}) as server:
            result = submit(server, certificate)
        assert (result.code, result.receipt['reply_code']) == (code, None), text


@pytest.mark.parametrize(('step', 'code'), [('greeting', 'connection_failed'), ('DATA', 'acceptance_unknown'), ('content', 'acceptance_unknown')])
@pytest.mark.parametrize('reply', [Drip(b'220 one byte at a time\r\n', 1.0), SILENT])
def test_e62_e64_e65_a_slow_or_silent_server_ends_in_the_time_limit(step, code, reply, certificate):
    with StubSmtpServer(certificate=certificate, **{step: reply}) as server:
        started = time.monotonic()
        result = submit(server, certificate, timeout_seconds=2)
        assert result.code == code and 1.5 < time.monotonic() - started <= 3
    if step == 'DATA':  # E180: no content byte leaves before the reply 354
        assert server.contents == []


@pytest.mark.parametrize('extensions', [(b'AUTH PLAIN LOGIN',), ()])
def test_e66_no_starttls_ends_before_a_credential_leaves(extensions, certificate):
    with StubSmtpServer(certificate=certificate, extensions=extensions) as server:
        result = submit(server, certificate)
    assert (result.code, result.result_class) == ('protocol_unsupported', 'final') and set(server.commands) == {b'EHLO'}


def test_no_usable_authentication_method_is_final_and_login_is_the_second_choice(certificate):
    for extensions in ((b'STARTTLS',), (b'STARTTLS', b'AUTH CRAM-MD5 XOAUTH2')):
        with StubSmtpServer(certificate=certificate, extensions=extensions) as server:
            assert submit(server, certificate).code == 'protocol_unsupported'
        assert b'AUTH' not in server.commands
    with StubSmtpServer(certificate=certificate, extensions=(b'STARTTLS', b'AUTH=LOGIN'), AUTH=b'334 VXNlcm5hbWU6\r\n',
                        response=[b'334 UGFzc3dvcmQ6\r\n', b'235 ok\r\n']) as server:
        assert submit(server, certificate).code == 'accepted'
    assert [base64.b64decode(line).decode() for line in server.lines[4:6]] == [CHANNEL['username'], CREDENTIAL]


def test_e67_the_certificate_and_the_host_name_are_verified(certificate, tmp_path):
    other = make_certificate(tmp_path / 'other', names='DNS:other.example.invalid')
    for security in ('starttls', 'implicit_tls'):
        with StubSmtpServer(security=security, certificate=certificate) as server:
            untrusted = SmtpTransport().send(MESSAGE, endpoint=server.endpoint(), credential=CREDENTIAL, on_dispatch=Dispatch())
        with StubSmtpServer(security=security, certificate=other) as server:
            wrong_name = submit(server, other)
        for result in (untrusted, wrong_name):
            assert (result.code, result.result_class, result.receipt['point']) == ('tls_failed', 'retry', 'tls')
        assert b'AUTH' not in server.commands
    without_name, unverified = ssl.create_default_context(), ssl.create_default_context()
    without_name.check_hostname = unverified.check_hostname = False
    unverified.verify_mode = ssl.CERT_NONE
    for context in (unverified, without_name, object()):
        with pytest.raises(ValueError, match='TLS context'):
            SmtpTransport(ssl_context=context)


def test_a_plain_text_server_on_the_tls_port_is_a_handshake_failure(certificate):
    with StubSmtpServer(security='implicit_tls') as server:  # no certificate: the greeting is plain text
        assert submit(server, certificate).code == 'tls_failed'


def test_e68_no_data_leaves_when_the_dispatch_is_refused(certificate):
    with StubSmtpServer(certificate=certificate) as server:
        result = submit(server, certificate, dispatch=Dispatch(RuntimeError('lock lost')))
        assert server.ended.wait(5), 'the client closed the connection'
    assert result.code == 'connection_failed' and server.commands[-1] == b'RCPT' and server.contents == []


def test_e174_a_server_that_closes_before_the_data_verb_leaves_is_certain(certificate):
    with StubSmtpServer(certificate=certificate) as server:
        answer = server._answer

        def answer_and_close(connection, step):
            answer(connection, step)
            if step == 'RCPT':
                connection.shutdown(socket.SHUT_RDWR)
                raise EOFError
        server._answer = answer_and_close
        result = submit(server, certificate, dispatch=lambda: time.sleep(0.3))
    assert (result.code, result.result_class) == ('connection_failed', 'retry') and b'DATA' not in server.commands


@pytest.mark.parametrize('content', [b'250 ' + b'x' * 1_048_576 + b'\r\n', b'250 \0\0\0\r\n', b'250 ' + CREDENTIAL.encode() + b'\r\n',
                                     b''.join(b'250-line\r\n' for _ in range(5000)) + b'250 end\r\n'])
def test_e69_no_server_text_is_kept(content, certificate):
    with StubSmtpServer(certificate=certificate, content=content) as server:
        result = submit(server, certificate)
    assert result.code == 'accepted' and result.receipt == {'point': 'content', 'reply_code': 250, 'simulated': False}


def test_e71_the_simulated_mode_opens_no_connection(monkeypatch):
    def blocked(*_args, **_options):
        raise AssertionError('a connection')
    monkeypatch.setattr(socket, 'socket', blocked)
    monkeypatch.setattr(socket, 'getaddrinfo', blocked)
    dispatch = Dispatch()
    result = SimulatedTransport().send(MESSAGE, endpoint=Endpoint('h', 1, 'starttls', 'u', 1), credential=None, on_dispatch=dispatch)
    assert (result.code, result.result_class, result.receipt['simulated'], dispatch.calls) == ('accepted', 'accepted', True, 1)


ERRORS = [UnicodeEncodeError('ascii', 'secret', 0, 1, 'x'), smtplib.SMTPException('secret'), ssl.SSLError('secret'), ValueError('secret'),
          RecursionError('secret'), MemoryError('secret')]


@pytest.mark.parametrize('error', ERRORS, ids=lambda error: type(error).__name__)
@pytest.mark.parametrize(('command', 'dispatched', 'code'), [(b'MAIL', 0, 'connection_failed'), (b'DATA', 1, 'connection_failed'),
                                                             (NO_CONTENT, 1, 'acceptance_unknown')])
def test_e182_an_exception_has_the_code_of_its_point(error, command, dispatched, code, certificate, monkeypatch):
    dispatch = Dispatch()
    send = transport._Submission._send

    def failing(self, data):
        if (command is NO_CONTENT and self.data_left) or (command is not NO_CONTENT and data.startswith(command)):
            raise error
        send(self, data)
    monkeypatch.setattr(transport._Submission, '_send', failing)
    with StubSmtpServer(certificate=certificate) as server:
        result = submit(server, certificate, dispatch=dispatch)
    assert (result.code, dispatch.calls) == (code, dispatched)


def test_e184_a_name_lookup_that_does_not_return_ends_in_the_time_limit(monkeypatch):
    monkeypatch.setattr(transport.socket, 'getaddrinfo', lambda *_args, **_options: time.sleep(30))
    started = time.monotonic()
    result = SmtpTransport().send(MESSAGE, endpoint=Endpoint('mail.example.invalid', 587, 'starttls', 'user', 2), credential=CREDENTIAL, on_dispatch=Dispatch())
    assert result.code == 'connection_failed' and time.monotonic() - started <= 3


def test_e187_no_text_form_of_the_transport_holds_a_value(certificate):
    endpoint = Endpoint('mail.example.invalid', 587, 'starttls', CHANNEL['username'], 5)
    texts = [repr(value) + str(value) for value in (endpoint, MESSAGE, SmtpTransport(), SimulatedTransport())]
    with pytest.raises(transport._Refused) as inside:  # an error inside the adapter
        transport._Submission(endpoint, None)._authenticate({}, 7)
    texts.append(''.join(traceback.format_exception(inside.value)))
    assert len(texts) == 5
    for secret in (CHANNEL['sender'], CHANNEL['recipient'], 'mail.example.invalid', CHANNEL['username'], CREDENTIAL):
        assert all(secret not in text for text in texts)
    for value in (endpoint, SmtpTransport(), SimulatedTransport()):
        with pytest.raises(TypeError):
            pickle.dumps(value)

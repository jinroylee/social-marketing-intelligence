"""One SMTP submission of one message to one recipient, over TLS, in one time limit (S29 AC8).

``send`` returns a ``SendResult`` and raises no ``Exception``. The result depends on the point that the submission reached:

- before the ``DATA`` command leaves, the server cannot have the message, so each failure is certain (retry or final);
- after it, only a clear reply of the server is certain; a lost connection, a timeout or an unreadable reply is uncertain.

``on_dispatch`` runs one time, after the server accepts the sender and the recipient and before ``DATA``. When it raises,
no ``DATA`` leaves. The adapter does not retry. No result, text form or traceback of this module holds a server text, an
address, a host, the user name or the credential.
"""

from __future__ import annotations

import base64
import contextlib
import re
import socket
import ssl
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

from . import codes
from .contracts import IMPLICIT_TLS, STARTTLS, Unpicklable

# The points of a submission, in order.
CONNECTION, TLS, GREETING, EHLO, START_TLS, AUTHENTICATION, SENDER, RECIPIENT, DATA, CONTENT = (
    'connection', 'tls', 'greeting', 'ehlo', 'starttls', 'authentication', 'sender', 'recipient', 'data', 'content')
POINTS = (CONNECTION, TLS, GREETING, EHLO, START_TLS, AUTHENTICATION, SENDER, RECIPIENT, DATA, CONTENT)
_REPLY = re.compile(rb'([2-5][0-9]{2})(?:([ -])(.*))?', re.DOTALL)
_KEPT_LINE = 1024
_KEPT_LINES = 200
_CHUNK = 65536
# The code and class of a 5xx reply at each point; an absent point has only the general rule.
_PERMANENT = {GREETING: (codes.PROTOCOL_UNSUPPORTED, codes.CLASS_FINAL), EHLO: (codes.PROTOCOL_UNSUPPORTED, codes.CLASS_FINAL),
              AUTHENTICATION: (codes.AUTHENTICATION_REFUSED, codes.CLASS_RETRY), SENDER: (codes.SENDER_REFUSED, codes.CLASS_FINAL),
              RECIPIENT: (codes.RECIPIENT_REFUSED, codes.CLASS_FINAL), DATA: (codes.MESSAGE_REFUSED, codes.CLASS_FINAL),
              CONTENT: (codes.MESSAGE_REFUSED, codes.CLASS_FINAL)}


@dataclass(frozen=True)
class SendResult:
    """The code and the class of one submission, with its source-free receipt ``{point, reply_code, simulated}``."""

    code: str
    result_class: str
    receipt: dict[str, Any]


@dataclass(frozen=True, repr=False)
class Endpoint(Unpicklable):
    """The mail server of one submission. Its text form holds no value."""

    host: str
    port: int
    security: str
    username: str
    timeout_seconds: int

    def __repr__(self) -> str:
        return 'Endpoint(...)'


@dataclass(frozen=True)
class Envelope:
    """One message in its wire form with its single sender and recipient."""

    sender: str = field(repr=False)
    recipient: str = field(repr=False)
    content: bytes = field(repr=False)


class Transport(Protocol):
    """The seam between ``Delivery`` and a mail server."""

    def send(self, message: Envelope, *, endpoint: Endpoint, credential: str | None, on_dispatch: Callable[[], None]) -> SendResult: ...


class SimulatedTransport(Unpicklable):
    """The transport of the mode ``simulated``: it calls ``on_dispatch``, opens no connection and accepts each message."""

    def send(self, message: Envelope, *, endpoint: Endpoint, credential: str | None, on_dispatch: Callable[[], None]) -> SendResult:
        on_dispatch()
        return SendResult(codes.ACCEPTED, codes.CLASS_ACCEPTED, {'point': CONTENT, 'reply_code': None, 'simulated': True})


class _Refused(Exception):
    """The end of a submission with a certain code and class."""

    def __init__(self, code: str, result_class: str, reply_code: int | None = None):
        self.code, self.result_class, self.reply_code = code, result_class, reply_code
        super().__init__(code)


class _Lost(Exception):
    """A lost connection, a timeout or a reply that is not SMTP: the point decides the code."""


class SmtpTransport(Unpicklable):
    """The SMTP submission adapter. ``ssl_context`` is a test seam; it must verify the certificate and the host name."""

    def __init__(self, *, ssl_context: ssl.SSLContext | None = None):
        if ssl_context is not None and not (isinstance(ssl_context, ssl.SSLContext) and ssl_context.verify_mode == ssl.CERT_REQUIRED
                                            and ssl_context.check_hostname):
            raise ValueError('the TLS context must verify the certificate and the host name')
        self._context = ssl_context

    def __repr__(self) -> str:
        return 'SmtpTransport(...)'

    def send(self, message: Envelope, *, endpoint: Endpoint, credential: str | None, on_dispatch: Callable[[], None]) -> SendResult:
        """Submit one message; return at most ``timeout_seconds`` plus 1 second after the start."""
        submission = _Submission(endpoint, self._context)
        try:
            submission.run(message, credential, on_dispatch)
            result = (codes.ACCEPTED, codes.CLASS_ACCEPTED)
        except _Refused as refused:
            result = (refused.code, refused.result_class)
            submission.reply_code = refused.reply_code
        except Exception:  # every other failure has the code of its point; its text is not kept
            result = ((codes.ACCEPTANCE_UNKNOWN, codes.CLASS_UNCERTAIN) if submission.data_left else (codes.CONNECTION_FAILED, codes.CLASS_RETRY))
        finally:
            submission.close()
        return SendResult(*result, {'point': submission.point, 'reply_code': submission.reply_code, 'simulated': False})


class _Submission:
    """The state of one submission: the socket, its unread bytes, the point and the time limit."""

    def __init__(self, endpoint: Endpoint, context: ssl.SSLContext | None):
        self.endpoint, self.context = endpoint, context
        self.end = time.monotonic() + endpoint.timeout_seconds
        self.socket: socket.socket | None = None
        self.unread = b''
        self.point = CONNECTION
        self.reply_code: int | None = None
        self.data_left = False

    def run(self, message: Envelope, credential: str | None, on_dispatch: Callable[[], None]) -> None:
        self._connect()
        if self.endpoint.security == IMPLICIT_TLS:
            self._encrypt()
        self.point = GREETING
        self._expect(self._reply(), {220})
        offered = self._hello()
        if self.endpoint.security == STARTTLS:
            if 'STARTTLS' not in offered:
                raise _Refused(codes.PROTOCOL_UNSUPPORTED, codes.CLASS_FINAL)
            self.point = START_TLS
            self._expect(self._command('STARTTLS'), {220})
            if self.unread:
                raise _Lost  # bytes before the handshake are not from the verified server
            self._encrypt()
            offered = self._hello()
        elif self.endpoint.security != IMPLICIT_TLS:
            raise _Refused(codes.PROTOCOL_UNSUPPORTED, codes.CLASS_FINAL)
        self._authenticate(offered.get('AUTH', ()), credential)
        self.point = SENDER
        self._expect(self._command(f'MAIL FROM:<{message.sender}>'), {250})
        self.point = RECIPIENT
        self._expect(self._command(f'RCPT TO:<{message.recipient}>'), {250, 251})
        content = re.sub(rb'(?m)^\.', b'..', message.content)
        self.point, self.reply_code = DATA, None
        on_dispatch()
        self._require_open()
        self._send(b'DATA\r\n')
        self.data_left = True
        self._expect(self._reply(), {354})
        self.point, self.reply_code = CONTENT, None
        self._send(content + (b'' if content.endswith(b'\r\n') else b'\r\n') + b'.\r\n')
        code, _ = self._reply()
        if 300 <= code < 400:
            raise _Lost
        self._expect((code, ()), range(200, 300))
        self._quit()

    # The conversation.

    def _hello(self) -> dict[str, tuple[str, ...]]:
        """Send ``EHLO`` and return the offered extensions with their words in upper case."""
        self.point = EHLO
        reply = self._command('EHLO [127.0.0.1]')
        self._expect(reply, {250})
        words = [line.decode('ascii', 'replace').upper().replace('=', ' ').split() for line in reply[1][1:]]
        return {line[0]: tuple(line[1:]) for line in words if line}

    def _authenticate(self, mechanisms: tuple[str, ...], credential: str | None) -> None:
        self.point = AUTHENTICATION
        if credential is None:
            raise _Lost
        username = self.endpoint.username
        if 'PLAIN' in mechanisms:
            reply = self._command('AUTH PLAIN ' + _base64(f'\0{username}\0{credential}'))
        elif 'LOGIN' in mechanisms:
            reply = self._command('AUTH LOGIN')
            for answer in (username, credential):
                self._expect(reply, {334})
                reply = self._command(_base64(answer))
        else:
            self.reply_code = None
            raise _Refused(codes.PROTOCOL_UNSUPPORTED, codes.CLASS_FINAL)
        self._expect(reply, {235})

    def _expect(self, reply: tuple[int, Any], expected: Any) -> None:
        """Return for an expected reply; raise the code and class of the point for each other reply."""
        code = reply[0]
        if code in expected:
            return
        if 400 <= code < 500:
            raise _Refused(codes.SERVER_DEFERRED, codes.CLASS_RETRY, code)
        if code >= 500 and self.point in _PERMANENT:
            raise _Refused(*_PERMANENT[self.point], code)
        raise _Refused(codes.CONNECTION_FAILED, codes.CLASS_RETRY, code)

    def _quit(self) -> None:
        """End the session politely; its failure does not change the accepted message."""
        kept = self.reply_code
        with contextlib.suppress(Exception):
            self._send(b'QUIT\r\n')
            self._reply()
        self.reply_code = kept

    # The socket. Each operation gets the remaining time of the submission.

    def _remaining(self) -> float:
        remaining = self.end - time.monotonic()
        if remaining <= 0:
            raise _Lost
        return remaining

    def _connected(self) -> socket.socket:
        if self.socket is None:
            raise _Lost
        self.socket.settimeout(self._remaining())
        return self.socket

    def _connect(self) -> None:
        for family, kind, protocol, _, address in self._addresses():
            self.close()
            try:
                self.socket = socket.socket(family, kind, protocol)
                self._connected().connect(address)
            except OSError:
                continue
            return
        raise _Lost

    def _addresses(self) -> list[Any]:
        """Look the host up in a thread: the system call has no time limit of its own."""
        found: list[Any] = []

        def look_up() -> None:
            with contextlib.suppress(Exception):  # an unknown name has no address
                found.extend(socket.getaddrinfo(self.endpoint.host, self.endpoint.port, type=socket.SOCK_STREAM))
        thread = threading.Thread(target=look_up, name='smi-notification-lookup', daemon=True)
        thread.start()
        thread.join(self._remaining())
        return [] if thread.is_alive() else found

    def _encrypt(self) -> None:
        """Start TLS with the verified context; a certificate, host name or handshake failure is ``tls_failed``."""
        self.point = TLS
        plain = self._connected()
        context = self.context or ssl.create_default_context()
        try:
            self.socket = context.wrap_socket(plain, server_hostname=self.endpoint.host, do_handshake_on_connect=False)
            self.socket.settimeout(self._remaining())
            self.socket.do_handshake()
        except ssl.SSLError:
            raise _Refused(codes.TLS_FAILED, codes.CLASS_RETRY) from None

    def _require_open(self) -> None:
        """Raise when the server closed the connection or sent bytes that no command asked for."""
        connection = self._connected()
        if self.unread:
            raise _Lost
        connection.settimeout(0)
        try:
            connection.recv(1)
        except (BlockingIOError, ssl.SSLWantReadError):
            return
        raise _Lost

    def _send(self, data: bytes) -> None:
        self._connected().sendall(data)

    def _command(self, line: str) -> tuple[int, list[bytes]]:
        self.reply_code = None
        self._send(line.encode('ascii') + b'\r\n')
        return self._reply()

    def _reply(self) -> tuple[int, list[bytes]]:
        """Read one reply: its code (200 to 599) and at most the start of its first lines. A reply of another form raises ``_Lost``."""
        self.reply_code = None
        code: bytes | None = None
        texts: list[bytes] = []
        while True:
            match = _REPLY.fullmatch(self._line())
            if match is None or (code is not None and match[1] != code):
                raise _Lost
            code = match[1]
            if len(texts) < _KEPT_LINES:
                texts.append(match[3] or b'')
            if match[2] != b'-':
                self.reply_code = int(code)
                return self.reply_code, texts

    def _line(self) -> bytes:
        """Read one line without its end; only its start is kept, so a long line uses no memory."""
        kept = b''
        while True:
            line, end, rest = self.unread.partition(b'\n')
            kept = (kept + line)[:_KEPT_LINE]
            if end:
                self.unread = rest
                return kept.rstrip(b'\r')
            self.unread = b''
            received = self._connected().recv(_CHUNK)
            if not received:
                raise _Lost
            self.unread = received

    def close(self) -> None:
        if self.socket is not None:
            with contextlib.suppress(OSError):
                self.socket.close()


def _base64(text: str) -> str:
    return base64.b64encode(text.encode('ascii')).decode()


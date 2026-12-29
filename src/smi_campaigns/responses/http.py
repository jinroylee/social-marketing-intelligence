"""One opt-in HTTPS Responses request with a total deadline, byte limit and no redirects, and the form of its base address."""

from collections.abc import Callable
from http.client import HTTPSConnection
from io import BufferedReader, RawIOBase
import json
import re
from time import monotonic

from smi_ingestion.evidence import EvidenceError


DEFAULT_ENDPOINT = 'https://api.openai.com/v1'
MAX_ENDPOINT = 200
_LABEL = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
_ENDPOINT = re.compile(rf'https://({_LABEL}(?:\.{_LABEL})*)(?::([1-9][0-9]{{0,4}}))?((?:/[A-Za-z0-9._~-]+)+)')


def _parts(value) -> tuple[str, int, str]:
    """The host, the port and the path of a base address; any other value raises `model_endpoint_invalid` without the value."""
    address = value.removesuffix('/') if isinstance(value, str) else ''
    match = _ENDPOINT.fullmatch(address) if len(address) <= MAX_ENDPOINT else None
    if match is None:
        raise EvidenceError('model_endpoint_invalid')
    host, port, path = match[1], int(match[2] or 443), match[3]
    segments = path.split('/')
    # A last segment `responses` is the address of the operation: the request would go to `/responses/responses`.
    if port > 65535 or {'.', '..'} & set(segments) or segments[-1] == 'responses':
        raise EvidenceError('model_endpoint_invalid')
    return host, port, path


def endpoint_text(value) -> str:
    """The one text of a base address: without the slash at its end and without the port 443. Else `model_endpoint_invalid`."""
    host, port, path = _parts(value)
    return f'https://{host}{"" if port == 443 else f":{port}"}{path}'


class ResponseBoundExceeded(Exception):
    """The HTTP response exceeded its finite admitted transport contract."""


class ResponseStatusError(RuntimeError):
    """The endpoint answered with a status other than 200. Only the number stays: no phrase, header or body."""

    def __init__(self, status: int):
        super().__init__(f'model_http_status_{status}')
        self.status = status


class _DeadlineReader(RawIOBase):
    """The receiving side of a socket. `remaining` gives the time that is left before each receive, or raises."""

    def __init__(self, socket, remaining: Callable[[], float]):
        self._socket, self._remaining, self._raw = socket, remaining, socket.makefile('rb', buffering=0)

    def readable(self) -> bool:
        return True

    def readinto(self, buffer) -> int | None:
        self._socket.settimeout(self._remaining())
        return self._raw.readinto(buffer)

    def close(self) -> None:
        self._raw.close()
        super().close()


class _DeadlineSocket:
    """A connected socket for `http.client` with one deadline for all its sends and receives.

    `http.client` receives many times in one call: a status line, a header, a `100 Continue` reply, a chunk size or a
    trailer that arrives in pieces. A timeout that is set before the call starts again for each piece.
    """

    def __init__(self, socket, remaining: Callable[[], float]):
        self._socket, self._remaining = socket, remaining

    def sendall(self, data) -> None:
        self._socket.settimeout(self._remaining())
        self._socket.sendall(data)

    def makefile(self, mode: str) -> BufferedReader:
        return BufferedReader(_DeadlineReader(self._socket, self._remaining))

    def close(self) -> None:
        self._socket.close()


class ResponsesHTTPTransport:
    """Concrete provider adapter for one endpoint, disabled until trusted opt-in.

    ``endpoint`` is a base address (`endpoint_text`); each request goes to its path with ``/responses`` added.
    ``connection_factory`` is the external HTTP seam used by offline tests. The
    default verifies TLS through HTTPSConnection; there are no redirects, retries,
    proxy/environment credential lookup, polling or secondary provider requests.
    """

    execution_mode = 'provider'

    def __init__(self, *, enabled: bool = False, connection_factory=HTTPSConnection, endpoint: str = DEFAULT_ENDPOINT):
        if type(enabled) is not bool:
            raise EvidenceError('model_enablement_invalid')
        self.enabled, self.connection_factory = enabled, connection_factory
        self._host, self._port, self._path = _parts(endpoint)

    def create(self, request: dict, *, credential: str, timeout_seconds: int, max_response_bytes: int) -> bytes:
        """POST once, read bounded bytes by deadline and close even on uncertainty."""
        if not self.enabled:
            raise EvidenceError('model_live_disabled')
        if (type(timeout_seconds) is not int or not 0 < timeout_seconds <= 30
                or type(max_response_bytes) is not int or not 0 < max_response_bytes <= 1000000):
            raise EvidenceError('model_bounds_invalid')
        body = json.dumps(request, ensure_ascii=False).encode()
        if len(body) > 1000000:
            raise EvidenceError('model_request_bound_exceeded')
        port = {} if self._port == 443 else {'port': self._port}
        connection = self.connection_factory(self._host, timeout=timeout_seconds, **port)
        deadline = monotonic() + timeout_seconds

        def remaining() -> float:
            value = deadline - monotonic()
            if value <= 0:
                raise TimeoutError('model_transport_timeout')
            return value
        try:
            connection.connect()
            if connection.sock is not None:
                connection.sock = _DeadlineSocket(connection.sock, remaining)
            connection.request('POST', self._path + '/responses', body, {'Authorization': f'Bearer {credential}',
                               'Content-Type': 'application/json', 'Accept': 'application/json', 'Connection': 'close'})
            remaining()
            response = connection.getresponse()
            remaining()
            if response.status != 200:
                # Do not follow redirects or retain provider error bodies/headers.
                raise ResponseStatusError(response.status)
            result = bytearray()
            while True:
                chunk = response.read1(min(65536, max_response_bytes + 1 - len(result)))
                remaining()
                if not chunk:
                    # http.client reports a short `Content-Length` reply as its end; only the open count shows it.
                    if getattr(response, 'length', None):
                        raise RuntimeError('model_http_reply_incomplete')
                    return bytes(result)
                result.extend(chunk)
                if len(result) > max_response_bytes:
                    raise ResponseBoundExceeded()
        finally:
            connection.close()

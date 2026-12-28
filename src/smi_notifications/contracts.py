"""Pure rules of the notification owner: canonical JSON, identities, the channel document and the channel state (S29 AC4 to AC6)."""

from __future__ import annotations

import hashlib
import ipaddress
import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, NoReturn

from . import codes

# The keys of `[notifications.email]` in the order in which the first failure is reported.
EMAIL_KEYS = ('sender', 'recipient', 'link_base', 'language', 'host', 'port', 'security', 'username', 'timeout_seconds', 'max_attempts',
              'retry_base_seconds', 'retry_max_seconds', 'max_reissues', 'batch_size', 'retention_days')
LANGUAGES = ('en', 'ko')
STARTTLS, IMPLICIT_TLS = 'starttls', 'implicit_tls'
SECURITY = (STARTTLS, IMPLICIT_TLS)
BOUNDS = {'port': (1, 65535), 'timeout_seconds': (1, 300), 'max_attempts': (1, 10), 'retry_base_seconds': (1, 86400), 'retry_max_seconds': (1, 604800),
          'max_reissues': (0, 10), 'batch_size': (1, 100), 'retention_days': (1, 3650)}
MAX_CREDENTIAL = 4096
# `sync` reads pages of this size when the configuration file has no `[notifications.email]`.
UNCONFIGURED_PAGE = 25
_ATOM = r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+"
_LOCAL = re.compile(rf'{_ATOM}(?:\.{_ATOM})*')
_LABEL = r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?'
_NAME = re.compile(rf'{_LABEL}(?:\.{_LABEL})*')
_DOMAIN = re.compile(rf'{_LABEL}(?:\.{_LABEL})+')
# A message ID has a SHA-256 key and the domain of an address of at most 254 characters, whose local part has at least one.
_MESSAGE_ID = re.compile(r'<[0-9a-f]{64}@([^<>@]+)>')
_MAX_MESSAGE_ID = 64 + 252 + 3
_USERNAME = re.compile(r'[!-~](?:[ -~]*[!-~])?')
_CREDENTIAL = re.compile(r'[!-~]+')
_PORT = r'(?::([1-9][0-9]{0,4}))'
_LINK = re.compile(rf'(http|https)://([a-z0-9.-]+|\[[0-9a-f:.]+\]){_PORT}?')
_LOOPBACK = ('127.0.0.1', 'localhost', '[::1]')


def canonical_json(value: Any) -> bytes:
    """ASCII JSON with sorted keys and no spaces, the one input of each digest of this owner."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def digest(value: Any) -> str:
    """The SHA-256 of the canonical JSON of a value."""
    return digest_bytes(canonical_json(value))


def normal_address(address: str) -> str:
    """The address with its domain in lower case; the local part does not change."""
    local, _, domain = address.rpartition('@')
    return f'{local}@{domain.lower()}'


def delivery_key(workspace_id: str, owner_kind: str, owner_event_id: str, recipient: str) -> str:
    return digest([workspace_id, owner_kind, owner_event_id, codes.EMAIL, normal_address(recipient)])


def reissue_key(original_key: str, number: int) -> str:
    return digest([codes.REISSUE, original_key, number])


def message_id(key: str, sender: str) -> str:
    return f"<{key}@{sender.rpartition('@')[2].lower()}>"


def is_message_id(value: Any) -> bool:
    """Whether a stored value has the form that ``message_id`` writes for a sender that ``_address`` accepts."""
    if not isinstance(value, str) or len(value) > _MAX_MESSAGE_ID:
        return False
    match = _MESSAGE_ID.fullmatch(value)
    return match is not None and _DOMAIN.fullmatch(match[1]) is not None and match[1] == match[1].lower()


class InvalidChannel(ValueError):
    """A channel table that breaks a rule: ``code`` and the ``key`` of the first failure, with no value in the text."""

    def __init__(self, code: str, key: str):
        self.code, self.key = code, key
        super().__init__(f'{code}: {key}')


INVALID_CONFIGURATION, INVALID_BOUND = 'invalid_notification_configuration', 'invalid_bound'


def _address(value: str) -> bool:
    local, separator, domain = value.rpartition('@')
    return (len(value) <= 254 and separator == '@' and len(local) <= 64 and _LOCAL.fullmatch(local) is not None and _DOMAIN.fullmatch(domain) is not None)


def _host(value: str) -> bool:
    if len(value) > 253:
        return False
    if _NAME.fullmatch(value):
        return True
    try:
        return '%' not in value and bool(ipaddress.IPv6Address(value))
    except ValueError:
        return False


def _link_base(value: str) -> bool:
    match = _LINK.fullmatch(value) if len(value) <= 200 else None
    if match is None or (match[3] is not None and int(match[3]) > 65535):
        return False
    scheme, host, port = match.groups()
    if scheme == 'http':
        return host in _LOOPBACK and port is not None
    if not host.startswith('['):
        return _host(host)
    try:
        return str(ipaddress.IPv6Address(host[1:-1])) == host[1:-1]
    except ValueError:
        return False


_TEXT_RULES: dict[str, Callable[[str], bool]] = {
    'sender': _address, 'recipient': _address, 'link_base': _link_base, 'language': LANGUAGES.__contains__, 'host': _host,
    'security': SECURITY.__contains__, 'username': lambda value: len(value) <= 254 and _USERNAME.fullmatch(value) is not None}


def check_channel(table: Mapping[str, Any]) -> dict[str, Any]:
    """Return the 15 checked values of a channel table, or raise ``InvalidChannel`` for the first failure in key order."""
    for key in EMAIL_KEYS:
        if key not in table:
            raise InvalidChannel(INVALID_CONFIGURATION, key)
        value = table[key]
        if key in _TEXT_RULES:
            if not isinstance(value, str) or not value.isascii() or not _TEXT_RULES[key](value):
                raise InvalidChannel(INVALID_CONFIGURATION, key)
        else:
            low, high = BOUNDS[key]
            low = table['retry_base_seconds'] if key == 'retry_max_seconds' else low
            if type(value) is not int or not low <= value <= high:
                raise InvalidChannel(INVALID_BOUND, key)
    return {key: table[key] for key in EMAIL_KEYS}


def channel_document(table: Mapping[str, Any], mode: str) -> dict[str, Any]:
    """The channel document: the checked table with the mode of the email route."""
    return {**check_channel(table), 'mode': mode}


def pinned_document(value: Any) -> dict[str, Any] | None:
    """A stored channel document that keeps every rule, or None."""
    if not isinstance(value, dict) or set(value) != {*EMAIL_KEYS, 'mode'} or value['mode'] not in codes.MODES:
        return None
    try:
        return channel_document(value, value['mode'])
    except InvalidChannel:
        return None


def usable_credential(value: Any) -> bool:
    """Whether a credential value keeps the startup rule: 1 to 4,096 characters from U+0021 to U+007E."""
    return isinstance(value, str) and len(value) <= MAX_CREDENTIAL and _CREDENTIAL.fullmatch(value) is not None


class Unpicklable:
    """A value that no copy of the process state can hold."""

    def __reduce_ex__(self, protocol: Any) -> NoReturn:
        raise TypeError(f'{type(self).__name__} cannot be pickled')


@dataclass(frozen=True)
class ChannelSettings:
    """The running configuration of the email channel, with no credential value.

    ``document`` is the channel document, or None without ``[notifications.email]``. The other fields are the parts of the
    email route that decide the block reasons. The text of an instance holds no address, host or user name.
    """

    document: Mapping[str, Any] | None = field(default=None, repr=False)
    route_enabled: bool = False
    operation_authorized: bool = False
    credential_available: bool = False
    cost_scope: bool = False

    @property
    def configuration_digest(self) -> str | None:
        return digest(dict(self.document)) if self.document is not None else None

    @property
    def block_reasons(self) -> tuple[str, ...]:
        """Each block reason that applies, in the order of the closed list. They do not depend on a preference version."""
        provider = self.document is not None and self.document['mode'] == codes.PROVIDER
        found = ((codes.ROUTE_DISABLED, not self.route_enabled), (codes.OPERATION_UNAUTHORIZED, provider and not self.operation_authorized),
                 (codes.CREDENTIAL_MISSING, provider and not self.credential_available), (codes.COST_ACCOUNTING_UNINSTALLED, self.cost_scope))
        return tuple(reason for reason, applies in found if applies)

    def state(self, version: Mapping[str, Any] | None) -> tuple[str, str | None]:
        """The channel state and its block reason for the current preference version: the first line of the state list that matches."""
        if self.document is None:
            return codes.NOT_CONFIGURED, None
        reason = next(iter(self.block_reasons), None)
        if version is None:
            return codes.NOT_ACTIVATED, reason
        if version['state'] == codes.DISABLED:
            return codes.DISABLED, reason
        if version['configuration_digest'] != self.configuration_digest:
            return codes.CONFIGURATION_CHANGED, reason
        return (codes.BLOCKED, reason) if reason else (codes.ACTIVE, None)

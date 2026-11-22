"""Trusted finite route registrations beside the existing form dispatcher."""

from dataclasses import dataclass
from datetime import datetime, timezone
import hmac
import re
from typing import Callable, Any
from urllib.parse import parse_qs, urlsplit

from ..navigation import navigation
from .contracts import (ApiFault, ApiRead, PresentationSettings, RequestContext,
    envelope, error_envelope, json_response, parse_json, request_identity)
from smi_review.api import codes as api_codes


def is_api_target(target: str) -> bool:
    """Identify versioned API requests without resolving any supplied filesystem path."""
    path = target.split('?', 1)[0]
    return path == '/api/v1' or path.startswith('/api/v1/')


@dataclass(frozen=True)
class Route:
    """An explicitly trusted full-match route, typed parser and public-owner handler.

    Parsers validate all payload and path fields. Handlers receive server context;
    registration cannot be supplied by HTTP. S04 installs no command route.
    """

    method: str
    pattern: str
    parse: Callable[[dict, dict], Any]
    execute: Callable[[RequestContext, Any], ApiRead]

    def __post_init__(self):
        if self.method not in {'GET', 'POST'} or not self.pattern.startswith('/'):
            raise ValueError('invalid API registration')
        re.compile(self.pattern)


class ApiRouter:
    """Bounded JSON/context/error boundary with optional trusted finite test/feature routes."""

    def __init__(self, *, actor, csrf: str, capabilities=frozenset(), presentation=None,
                 routes=(), clock=lambda: datetime.now(timezone.utc)):
        self.actor, self.csrf, self.capabilities = actor, csrf, frozenset(capabilities)
        self.presentation, self.clock = presentation or PresentationSettings(), clock
        self.routes = (Route('GET', '/bootstrap', self._parse_bootstrap, self._bootstrap), *routes)
        identities = [(r.method, r.pattern) for r in self.routes]
        if len(set(identities)) != len(identities):
            raise ValueError('duplicate API registration')

    def _parse_bootstrap(self, document, captures):
        if set(document) - {'locale'} or len(document.get('locale', ['en'])) != 1:
            raise ApiFault()
        locale = document.get('locale', ['en'])[0]
        if locale not in {'en', 'ko'}:
            raise ApiFault()
        return locale

    def _bootstrap(self, context, locale):
        return ApiRead({'locale': locale, 'locales': ['en', 'ko'], 'csrf_token': self.csrf,
            'workspace_id': context.actor.workspace_id, 'actor_id': context.actor.actor_id,
            'capabilities': sorted(context.capabilities), 'navigation': navigation()['destinations'],
            'presentation': {'display_max_age_seconds': self.presentation.display_max_age_seconds,
                'revalidation_interval_seconds': self.presentation.revalidation_interval_seconds}})

    def reject(self, status: int, code=api_codes.INVALID_REQUEST):
        """Project transport rejection without reflecting headers, bodies or exceptions."""
        context = RequestContext(self.actor, self.capabilities)
        return json_response(error_envelope(ApiFault(code, status), context, self.clock()), status)

    def handle(self, method: str, target: str, *, body=b'', csrf_tokens=()):
        """Parse and dispatch one operation; failures never invoke HTML recovery or retry."""
        context, identity = RequestContext(self.actor, self.capabilities), None
        dispatched, projecting = False, False
        try:
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or parsed.fragment or len(target.encode()) > 8192:
                raise ApiFault()
            if not is_api_target(target):
                raise ApiFault(api_codes.NOT_FOUND, 404)
            path = parsed.path.removeprefix('/api/v1')
            if method == 'POST':
                if len(csrf_tokens) != 1 or not csrf_tokens[0].isascii() or not hmac.compare_digest(csrf_tokens[0], self.csrf):
                    raise ApiFault(api_codes.CSRF_REQUIRED, 403)
                if parsed.query:
                    raise ApiFault()
                document = parse_json(body)
                identity = request_identity(document)
            elif method == 'GET':
                document = parse_qs(parsed.query, keep_blank_values=True, max_num_fields=100, errors='strict')
            else:
                raise ApiFault(api_codes.NOT_FOUND, 405)
            for route in self.routes:
                matched = re.fullmatch(route.pattern, path)
                if route.method == method and matched:
                    command = route.parse(document, matched.groupdict())
                    dispatched = True
                    result = route.execute(context, command)
                    projecting = True
                    return json_response(envelope(result, context, now=self.clock(), settings=self.presentation, request_id=identity))
            raise ApiFault(api_codes.NOT_FOUND, 404)
        except ApiFault as failure:
            projected = ApiFault(api_codes.UNAVAILABLE, 503, api_codes.RETRY_UNKNOWN_EXTERNAL_RESPONSE) if projecting and method == 'POST' else failure
            return json_response(error_envelope(projected, context, self.clock(), request_id=identity), projected.status)
        except (ValueError, UnicodeError):
            fault = (ApiFault(api_codes.UNAVAILABLE, 503, api_codes.RETRY_UNKNOWN_EXTERNAL_RESPONSE if method == 'POST' else api_codes.RETRY_SAME_READ)
                     if dispatched else ApiFault())
            return json_response(error_envelope(fault, context, self.clock(), request_id=identity), fault.status)
        except Exception:
            fault = ApiFault(api_codes.UNAVAILABLE, 503, api_codes.RETRY_SAME_READ if method == 'GET' else api_codes.RETRY_UNKNOWN_EXTERNAL_RESPONSE)
            return json_response(error_envelope(fault, context, self.clock(), request_id=identity), fault.status)

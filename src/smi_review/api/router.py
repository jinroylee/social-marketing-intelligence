"""Trusted finite route registrations beside the existing form dispatcher."""

from dataclasses import dataclass
from datetime import datetime, timezone
import hmac
import re
from typing import Callable, Any
from urllib.parse import parse_qs, urlsplit

import psycopg

from smi_ingestion.evidence import EvidenceError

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
    registration cannot be supplied by HTTP. The production command routes are the
    locale preference and the S12 campaign decision commands. With ``reasons``, every
    error envelope of a request to this method and pattern has ``error.reason``, also
    for a refusal before the route parser runs (CSRF, body size, depth). With ``post_only``,
    a GET of the path of a command answers 405 in place of 404 (S29).
    """

    method: str
    pattern: str
    parse: Callable[[dict, dict], Any]
    execute: Callable[[RequestContext, Any], ApiRead]
    no_query: bool = False
    reasons: bool = False
    post_only: bool = False

    def __post_init__(self):
        if self.method not in {'GET', 'POST'} or not self.pattern.startswith('/'):
            raise ValueError('invalid API registration')
        re.compile(self.pattern)


class ApiRouter:
    """Bounded JSON/context/error boundary with optional trusted finite test/feature routes."""

    def __init__(self, *, actor, csrf: str, capabilities=frozenset(), presentation=None,
                 routes=(), clock=lambda: datetime.now(timezone.utc), preferences=None):
        self.actor, self.csrf, self.capabilities = actor, csrf, frozenset(capabilities)
        self.preferences = preferences
        self.presentation, self.clock = presentation or PresentationSettings(), clock
        self.routes = (Route('GET', '/bootstrap', self._parse_bootstrap, self._bootstrap), *routes)
        identities = [(r.method, r.pattern) for r in self.routes]
        if len(set(identities)) != len(identities):
            raise ValueError('duplicate API registration')

    def _parse_bootstrap(self, document, captures):
        if set(document) - {'locale'} or 'locale' in document and len(document['locale']) != 1:
            raise ApiFault()
        locale = document['locale'][0] if 'locale' in document else None
        if locale is not None and locale not in {'en', 'ko'}:
            raise ApiFault()
        return locale

    def _bootstrap(self, context, locale):
        """A valid URL locale applies to this page only; otherwise the saved actor locale, else English.

        ``locale_preference`` is the stored head (a damaged locale is null with its
        version; both values null without a row), or null when the read fails.
        """
        preference = None
        if self.preferences is not None:
            try:
                preference = self.preferences.read(context.actor)
            except (psycopg.Error, EvidenceError):
                preference = None
        locale = locale or (preference or {}).get('locale') or 'en'
        return ApiRead({'locale': locale, 'locale_preference': preference, 'locales': ['en', 'ko'], 'csrf_token': self.csrf,
            'workspace_id': context.actor.workspace_id, 'actor_id': context.actor.actor_id,
            'capabilities': sorted(context.capabilities), 'navigation': navigation()['destinations'],
            'presentation': {'display_max_age_seconds': self.presentation.display_max_age_seconds,
                'revalidation_interval_seconds': self.presentation.revalidation_interval_seconds}})

    def _reasons(self, method: str, path: str) -> bool:
        """Whether errors of this method and path carry ``error.reason``: a route with ``reasons`` matches both."""
        return any(r.reasons and r.method == method and re.fullmatch(r.pattern, path) for r in self.routes)

    def reject(self, status: int, code=api_codes.INVALID_REQUEST, *, method: str | None = None, target: str | None = None):
        """Project transport rejection without reflecting headers, bodies or exceptions.

        With the request ``method`` and ``target``, a refusal on a path of a ``reasons`` route
        has ``error.reason`` (null), as the router-level refusals of that path have.
        """
        context = RequestContext(self.actor, self.capabilities)
        reasons = (method is not None and target is not None and is_api_target(target)
                   and self._reasons(method, urlsplit(target).path.removeprefix('/api/v1')))
        return json_response(error_envelope(ApiFault(code, status), context, self.clock(), reasons=reasons), status)

    def handle(self, method: str, target: str, *, body=b'', csrf_tokens=()):
        """Parse and dispatch one operation; failures never invoke HTML recovery or retry."""
        context, identity = RequestContext(self.actor, self.capabilities), None
        dispatched, projecting, reasons = False, False, False
        try:
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or parsed.fragment or len(target.encode()) > 8192:
                raise ApiFault()
            if not is_api_target(target):
                raise ApiFault(api_codes.NOT_FOUND, 404)
            path = parsed.path.removeprefix('/api/v1')
            reasons = self._reasons(method, path)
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
                    if route.no_query and '?' in target:
                        raise ApiFault()
                    command = route.parse(document, matched.groupdict())
                    dispatched = True
                    result = route.execute(context, command)
                    projecting = True
                    now = result.request_time or self.clock()
                    return json_response(envelope(result, context, now=now, settings=self.presentation, request_id=identity))
            other = any(r.post_only and method == 'GET' and re.fullmatch(r.pattern, path) for r in self.routes)
            raise ApiFault(api_codes.NOT_FOUND, 405 if other else 404)
        except ApiFault as failure:
            projected = ApiFault(api_codes.UNAVAILABLE, 503, api_codes.RETRY_UNKNOWN_EXTERNAL_RESPONSE) if projecting and method == 'POST' else failure
            return json_response(error_envelope(projected, context, self.clock(), request_id=identity, reasons=reasons), projected.status)
        except (ValueError, UnicodeError):
            fault = (ApiFault(api_codes.UNAVAILABLE, 503, api_codes.RETRY_UNKNOWN_EXTERNAL_RESPONSE if method == 'POST' else api_codes.RETRY_SAME_READ)
                     if dispatched else ApiFault())
            return json_response(error_envelope(fault, context, self.clock(), request_id=identity, reasons=reasons), fault.status)
        except Exception:
            fault = ApiFault(api_codes.UNAVAILABLE, 503, api_codes.RETRY_SAME_READ if method == 'GET' else api_codes.RETRY_UNKNOWN_EXTERNAL_RESPONSE)
            return json_response(error_envelope(fault, context, self.clock(), request_id=identity, reasons=reasons), fault.status)

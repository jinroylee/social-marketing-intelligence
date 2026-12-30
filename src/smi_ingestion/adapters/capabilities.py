"""Versioned, literal descriptions of the installed source routes and their readiness read.

Each entry states what the installed software can do: operations, platform, native
namespace, returned and unavailable fields, metrics, time semantics, fixed bounds, policy
basis and task integration. Entries describe code facts only. Access, permission and
activation are configuration facts supplied by trusted composition through ``readiness``.
Entries for routes owned elsewhere (recent X in ``smi_monitoring``) are literal copies;
tests keep each copy equal to its owner's constants.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
from typing import Any
from collections.abc import Callable, Mapping

from ..evidence import EvidenceError
from ..evidence_sets import ActorContext

REGISTRY_VERSION = 'source-capabilities-v1'
# Every registry version this software knows; a stored pin naming another version is unreadable.
REGISTRY_VERSIONS = frozenset({REGISTRY_VERSION})
UNKNOWN_SOURCE_ROUTE = 'unknown_source_route'
KEYWORD_DISCOVERY = 'keyword_discovery'

OPERATIONS = frozenset({KEYWORD_DISCOVERY, 'reference_lookup', 'profile_lookup', 'profile_field_supplement',
                        'snapshot_import', 'recent_search', 'capture_promotion'})
TASK_INTEGRATIONS = frozenset({'task_discovery', 'task_supplied_reference', 'task_supplementation', 'monitoring',
                               'not_task_integrated'})
_MATERIAL = ('route_id', 'operations', 'platform', 'native_namespace', 'fields', 'unavailable_fields', 'metrics',
             'time_semantics', 'limits', 'policy_basis', 'task_integration', 'acquires_task_records', 'supplement')


def canonical_json(value: Any) -> bytes:
    """Serialize with sorted keys, no spaces and ASCII escapes; the basis of every capability digest."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('utf-8')


def canonical_digest(value: Any) -> str:
    """Return the lowercase hex SHA-256 of ``canonical_json(value)``."""
    return hashlib.sha256(canonical_json(value)).hexdigest()


@dataclass(frozen=True)
class RouteCapability:
    """One installed route. ``label`` is display text and is not part of the entry digest."""

    route_id: str
    label: str
    operations: tuple[str, ...]
    platform: str
    native_namespace: str | None
    fields: tuple[str, ...]
    unavailable_fields: tuple[str, ...]
    metrics: tuple[str, ...]
    time_semantics: tuple[tuple[str, str], ...]
    limits: tuple[tuple[str, int], ...]
    policy_basis: str
    task_integration: str
    acquires_task_records: bool
    supplement: tuple[tuple[str, str], ...] | None = None

    def _material(self) -> dict[str, Any]:
        document = {
            'route_id': self.route_id, 'operations': list(self.operations), 'platform': self.platform,
            'native_namespace': self.native_namespace, 'fields': list(self.fields),
            'unavailable_fields': list(self.unavailable_fields), 'metrics': list(self.metrics),
            'time_semantics': dict(self.time_semantics), 'limits': dict(self.limits),
            'policy_basis': self.policy_basis, 'task_integration': self.task_integration,
            'acquires_task_records': self.acquires_task_records,
            'supplement': dict(self.supplement) if self.supplement is not None else None,
        }
        return {key: document[key] for key in _MATERIAL}

    def digest(self) -> str:
        """Return the entry digest over the material keys (never ``label``)."""
        return canonical_digest(self._material())

    def document(self) -> dict[str, Any]:
        """Return a fresh JSON-ready copy with label, registry version and entry digest."""
        material = self._material()
        return {'route_id': self.route_id, 'registry_version': REGISTRY_VERSION, 'label': self.label,
                **{key: value for key, value in material.items() if key != 'route_id'},
                'entry_digest': canonical_digest(material)}


def _times(published: str, captured: str, measured: str) -> tuple[tuple[str, str], ...]:
    return (('published_at', published), ('captured_at', captured), ('measured_at', measured))


_POST_FIELDS = ('author_account', 'caption', 'handle', 'published_at')
_X_METRICS = ('x_public_like_count', 'x_public_reply_count', 'x_public_repost_count')
_X_UNAVAILABLE = ('author_account', 'creator', 'product_association')

_ENTRIES = (
    RouteCapability('fixture-json', 'Synthetic JSON supplied-reference fixture', ('reference_lookup',), 'tiktok',
                    'fixture:public', _POST_FIELDS, (), ('synthetic.views.v1',),
                    _times('returned', 'source_record', 'source_as_of_or_captured_at'),
                    (('max_manifest_items', 100), ('max_manifest_bytes', 1_048_576)), 'manifest',
                    'task_supplied_reference', True),
    RouteCapability('fixture-html', 'Synthetic HTML fixture', ('reference_lookup',), 'tiktok', 'fixture:public',
                    _POST_FIELDS, (), ('synthetic.views.v1',),
                    _times('returned', 'source_record', 'source_as_of_or_captured_at'), (), 'manifest',
                    'not_task_integrated', False),
    RouteCapability('snapshot-json', 'Retained snapshot export import', ('snapshot_import',), 'tiktok', 'web:public',
                    (*_POST_FIELDS, 'url'), (),
                    ('tiktok.web.comments.v1', 'tiktok.web.likes.v1', 'tiktok.web.shares.v1', 'tiktok.web.views.v1'),
                    _times('returned', 'source_record', 'captured_at'), (('max_snapshot_bytes', 16_777_216),),
                    'recorded_export', 'not_task_integrated', False),
    RouteCapability('offline-keyword-json', 'Offline keyword discovery fixture', (KEYWORD_DISCOVERY,), 'tiktok',
                    'offline-keyword:public', _POST_FIELDS, (), ('synthetic.views.v1',),
                    _times('returned', 'source_record', 'source_as_of_or_captured_at'),
                    (('max_corpus_records', 100), ('max_corpus_bytes', 1_048_576), ('records_per_request', 1)),
                    'manifest', 'task_discovery', True),
    RouteCapability('brightdata-tiktok-keyword', 'Bright Data TikTok keyword discovery', (KEYWORD_DISCOVERY,),
                    'tiktok', 'brightdata:tiktok-posts', _POST_FIELDS,
                    ('collect_count', 'comment_count', 'create_time', 'description', 'digg_count', 'play_count',
                     'post_id', 'profile_id', 'profile_username'),
                    ('brightdata.tiktok.play_count.v1', 'brightdata.tiktok.collect_count.v1',
                     'brightdata.tiktok.comment_count.v1', 'brightdata.tiktok.digg_count.v1'),
                    _times('returned', 'unknown', 'unknown'),
                    (('records_per_request', 1), ('max_request_body_bytes', 8192), ('max_response_bytes', 65_536)),
                    'manifest', 'task_discovery', True),
    RouteCapability('brightdata-tiktok', 'Bright Data TikTok supplied-profile lookup', ('profile_lookup',), 'tiktok',
                    'tiktok:public',
                    ('author_account', 'biography', 'caption', 'handle', 'nickname', 'post_url', 'profile_url',
                     'published_at'), (),
                    ('brightdata.collect_count.v1', 'brightdata.comment_count.v1', 'brightdata.digg_count.v1',
                     'brightdata.followers.v1', 'brightdata.following.v1', 'brightdata.likes.v1',
                     'brightdata.play_count.v1', 'brightdata.share_count.v1', 'brightdata.videos_count.v1'),
                    _times('returned', 'retrieval_clock', 'captured_at'),
                    (('max_profiles', 3), ('max_posts', 10), ('max_paid_requests', 6), ('max_http_requests', 24),
                     ('max_response_bytes', 262_144)),
                    'brightdata-unpublished-local-prototype-unverified', 'not_task_integrated', False),
    RouteCapability('brightdata-tiktok-profile', 'Bright Data supplied-profile nickname supplement',
                    ('profile_field_supplement',), 'tiktok', 'tiktok:public', ('nickname',),
                    ('account_equivalence_unestablished', 'biography', 'profile_metrics'), (),
                    _times('not_returned', 'unknown', 'not_applicable'),
                    (('max_requests', 1), ('max_response_bytes', 262_144)), 'manifest', 'task_supplementation', True,
                    (('field', 'nickname'), ('subject', 'account'),
                     ('billing', 'shared_cost_scope_with:brightdata-tiktok-keyword'),
                     ('parent_scope', 'original_run_remaining'), ('policy_version', 'missing-nickname-v1'))),
    RouteCapability('brightdata-tiktok-detail', 'Bright Data supplied-profile counts and posts supplement',
                    ('profile_field_supplement',), 'tiktok', 'tiktok:public', ('author_account', 'post_url', 'published_at'),
                    ('account_equivalence_unestablished', 'biography', 'caption', 'comparison_grade_post_history', 'nickname'),
                    ('brightdata.collect_count.v1', 'brightdata.comment_count.v1', 'brightdata.digg_count.v1',
                     'brightdata.followers.v1', 'brightdata.following.v1', 'brightdata.likes.v1',
                     'brightdata.play_count.v1', 'brightdata.share_count.v1', 'brightdata.videos_count.v1'),
                    _times('returned', 'unknown', 'unknown'),
                    (('max_requests', 1), ('max_records', 10), ('max_response_bytes', 262_144)), 'manifest',
                    'task_supplementation', True,
                    (('field', 'profile_metrics|post_history'), ('subject', 'account'),
                     ('billing', 'shared_cost_scope_with:brightdata-tiktok-keyword'),
                     ('parent_scope', 'original_run_remaining'), ('policy_version', 'supplementary-detail-v1'))),
    RouteCapability('tiktok-oembed', 'TikTok oEmbed supplied-reference lookup', ('reference_lookup',), 'tiktok', None,
                    (), ('audience_geography', 'engagement_counts', 'follower_count', 'post_history',
                         'sales_outcomes', 'view_count'), (),
                    _times('not_returned', 'retrieval_clock', 'not_applicable'),
                    (('max_references', 10), ('max_attempts_per_reference', 2), ('max_http_attempts', 10),
                     ('max_response_bytes', 65_536)),
                    'tiktok-oembed-reference-only', 'not_task_integrated', False),
    RouteCapability('tiktok-web', 'TikTok public web supplied-reference lookup', ('reference_lookup',), 'tiktok',
                    'web:public', (*_POST_FIELDS, 'url'), ('comparison_grade_post_history',),
                    ('tiktok.web.comments.v1', 'tiktok.web.likes.v1', 'tiktok.web.saves.v1', 'tiktok.web.shares.v1',
                     'tiktok.web.views.v1'),
                    _times('returned', 'retrieval_clock', 'captured_at'),
                    (('max_references', 10), ('max_http_attempts', 10), ('max_response_bytes', 1_048_576)),
                    'tiktok-web-local-experiment', 'not_task_integrated', False),
    RouteCapability('x-recent-search', 'Official X recent search for monitoring topics', ('recent_search',), 'x',
                    'public', ('caption', 'published_at'), _X_UNAVAILABLE, _X_METRICS,
                    _times('returned', 'unknown', 'unknown'),
                    (('max_requests', 1), ('max_records', 10), ('max_request_bytes', 2048),
                     ('max_response_bytes', 65_536), ('max_window_days', 7)),
                    'monitoring_source_policy', 'monitoring', False),
    RouteCapability('monitoring-x', 'Promotion of retained recent-X captures', ('capture_promotion',), 'x', 'public',
                    ('author_account', 'caption', 'published_at'), _X_UNAVAILABLE, _X_METRICS,
                    _times('returned', 'source_record', 'source_record'), (('max_records_per_run', 1),),
                    'monitoring_source_policy', 'monitoring', False),
)
_BY_ID = {entry.route_id: entry for entry in _ENTRIES}

# Entry digests at source-capabilities-v1. Rows without a capability pin compare with these.
BASELINE_DIGESTS = {
    'fixture-json': '946b2b74eb799f8ee61540403b05f173d32853fe16d2b5584c71daab403d5e5d',
    'fixture-html': '3d727d369f2efa63c8e0a5d4d9a7d3c96ca6b90c8961212554424ed77903c7fc',
    'snapshot-json': 'a399d3986ef9d1af0fbd61336232b49c0c46a89bca4774a278b1d6a4ab6f3b5a',
    'offline-keyword-json': 'c7703b10edb2dde2385630f5924711dfc1190e8e589b8db43af89fe2df7ec795',
    'brightdata-tiktok-keyword': 'b616c9b39f800d53097f3510cfe7fc1b5e93544d87962c7f886b0606d7f6e982',
    'brightdata-tiktok': '8bd7459f8a432d67d90f9ad9b73980bcb4a364f9bd488c9b6d86b33bb21b6f4c',
    'brightdata-tiktok-profile': '15d61100984d39f23e6388554a8d742796566e5dbe219f95fcb9322d41fb6013',
    'brightdata-tiktok-detail': '5c56354655c164e6a252cbc3d1ad74969a1e86990c9344d29b3bc0824d004160',
    'tiktok-oembed': '7f649b9ff3fd7b54798618676d86d36aa99d5327b39b13761f4e537f056da2c5',
    'tiktok-web': '7edbce93cd4b61d81e62dbd58ec1ff4318d5f8a1903691ce4ac4e6c5ff8da89b',
    'x-recent-search': '3f3f9ab6834a5fbc12bae03a0291c653c2f870b6cd6ace2cb9621cb190b91913',
    'monitoring-x': '944c657857eb4b7f3b2e2fd70493448303e8dd1bb3a4ec013a2726668bb3f1c3',
}


# Method labels that task-facing capability reads report for each task manifest adapter.
TASK_METHODS = {
    'fixture-json': 'supplied-reference-fixture-v1',
    'offline-keyword-json': 'literal-caption-subject-time-v1',
    'brightdata-tiktok-keyword': 'brightdata-keyword-caption-time-v1',
}


def entries() -> list[dict[str, Any]]:
    """Return fresh documents of the installed routes in registry order."""
    return [entry.document() for entry in _ENTRIES]


def entry(route_id: object) -> RouteCapability:
    """Return the installed entry or raise ``unknown_source_route``; IDs are exact, never aliased."""
    if not isinstance(route_id, str) or route_id not in _BY_ID:
        raise EvidenceError(UNKNOWN_SOURCE_ROUTE)
    return _BY_ID[route_id]


def replace_entry(base: RouteCapability, **changes: Any) -> RouteCapability:
    """Return a changed copy for trusted composition and tests; the installed table never changes."""
    return replace(base, **changes)


def pin(route_id: str, capability: RouteCapability | None = None) -> dict[str, str]:
    """Return the capability pin stored in a new discovery task's scope."""
    current = capability or entry(route_id)
    return {'registry_version': REGISTRY_VERSION, 'route': route_id, 'entry_digest': current.digest()}


class SourceCapabilities:
    """Public capability read: registry entry plus readiness facets from trusted composition.

    ``readiness`` is called once per read and returns route ID -> facets. Only that callable
    may touch configuration or a database; this class opens no file, socket or connection.
    """

    def __init__(self, workspace_id: str, readiness: Callable[[], Mapping[str, Mapping[str, Any]]],
                 registry: Mapping[str, RouteCapability] | None = None):
        self.workspace_id = workspace_id
        self._readiness = readiness
        self._registry = dict(registry) if registry is not None else dict(_BY_ID)

    def entry(self, route_id: object) -> RouteCapability:
        """Return the current entry of this composition (installed unless a trusted registry was given)."""
        if not isinstance(route_id, str) or route_id not in self._registry:
            raise EvidenceError(UNKNOWN_SOURCE_ROUTE)
        return self._registry[route_id]

    def read(self, route: object, actor: ActorContext) -> dict[str, Any]:
        """Return one route's entry and readiness after the workspace check."""
        actor.require_workspace(self.workspace_id)
        current = self.entry(route)
        facets = self._readiness()
        return {**current.document(), 'readiness': dict(facets[current.route_id])}

    def read_all(self, actor: ActorContext) -> list[dict[str, Any]]:
        """Return every route in registry order with one readiness call."""
        actor.require_workspace(self.workspace_id)
        facets = self._readiness()
        return [{**item.document(), 'readiness': dict(facets[item.route_id])} for item in self._registry.values()]

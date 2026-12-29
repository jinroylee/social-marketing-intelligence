"""Explicitly gated Bright Data TikTok keyword discovery."""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import json
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request

from ..http import open_no_redirect
from ..local import parse_time
from ..selection import (OUTSIDE_QUERY_SCOPE, Candidate, count, rank_inputs, validate_policy,
                         checkpoint as selection_checkpoint, coverage as selection_coverage)
from ...contracts import RawObservation, RunLimits, ExternalKey, FieldCandidate, MetricCandidate, NormalizedBatch, ObservationDraft, SourcePolicy, SourceReference

from ...contracts import CollectedBatch
from ...evidence import CollectionFailure, EvidenceError
from smi_ingestion import codes as wait_codes

ROUTE = 'brightdata-tiktok-keyword'
PRIMARY_METRIC = 'brightdata.tiktok.play_count.v1'
FORMAT = 'tiktok-posts-2026-10-23'
DATASET = 'gd_lu702nij2f790tmv9h'
PROGRESS_DELAY, DOWNLOAD_DELAY = '30', '10'  # Seconds before the next request when a reply has no Retry-After.


def _retry_seconds(headers: Any, default: str) -> int | None:
    """The delay of a pending reply: ``Retry-After`` from 1 to 3600, ``default`` without the header, or None for another value."""
    value = headers.get('Retry-After', default)
    if not isinstance(value, str) or re.fullmatch(r'[0-9]{1,4}', value) is None or not 1 <= int(value) <= 3600:
        return None
    return int(value)


def usable_credential(value: object) -> bool:
    """Whether a credential can go in a request header: 1 to 4,096 ASCII characters with no whitespace."""
    return isinstance(value, str) and 1 <= len(value) <= 4096 and value.isascii() and not any(c.isspace() for c in value)


@dataclass(frozen=True)
class LiveDiscoveryConfig:
    """Trusted process configuration; default construction authorizes no source I/O.

    Credentials are transient and excluded from repr and persisted task scope.
    Source-use authorization is separate from technical HTTP access.
    """

    enabled: bool = False
    operation_authorized: bool = False
    source_use_authorized: bool = False
    api_key: str | None = field(default=None, repr=False)
    profile_supplementation_authorized: bool = False
    profile_api_key: str | None = field(default=None, repr=False)

    def unavailable_reason(self) -> str | None:
        """Return the first unmet external prerequisite without disclosing secrets."""
        if self.enabled is not True:
            return 'live_discovery_disabled'
        if self.operation_authorized is not True:
            return 'live_operation_authorization_required'
        if self.source_use_authorized is not True:
            return 'live_source_use_authorization_required'
        if not usable_credential(self.api_key):
            return 'live_discovery_credentials_required'
        return None


class LiveDiscoveryUnavailable(RuntimeError):
    """A recoverable runtime prerequisite failed before HTTP dispatch."""

    def __init__(self, reason: str, *, retry_not_before: str | None = None):
        super().__init__(reason)
        self.retry_not_before = retry_not_before


class TikTokKeywordCollector:
    """Collect only through the explicitly configured route and gates."""

    def __init__(self, scope: dict[str, Any], config: LiveDiscoveryConfig, *,
                 cost_configured: bool = False, clock: Callable[[], datetime] | None = None,
                 selection: dict[str, Any] | None = None):
        self.scope, self.config = scope, config
        self.selection = validate_policy(selection) if selection is not None else None
        self.cost_configured = cost_configured
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def require_available(self, manifest: dict[str, Any]) -> None:
        """Keep source-use policy independent of credential/transport access."""
        reason = self.config.unavailable_reason()
        if reason:
            raise LiveDiscoveryUnavailable(reason)
        policy = manifest.get('policy', {})
        if not all(policy.get(k) is True for k in ('can_process', 'can_retain')) or policy.get('revoked'):
            raise LiveDiscoveryUnavailable('source_policy_disallows_discovery')
        expires = parse_time(policy.get('expires_at'))
        if expires is not None:
            if expires <= datetime.now(timezone.utc):
                raise LiveDiscoveryUnavailable('source_policy_disallows_discovery')
        if not self.cost_configured:
            raise LiveDiscoveryUnavailable('live_discovery_cost_configuration_required')

    @staticmethod
    def check_checkpoint(checkpoint: Any) -> None:
        """Refuse a checkpoint that holds the selection of a finished response but no finished phase.

        The run keeps such a frontier after a failed payload save. The paid response is gone, so a resume must not
        send the request again. The presence of the member decides, whatever its value is. The refusal keeps the
        checkpoint as the frontier of the run and ends its wait.
        """
        if not isinstance(checkpoint, dict):
            raise EvidenceError('invalid_discovery_checkpoint')
        if 'selection' in checkpoint and checkpoint.get('phase') in (None, 'start', 'progress', 'download'):
            raise CollectionFailure('invalid_discovery_checkpoint', checkpoint)

    def require_due(self, checkpoint: dict[str, Any]) -> None:
        """Wait until the retry time that the provider gave; a value that is not a time refuses the checkpoint."""
        value = checkpoint.get('not_before')
        if value is None:
            return
        try:
            due = parse_time(value)
        except (EvidenceError, AttributeError, TypeError, ValueError, OverflowError):
            due = None
        if due is None:
            raise CollectionFailure('invalid_discovery_checkpoint', checkpoint)
        if self.clock() < due:
            raise LiveDiscoveryUnavailable('provider_retry_not_due', retry_not_before=due.isoformat())

    def collect(self, manifest: dict[str, Any], checkpoint: dict[str, Any], limits: RunLimits) -> CollectedBatch:
        """Perform one bounded HTTPS attempt or reopen the saved snapshot phase."""
        self.require_available(manifest)
        self.check_checkpoint(checkpoint)
        self.require_due(checkpoint)
        phase = checkpoint.get('phase', 'start')
        if phase not in {'start', 'progress', 'download'}:
            raise EvidenceError('invalid_discovery_checkpoint')
        step = checkpoint.get('step', 0)
        if type(step) is not int or not 0 <= step < 100:
            raise EvidenceError('invalid_discovery_checkpoint')
        headers = {'Authorization': f'Bearer {self.config.api_key}', 'Content-Type': 'application/json'}
        if phase == 'start':
            body = json.dumps({'input': [{'search_keyword': self.scope['query'], 'num_of_posts': 1}], 'limit_per_input': 1}).encode()
            if len(body) > 8192:
                raise LiveDiscoveryUnavailable('live_discovery_request_too_large')
            request = Request('https://api.brightdata.com/datasets/v3/scrape?dataset_id=' + DATASET
                              + '&type=discover_new&discover_by=keyword&format=json&include_errors=true',
                              data=body, headers=headers, method='POST')
        else:
            snapshot = checkpoint.get('snapshot_id')
            if not isinstance(snapshot, str) or re.fullmatch(r'[A-Za-z0-9_-]{1,128}', snapshot) is None:
                raise EvidenceError('invalid_discovery_checkpoint')
            endpoint = 'progress/' if phase == 'progress' else 'snapshot/'
            request = Request('https://api.brightdata.com/datasets/v3/' + endpoint + snapshot
                              + ('?format=json' if phase == 'download' else ''), headers=headers, method='GET')
        following = {**checkpoint, 'step': step + 1}

        def wait(code=wait_codes.PROVIDER_OPERATION_AMBIGUOUS, consumed=0):
            return CollectedBatch((), following, False, code, 1, consumed)

        cap = min(65_536, limits.max_bytes)
        try:
            with open_no_redirect(request, timeout=75) as response:
                status = response.status
                delay = _retry_seconds(response.headers, DOWNLOAD_DELAY if phase == 'download' else PROGRESS_DELAY)
                raw = response.read(cap)
        except (HTTPError, URLError, OSError, TimeoutError):
            return wait()
        if len(raw) >= cap:
            return wait(consumed=len(raw))
        try:
            records = json.loads(raw)
        except (ValueError, UnicodeError, RecursionError):
            return wait(consumed=len(raw))
        if phase == 'start' and status == 202:
            snapshot = records.get('snapshot_id') if isinstance(records, dict) else None
            if not isinstance(snapshot, str) or re.fullmatch(r'[A-Za-z0-9_-]{1,128}', snapshot) is None:
                return wait(consumed=len(raw))
            following.update(phase='progress', snapshot_id=snapshot)
            if delay is None:
                return wait(consumed=len(raw))
            following.update(not_before=(self.clock() + timedelta(seconds=delay)).isoformat())
            return wait(wait_codes.PROVIDER_PENDING, len(raw))
        if phase == 'download' and status == 202:
            if (not isinstance(records, dict) or not isinstance(records.get('status'), str)
                    or not 1 <= len(records['status']) <= 64 or delay is None):
                return wait(consumed=len(raw))
            following['not_before'] = (self.clock() + timedelta(seconds=delay)).isoformat()
            return wait(wait_codes.PROVIDER_PENDING, len(raw))
        if status != 200:
            return wait(consumed=len(raw))
        terminal = None
        if phase == 'progress':
            if (not isinstance(records, dict) or records.get('snapshot_id') != snapshot
                    or records.get('dataset_id') != DATASET or records.get('status') not in {'starting', 'running', 'ready', 'failed', 'canceled'}):
                return wait(consumed=len(raw))
            if records['status'] in {'failed', 'canceled'}:
                terminal = records['status']
            else:
                ready = records['status'] == 'ready'
                if ready:
                    delay = 0  # The snapshot is complete, so the header of this reply has no effect.
                if delay is None:
                    return wait(consumed=len(raw))
                following['phase'] = 'download' if ready else 'progress'
                following['not_before'] = (self.clock() + timedelta(seconds=delay)).isoformat()
                return wait(wait_codes.PROVIDER_PENDING, len(raw))
        if terminal:
            draft = self._draft(raw, manifest, {'outcome': 'snapshot_' + terminal, 'terminal_failure': terminal,
                'http_status': 200, 'http_attempts': 1, 'row_count': 0, 'returned_records': 0,
                'eligible_records': 0, 'failed_records': 0})
            return self._finished(draft, following, [], [])
        if not isinstance(records, list) or len(records) > 1:
            return wait(consumed=len(raw))
        if not records:
            return CollectedBatch((), self._completed([], []), True, request_attempts=1, response_bytes=len(raw))
        record = records[0]
        eligible = False
        selection = 'unassessable'
        if (isinstance(record, dict) and isinstance(record.get('description'), str)
                and isinstance(record.get('create_time'), str)):
            try:
                published = parse_time(record.get('create_time'))
                start, end = parse_time(self.scope['published_from']), parse_time(self.scope['published_before'])
                eligible = (published is not None and start is not None and end is not None and start <= published < end
                            and all(term in record['description'].casefold() for term in self.scope['query'].casefold().split()))
                if published is not None:
                    selection = 'matched' if eligible else 'outside_scope'
            except (ValueError, TypeError, EvidenceError):
                pass
        draft = self._draft(raw, manifest,
            {'outcome': 'ok', 'http_status': 200, 'http_attempts': 1, 'row_count': 1,
             'returned_records': 1, 'eligible_records': int(eligible), 'failed_records': int(selection == 'unassessable'),
             'capture_time': 'not_returned', 'retrieved_at': self.clock().isoformat(),
             'unavailable_fields': [name for name in ('post_id', 'profile_id', 'description', 'create_time',
                  'profile_username', 'play_count', 'digg_count', 'comment_count', 'collect_count')
                  if not isinstance(record, dict) or record.get(name) is None], 'market_coverage': 'unknown',
             'discovery': {**self.scope, 'selection_status': selection,
                           'method': 'brightdata-keyword-caption-time-v1', 'subject_basis': 'approved_context_only',
                           **self._ranked_coverage(record, selection)}})
        if selection == 'outside_scope':
            return self._finished(draft, following, [], [(1, OUTSIDE_QUERY_SCOPE)])
        return self._finished(draft, following, [self._candidate(record, selection)], [])

    def _finished(self, draft, following: dict[str, Any], ranked: list[Candidate], omitted: list[tuple[int, str]]) -> CollectedBatch:
        """The one terminal record; a pinned policy keeps its selection in the run even when the record does not commit."""
        completed = self._completed(ranked, omitted)
        frontier = {**following, 'selection': completed['selection']} if 'selection' in completed else None
        return CollectedBatch((draft,), completed, True, frontier=frontier)

    @staticmethod
    def _candidate(record: Any, selection: str) -> Candidate:
        """Rank inputs of the one returned record: creation time and play count, when valid."""
        if not isinstance(record, dict):
            return Candidate(1, False, None, None)
        try:
            published = parse_time(record['create_time']) if isinstance(record.get('create_time'), str) else None
        except (ValueError, TypeError, EvidenceError):
            published = None
        return Candidate(1, selection == 'matched', published, count(record.get('play_count')))

    def _ranked_coverage(self, record: Any, selection: str) -> dict[str, Any]:
        """A ranked live record gets rank 1; an out-of-scope record gets no rank and no rank inputs."""
        if self.selection is None or selection == 'outside_scope':
            return {}
        return selection_coverage(self.selection, 1, rank_inputs(self._candidate(record, selection), self.selection, PRIMARY_METRIC))

    def _completed(self, ranked: list[Candidate], omitted: list[tuple[int, str]]) -> dict[str, Any]:
        """The terminal checkpoint; a pinned policy adds source positions and omission codes only."""
        if self.selection is None:
            return {'phase': 'completed'}
        return {'phase': 'completed', 'selection': selection_checkpoint(self.selection, ranked, omitted)}

    def _draft(self, raw, manifest, coverage):
        policy = manifest['policy']
        return ObservationDraft('keyword-result', ROUTE, 'brightdata', FORMAT, SourceReference('brightdata://tiktok/keyword'),
            raw, 'application/json', None, None,
            SourcePolicy(policy['context_id'], policy['can_process'], policy['can_retain'], policy['can_display'],
                         expires_at=parse_time(policy.get('expires_at')), revoked=policy.get('revoked', False)), False, coverage)


class TikTokKeywordMapper:
    """Map this route's versioned source schema, never a fixture namespace.

    v2 reads the handle from ``account_id``. v1 read it from ``profile_username``, which holds the display name.
    """

    version = 'v2'

    def normalize(self, observation: RawObservation, payload: bytes) -> NormalizedBatch:
        """Validate optional full fields without inventing identity, capture or metric times."""
        if observation.format_version != FORMAT or observation.synthetic:
            raise EvidenceError('unsupported_discovery_format')
        if observation.coverage.get('terminal_failure') in {'failed', 'canceled'}:
            raise EvidenceError('provider_snapshot_' + observation.coverage['terminal_failure'])
        record = json.loads(payload)[0]
        if observation.coverage['discovery']['selection_status'] == 'outside_scope':
            return NormalizedBatch((), (), ())
        if (not isinstance(record, dict) or observation.coverage['discovery']['selection_status'] != 'matched'
                or 'error' in record or 'error_code' in record):
            raise EvidenceError('discovery_selection_unassessable')
        post_id, profile_id = record.get('post_id'), record.get('profile_id')
        if (not isinstance(post_id, str) or re.fullmatch(r'[0-9]{1,30}', post_id) is None
                or not isinstance(profile_id, str) or re.fullmatch(r'[0-9]{1,30}', profile_id) is None):
            raise EvidenceError('discovery_native_identity_missing')
        handle = record.get('account_id')
        url = record.get('url')
        if not isinstance(url, str) or re.fullmatch(r'https://www\.tiktok\.com/@[A-Za-z0-9._]{1,64}/(?:video|photo)/' + post_id, url) is None:
            raise EvidenceError('discovery_identity_conflict')
        if handle is not None and (not isinstance(handle, str) or re.fullmatch(r'[A-Za-z0-9._]{1,64}', handle) is None):
            raise EvidenceError('discovery_identity_conflict')
        if handle is not None and url.split('/')[3] != '@' + handle:
            raise EvidenceError('discovery_identity_conflict')
        post = ExternalKey('tiktok', 'brightdata:tiktok-posts', 'content', post_id)
        account = ExternalKey('tiktok', 'brightdata:tiktok-posts', 'account', profile_id)
        fields = [FieldCandidate(account, 'handle', 'observed' if handle else 'not_returned', handle, '$[0].account_id'),
                  FieldCandidate(post, 'author_account', 'observed', {'platform': account.platform, 'namespace': account.namespace,
                      'kind': account.kind, 'native_id': account.native_id}, '$[0].profile_id'),
                  FieldCandidate(post, 'caption', 'observed', record['description'], '$[0].description'),
                  FieldCandidate(post, 'published_at', 'observed', record['create_time'], '$[0].create_time')]
        metrics = []
        for name in ('play_count', 'digg_count', 'comment_count', 'collect_count'):
            value = record.get(name)
            if value is None:
                fields.append(FieldCandidate(post, 'metric:' + name, 'not_returned', None, '$[0].' + name))
            elif type(value) is not int or value < 0:
                raise EvidenceError('invalid_discovery_metric')
            else:
                metrics.append(MetricCandidate(post, 'brightdata.tiktok.' + name + '.v1', name, value, str(value),
                                               'exact', 'count', None, '$[0].' + name))
        return NormalizedBatch((account, post), tuple(fields), tuple(metrics))

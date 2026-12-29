"""Shared S28 helpers: literal provider rows, scripted HTTP faults and detail tasks. No helper calls a live provider."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from email.message import Message
import io
import json
from urllib.parse import urlsplit
from urllib.request import OpenerDirector

from smi_ingestion.adapters.bright_data import BrightDataDetailCollector, BrightDataDetailMapper
from smi_ingestion.contracts import RawObservation, RunLimits
from smi_tasks import AcquisitionTasks, SupplementationPolicy
from s27_support import Live
from test_live_discovery import post
from test_tasks import HUMAN

ROUTE = 'brightdata-tiktok-detail'
VERSION = 'supplementary-detail-v1'
URL = 'https://www.tiktok.com/@example'
CREDENTIAL = 'detail-dummy-secret'
METRICS = ('brightdata.followers.v1', 'brightdata.following.v1', 'brightdata.likes.v1', 'brightdata.videos_count.v1')
POST_METRICS = ('brightdata.play_count.v1', 'brightdata.digg_count.v1', 'brightdata.comment_count.v1', 'brightdata.share_count.v1',
                'brightdata.collect_count.v1')
POSTS = ('author_account', 'post_url', 'published_at', *POST_METRICS)
UNSUPPORTED = ['account_equivalence_unestablished', 'biography', 'caption', 'comparison_grade_post_history', 'nickname']
AT = datetime(2026, 10, 23, 4, tzinfo=UTC)
MANIFEST = {'policy': {'context_id': 'test-authorized-source', 'can_process': True, 'can_retain': True, 'can_display': True}}


def changed(row, changes):
    """``row`` with changed keys; a value ``...`` removes the key."""
    return {key: value for key, value in {**row, **changes}.items() if value is not ...}


def metrics_row(**changes):
    return changed({'id': '9876', 'account_id': 'example', 'url': URL, 'followers': 100, 'following': 3, 'likes': 20, 'videos_count': 2}, changes)


def post_row(number, **changes):
    return changed({'post_id': f'800{number}', 'profile_id': '9876', 'profile_url': URL, 'url': f'{URL}/video/800{number}',
                    'create_time': '2026-09-01T12:00:00Z', 'play_count': 10, 'digg_count': 5, 'comment_count': 2, 'share_count': 1,
                    'collect_count': 0}, changes)


def posts(count, *first):
    """``PH(count)``: ``first`` holds the changes of the first rows."""
    return [post_row(number + 1, **(first[number] if number < len(first) else {})) for number in range(count)]


PM = (200, [metrics_row()])


def ph(count, *first):
    return 200, posts(count, *first)


class Raw(bytes):
    """A reply body that is sent as it is."""


def scripted(monkeypatch, replies):
    """Script the Bright Data host. A reply is ``(status, value[, headers])`` or an exception; a ``Raw`` value is sent as it is."""
    calls = []
    original = OpenerDirector.open

    def send(opener, request, data=None, timeout=None):
        if urlsplit(request.full_url).hostname != 'api.brightdata.com':
            return original(opener, request, data, timeout)
        calls.append(request)
        reply = replies.pop(0)
        if callable(reply):
            reply = reply(request)
        if isinstance(reply, BaseException):
            raise reply
        status, value, *headers = reply
        response = io.BytesIO(value if isinstance(value, Raw) else json.dumps(value).encode())
        response.status = status
        request.timeout_used = timeout
        request.response_read_limits = []
        source_read = response.read

        def bounded_read(size=-1):
            request.response_read_limits.append(size)
            return source_read(size)
        response.read = bounded_read
        response.geturl = lambda: request.full_url
        response.headers = Message()
        for name, text in {'Content-Type': 'application/json', **(headers[0] if headers else {})}.items():
            response.headers[name] = text
        return response

    monkeypatch.setattr(OpenerDirector, 'open', send)
    return calls


def detail_batch(monkeypatch, kind, body, *, records=None, limit=1_000_000, url=URL, native_id='9876', names=None):
    """Collect one scripted response; return the collected batch and the calls."""
    calls = scripted(monkeypatch, [body if isinstance(body, (tuple, BaseException)) else (200, body)])
    collector = BrightDataDetailCollector({'profile_url': url, 'native_id': native_id}, kind,
                                          records or (1 if kind == 'profile_metrics' else 10), CREDENTIAL, names=names, clock=lambda: AT)
    return collector.collect(MANIFEST, {}, RunLimits(1, 1, 1, limit)), calls


def observed(draft):
    return RawObservation('', '', draft.source_item_key, draft.adapter_id, draft.provider_id, draft.format_version, draft.reference,
                          draft.media_type, draft.captured_at, draft.source_as_of, AT, draft.policy, draft.synthetic, '', None, draft.coverage)


def mapped(monkeypatch, kind, body, **options):
    """Collect and map one scripted response."""
    batch, _ = detail_batch(monkeypatch, kind, body, **options)
    draft, = batch.items
    return BrightDataDetailMapper().normalize(observed(draft), draft.payload)


def broad(number=1234, **changes):
    """The broad reply with one post of the approved profile; another ``number`` is new broad evidence."""
    return 200, [post(post_id=str(number), url=f'{URL}/video/{number}', **changes)]


class Detail(Live):
    """Live keyword tasks with one new detail kind over a scripted HTTP boundary."""

    def __init__(self, stack, tmp_path, monkeypatch, *replies, kind='profile_metrics', limits=None, ceiling='100', bind=True, **policy):
        super().__init__(stack, tmp_path, monkeypatch, (), limits=limits, ceiling=ceiling,
                         **{'field': kind, 'version': VERSION, 'route': ROUTE, **policy})
        if bind:
            self.costs.configure_route(ROUTE, 'live-oct', HUMAN, max_units='10')
        self.replies = list(replies)
        self.calls = scripted(monkeypatch, self.replies)

    def configure(self, kind=None, **changes):
        """Set another operator policy (``kind`` None removes it) or other limits; saved tasks keep their pinned scope."""
        policy = SupplementationPolicy(**{'version': VERSION if kind != 'nickname' else 'missing-nickname-v1', 'field': kind,
                                          'route': ROUTE if kind != 'nickname' else 'brightdata-tiktok-profile', **changes}) if kind else None
        self.tasks = AcquisitionTasks(self.db, route=replace(self.tasks.route, supplementation=policy), authority=self.tasks.authority,
                                      live_discovery_enabled=True)

    def body(self, number):
        return json.loads(self.calls[number].data)

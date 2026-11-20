"""Shared live-shaped X window builder for monitoring tests (S19).

The builder saves one window exactly as the installed live route produces it:
`XRecentRoute.collect` reads one simulated HTTPS reply, and the public recent
`prepare_collection_in_transaction`/`save_collection_in_transaction` ports save
it with the receipt time that `RecentPolling` adds. It makes no network or
provider call, needs no live credential, writes no `operation_id` and creates no
cost rows. Use `RecentPolling.run_due` when a test needs the real poll path.
"""

import io
import json
import uuid
from datetime import datetime, timedelta, timezone
from unittest import mock

from smi_monitoring.polling import LiveXConfig
from smi_monitoring.polling import route as live_route
from smi_monitoring.polling.route import XRecentRoute
from smi_monitoring.recent.route import instant

# Contract standard topic times (S19 contract, Definitions).
CLOCK = datetime(2026, 10, 28, 10, 1, tzinfo=timezone.utc)
BASELINE_END = '2026-10-28T08:00:00+00:00'
DETECTION_END = '2026-10-28T10:00:00+00:00'
NEXT_TOKEN = 'synthetic-next-page-S19'
SYNTHETIC_CONFIG = LiveXConfig(enabled=True, operation_authorized=True, source_use_authorized=True,
                               bearer_token='synthetic-test-token')


def x_post(native_id, published_at, text='cushion sample', **fields):
    """Return one X API v2 recent-search record with public metrics."""
    record = {'id': str(native_id), 'text': text, 'public_metrics': {'like_count': 1, 'repost_count': 0, 'reply_count': 0}}
    if published_at is not None:
        record['created_at'] = published_at
    record.update(fields)
    return record


def posts_in(window_end, count, *, first=1, text='cushion sample'):
    """Return `count` distinct matching posts published 30 minutes before `window_end`."""
    published = (instant(window_end) - timedelta(minutes=30)).isoformat().replace('+00:00', 'Z')
    return [x_post(first + i, published, f'{text} {first + i}') for i in range(count)]


def live_reply(records, *, pagination_remaining=False, next_token=NEXT_TOKEN, meta=None, status=200, headers=None):
    """Return a simulated `(status, body bytes, headers)` recent-search reply."""
    document_meta = {'result_count': len(records)}
    if pagination_remaining:
        document_meta['next_token'] = next_token
    document_meta.update(meta or {})
    body = json.dumps({'data': list(records), 'meta': document_meta}).encode()
    return status, body, dict(headers or {})


class _Reply(io.BytesIO):
    def __init__(self, status, body, headers):
        super().__init__(body)
        self.status, self.headers = status, headers


def collect_live(prepared, reply, now, *, elapsed_seconds=0.25, response_id=None):
    """Run the real `XRecentRoute.collect` against one simulated reply.

    Returns the validated records and the route's own receipt. A route refusal
    raises its installed `EvidenceError` code, for example `live_x_response_record_limit`.
    """
    sent = []

    def respond(request, timeout):
        sent.append(request)
        return _Reply(*reply)

    ticks = iter([0.0])
    route = XRecentRoute(SYNTHETIC_CONFIG, monotonic=lambda: next(ticks, elapsed_seconds))
    with mock.patch.object(live_route, 'open_no_redirect', respond):
        records, receipt = route.collect(prepared, response_id or str(uuid.uuid4()), now)
    assert len(sent) == 1
    return records, receipt


def save_live_window(recent, actor, window_end, records=(), *, pagination_remaining=False, reply=None,
                     topic_key='cushion', elapsed_seconds=0.25, now=None):
    """Save one live-shaped window through the public recent ports; return its ID.

    `records` are X API records (see `x_post`). `pagination_remaining=True` adds a
    `meta.next_token`. `reply` replaces the built reply with an exact simulated one.
    The receipt time is the recent owner's trusted clock, as in `RecentPolling`.
    """
    now = instant((now or recent.clock()).isoformat())
    reply = reply or live_reply(records, pagination_remaining=pagination_remaining)
    with recent.db.connect() as connection:
        prepared = recent.prepare_collection_in_transaction(connection, topic_key, window_end, actor)
    assert prepared['existing_window_id'] is None, 'window already saved'
    collected, receipt = collect_live(prepared, reply, now, elapsed_seconds=elapsed_seconds)
    acquisition = {**receipt, 'retrieved_at': now.isoformat()}
    with recent.db.connect() as connection:
        saved = recent.save_collection_in_transaction(connection, topic_key, window_end, actor,
            revision_id=prepared['revision_id'], records=collected, acquisition=acquisition)
    return saved['window_id']

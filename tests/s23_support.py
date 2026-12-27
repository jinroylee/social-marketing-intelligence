"""Shared builders of the S23 engagement owner tests: fixture F, live pair L and windows of chosen captures.

Each window comes from the real recent owner: `RecentMonitoring.poll` with an offline fixture file,
or the S19 shared live-shaped builder (`save_live_window`). A row that a test changes with SQL has a
comment that names its producer. Nothing here makes a network, provider or model call.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone, UTC

from psycopg import sql

from live_x_support import save_live_window, x_post
from smi_ingestion.evidence_sets import ActorContext
from smi_monitoring.engagement import V1, EngagementAlerts, EngagementDefinition
from smi_monitoring.recent import OfflineXRoute, RecentMonitoring
from support.clock import Clock
from test_recent_monitoring import OPERATOR, POLICY

SECOND_OPERATOR = ActorContext('local', 'second-operator', 'human')
AUTOMATION = ActorContext('local', 'engagement-runtime', 'automation')
DAY = '2026-10-28'
# Definition D of the contract.
D = EngagementDefinition(platform='x', metric='like_count', unit='likes', statistic='median', reference_age_seconds=3600,
                         age_tolerance_seconds=900, indexing_delay_seconds=600, minimum_sample_posts=3, minimum_increase=5,
                         minimum_ratio=2, missing_value_policy='exclude')
D_FIELDS = {'platform': 'x', 'metric': 'like_count', 'unit': 'likes', 'statistic': 'median', 'reference_age_seconds': 3600,
            'age_tolerance_seconds': 900, 'indexing_delay_seconds': 600, 'minimum_sample_posts': 3, 'minimum_increase': 5,
            'minimum_ratio': 2, 'missing_value_policy': 'exclude'}
TOPIC = {'query': 'cushion', 'cadence_minutes': 60, 'window_minutes': 60, 'max_records': 100, 'retention_hours': 720, 'source_policy_id': 'offline-x'}
F_BASELINE = (1, 2, 3, 4, 100)
F_DETECTION = (10, 12, 15, 20, 22)


def at(clock: str, day: str = DAY) -> datetime:
    """Return the UTC instant of `HH:MM` or `HH:MM:SS` on the day of the fixtures."""
    return datetime.fromisoformat(f'{day}T{clock}:00+00:00' if clock.count(':') == 1 else f'{day}T{clock}+00:00')


@dataclass
class Post:
    """One capture of a fixture window. `likes` None leaves `like_count` out of `body.metrics`.

    `age` is the measurement age in seconds (a float keeps microseconds); `measured` False writes a
    null `metric_measured_at`. `published` is the publication time; None takes the middle of the window.
    """

    native: str
    likes: int | None
    age: float = 3600
    capture: str | None = None
    measured: bool = True
    published: datetime | None = None
    metrics: dict = field(default_factory=dict)
    spelling: str = '+00:00'


def _text(moment: datetime, spelling: str) -> str:
    """Write one instant with the offset `spelling` (`Z`, `+09:00`, `-05:00` or `+00:00`)."""
    if spelling == 'Z':
        return moment.astimezone(UTC).isoformat().replace('+00:00', 'Z')
    offset = timedelta(hours=int(spelling[1:3]), minutes=int(spelling[4:6])) * (1 if spelling[0] == '+' else -1)
    return moment.astimezone(timezone(offset)).isoformat()


class Engagement:
    """One topic `cushion` (cadence and window 60 minutes, at most 100 records) over real owners, with a clock that only moves forward."""

    def __init__(self, stack, tmp_path, *, settings: dict | None = None, start: str = '05:30', topic_key: str = 'cushion'):
        self.tmp_path, self.count = tmp_path, 0
        self.recent = RecentMonitoring(stack[0], operators=frozenset({OPERATOR.actor_id, SECOND_OPERATOR.actor_id}), clock=Clock(at(start)))
        self.recent.migrate()
        self.db = self.recent.db
        self.recent.set_policy(POLICY, OPERATOR, expected_version=0)
        self.settings = {**TOPIC, **(settings or {})}
        self.topics = {}
        self.add_topic(topic_key, self.settings)

    def add_topic(self, key: str, settings: dict) -> None:
        self.recent.configure(key, settings, OPERATOR, expected_version=0, request_id=f'topic-{key}')
        self.topics[key] = settings

    @property
    def clock(self) -> Clock:
        return self.recent.clock

    def owner(self, *, definition: EngagementDefinition | None = D, version: str = V1, automations=frozenset(), migrate: bool = True, clock=None) -> EngagementAlerts:
        owner = EngagementAlerts(self.recent, definition=definition, clock=clock or self.clock, method_version=version, automations=automations)
        if migrate:
            owner.migrate()
        return owner

    def window(self, end: str, posts: list[Post], *, coverage: str = 'complete', topic: str = 'cushion') -> str:
        """Import one offline window that ends at `HH:MM` through `RecentMonitoring.poll`; return its ID."""
        settings, end_at = self.topics[topic], at(end)
        middle = end_at - timedelta(minutes=settings['window_minutes']) / 2
        records, latest = [], end_at
        for index, post in enumerate(posts, start=1):
            published = post.published or middle
            measured = published + timedelta(seconds=post.age)
            captured = max(measured if post.measured else published, published) + timedelta(seconds=index)
            latest = max(latest, captured)
            metrics = dict(post.metrics) if post.metrics else ({} if post.likes is None else {'like_count': post.likes})
            records.append({'capture_id': post.capture or f'c-{post.native}-{index}', 'native_id': post.native, 'text': f'cushion {post.native}',
                            'published_at': _text(published, post.spelling), 'captured_at': _text(captured, post.spelling),
                            'metric_measured_at': _text(measured, post.spelling) if post.measured else None, 'metrics': metrics})
        self.clock.at = max(self.clock.at, latest + timedelta(seconds=1))
        self.count += 1
        path = self.tmp_path / f's23-window-{self.count}.json'
        path.write_text(json.dumps({'coverage': coverage, 'records': records}))
        self.recent.route = OfflineXRoute(path)
        return self.recent.poll(topic, end_at.isoformat(), OPERATOR)['window_id']

    def posts(self, likes, *, first: int, age: float = 3600) -> list[Post]:
        """Return one post for each value of `likes`, with native IDs from `first`."""
        return [Post(str(first + index), value, age) for index, value in enumerate(likes)]

    def fixture_f(self, baseline=F_BASELINE, detection=F_DETECTION, *, ends=('06:00', '07:00')) -> tuple[str, str]:
        """Fixture F: baseline window B and the next window W, five posts each with age 3,600 s; return `(B, W)`."""
        return (self.window(ends[0], self.posts(baseline, first=1)), self.window(ends[1], self.posts(detection, first=101)))

    def live(self, end: str, likes, *, first: int, age: int = 3600, pagination_remaining: bool = False, topic: str = 'cushion') -> str:
        """Save one live-shaped window that ends at `HH:MM` with the S19 builder; `metrics_retrieved_at` − `published_at` = `age`."""
        settings, end_at = self.topics[topic], at(end)
        published = end_at - timedelta(minutes=settings['window_minutes']) / 2
        retrieved = published + timedelta(seconds=age)
        self.clock.at = max(self.clock.at, retrieved)
        records = [x_post(first + index, published.isoformat().replace('+00:00', 'Z'), f'cushion live {first + index}',
                          public_metrics={'like_count': value, 'repost_count': 0, 'reply_count': 0}) for index, value in enumerate(likes)]
        return save_live_window(self.recent, OPERATOR, end_at.isoformat(), records, pagination_remaining=pagination_remaining, topic_key=topic, now=self.clock.at)

    def live_pair(self, baseline=(2, 3, 4), detection=(20, 30, 40), **options) -> tuple[str, str]:
        """Live pair L: two neighbour live windows with three posts each; return `(B, W)`."""
        b_options = {key[2:]: value for key, value in options.items() if key.startswith('b_')}
        w_options = {key[2:]: value for key, value in options.items() if key.startswith('w_')}
        return self.live('06:00', baseline, first=1, **b_options), self.live('07:00', detection, first=101, **w_options)

    def sql(self, statement: str, *values):
        """Run one statement of the test; the test names the producer of the row that it changes."""
        with self.db.connect() as connection:
            return connection.execute(statement, values).rowcount

    def rows(self, statement: str, *values) -> list[dict]:
        with self.db.connect() as connection:
            return connection.execute(statement, values).fetchall()

    def members(self, window_id: str) -> list[dict]:
        """Return the stored captures of one window: observation UUID, `capture_id`, `native_id` and likes."""
        return self.rows("SELECT o.id::text AS observation_id,o.capture_id,o.native_id,(o.body->'metrics'->>'like_count')::bigint AS likes "
                         "FROM recent_x_observations o JOIN monitoring_window_members m ON m.observation_id=o.id WHERE m.window_id=%s ORDER BY o.native_id,o.capture_id",
                         window_id)

    def table_rows(self) -> dict[str, int]:
        """Return the row count of each engagement table that exists."""
        result = {}
        for table in ('monitoring_engagement_assessments', 'monitoring_engagement_requests', 'monitoring_engagement_alerts'):
            if self.rows('SELECT to_regclass(%s) AS t', table)[0]['t'] is not None:
                result[table] = self.rows(sql.SQL('SELECT count(*) AS n FROM {}').format(sql.Identifier(table)).as_string(None))[0]['n']
        return result

    def read(self, owner: EngagementAlerts, assessment_id: str) -> dict:
        """Return the `assessment` document inside one recent snapshot."""
        with self.db.connect() as connection:
            return owner.assessment(self.recent.snapshot(connection), assessment_id)

    def points(self, owner: EngagementAlerts, window_ids, topic: str = 'cushion') -> dict:
        with self.db.connect() as connection:
            moment = self.recent.snapshot(connection)
            return owner.points(moment, moment.topic(topic), tuple(window_ids))

    def newest(self, owner: EngagementAlerts, window_ids) -> dict:
        with self.db.connect() as connection:
            return owner.newest_for_windows(self.recent.snapshot(connection), list(window_ids))


def support_ids_of(env: Engagement, window_id: str, side: dict) -> list[str]:
    """Check row E108 for one side of a comparison and return its `support_ids`.

    The list has exactly `sample` entries, it is not empty, it is sorted by code point and each ID
    is the observation UUID of a member of the window.
    """
    ids = side['support_ids']
    members = {row['observation_id'] for row in env.members(window_id)}
    assert len(ids) == side['sample'] and ids, side
    assert ids == sorted(ids) and set(ids) <= members
    return ids

"""Shared builders of the S24 semantic shift owner tests: the factory `shift(...)`, fixture G, live pair L and table digests.

Each window comes from the real recent owner: `RecentMonitoring.poll` with an offline fixture file,
or the S19 shared live-shaped builder (`save_live_window`). The model is the counted local fake
`Model` of `tests/test_semantic_alerts.py`; each test sets `Model.output` to a function of the posts
(see `coder`). A row that a test changes with SQL has a comment that names its producer. Nothing
here makes a network, provider or model call.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta

from psycopg import sql

from live_x_support import save_live_window, x_post
from s20_support import copy_rows
from smi_campaigns.responses import ResponsesRoute
from smi_costs import CostScope, UsageAccounting
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_monitoring.recent import OfflineXRoute, RecentMonitoring
from smi_monitoring.semantic.shift import V1, SemanticShift, SemanticShiftDefinition
from support.clock import BASE, Clock
from test_recent_monitoring import OPERATOR, POLICY
from test_semantic_alerts import Model

SECOND_OPERATOR = ActorContext('local', 'second-operator', 'human')
AUTOMATION = ActorContext('local', 'shift-runtime', 'automation')
DAY = '2026-10-28'
# Definition D of the contract: minimum resolved 5, maximum unresolved 25, minimum change 20, maximum language difference 10.
D = SemanticShiftDefinition(minimum_resolved_posts=5, maximum_unresolved_percent=25, minimum_change_points=20, maximum_language_difference_points=10)
TOPIC = {'query': 'cushion', 'cadence_minutes': 60, 'window_minutes': 60, 'max_records': 100, 'retention_hours': 720, 'source_policy_id': 'offline-x'}
# The tables of the shift owner (AC3).
TABLES = ('monitoring_semantic_shift_assessments', 'monitoring_semantic_shift_requests', 'monitoring_semantic_shift_alerts')
# Fixture G: the codes of baseline B (natives 1 to 10) and of detection W (natives 101 to 110), each language `ko`.
G_BASELINE = ('negative', 'negative', 'positive', 'positive', 'positive', 'neutral', 'neutral', 'neutral', 'ambiguous', 'unresolved')
G_DETECTION = ('negative', 'negative', 'negative', 'negative', 'negative', 'positive', 'positive', 'neutral', 'ambiguous', 'unresolved')
SPAN_CODES = ('negative', 'positive', 'ambiguous')
SCOPE = 'shift-model'
# The route bounds of the factory (contract Definitions, Fakes).
BOUNDS = {'max_input_tokens': 200000, 'max_output_tokens': 10000, 'max_request_bytes': 1000000, 'max_response_bytes': 1000000, 'timeout_seconds': 2}


def route(**bounds) -> ResponsesRoute:
    """Return the simulated route of the factory with the bounds of `BOUNDS`, each replaced by `bounds`."""
    values = {**BOUNDS, **bounds}
    return ResponsesRoute('synthetic-responses-model-v1', 'synthetic-model-revision-v1', SCOPE, 'synthetic-rates-v1', '1', '0.5', '1.5', '2',
                          values['max_input_tokens'], values['max_output_tokens'], values['max_request_bytes'], values['max_response_bytes'],
                          values['timeout_seconds'], 'synthetic-transport-input-bound-v1')


def shift(recent: RecentMonitoring, *, definition: SemanticShiftDefinition | None = D, version: str = V1, ceiling: str = '10000', **bounds):
    """Return `(owner, costs, model)`: a migrated `SemanticShift` with a ready simulated route, a cost scope and a counted `Model`.

    The cost scope `shift-model` and its ceiling are configured once for each database; a second call keeps them.
    `bounds` replaces route bounds of `BOUNDS`. The owner clock is the clock of `recent` (the omitted argument).
    """
    costs = UsageAccounting(recent.db)
    costs.migrate()
    start, end = (BASE - timedelta(days=1)).isoformat(), (BASE + timedelta(days=1)).isoformat()
    try:
        costs.configure_scope(CostScope(SCOPE, 'synthetic-openai', 'responses-simulation', 'metered', 'USD', start, end, unit='weighted_token',
                                        rate_version='synthetic-rates-v1', unit_rate='0.001'), OPERATOR)
        costs.configure_ceiling(SCOPE, OPERATOR, amount=ceiling, currency='USD', period_start=start, period_end=end)
    except EvidenceError:
        pass  # The scope of an earlier call of this test stays.
    model = Model()
    owner = SemanticShift(recent, definition=definition, model_route=route(**bounds), model_transport=model,
                          model_credential='synthetic-test-key', method_version=version)
    owner.migrate()
    return owner, costs, model


class RawModel(Model):
    """The counted `Model` with three more seams for hostile answers.

    `text(posts)` gives the raw output text in place of `json.dumps(output)`; `items(text)` gives the
    whole `output` list of the response; `envelope` replaces keys of the response; `body(posts)` gives
    the whole raw response bytes.
    """

    def __init__(self):
        super().__init__()
        self.text = self.items = self.body = None
        self.envelope: dict = {}

    def create(self, request, **bounds):
        self.calls.append(request)
        if self.on_call:
            self.on_call()
        posts = json.loads(request['input'][0]['content'][0]['text'])['observations']
        if self.body:
            return self.body(posts)
        output = self.output(posts) if callable(self.output) else self.output
        written = self.text(posts) if self.text else json.dumps(output)
        items = self.items(written) if self.items else [{'type': 'message', 'role': 'assistant', 'status': 'completed',
                                                          'content': [{'type': 'output_text', 'text': written}]}]
        return json.dumps({'model': request['model'], 'status': self.status, 'output': items, 'usage': self.usage, **self.envelope}).encode()


def controversy(recent: RecentMonitoring):
    """Return a migrated controversy owner (`SemanticAlerts`, threshold 1 and 1) with its own cost scope `semantic-model` and a counted `Model`."""
    from smi_monitoring.semantic import ControversyThreshold, SemanticAlerts
    costs = UsageAccounting(recent.db)
    costs.migrate()
    start, end = (BASE - timedelta(days=1)).isoformat(), (BASE + timedelta(days=1)).isoformat()
    try:
        costs.configure_scope(CostScope('semantic-model', 'synthetic-openai', 'responses-simulation', 'metered', 'USD', start, end, unit='weighted_token',
                                        rate_version='synthetic-rates-v1', unit_rate='0.001'), OPERATOR)
        costs.configure_ceiling('semantic-model', OPERATOR, amount='10000', currency='USD', period_start=start, period_end=end)
    except EvidenceError:
        pass  # The scope of an earlier call of this test stays.
    owner = SemanticAlerts(recent, threshold=ControversyThreshold(1, 1), model_route=replace(route(), scope_id='semantic-model'), model_transport=Model(),
                           model_credential='synthetic-test-key', clock=recent.clock)
    owner.migrate()
    return owner


def judgment(post: dict, code: str, language: str = 'ko') -> dict:
    """Return the judgment of one input post: a span codes the whole text (at most 300 code points), else null span."""
    if code in SPAN_CODES:
        text = post['text']
        return {'observation_id': post['observation_id'], 'code': code, 'language': language, 'start': 0, 'end': len(text), 'quote': text}
    return {'observation_id': post['observation_id'], 'code': code, 'language': language, 'start': None, 'end': None, 'quote': None}


def coder(plan: dict, *, order=None):
    """Return a `Model.output` function: each post text maps to its code, or to `(code, language)`; `order` reorders the judgments."""
    def output(posts):
        items = []
        for post in posts:
            value = plan[post['text']]
            code, language = value if isinstance(value, tuple) else (value, 'ko')
            items.append(judgment(post, code, language))
        return {'judgments': order(items) if order else items}
    return output


def text(native: str) -> str:
    """The text of the fixture post with this native ID."""
    return f'cushion note {native}'


def at(clock: str, day: str = DAY) -> datetime:
    """Return the UTC instant of `HH:MM` on the day of the fixtures."""
    return datetime.fromisoformat(f'{day}T{clock}:00+00:00')


@dataclass
class Post:
    """One capture of an offline fixture window. `text` None takes `text(native)`; `capture` None takes `c-<native>-<index>`."""

    native: str
    text: str | None = None
    capture: str | None = None


class Shift:
    """One topic `cushion` (cadence and window 60 minutes, at most 100 records) over real owners, with a clock that only moves forward."""

    def __init__(self, stack, tmp_path, *, settings: dict | None = None, start: str = '05:30'):
        self.tmp_path, self.count = tmp_path, 0
        self.recent = RecentMonitoring(stack[0], operators=frozenset({OPERATOR.actor_id, SECOND_OPERATOR.actor_id}), clock=Clock(at(start)))
        self.recent.migrate()
        self.db = self.recent.db
        self.recent.set_policy(POLICY, OPERATOR, expected_version=0)
        self.topics: dict[str, dict] = {}
        self.add_topic('cushion', {**TOPIC, **(settings or {})})
        self.plan: dict = {}

    def add_topic(self, key: str, settings: dict) -> None:
        self.recent.configure(key, settings, OPERATOR, expected_version=0, request_id=f'topic-{key}')
        self.topics[key] = settings

    def reconfigure(self, version: int, key: str = 'cushion', **settings) -> None:
        """Save a new revision of a topic with changed settings."""
        self.topics[key] = {**self.topics[key], **settings}
        self.recent.configure(key, self.topics[key], OPERATOR, expected_version=version, request_id=f'topic-{key}-{version}')

    @property
    def clock(self) -> Clock:
        return self.recent.clock

    def owner(self, **options):
        """Return `(owner, costs, model)` of `shift(self.recent, **options)`."""
        return shift(self.recent, **options)

    def window(self, end: str, posts: list[Post], *, coverage: str = 'complete', topic: str = 'cushion') -> str:
        """Import one offline window that ends at `HH:MM` through `RecentMonitoring.poll`; return its ID."""
        settings, end_at = self.topics[topic], at(end)
        published = end_at - timedelta(minutes=settings['window_minutes']) / 2
        records = []
        for index, post in enumerate(posts, start=1):
            captured = published + timedelta(seconds=index)
            records.append({'capture_id': post.capture or f'c-{post.native}-{index}', 'native_id': post.native,
                            'text': text(post.native) if post.text is None else post.text, 'published_at': published.isoformat(),
                            'captured_at': captured.isoformat(), 'metric_measured_at': captured.isoformat(), 'metrics': {'like_count': 1}})
        self.clock.at = max(self.clock.at, end_at + timedelta(seconds=1))
        self.count += 1
        path = self.tmp_path / f's24-window-{self.count}.json'
        path.write_text(json.dumps({'coverage': coverage, 'records': records}, ensure_ascii=False))
        self.recent.route = OfflineXRoute(path)
        return self.recent.poll(topic, end_at.isoformat(), OPERATOR)['window_id']

    def coded(self, end: str, codes_of_posts, *, first: int, languages=None, coverage: str = 'complete', topic: str = 'cushion',
              words: str | None = None) -> str:
        """Import one offline window with one post for each code (natives from `first`) and add each to the plan.

        `words` replaces `cushion` in each text, for a topic with another query (the recent owner keeps a text that contains the query).
        """
        languages = languages or ['ko'] * len(codes_of_posts)
        posts = [Post(str(first + index), None if words is None else f'{words} note {first + index}') for index in range(len(codes_of_posts))]
        for post, code, language in zip(posts, codes_of_posts, languages, strict=True):
            self.plan[post.text or text(post.native)] = (code, language)
        return self.window(end, posts, coverage=coverage, topic=topic)

    def fixture_g(self, baseline=G_BASELINE, detection=G_DETECTION, *, ends=('06:00', '07:00'), b_languages=None, w_languages=None) -> tuple[str, str]:
        """Fixture G: baseline window B (natives 1 to 10) and the next window W (natives 101 to 110); return `(B, W)`."""
        return (self.coded(ends[0], baseline, first=1, languages=b_languages), self.coded(ends[1], detection, first=101, languages=w_languages))

    def live(self, end: str, codes_of_posts, *, first: int, pagination_remaining: bool = False, topic: str = 'cushion') -> str:
        """Save one live-shaped window that ends at `HH:MM` with the S19 builder and add each post to the plan."""
        settings, end_at = self.topics[topic], at(end)
        published = (end_at - timedelta(minutes=settings['window_minutes']) / 2).astimezone(UTC)
        self.clock.at = max(self.clock.at, end_at + timedelta(minutes=1))
        records = []
        for index, code in enumerate(codes_of_posts):
            native = str(first + index)
            self.plan[text(native)] = (code, 'ko')
            records.append(x_post(native, published.isoformat().replace('+00:00', 'Z'), text(native)))
        return save_live_window(self.recent, OPERATOR, end_at.isoformat(), records, pagination_remaining=pagination_remaining, topic_key=topic, now=self.clock.at)

    def live_pair(self, *, b_pagination: bool = False, w_pagination: bool = False) -> tuple[str, str]:
        """Live pair L: two neighbour live windows of ten posts each, coded as fixture G; return `(B, W)`."""
        return (self.live('06:00', G_BASELINE, first=1, pagination_remaining=b_pagination),
                self.live('07:00', G_DETECTION, first=101, pagination_remaining=w_pagination))

    def output(self, *, order=None):
        """Return the `Model.output` function of the current plan."""
        return coder(self.plan, order=order)

    def sql(self, statement, *values) -> int:
        """Run one statement of the test; the test names the producer of the row that it changes."""
        with self.db.connect() as connection:
            return connection.execute(statement, values).rowcount

    def rows(self, statement: str, *values) -> list[dict]:
        with self.db.connect() as connection:
            return connection.execute(statement, values).fetchall()

    def members(self, window_id: str) -> list[dict]:
        """Return the stored captures of one window (observation UUID text, `native_id`), in the order of the UUID text."""
        return self.rows("SELECT o.id::text AS observation_id,o.native_id FROM recent_x_observations o JOIN monitoring_window_members m "
                         "ON m.observation_id=o.id WHERE m.window_id=%s ORDER BY o.id::text", window_id)

    def table_rows(self) -> dict[str, int]:
        """Return the row count of each shift table that exists."""
        result = {}
        for table in TABLES:
            if self.rows('SELECT to_regclass(%s) AS t', table)[0]['t'] is not None:
                result[table] = self.rows(sql.SQL('SELECT count(*) AS n FROM {}').format(sql.Identifier(table)).as_string(None))[0]['n']
        return result

    def stored(self, assessment_id: str) -> dict:
        """Return the stored row of one assessment."""
        return self.rows('SELECT * FROM monitoring_semantic_shift_assessments WHERE id=%s', assessment_id)[0]

    def read(self, owner: SemanticShift, assessment_id: str) -> dict:
        """Return the `assessment` document inside one recent snapshot."""
        with self.db.connect() as connection:
            return owner.assessment(self.recent.snapshot(connection), assessment_id)

    def points(self, owner: SemanticShift, window_ids, topic: str = 'cushion') -> dict:
        with self.db.connect() as connection:
            moment = self.recent.snapshot(connection)
            return owner.points(moment, moment.topic(topic), tuple(window_ids))

    def newest(self, owner: SemanticShift, window_ids) -> dict:
        with self.db.connect() as connection:
            return owner.newest_for_windows(self.recent.snapshot(connection), list(window_ids))

    def operations(self) -> int:
        """Return the count of cost operations."""
        return self.rows('SELECT count(*) AS n FROM cost_operations')[0]['n']

    def liability(self, operation_id: str) -> dict:
        """Return the admission state and the entry kinds of one cost operation."""
        admission = self.rows('SELECT state,reason FROM cost_admissions WHERE operation_id=%s', operation_id)
        entries = self.rows('SELECT kind FROM cost_entries WHERE operation_id=%s ORDER BY kind', operation_id)
        return {'admission': admission[0]['state'] if admission else None, 'entries': [row['kind'] for row in entries]}


def seed_assessments(db, count: int) -> None:
    """Copy one saved assessment `count` times with new `id`, `assessment_digest` and `operation_id` NULL (E55).

    The producer of the copied row is `SemanticShift.assess`; the copies are made by this statement.
    """
    copy_rows(db, TABLES[0], count, "jsonb_build_object('id',gen_random_uuid(),'assessment_digest',gen_random_uuid()::text,'operation_id',NULL)")


def seed_requests(db, count: int) -> None:
    """Copy one saved request `count` times with a new `request_id` (E55). The producer of the copied row is `SemanticShift.assess`."""
    copy_rows(db, TABLES[1], count, "jsonb_build_object('request_id','seed-'||n)")


def digest_tables(db) -> dict[str, list[str]]:
    """Return the text of every row of each monitoring, recent capture and cost table of the schema (E113)."""
    with db.connect() as connection:
        names = [row['table_name'] for row in connection.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema=current_schema() AND table_type='BASE TABLE' "
            "AND (table_name LIKE 'monitoring\\_%%' OR table_name LIKE 'cost\\_%%' OR table_name LIKE 'recent\\_x\\_%%') ORDER BY table_name").fetchall()]
        return {name: [row['t'] for row in connection.execute(sql.SQL('SELECT t::text AS t FROM {} t ORDER BY 1').format(sql.Identifier(name))).fetchall()]
                for name in names}

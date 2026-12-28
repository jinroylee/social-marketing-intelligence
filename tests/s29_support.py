"""Shared builders of the S29 inbox and email tests: the base cases, the event sets, the scripted transport and the stub mail server.

Each task, publication, campaign and alert row comes from its real owner. A row that a test changes with SQL has a comment that
names its producer. Nothing here opens a connection to a host outside the loopback interface, sends a real email or calls a
live provider; each address uses the domain `example.invalid`.
"""

from __future__ import annotations

import contextlib
import html
import json
import re
import shutil
import socket
import ssl
import subprocess
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, UTC
from pathlib import Path
from typing import Any

from smi_campaigns import CampaignStore
from smi_ingestion.event_pages import parse_position, position_order
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.stored_json import marked_cursor
from smi_knowledge import KnowledgeStore
from smi_monitoring import MonitoringStore
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.engagement import LIVE_PAGE as ENGAGEMENT_LIVE
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.semantic.shift import LIVE_PAGE as SHIFT_LIVE
from smi_notifications import ChannelSettings, Delivery, Notifications, channel_document, migrate
from smi_notifications.transport import Endpoint, SendResult
from smi_review import ReviewApp
from smi_tasks import AcquisitionTasks, CompletionInbox, OfflineTaskWorker
from decisions_support import Api
from live_x_support import BASELINE_END, DETECTION_END, posts_in, save_live_window
from s20_support import M1, copy_rows, live_topic
from s23_support import D as ENGAGEMENT_D
from s23_support import Engagement
from s24_support import D as SHIFT_D
from s24_support import Shift, coder, shift
from test_recent_monitoring import OPERATOR
from test_s19_live_volume import offline_window
from test_tasks import HUMAN, WORKER, setup_task, submit

OWNER_KINDS = ('task_completion', 'volume', 'controversy', 'engagement', 'semantic_shift')
NAMESPACE = uuid.UUID('29292929-2929-4929-8929-292929292929')
UUID_TEXT = re.compile(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}')
# The completion times of the base cases: one minute apart, newest last. The column is written by the worker; the test fixes its time.
COMPLETED = datetime(2026, 10, 28, 9, 0, tzinfo=UTC)


def sql(db, statement: str, *values: Any) -> int:
    """Run one statement of the test; the caller names the producer of the row that it changes."""
    with db.connect() as connection:
        return connection.execute(statement, values).rowcount


def rows(db, statement: str, *values: Any) -> list[dict]:
    """Read rows; a value that a test damaged reads as `DAMAGED`."""
    with db.connect() as connection:
        return marked_cursor(connection).execute(statement, values).fetchall()


@dataclass
class Case:
    """One database state of the retired pages: the application, and a stable name for each identity of its rows."""

    app: ReviewApp
    names: dict[str, str] = field(default_factory=dict)

    def name(self, identity: str | None, label: str) -> None:
        """Give an identity the UUID of its label, so two runs of one case have equal texts."""
        if identity is not None:
            self.names[identity] = str(uuid.uuid5(NAMESPACE, label))

    def stable(self, text: str) -> str:
        """Replace each identity of a text; an identity with no label gets the name of its place in the order of the first use."""
        def named(match):
            identity = match[0]
            if identity not in self.names and identity not in self.names.values():
                self.name(identity, f'other/{len(self.names)}')
            return self.names.get(identity, identity)
        return UUID_TEXT.sub(named, text)


def name_events(case: Case, key: str) -> Case:
    """Name each event, task, publication, campaign, shortlist, alert and assessment of a case in the order of its owner rows."""
    db = case.app.inbox.db
    # The producer of the row is `OfflineTaskWorker`; the test fixes the time, so two runs of a case are equal.
    for index, row in enumerate(rows(db, 'SELECT id::text AS id,task_id::text AS task_id FROM task_completion_events ORDER BY created_at,id')):
        sql(db, 'UPDATE task_completion_events SET created_at=%s WHERE id=%s', COMPLETED + timedelta(minutes=index), row['id'])
        case.name(row['id'], f'{key}/event/{index}')
        case.name(row['task_id'], f'{key}/task/{index}')
    for event in reversed(case.app.inbox.list(case.app.actor)):
        label = case.names[event['event_id']]
        for number, publication in enumerate(event['publications']):
            case.name(publication['publication_id'], f'{label}/publication/{number}')
        if event['campaign_discovery']:
            case.name(event['campaign_discovery']['campaign_id'], f'{label}/campaign')
            case.name(event['campaign_discovery']['shortlist_id'], f'{label}/shortlist')
    for kind, table, assessments in (('volume', 'monitoring_alerts', 'monitoring_volume_assessments'),
                                     ('controversy', 'monitoring_semantic_alerts', 'monitoring_semantic_assessments'),
                                     ('engagement', 'monitoring_engagement_alerts', 'monitoring_engagement_assessments'),
                                     ('semantic_shift', 'monitoring_semantic_shift_alerts', 'monitoring_semantic_shift_assessments')):
        if rows(db, 'SELECT to_regclass(%s) AS t', table)[0]['t'] is None:
            continue
        # The producer of the row is the alert owner; one minute apart in the order of the insert.
        found = rows(db, f'SELECT l.id::text AS id,l.notification_id::text AS notification_id,l.assessment_id::text AS assessment_id '  # noqa: S608 - fixed table names
                         f'FROM {table} l JOIN {assessments} a ON a.id=l.assessment_id ORDER BY l.ctid')
        for index, row in enumerate(found):
            moment = COMPLETED + timedelta(hours=1, minutes=index)
            sql(db, f'UPDATE {table} SET created_at=%s WHERE id=%s', moment, row['id'])  # noqa: S608
            sql(db, f'UPDATE {assessments} SET recorded_at=%s WHERE id=%s', moment, row['assessment_id'])  # noqa: S608
            for column in ('id', 'notification_id', 'assessment_id'):
                case.name(row[column], f'{key}/{kind}/{index}/{column}')
    return case


def migrate_pages(db) -> None:
    """Install the tables of the owners that the application reads."""
    KnowledgeStore(db).migrate()
    CampaignStore(db).migrate()
    AcquisitionTasks(db).migrate()
    MonitoringStore(db).migrate()


def task_app(db) -> ReviewApp:
    app = ReviewApp(db)
    for owner in (app.recent, app.alerts, app.semantic_alerts, app.engagement_alerts, app.semantic_shift):
        owner.migrate()
    return app


def finished_task(stack, tmp_path, mode: str = 'usable'):
    """Run one offline campaign task to the outcome of `mode` (`usable`, `partial`, `empty` or `failed`); return `(tasks, evidence, task)`."""
    options: dict = {'items': []} if mode == 'empty' else {'payload': {'account': {'id': 17}}} if mode == 'failed' else {}
    if mode == 'partial':
        (tmp_path / 'invalid.json').write_text(json.dumps({'account': {'id': 17}}))
        options['items'] = [{'path': 'account.json', 'reference': 'synthetic://valid'}, {'path': 'invalid.json', 'reference': 'synthetic://invalid'}]
    tasks, campaign, evidence, _ = setup_task(stack, tmp_path, **options)
    task_id = submit(tasks, campaign)['task_id']
    return tasks, evidence, OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)


def withdraw_publications(stack, app) -> None:
    """Withdraw the support of each publication member of each completion."""
    for event in app.inbox.list(app.actor):
        for publication in event['publications']:
            members = app.publications.read(publication['publication_id'], app.actor, include_synthetic=True)['members']
            for member in members:
                stack[1].revoke(member['observation_id'])


def _empty(stack, tmp_path, monkeypatch) -> ReviewApp:
    migrate_pages(stack[0])
    return task_app(stack[0])


def _task(mode: str):
    def build(stack, tmp_path, monkeypatch) -> ReviewApp:
        tasks, _, _ = finished_task(stack, tmp_path, mode)
        MonitoringStore(tasks.db).migrate()
        return task_app(tasks.db)
    return build


def _task_withdrawn(stack, tmp_path, monkeypatch) -> ReviewApp:
    app = _task('usable')(stack, tmp_path, monkeypatch)
    withdraw_publications(stack, app)
    return app


def _task_unknown(stack, tmp_path, monkeypatch) -> ReviewApp:
    app = _task('empty')(stack, tmp_path, monkeypatch)
    # The producer of the coverage document is `OfflineTaskWorker`; an older document has no such keys.
    sql(app.tasks.db, "UPDATE acquisition_tasks SET coverage=coverage-'remaining_inputs'-'quarantined_observations'-'collected_observations'")
    return app


def _campaign(mode: str, *, withdrawn: bool = False):
    def build(stack, tmp_path, monkeypatch) -> ReviewApp:
        from test_campaign_regeneration import completed_discovery
        recommendations, _, _, _ = completed_discovery(stack, tmp_path, monkeypatch, mode=mode)
        MonitoringStore(recommendations.tasks.db).migrate()
        app = task_app(recommendations.tasks.db)
        if withdrawn:
            withdraw_publications(stack, app)
        return app
    return build


def alert_app(recent: RecentMonitoring) -> ReviewApp:
    app = ReviewApp(recent.db, OPERATOR.actor_id, monitoring_operator=True, monitoring_clock=recent.clock,
                    monitoring_engagement_definition=ENGAGEMENT_D, monitoring_semantic_shift_definition=SHIFT_D)
    for owner in (app.alerts, app.semantic_alerts, app.engagement_alerts, app.semantic_shift):
        owner.migrate()
    return app


def _volume(stack, tmp_path, monkeypatch) -> ReviewApp:
    """Three alerts: a version 1 synthetic sample, a live sample with exact counts and a live sample with a lower bound."""
    migrate_pages(stack[0])
    recent = live_topic(stack, tmp_path)
    app = alert_app(recent)
    threshold = VolumeThreshold(1, 3, 3)
    old = QuantitativeAlerts(recent, threshold=threshold, clock=recent.clock)
    live = QuantitativeAlerts(recent, threshold=threshold, clock=recent.clock, method_version='distinct-post-volume-live-page-v1')
    baseline = offline_window(recent, tmp_path, '2026-10-28T07:00:00Z', 1, 1)
    detection = offline_window(recent, tmp_path, '2026-10-28T09:00:00Z', 4, 100)
    assert old.detect(detection, baseline, OPERATOR, request_id='synthetic')['alert_id']
    for name, ends, saturated, first in (('exact', ('2026-10-28T02:00:00+00:00', '2026-10-28T04:00:00+00:00'), False, 3000),
                                         ('lower', (BASELINE_END, DETECTION_END), True, 5000)):
        before = save_live_window(recent, OPERATOR, ends[0], posts_in(ends[0], 2, first=first))
        after = save_live_window(recent, OPERATOR, ends[1], posts_in(ends[1], 10, first=first + 100), pagination_remaining=saturated)
        assert live.detect(after, before, OPERATOR, request_id=name)['alert_id']
    return app


def withdraw_captures(recent: RecentMonitoring) -> None:
    """Withdraw each retained capture of the recent owner."""
    for row in rows(recent.db, 'SELECT DISTINCT native_id FROM recent_x_observations ORDER BY native_id'):
        recent.withdraw(row['native_id'], OPERATOR)


def _controversy(stack, tmp_path, monkeypatch) -> ReviewApp:
    """Two alerts: a complete sample and a saturated sample."""
    migrate_pages(stack[0])
    recent = live_topic(stack, tmp_path)
    app = alert_app(recent)
    m1 = M1(recent)
    for end, saturated, first in ((BASELINE_END, False, 1000), (DETECTION_END, True, 2000)):
        window = save_live_window(recent, OPERATOR, end, posts_in(end, 4, first=first), pagination_remaining=saturated)
        assert m1.judge(window)['alert_id']
    return app


def _engagement(stack, tmp_path, monkeypatch) -> ReviewApp:
    """Three alerts: a version 1 synthetic sample, a live-page version over a synthetic sample and a live sample."""
    migrate_pages(stack[0])
    env = Engagement(stack, tmp_path)
    app = alert_app(env.recent)
    baseline, detection = env.fixture_f()
    pairs = [(env.owner(), baseline, detection), (env.owner(version=ENGAGEMENT_LIVE), baseline, detection)]
    pairs.append((env.owner(version=ENGAGEMENT_LIVE), env.live('09:00', (2, 3, 4), first=201), env.live('10:00', (20, 30, 40), first=301)))
    for number, (owner, first, second) in enumerate(pairs):
        assert owner.assess(second, first, OPERATOR, request_id=f'engagement-{number}')['alert_id'], number
    return app


def _shift(stack, tmp_path, monkeypatch) -> ReviewApp:
    """Two alerts: a synthetic sample and a supplied live sample."""
    migrate_pages(stack[0])
    env = Shift(stack, tmp_path)
    app = alert_app(env.recent)
    first = env.fixture_g()
    second = (env.live('09:00', ('negative', *['positive'] * 7), first=201), env.live('10:00', ('positive', *['negative'] * 7), first=301))
    owner, _, model = env.owner(version=SHIFT_LIVE)
    model.output = env.output()
    for number, (baseline, detection) in enumerate((first, second)):
        assert owner.assess(detection, baseline, OPERATOR, request_id=f'shift-{number}')['alert_id'], number
    return app


def _lost(build: Callable) -> Callable:
    def lost(stack, tmp_path, monkeypatch) -> ReviewApp:
        app = build(stack, tmp_path, monkeypatch)
        withdraw_captures(app.recent)
        return app
    return lost


def _shift_unreadable(stack, tmp_path, monkeypatch) -> ReviewApp:
    app = _shift(stack, tmp_path, monkeypatch)
    # The producer of the judgments is `SemanticShift.assess`.
    sql(app.inbox.db, "UPDATE monitoring_semantic_shift_assessments SET judgments='[true]'::jsonb")
    return app


def one_alert_of_each_kind(stack, tmp_path) -> tuple[Engagement, ReviewApp]:
    """Save one alert of each of the four methods over one pair of windows; return the environment and the application."""
    migrate_pages(stack[0])
    env = Engagement(stack, tmp_path)
    app = alert_app(env.recent)
    baseline = env.window('06:00', env.posts((1, 2, 3), first=1))
    detection = env.window('07:00', env.posts(range(10, 20), first=101))
    m1 = M1(env.recent)
    assert m1.assess(detection, baseline)['alert_id'] and m1.judge(detection)['alert_id']
    assert env.owner(version=ENGAGEMENT_LIVE).assess(detection, baseline, OPERATOR, request_id='each-engagement')['alert_id']
    owner, _, model = shift(env.recent, definition=replace(SHIFT_D, minimum_resolved_posts=1), version=SHIFT_LIVE)
    model.output = coder({'cushion 1': 'negative', 'cushion 2': 'positive', 'cushion 3': 'positive',
                          **{f'cushion {native}': 'negative' if native < 109 else 'positive' for native in range(101, 111)}})
    assert owner.assess(detection, baseline, OPERATOR, request_id='each-shift')['alert_id']
    return env, app


def _each_kind(stack, tmp_path, monkeypatch) -> ReviewApp:
    """One usable task completion and one alert of each of the four methods."""
    finished_task(stack, tmp_path)
    _, app = one_alert_of_each_kind(stack, tmp_path)
    return app


# Each database state whose base pages and owner results `tests/fixtures/s29/make_legacy.py` recorded.
CASES: dict[str, Callable[..., ReviewApp]] = {
    'empty': _empty, 'task-usable': _task('usable'), 'task-partial': _task('partial'), 'task-none': _task('empty'), 'task-failed': _task('failed'),
    'task-withdrawn': _task_withdrawn, 'task-unknown': _task_unknown,
    'campaign-offer': _campaign('usable'), 'campaign-none': _campaign('none'), 'campaign-withdrawn': _campaign('usable', withdrawn=True),
    'volume': _volume, 'volume-lost': _lost(_volume), 'controversy': _controversy, 'controversy-lost': _lost(_controversy),
    'engagement': _engagement, 'engagement-lost': _lost(_engagement), 'shift': _shift, 'shift-lost': _lost(_shift),
    'shift-unreadable': _shift_unreadable, 'each-kind': _each_kind,
}


def build_case(key: str, stack, tmp_path: Path, monkeypatch) -> Case:
    """Build one base case and name its identities."""
    return name_events(Case(CASES[key](stack, tmp_path, monkeypatch)), key)


def owner_results(case: Case) -> dict[str, Any]:
    """Return the results of the installed owner methods of one case, with stable identities (E15)."""
    app, actor = case.app, case.app.actor
    listed = app.inbox.list(actor)
    result = {'list': listed, 'read': [app.inbox.read(event['event_id'], actor) for event in listed],
              'read_task': [app.inbox.read_task(event['task_id'], actor) for event in listed],
              'reconcile': CompletionInbox(app.inbox.db).reconcile(HUMAN),
              'volume': app.alerts.notifications(actor), 'controversy': app.semantic_alerts.notifications(actor),
              'engagement': app.engagement_alerts.notifications(actor), 'semantic_shift': app.semantic_shift.notifications(actor)}
    # The worker computes this digest over random row IDs, so its value has no stable form; the key and the 64 characters stay.
    text = re.sub(r'("support_digest": ")[0-9a-f]{64}"', r'\1<64 hex characters>"', json.dumps(result, ensure_ascii=False))
    return json.loads(case.stable(text))


ALERT_TABLES = {'volume': ('monitoring_alerts', 'monitoring_volume_assessments'), 'controversy': ('monitoring_semantic_alerts', 'monitoring_semantic_assessments'),
                'engagement': ('monitoring_engagement_alerts', 'monitoring_engagement_assessments'),
                'semantic_shift': ('monitoring_semantic_shift_alerts', 'monitoring_semantic_shift_assessments')}
EVENT_TABLES = {'task_completion': 'task_completion_events', **{kind: tables[0] for kind, tables in ALERT_TABLES.items()}}
EVENT_IDS = {kind: 'id' if kind == 'task_completion' else 'notification_id' for kind in OWNER_KINDS}


def owners_of(app: ReviewApp) -> dict[str, Any]:
    """The five event owners of an application in the order of the definition list."""
    return {'task_completion': app.inbox, 'volume': app.alerts, 'controversy': app.semantic_alerts, 'engagement': app.engagement_alerts,
            'semantic_shift': app.semantic_shift}


def seed_completions(db, count: int, *, first: datetime, step: timedelta = timedelta(minutes=1)) -> None:
    """Copy one finished task `count` times with one completion event each, `step` apart from `first`.

    The producer of the copied rows is `OfflineTaskWorker`; the copies are made by this statement.
    """
    copy_rows(db, 'acquisition_tasks', count, "jsonb_build_object('id',gen_random_uuid(),'request_id','s29-'||gen_random_uuid()::text)", where='outcome IS NOT NULL')
    sql(db, 'INSERT INTO task_completion_events(task_id,created_at) SELECT id,%s::timestamptz+(row_number() OVER (ORDER BY id)-1)*%s '
            'FROM acquisition_tasks t WHERE outcome IS NOT NULL AND NOT EXISTS (SELECT 1 FROM task_completion_events e WHERE e.task_id=t.id)', first, step)


def seed_alerts(db, kind: str, count: int, *, first: datetime, step: timedelta = timedelta(minutes=1)) -> None:
    """Copy one saved alert and its assessment `count` times, `step` apart from `first`. The producer of the copied rows is the alert owner."""
    alerts, assessments = ALERT_TABLES[kind]
    keys = {'volume': "'pair_digest',gen_random_uuid()::text", 'controversy': "'assessment_digest',gen_random_uuid()::text,'operation_id',NULL",
            'engagement': "'pair_digest',gen_random_uuid()::text", 'semantic_shift': "'assessment_digest',gen_random_uuid()::text,'operation_id',NULL"}
    known = {row['id'] for row in rows(db, f'SELECT id::text AS id FROM {assessments}')}  # noqa: S608 - fixed table names
    copy_rows(db, assessments, count, f"jsonb_build_object('id',gen_random_uuid(),{keys[kind]})", where=f'id IN (SELECT assessment_id FROM {alerts})')  # noqa: S608
    sql(db, f'INSERT INTO {alerts}(id,assessment_id,notification_id,created_at) SELECT gen_random_uuid(),id,gen_random_uuid(),'  # noqa: S608
            f'%s::timestamptz+(row_number() OVER (ORDER BY id)-1)*%s FROM {assessments} WHERE NOT id::text=ANY(%s)', first, step, list(known))


# Notification owner: scripted event ports, the channel, the scripted transport and the stub mail server.

RUNTIME = ActorContext('local', 'local-runtime', 'automation')
CREDENTIAL = 'Fake-Credential-29'
CHANNEL = {'sender': 'alerts@sender.example.invalid', 'recipient': 'Reader.One@Example.invalid', 'link_base': 'http://127.0.0.1:8000', 'language': 'en',
           'host': 'mail.example.invalid', 'port': 587, 'security': 'starttls', 'username': 'mail-user-29', 'timeout_seconds': 10, 'max_attempts': 3,
           'retry_base_seconds': 60, 'retry_max_seconds': 200, 'max_reissues': 2, 'batch_size': 10, 'retention_days': 30}


def channel(*, mode: str = 'provider', enabled: bool = True, authorized: bool = True, credential: bool = True, cost_scope: bool = False,
            **changes: Any) -> ChannelSettings:
    """The running channel of a test, complete when no option says other."""
    return ChannelSettings(channel_document({**CHANNEL, **changes}, mode), enabled, authorized, credential, cost_scope)


def reference(created_at: Any, outcome: str = 'usable_update', *, event_id: str | None = None, subject_id: str | None = None) -> dict[str, Any]:
    """An event reference of a scripted port with its position."""
    identity = event_id or str(uuid.uuid4())
    text = created_at.astimezone(UTC).isoformat() if isinstance(created_at, datetime) else created_at
    delta = created_at - datetime(1970, 1, 1, tzinfo=UTC) if isinstance(created_at, datetime) else timedelta(0)
    return {'event_id': identity, 'created_at': text, 'outcome': outcome, 'subject_id': subject_id or str(uuid.uuid4()),
            'position': f'{delta // timedelta(microseconds=1)}|{identity}'}


class ScriptedPort:
    """An event owner over a list of references, newest first; it refuses a position of no event as the installed owners do."""

    def __init__(self, *refs: dict[str, Any]):
        self.refs, self.calls, self.error = list(refs), [], None

    def event_refs(self, actor, *, before=None, limit):
        self.calls.append((before, limit))
        if self.error:
            raise self.error
        assert before is None or parse_position(before)  # AC3: the owner never gets a value that is not a position
        ordered = sorted(self.refs, key=lambda ref: position_order(ref['position']), reverse=True)
        start = 0
        if before is not None:
            places = [index for index, ref in enumerate(ordered) if ref['position'] == before]
            if not places:
                raise EvidenceError('invalid_event_page')
            start = places[0] + 1
        page = ordered[start:start + limit]
        return {'refs': page, 'next_before': page[-1]['position'] if start + limit < len(ordered) else None}

    def event_item(self, event_id, actor):
        if self.error:
            raise self.error
        return next((ref for ref in self.refs if ref['event_id'] == event_id), None)


def database_now(db) -> datetime:
    return rows(db, 'SELECT clock_timestamp() AS now')[0]['now']


def notifications(db, *, ports: dict[str, Any] | None = None, settings: ChannelSettings | None = None, operator: bool = True) -> Notifications:
    return Notifications(db, owners=ports or {}, channel=settings or channel(), operator=operator, automations=['local-runtime'])


def activate(owner: Notifications, *, version: int = 0, request_id: str | None = None) -> dict[str, Any]:
    return owner.configure_channel(HUMAN, action='activate', configuration_digest=owner.channel.configuration_digest, expected_version=version,
                                   request_id=request_id or str(uuid.uuid4()))


def disable(owner: Notifications, *, version: int) -> dict[str, Any]:
    return owner.configure_channel(HUMAN, action='disable', configuration_digest='0' * 64, expected_version=version, request_id=str(uuid.uuid4()))


def results(*names: str) -> list[SendResult]:
    """Scripted results by their code: `accepted`, a retry code, a final code or `acceptance_unknown`."""
    classes = {'accepted': 'accepted', 'connection_failed': 'retry', 'tls_failed': 'retry', 'authentication_refused': 'retry', 'server_deferred': 'retry',
               'protocol_unsupported': 'final', 'sender_refused': 'final', 'recipient_refused': 'final', 'message_refused': 'final',
               'acceptance_unknown': 'uncertain'}
    return [SendResult(name, classes[name], {'point': 'content', 'reply_code': 250 if name == 'accepted' else None, 'simulated': False}) for name in names]


class ScriptedTransport:
    """Give one scripted result for each call and record each message; the last result repeats.

    A script entry is a `SendResult`, an exception to raise, or a function of `on_dispatch` that returns one of them. A
    `SendResult` calls `on_dispatch` first when `dispatches` is true.
    """

    def __init__(self, *script: Any, dispatches: bool = True):
        self.script, self.dispatches, self.calls = list(script), dispatches, []

    @property
    def messages(self) -> list[bytes]:
        return [call['message'].content for call in self.calls]

    def send(self, message, *, endpoint, credential, on_dispatch):
        self.calls.append({'message': message, 'endpoint': endpoint, 'credential': credential})
        entry = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        if callable(entry) and not isinstance(entry, type):
            entry = entry(on_dispatch)
        elif self.dispatches:
            on_dispatch()
        if isinstance(entry, BaseException):
            raise entry
        return entry


def delivery(db, transport: Any, *, settings: ChannelSettings | None = None, credential: str | None = CREDENTIAL) -> Delivery:
    return Delivery(db, channel=settings or channel(), credential=credential, transport=transport, automations=['local-runtime'])


def run_due(sender: Delivery, *, seconds: float = 3600.0) -> dict[str, Any]:
    return sender.run_due(RUNTIME, deadline=seconds, now=lambda: 0.0)


def make_due(db) -> None:
    """Move each waiting delivery to the present. The producer of the time is `Delivery.run_due`; the test does not wait for it."""
    sql(db, "UPDATE notification_deliveries SET next_attempt_at=now()-interval '1 second' WHERE state='waiting'")


NOTIFICATION_TABLES = ('notification_preferences', 'notification_sources', 'notification_events', 'notification_attention', 'notification_deliveries',
                       'notification_attempts', 'notification_requests')


def table_texts(db, *tables: str) -> dict[str, list[str]]:
    """Each row of the named tables as sorted text."""
    with db.connect() as connection:  # one connection for all tables: a snapshot in a loop must not use up the ports of the server
        return {table: sorted(row['row'] for row in connection.execute(f'SELECT t::text AS row FROM {table} t').fetchall()) for table in tables}  # noqa: S608 - fixed table names


CLOSE, SILENT = object(), object()


@dataclass(frozen=True)
class Drip:
    """A reply that leaves one byte each `seconds`."""

    text: bytes
    seconds: float


class StubSmtpServer:
    """A mail server on 127.0.0.1 with one scripted reply for each step of a submission.

    `replies` maps `greeting`, `EHLO`, `STARTTLS`, `AUTH`, `response` (each later authentication line), `MAIL`, `RCPT`, `DATA`,
    `content` and `QUIT` to bytes, `Drip`, `CLOSE` or `SILENT`; a list gives one entry for each use. `lines` holds each command
    line that arrived, and `contents` the bytes of each message.
    """

    def __init__(self, *, security: str = 'starttls', certificate: Path | None = None, extensions: tuple[bytes, ...] | None = None, **replies: Any):
        self.security = security
        self.context = None
        if certificate is not None:
            self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            self.context.load_cert_chain(certificate)
        offered = extensions if extensions is not None else ((b'STARTTLS',) if security == 'starttls' else ()) + (b'AUTH PLAIN LOGIN',)
        ehlo = b'250-stub\r\n' + b''.join(b'250-' + line + b'\r\n' for line in offered) + b'250 8BITMIME\r\n'
        self.replies = {'greeting': b'220 stub\r\n', 'EHLO': ehlo, 'STARTTLS': b'220 go\r\n', 'AUTH': b'235 ok\r\n', 'response': b'235 ok\r\n',
                        'MAIL': b'250 ok\r\n', 'RCPT': b'250 ok\r\n', 'DATA': b'354 go\r\n', 'content': b'250 queued as secret-queue\r\n',
                        'QUIT': b'221 bye\r\n', **replies}
        self.lines: list[bytes] = []
        self.contents: list[bytes] = []
        self.connections = 0
        self.ended = threading.Event()  # a conversation ended before the time limit of the stub
        self._stopping = threading.Event()

    def __enter__(self):
        self._listener = socket.create_server(('127.0.0.1', 0))
        self._listener.settimeout(0.1)
        self.port = self._listener.getsockname()[1]
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._stopping.set()
        self._thread.join(5)
        self._listener.close()

    def endpoint(self, *, host: str = '127.0.0.1', timeout_seconds: int = 5) -> Endpoint:
        return Endpoint(host, self.port, self.security, CHANNEL['username'], timeout_seconds)

    @property
    def commands(self) -> list[bytes]:
        return [line.split()[0].upper() if line.split() else b'' for line in self.lines]

    def _serve(self) -> None:
        while not self._stopping.is_set():
            try:
                connection, _ = self._listener.accept()
            except TimeoutError:
                continue
            self.connections += 1
            connection.settimeout(20)
            with contextlib.suppress(OSError, ssl.SSLError, EOFError):
                self._talk(connection)
            self.ended.set()
            with contextlib.suppress(OSError):
                connection.close()

    def _answer(self, connection, step: str) -> None:
        reply = self.replies[step]
        if isinstance(reply, list):
            reply = reply.pop(0) if len(reply) > 1 else reply[0]
        if reply is CLOSE:
            raise EOFError
        if reply is SILENT:
            self._stopping.wait(20)
            raise EOFError
        if isinstance(reply, Drip):
            for index in range(len(reply.text)):
                connection.sendall(reply.text[index:index + 1])
                if self._stopping.wait(reply.seconds):
                    raise EOFError
        else:
            connection.sendall(reply)

    def _talk(self, connection) -> None:
        if self.security == 'implicit_tls' and self.context:
            connection = self.context.wrap_socket(connection, server_side=True)
        stream = connection.makefile('rb')
        self._answer(connection, 'greeting')
        while line := stream.readline():
            self.lines.append(line.rstrip(b'\r\n'))
            command = self.commands[-1].decode('ascii', 'replace')
            step = command if command in self.replies else 'response'
            self._answer(connection, step)
            if step == 'STARTTLS' and self.context:
                connection = self.context.wrap_socket(connection, server_side=True)
                stream = connection.makefile('rb')
            elif step == 'DATA':
                content = b''
                while not content.endswith(b'\r\n.\r\n'):
                    content += stream.readline() or self._end()
                self.contents.append(content[:-3])
                self._answer(connection, 'content')
            elif step == 'QUIT':
                return

    @staticmethod
    def _end() -> bytes:
        raise EOFError


def make_certificate(directory: Path, *, names: str = 'DNS:localhost,IP:127.0.0.1') -> Path:
    """Make a self-signed certificate with its key in one file of a temporary directory, with the `openssl` program."""
    directory.mkdir(parents=True, exist_ok=True)
    config, key, certificate = directory / 'openssl.cnf', directory / 'key.pem', directory / 'certificate.pem'
    config.write_text('[req]\ndistinguished_name=dn\nx509_extensions=ext\nprompt=no\n[dn]\nCN=stub\n[ext]\n'
                      f'subjectAltName={names}\nbasicConstraints=critical,CA:true\nkeyUsage=critical,digitalSignature,keyCertSign\n')
    program = shutil.which('openssl')
    assert program, 'the TLS cases need the openssl program'
    subprocess.run([program, 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '30', '-config', str(config), '-keyout', str(key),
                    '-out', str(certificate)], check=True, capture_output=True)
    joined = directory / 'stub.pem'
    joined.write_text(key.read_text() + certificate.read_text())
    return joined


def trusting(certificate: Path) -> ssl.SSLContext:
    """A client context that trusts the certificate of the stub and checks the host name."""
    return ssl.create_default_context(cafile=str(certificate))


# The review application with a channel, and its `/api/v1` client.

def inbox_app(app: ReviewApp, *, settings: ChannelSettings | None = None, operator: bool = True, sender: bool = True) -> ReviewApp:
    """The application over the rows of `app` with an email channel; the tables of the notification owner are installed."""
    migrate(app.inbox.db)
    return ReviewApp(app.inbox.db, app.actor.actor_id, monitoring_operator=True, monitoring_clock=app.recent.clock,
                     monitoring_engagement_definition=ENGAGEMENT_D, monitoring_semantic_shift_definition=SHIFT_D,
                     notification_channel=settings or channel(), notification_operator=operator, notification_sender=sender)


def registered(app: ReviewApp, *, limit: int = 100) -> dict[str, Any]:
    """Register the events of an application as its runtime does."""
    return notifications(app.inbox.db, ports=owners_of(app), settings=app.notifications.channel).sync(RUNTIME, limit=limit)


def move_frontier(db, days: int = 1000) -> None:
    """Move the frontier before each event of the fixtures. The producer of the time is `Notifications.configure_channel`."""
    sql(db, 'UPDATE notification_preferences SET frontier_at=frontier_at-make_interval(days=>%s)', days)


def sent(app: ReviewApp, *codes_of_results: str) -> list[bytes]:
    """Activate the channel, register each event as planned and run one delivery turn with the scripted results."""
    db = app.inbox.db
    activate(notifications(db, settings=app.notifications.channel))
    move_frontier(db)
    registered(app)
    transport = ScriptedTransport(*results(*(codes_of_results or ('accepted',))))
    run_due(delivery(db, transport, settings=app.notifications.channel))
    return transport.messages


def read(app: ReviewApp, path: str) -> dict[str, Any]:
    """The body of one successful read."""
    status, body = Api(app).get(path)
    assert status == 200, body
    return body


def listed(app: ReviewApp) -> list[dict[str, Any]]:
    """The items of each page of NR1 in order."""
    items, cursor = [], None
    while True:
        data = read(app, '/inbox' + (f'?cursor={cursor}' if cursor else ''))['data']
        items += data['items']
        cursor = data['next_cursor']
        if cursor is None:
            return items


def command(app: ReviewApp, path: str, payload: Any, *, request_id: str | None = None) -> tuple[int, dict[str, Any]]:
    """Send one command body with exactly the two envelope keys."""
    return Api(app).post(path, {'request_id': request_id or str(uuid.uuid4()), 'payload': payload})


# The inbox screen N1 over the HTTP server: the shell, its reads and the render of the real client modules.

NODE = shutil.which('node') or 'node'
MOUNT = re.compile(r'<section data-inbox data-inbox-view="([^"]*)"(?: data-event-id="([^"]*)")?></section>')


def render(view: str, identifier: str | None, routes: dict, *, locale: str = 'en', actions: list | None = None) -> dict[str, Any]:
    """Render one N1 view with the real client modules from real response bodies (`tests/client/inbox-render.mjs`)."""
    process = subprocess.run([NODE, 'tests/client/inbox-render.mjs'], cwd=Path(__file__).parents[1], capture_output=True, text=True, timeout=120,
                             input=json.dumps({'view': view, 'id': identifier, 'locale': locale, 'routes': routes, 'actions': actions or []}, ensure_ascii=False))
    assert process.returncode == 0, process.stderr[-2000:]
    return json.loads(process.stdout)


@dataclass
class Screen:
    """One inbox address as a browser shows it: the HTTP status, the shell, the bodies of the reads and the rendered texts and links."""

    status: int
    shell: str
    bodies: dict[str, Any]
    page: dict[str, Any]

    @property
    def lines(self) -> str:
        """The visible texts of the screen, one for each line."""
        return '\n'.join(self.page['text'])

    @property
    def hrefs(self) -> list[str]:
        return [href for href, _ in self.page['links']]

    @property
    def items(self) -> list[dict[str, Any]]:
        """The items of the NR1 page, or the one item of NR2."""
        [data] = [body['data'] for path, body in self.bodies.items() if path.startswith('/inbox')]
        return data['items'] if 'items' in data else [data['item']]

    @property
    def everything(self) -> str:
        """The shell, the bodies and the render, for a text that no part may hold."""
        return self.shell + json.dumps(self.bodies, ensure_ascii=False) + self.lines + '\n'.join(self.hrefs)

    def value(self, label: str) -> list[str]:
        """The text after each occurrence of a label."""
        text = self.page['text']
        return [text[index + 1] for index, line in enumerate(text[:-1]) if line == label]


def open_inbox(url: str, path: str = '/inbox', *, locale: str = 'en') -> Screen:
    """Open an inbox address of a running server: GET the shell, then the reads that its mount names, then the render."""
    from test_review import request
    status, _, shell = request(url, path=path)
    found = MOUNT.search(shell)
    assert found is not None, (status, shell[:400])
    view, identifier = found[1], html.unescape(found[2]) if found[2] is not None else None
    bodies = {}
    for route in ('/inbox' if view == 'list' else f'/inbox/{identifier}', '/notifications/channel'):
        body = request(url, path='/api/v1' + route)[2]
        bodies[route] = json.loads(body)
    return Screen(status, shell, bodies, render(view, identifier, bodies, locale=locale))

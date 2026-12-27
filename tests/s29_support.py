"""Shared builders of the S29 inbox and email tests: the base cases, the event sets, the scripted transport and the stub mail server.

Each task, publication, campaign and alert row comes from its real owner. A row that a test changes with SQL has a comment that
names its producer. Nothing here opens a connection to a host outside the loopback interface, sends a real email or calls a
live provider; each address uses the domain `example.invalid`.
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, UTC
from pathlib import Path
from typing import Any

from smi_campaigns import CampaignStore
from smi_knowledge import KnowledgeStore
from smi_monitoring import MonitoringStore
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.engagement import LIVE_PAGE as ENGAGEMENT_LIVE
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.semantic.shift import LIVE_PAGE as SHIFT_LIVE
from smi_review import ReviewApp
from smi_tasks import AcquisitionTasks, CompletionInbox, OfflineTaskWorker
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
    with db.connect() as connection:
        return connection.execute(statement, values).fetchall()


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

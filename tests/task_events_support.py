"""Shared S13 fixtures: real task producers (F13) and read helpers for the progress events and task reads."""

from __future__ import annotations

import json
from contextlib import contextmanager

from smi_ingestion.contracts import CollectedBatch, RunLimits
from smi_ingestion.adapters.local import LocalFileCollector
from smi_tasks import AcquisitionTasks, OfflineRoute, OfflineTaskWorker
from test_tasks import HUMAN, WORKER, setup_task, submit

# The successful run of one supplied-reference campaign task with one input (F13).
ONE_INPUT_PHASES = ['accepted', 'collecting', 'evidence_committed', 'canonical_committed', 'publication_prepared',
                    'interpretation_prepared', 'publication_committed', 'completed']
ONE_INPUT_STATUSES = ['queued', 'collecting', 'ingesting', 'ingesting', 'publishing', 'publishing', 'publishing', 'completed']


def campaign_task(stack, tmp_path, *, inputs=1, limits=None, request_id='task', **options):
    """An F13 campaign task over ``inputs`` distinct synthetic account files; returns (tasks, campaign, evidence, task_id)."""
    items = []
    for index in range(inputs):
        name = 'account.json' if index == 0 else f'account-{index}.json'
        if index:
            (tmp_path / name).write_text(json.dumps({'account': {'id': f'offline-account-{index}', 'handle': f'account-{index}'}}))
        items.append({'path': name, 'reference': f'synthetic://account/{index}'})
    tasks, campaign, evidence, manifest = setup_task(stack, tmp_path, items=items, **options)
    if limits is not None:
        tasks = AcquisitionTasks(tasks.db, route=OfflineRoute(manifest, limits=limits), authority=tasks.authority)
    return tasks, campaign, evidence, submit(tasks, campaign, request_id=request_id)['task_id']


def all_events(tasks, task_id, *, after=0):
    """Every retained event of a task, read through the owner read in pages of 100."""
    result, cursor = [], after
    while True:
        page = tasks.events(task_id, HUMAN, after_sequence=cursor, limit=100)
        result += page['events']
        if page['cursor'] == page['head'] or not page['events']:
            return result
        cursor = page['cursor']


def phases(tasks, task_id):
    return [event['phase'] for event in all_events(tasks, task_id)]


def run(tasks, evidence, task_id, actor=WORKER, **options):
    return OfflineTaskWorker(tasks.db, evidence.root, **options).run_one(task_id, actor)


def sql(tasks, statement, params=()):
    with tasks.db.connect() as connection:
        return connection.execute(statement, params).fetchall() if statement.lstrip().upper().startswith('SELECT') else connection.execute(statement, params)


# The AC8 equality oracle: every row of these tables is the same before and after an S13 read.
AC8_TABLES = ('acquisition_tasks', 'acquisition_attempts', 'task_progress_events', 'acquisition_task_publications', 'ingestion_runs',
              'cost_operations', 'cost_admissions', 'task_completion_events')
_ROWS = {'acquisition_tasks': 'SELECT to_jsonb(t)::text AS row FROM acquisition_tasks t ORDER BY 1',
         'acquisition_attempts': 'SELECT to_jsonb(t)::text AS row FROM acquisition_attempts t ORDER BY 1',
         'task_progress_events': 'SELECT to_jsonb(t)::text AS row FROM task_progress_events t ORDER BY 1',
         'acquisition_task_publications': 'SELECT to_jsonb(t)::text AS row FROM acquisition_task_publications t ORDER BY 1',
         'ingestion_runs': 'SELECT to_jsonb(t)::text AS row FROM ingestion_runs t ORDER BY 1',
         'cost_operations': 'SELECT to_jsonb(t)::text AS row FROM cost_operations t ORDER BY 1',
         'cost_admissions': 'SELECT to_jsonb(t)::text AS row FROM cost_admissions t ORDER BY 1',
         'task_completion_events': 'SELECT to_jsonb(t)::text AS row FROM task_completion_events t ORDER BY 1'}


def table_rows(tasks):
    """The rows of the AC8 tables, as JSON text in a stable order."""
    with tasks.db.connect() as connection:
        return {table: [r['row'] for r in connection.execute(statement).fetchall()] for table, statement in _ROWS.items()}


def review_app(tasks, **options):
    from smi_review import ReviewApp
    return ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, **options)


@contextmanager
def served_tasks(tasks, **options):
    """Serve the review application of ``tasks`` on loopback and yield an HTTP ``/api/v1`` client."""
    from decisions_support import served
    with served(review_app(tasks, **options)) as client:
        yield client


class SimulatedWait:
    """A simulated provider: the first call records a saved wait with ``code``; a later call reads the fixture files."""

    def __init__(self, code):
        self.code, self.starts, self.resumes = code, 0, 0

    def collect(self, manifest, checkpoint, limits: RunLimits):
        if 'operation_id' not in checkpoint:
            self.starts += 1
            return CollectedBatch((), {'index': 0, 'operation_id': 'simulated-operation'}, False, waiting=self.code, request_attempts=1)
        self.resumes += 1
        return LocalFileCollector('fixture-json').collect(manifest, checkpoint, limits)


__all__ = ['AC8_TABLES', 'HUMAN', 'WORKER', 'ONE_INPUT_PHASES', 'ONE_INPUT_STATUSES', 'SimulatedWait', 'all_events', 'campaign_task',
           'phases', 'review_app', 'run', 'served_tasks', 'sql', 'table_rows']

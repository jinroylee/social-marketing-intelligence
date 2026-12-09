"""Shared S13 fixtures: real task producers (F13) and read helpers for the progress events and task reads."""

from __future__ import annotations

import json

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


__all__ = ['HUMAN', 'WORKER', 'ONE_INPUT_PHASES', 'ONE_INPUT_STATUSES', 'SimulatedWait', 'all_events', 'campaign_task', 'phases', 'run', 'sql']

"""Shared S27 helpers: faults at a payload save, stored-value edits and plan reads. No helper calls a live provider."""

from __future__ import annotations

import stat
from contextlib import contextmanager
from dataclasses import replace

from psycopg import sql

from smi_tasks import OfflineTaskWorker
from test_live_discovery import enabled
from test_tasks import HUMAN, WORKER

LIVE = replace(enabled(), profile_supplementation_authorized=True)
READ_ONLY = stat.S_IRUSR | stat.S_IXUSR


@contextmanager
def readonly_after(saves, root):
    """Make the evidence ``root`` not writable after ``saves`` evidence commits, and writable again at the end.

    It yields a ``before_commit`` observer. The mode changes at the first commit after save number ``saves``, so the
    effects of that save stay.
    """
    seen = {'evidence': 0}
    if saves == 0:
        root.chmod(READ_ONLY)

    def observe(phase):
        if saves and seen['evidence'] == saves:
            root.chmod(READ_ONLY)
        if phase == 'evidence':
            seen['evidence'] += 1
    try:
        yield observe
    finally:
        root.chmod(stat.S_IRWXU)


def execute(tasks, statement, parameters=()):
    with tasks.db.connect() as connection:
        connection.execute(statement, parameters)


def query(tasks, statement, parameters=()):
    with tasks.db.connect() as connection:
        return connection.execute(statement, parameters).fetchall()


def rows(tasks, table):
    """Each row of one table as JSON text, in a stable order."""
    return [r['row'] for r in query(tasks, sql.SQL('SELECT to_jsonb(t)::text AS row FROM {} t ORDER BY 1').format(sql.Identifier(table)))]


def run_id(tasks, task_id):
    return tasks.read(task_id, HUMAN)['attempts'][0]['run_id']


def work(tasks, evidence, task_id, *, live=LIVE, **options):
    return OfflineTaskWorker(tasks.db, evidence.root, live_discovery=live, **options).run_one(task_id, WORKER)

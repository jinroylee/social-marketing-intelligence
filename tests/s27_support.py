"""Shared S27 helpers: faults at a payload save, stored-value edits and plan reads. No helper calls a live provider."""

from __future__ import annotations

import stat
from contextlib import contextmanager
from dataclasses import replace

from psycopg import sql

from smi_ingestion.contracts import RunLimits
from smi_tasks import AcquisitionTasks, OfflineTaskWorker
from test_costs import END, START
from test_keyword_discovery import approved_task, proposal
from test_live_discovery import enabled, post
from test_supplementation import boundary, configured, profile, target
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


PLAN_TABLES = ('acquisition_plans', 'acquisition_plan_steps', 'acquisition_plan_decisions')
POST, PROFILE = (200, [post()]), (200, [profile()])


class Interrupted(RuntimeError):
    """The process stops at a commit."""


def interrupt(phase, number=1, error=Interrupted):
    """A ``before_commit`` observer that raises at commit ``number`` of ``phase``; it raises one time."""
    seen = []

    def observe(current):
        if current == phase:
            seen.append(current)
            if len(seen) == number:
                raise error(phase)
    return observe


class Live:
    """Live keyword tasks with a nickname policy over a scripted HTTP boundary."""

    def __init__(self, stack, tmp_path, monkeypatch, replies=(POST, PROFILE), *, limits=None, ceiling=None, **policy):
        self.stack, self.db = stack, stack[0]
        self.tasks, self.evidence, self.costs = configured(stack, tmp_path, **policy)
        if limits:
            self.tasks = AcquisitionTasks(self.db, route=replace(self.tasks.route, limits=RunLimits(**limits)), authority=self.tasks.authority,
                                          live_discovery_enabled=True)
        if ceiling:
            self.ceiling(ceiling)
        self.replies = list(replies)
        self.calls = boundary(monkeypatch, self.replies)

    def ceiling(self, amount):
        self.costs.configure_ceiling('live-oct', HUMAN, amount=amount, currency='USD', period_start=START, period_end=END)

    def submit(self, request_id='discovery', *, scope=None, **changes):
        return approved_task(self.tasks, proposal(profile_supplement=target(**changes), **(scope or {})), request_id=request_id)

    def work(self, task_id, **options):
        return work(self.tasks, self.evidence, task_id, **options)

    def run(self, request_id='discovery', *, scope=None, options=None, **changes):
        """Submit and run one task; return its owner read."""
        return self.work(self.submit(request_id, scope=scope, **changes), **(options or {}))

    def profile_calls(self):
        return [call for call in self.calls if 'gd_l1villgoiiidt09ci' in call.full_url]

    def outstanding(self):
        return self.costs.allowance('live-oct', HUMAN)['outstanding_amount']


def step(task, number):
    return next(item for item in task['plan']['steps'] if item['number'] == number)


def result(task, number):
    """The state, reason and stop class of one step."""
    found = step(task, number)
    return found['state'], found['reason'], found['stop_class']


def decisions(tasks, task_id):
    """The stored decision rows of one task in their order."""
    return [(row['step_number'], row['state'], row['reason'], row['stop_class']) for row in query(tasks,
            'SELECT d.* FROM acquisition_plan_decisions d JOIN acquisition_plans p ON p.id=d.plan_id WHERE p.task_id=%s '
            "ORDER BY d.step_number,array_position(ARRAY['planned','selected','returned','completed','stopped'],d.state)", (task_id,))]


def plan_rows(tasks):
    return {table: rows(tasks, table) for table in PLAN_TABLES}

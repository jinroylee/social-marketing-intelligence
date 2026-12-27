"""Restore a task that the code before S27 recorded (``tests/fixtures/s27``) in the database of a test.

The rows are inserted with their recorded values. Only the temporary directory and each digest that includes it change.
"""

from __future__ import annotations

import base64
from datetime import datetime
import json
from pathlib import Path

from psycopg import sql

from smi_campaigns import CampaignStore
from smi_costs import UsageAccounting
from smi_knowledge import KnowledgePublications, KnowledgeQueries, KnowledgeStore
from smi_tasks import AcquisitionTasks, OfflineRoute, TaskAuthority
from smi_tasks.contracts import execution_configuration_digest
from test_tasks import HUMAN, WORKER

FIXTURES = Path(__file__).parent / 'fixtures/s27'


def saved(name):
    return json.loads((FIXTURES / f'{name}.json').read_text(encoding='utf-8'))


def _tables(connection, names):
    """The table names with each referenced table first."""
    edges = {(row['child'], row['parent']) for row in connection.execute(
        "SELECT conrelid::regclass::text AS child,confrelid::regclass::text AS parent FROM pg_constraint WHERE contype='f' "
        'AND connamespace=current_schema()::regnamespace').fetchall()}
    waiting, ordered = set(names), []
    while waiting:
        ready = sorted(name for name in waiting if not any(child == name and parent in waiting and parent != name for child, parent in edges))
        assert ready, waiting
        ordered += ready
        waiting -= set(ready)
    return ordered


def _digests(tables):
    """Compute again the execution digest of each scope whose manifest path changed; return the old and the new texts."""
    changed = {}
    for task in tables['acquisition_tasks']:
        scope = {key: value for key, value in task['scope'].items() if key != 'execution_digest'}
        changed[task['scope']['execution_digest']] = execution_configuration_digest(scope, task['limits'], task['manifest_path'])
    return changed


def restore(name, stack, tmp_path, clock):
    """Return ``(tasks, evidence, task_id, document)`` of one recorded scenario; ``clock`` gets the recorded time."""
    db, evidence = stack[0], stack[1]
    for owner in (KnowledgeStore(db), KnowledgePublications(db), KnowledgeQueries(db), CampaignStore(db), AcquisitionTasks(db), UsageAccounting(db)):
        owner.migrate()
    text = (FIXTURES / f'{name}.json').read_text(encoding='utf-8').replace('@ROOT@', str(tmp_path.resolve()))
    for old, new in _digests(json.loads(text)['tables']).items():
        text = text.replace(old, new)
    document = json.loads(text)
    for path, content in document['files'].items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_bytes(base64.b64decode(content))
    with db.connect() as connection:
        for table in _tables(connection, document['tables']):
            columns = [row['column_name'] for row in connection.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema=current_schema() AND table_name=%s AND is_generated='NEVER'",
                (table,)).fetchall() if row['column_name'] in document['tables'][table][0]]
            names = sql.SQL(',').join(map(sql.Identifier, columns))
            connection.execute(sql.SQL('INSERT INTO {table}({names}) OVERRIDING SYSTEM VALUE SELECT {names} FROM jsonb_populate_recordset(NULL::{table},%s::jsonb)')
                               .format(table=sql.Identifier(table), names=names), (json.dumps(document['tables'][table]),))
        for row in connection.execute(
                'SELECT table_name,column_name,pg_get_serial_sequence(table_name,column_name) AS name FROM information_schema.columns '
                "WHERE table_schema=current_schema() AND pg_get_serial_sequence(table_name,column_name) IS NOT NULL").fetchall():
            connection.execute(sql.SQL('SELECT setval(%s,(SELECT coalesce(max({}),0)+1 FROM {}),false)').format(
                sql.Identifier(row['column_name']), sql.Identifier(row['table_name'])), (row['name'],))
    clock.at = datetime.fromisoformat(document['clock'])
    [task] = [task for task in document['tables']['acquisition_tasks'] if task['id'] == document['task_id']]
    tasks = AcquisitionTasks(db, route=OfflineRoute(Path(task['manifest_path'])), live_discovery_enabled=True, authority=TaskAuthority(
        proposal_approvers=frozenset({HUMAN.actor_id}), schedule_operators=frozenset({HUMAN.actor_id}), schedule_automations=frozenset({WORKER.actor_id})))
    # The upgrade of an installation runs the migration over the recorded rows.
    tasks.migrate()
    return tasks, evidence, document['task_id'], document

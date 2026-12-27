"""Source-free runtime instance, heartbeat, component and maintenance records.

The runtime owns only these three tables. Owners keep their work and lock tables.
Readers write nothing and never require the instance lock.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import uuid

from smi_ingestion.db import Database

from . import codes

INSTANCE_LIMIT = 20


def instance_lock_name(workspace_id: str, instance_id: str) -> str:
    """Identify one instance's session advisory lock."""
    return f'runtime-instance:{workspace_id}:{instance_id}'


def maintenance_lock_name(workspace_id: str) -> str:
    """Identify the workspace maintenance try-lock."""
    return f'runtime-maintenance:{workspace_id}'


_HELD = ("WITH key AS (SELECT hashtextextended(%s,0) AS id) "
         "SELECT EXISTS(SELECT 1 FROM pg_locks,key WHERE locktype='advisory' AND granted AND pid=%s AND objsubid=1 "
         "AND classid=((key.id >> 32) & 4294967295)::oid AND objid=(key.id & 4294967295)::oid) AS held")


def _iso(value):
    return value.astimezone(timezone.utc).isoformat() if isinstance(value, datetime) else None


def unreadable() -> dict[str, str]:
    """The value of a stored runtime field that the health read cannot decode (S16 AC14)."""
    return {'state': 'unreadable', 'code': codes.RUNTIME_VALUE_UNREADABLE}


def _instant(text):
    """A stored time from its text form (``column::text``): the aware time, None for null, else ``unreadable()``."""
    if text is None:
        return None
    try:
        value = datetime.fromisoformat(text)
        return value if value.tzinfo is not None and value.astimezone(timezone.utc) else unreadable()
    except (ValueError, OverflowError):
        return unreadable()


def _shown(value):
    """A decoded time as UTC ISO 8601 text; None and the unreadable value stay."""
    return _iso(value) if isinstance(value, datetime) else value


# Health selects read times as text (S16 AC14).
_INSTANCES_SQL = ('SELECT id,automation_id,configuration_digest,components,interval_seconds,backend_pid,started_at::text AS started_at,'
                  'heartbeat_at::text AS heartbeat_at,last_tick_at::text AS last_tick_at,'
                  'last_successful_tick_at::text AS last_successful_tick_at,stopped_at::text AS stopped_at '
                  'FROM runtime_instances WHERE workspace_id=%s ORDER BY started_at DESC,id')
_COMPONENTS_SQL = ('SELECT component,enabled,state,reason,last_attempt_at::text AS last_attempt_at,last_success_at::text AS last_success_at,'
                   'next_due_at::text AS next_due_at FROM runtime_component_states WHERE instance_id=%s')
_RUN_SQL = ('SELECT id,instance_id,started_at::text AS started_at,finished_at::text AS finished_at,succeeded,expired,removed_orphan_files,'
            'purged_interpretations,datasets_reconciled,remaining FROM runtime_maintenance_runs WHERE workspace_id=%s '
            'ORDER BY finished_at DESC,id DESC LIMIT 1')


class RuntimeStore:
    """SQL owner of the runtime schema."""

    def __init__(self, db: Database, workspace_id: str = 'local'):
        self.db, self.workspace_id = db, workspace_id

    def migrate(self):
        """Install the runtime tables additively."""
        with self.db.connect() as connection:
            connection.execute(Path(__file__).with_name('schema.sql').read_text())

    def installed(self, connection) -> bool:
        return connection.execute("SELECT to_regclass('runtime_instances') AS name").fetchone()['name'] is not None

    # Writes, each on the caller's short connection.
    def insert_instance(self, connection, *, instance_id, automation_id, digest, components, interval_seconds, backend_pid, now):
        connection.execute('INSERT INTO runtime_instances(id,workspace_id,automation_id,configuration_digest,components,interval_seconds,'
                           'backend_pid,started_at,heartbeat_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                           (instance_id, self.workspace_id, automation_id, digest, list(components), interval_seconds, backend_pid, now, now))
        for name in codes.COMPONENTS:
            enabled = name in components
            connection.execute('INSERT INTO runtime_component_states(instance_id,component,enabled,state) VALUES (%s,%s,%s,%s)',
                               (instance_id, name, enabled, codes.NEVER_RUN if enabled else codes.DISABLED))

    def heartbeat(self, connection, instance_id, now):
        connection.execute('UPDATE runtime_instances SET heartbeat_at=%s WHERE id=%s', (now, instance_id))

    def record_tick(self, connection, instance_id, *, now, successful, next_due, components):
        connection.execute('UPDATE runtime_instances SET heartbeat_at=%s,last_tick_at=%s,next_due_at=%s,'
                           'last_successful_tick_at=CASE WHEN %s THEN %s ELSE last_successful_tick_at END WHERE id=%s',
                           (now, now, next_due, successful, now, instance_id))
        for name, row in components.items():
            connection.execute('UPDATE runtime_component_states SET state=%s,reason=%s,last_attempt_at=%s,'
                               'last_success_at=CASE WHEN %s THEN %s ELSE last_success_at END,next_due_at=%s '
                               'WHERE instance_id=%s AND component=%s',
                               (row['state'], row['reason'], now, row['state'] not in (codes.FAILING, codes.BLOCKED), now,
                                row['next_due'], instance_id, name))

    def stop(self, connection, instance_id, now):
        connection.execute('UPDATE runtime_instances SET stopped_at=%s,heartbeat_at=%s WHERE id=%s', (now, now, instance_id))

    def last_maintenance(self, connection):
        """Return (last successful finish, dataset cursor of the latest run)."""
        success = connection.execute('SELECT max(finished_at) AS at FROM runtime_maintenance_runs WHERE workspace_id=%s AND succeeded',
                                     (self.workspace_id,)).fetchone()['at']
        latest = connection.execute('SELECT dataset_cursor FROM runtime_maintenance_runs WHERE workspace_id=%s ORDER BY finished_at DESC,id DESC LIMIT 1',
                                    (self.workspace_id,)).fetchone()
        return success, latest['dataset_cursor'] if latest else None

    def record_maintenance(self, connection, *, instance_id, started_at, finished_at, succeeded, counts, remaining, cursor):
        connection.execute('INSERT INTO runtime_maintenance_runs(id,workspace_id,instance_id,started_at,finished_at,succeeded,expired,'
                           'removed_orphan_files,purged_interpretations,datasets_reconciled,remaining,dataset_cursor) '
                           'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                           (uuid.uuid4(), self.workspace_id, instance_id, started_at, finished_at, succeeded, counts['expired'],
                            counts['removed_orphan_files'], counts['purged_interpretations'], counts['datasets_reconciled'], remaining, cursor))

    # Reads.
    def health(self, now):
        """Return the source-free health projection; writes nothing.

        Times are read as text, so a stored time that Python cannot hold (``infinity``,
        year 10000) reads as ``unreadable()`` and never raises (S16 AC14). An instance whose
        heartbeat cannot be read is not fresh.
        """
        empty = {'instances': [], 'maintenance': None, 'next_due': None}
        with self.db.connect() as connection:
            if not self.installed(connection):
                return empty
            rows = connection.execute(_INSTANCES_SQL, (self.workspace_id,)).fetchall()
            instances = []
            for row in rows:
                held = (row['stopped_at'] is None and
                        connection.execute(_HELD, (instance_lock_name(self.workspace_id, str(row['id'])), row['backend_pid'])).fetchone()['held'])
                heartbeat = _instant(row['heartbeat_at'])
                fresh = isinstance(heartbeat, datetime) and heartbeat >= now - timedelta(seconds=3 * row['interval_seconds'])
                state = codes.STOPPED if row['stopped_at'] is not None else codes.RUNNING if held and fresh else codes.STALE
                instances.append((row, state))
            running = [item for item in instances if item[1] == codes.RUNNING]
            others = [item for item in instances if item[1] != codes.RUNNING]
            selected = (running + others)[:max(INSTANCE_LIMIT, len(running))]
            projected = [self._instance(connection, row, state) for row, state in selected]
            run = connection.execute(_RUN_SQL, (self.workspace_id,)).fetchone()
        dues = [item['next_due'] for item in projected if item['state'] == codes.RUNNING and isinstance(item['next_due'], str)]
        maintenance = None if run is None else {
            'run_id': str(run['id']), 'instance_id': str(run['instance_id']), 'started_at': _shown(_instant(run['started_at'])),
            'finished_at': _shown(_instant(run['finished_at'])), 'succeeded': run['succeeded'], 'expired': run['expired'],
            'removed_orphan_files': run['removed_orphan_files'], 'purged_interpretations': run['purged_interpretations'],
            'datasets_reconciled': run['datasets_reconciled'], 'remaining': run['remaining']}
        return {'instances': projected, 'maintenance': maintenance, 'next_due': min(dues) if dues else None}

    def instance_count(self) -> int:
        """The number of runtime instances of the workspace (0 without the runtime tables); writes nothing."""
        with self.db.connect() as connection:
            if not self.installed(connection):
                return 0
            return connection.execute('SELECT count(*) AS n FROM runtime_instances WHERE workspace_id=%s', (self.workspace_id,)).fetchone()['n']

    def _instance(self, connection, row, state):
        components = {}
        stored = {r['component']: r for r in connection.execute(_COMPONENTS_SQL, (row['id'],)).fetchall()}
        for name in codes.COMPONENTS:
            item = stored.get(name)
            if item is None and name == codes.NOTIFICATIONS and name not in row['components']:
                # S29 AC12: an instance that an older version started has no row of this component.
                components[name] = {'enabled': False, 'state': codes.DISABLED, 'last_attempt_at': None, 'last_success_at': None, 'reason': None, 'next_due': None}
                continue
            if item is None:
                components[name] = {'enabled': name in row['components'], 'state': codes.UNRECOGNIZED,
                                    'last_attempt_at': None, 'last_success_at': None, 'reason': codes.RUNTIME_REASON_UNRECOGNIZED, 'next_due': None}
                continue
            recognized = item['state'] in codes.COMPONENT_STATES and (item['reason'] is None or item['reason'] in codes.STORED_REASONS)
            components[name] = {'enabled': item['enabled'], 'state': item['state'] if recognized else codes.UNRECOGNIZED,
                                'last_attempt_at': _shown(_instant(item['last_attempt_at'])), 'last_success_at': _shown(_instant(item['last_success_at'])),
                                'reason': item['reason'] if recognized else codes.RUNTIME_REASON_UNRECOGNIZED,
                                'next_due': _shown(_instant(item['next_due_at']))}
        dues = [c['next_due'] for c in components.values() if c['enabled'] and isinstance(c['next_due'], str)]
        return {'instance_id': str(row['id']), 'automation_id': row['automation_id'], 'configuration_digest': row['configuration_digest'],
                'state': state, 'started_at': _shown(_instant(row['started_at'])), 'heartbeat_at': _shown(_instant(row['heartbeat_at'])),
                'last_tick_at': _shown(_instant(row['last_tick_at'])), 'last_successful_tick_at': _shown(_instant(row['last_successful_tick_at'])),
                'stopped_at': _shown(_instant(row['stopped_at'])), 'next_due': min(dues) if dues else None, 'components': components}

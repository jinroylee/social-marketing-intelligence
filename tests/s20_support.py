"""Shared builders of the S20 monitoring tests: a fixed clock, bulk rows and table digests.

Bulk rows only fill a count up to a limit. Each row copies a row that the real owner wrote,
so its shape is the installed one. Nothing here makes a network, provider or model call.
"""

import json
import shutil
import subprocess
import uuid
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlencode

from psycopg import sql

from smi_monitoring import MonitoringStore
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.semantic import ControversyThreshold
from smi_review.api.contracts import PresentationSettings
from smi_review.api.router import ApiRouter
from smi_review.monitoring_reads import MonitoringReads
from live_x_support import CLOCK
from support.clock import Clock
from test_recent_monitoring import OPERATOR, READER, SETTINGS, configured
from test_s19_live_semantic import positions, semantic
from test_s19_live_windows import polling

VERSIONS = ('distinct-post-volume-live-page-v1', 'bounded-quality-controversy-live-page-v1')
VERSIONS_1 = ('distinct-post-volume-v1', 'bounded-quality-controversy-v1')

TABLES = ('monitoring_topics', 'monitoring_topic_revisions', 'monitoring_source_policies', 'monitoring_windows', 'monitoring_window_members',
          'recent_x_observations', 'monitoring_poll_activations', 'monitoring_poll_occurrences', 'monitoring_volume_assessments',
          'monitoring_detection_requests', 'monitoring_alerts', 'monitoring_semantic_assessments', 'monitoring_semantic_requests',
          'monitoring_semantic_alerts', 'cost_operations')


def live_topic(stack, tmp_path, **settings):
    """The standard topic at the S19 clock (2026-10-28T10:01Z, cadence 60); optional settings make revision 2."""
    recent = configured(stack, tmp_path)
    if settings:
        recent.configure('cushion', {**SETTINGS, **settings}, OPERATOR, expected_version=1, request_id='s20-settings')
    recent.clock = Clock(CLOCK)
    return recent


def digest(db, *, without=()):
    """Return the text of every row of each installed monitoring table; `without` names tables to leave out."""
    with db.connect() as connection:
        result = {}
        for table in TABLES:
            if table in without or connection.execute('SELECT to_regclass(%s) AS t', (table,)).fetchone()['t'] is None:
                continue
            query = sql.SQL('SELECT t::text AS t FROM {} t ORDER BY 1').format(sql.Identifier(table))
            result[table] = [row['t'] for row in connection.execute(query).fetchall()]
    return result


def set_stored(db, table, column, json_text, where):
    """Write one JSON text into one stored column; `where` is `{column: value}`. The product owner is the producer of the row; the value is made by the test."""
    condition = sql.SQL(' AND ').join(sql.SQL('{}=%s').format(sql.Identifier(name)) for name in where)
    with db.connect() as connection:
        changed = connection.execute(sql.SQL('UPDATE {} SET {}=%s::jsonb WHERE ').format(sql.Identifier(table), sql.Identifier(column)) + condition,
                                     (json_text, *where.values())).rowcount
    assert changed >= 1, (table, column)


def copy_rows(db, table, count, changes, *, where='true'):
    """Copy one stored row `count` times; `changes` is the SQL object of the new column values, with `n` from 1 to `count`.

    The product owner is the producer of the copied row; the copies are made by this statement."""
    with db.connect() as connection:
        connection.execute(sql.SQL('INSERT INTO {0} SELECT (jsonb_populate_record(NULL::{0},to_jsonb(a)||{1})).* '
                                   'FROM (SELECT * FROM {0} WHERE {2} LIMIT 1) a, generate_series(1,%s) n')
                           .format(sql.Identifier(table), sql.SQL(changes), sql.SQL(where)), (count,))


def fill_windows(db, count, *, before='2026-01-01T00:00:00Z'):
    """Copy a stored window `count` times; the copies end 1 to `count` hours before `before`. The producer of the copied row is `RecentMonitoring.poll`."""
    copy_rows(db, 'monitoring_windows', count, "jsonb_build_object('id',gen_random_uuid(),'window_end',timestamptz '" + before + "'-make_interval(hours=>n),"
              "'window_start',timestamptz '" + before + "'-make_interval(hours=>2+n))")


def fill_observations(db, count, *, prefix='9000'):
    """Copy a stored capture `count` times as retained tombstones that no window holds. The producer of the copied row is `RecentMonitoring.poll`."""
    copy_rows(db, 'recent_x_observations', count, "jsonb_build_object('id',gen_random_uuid(),'capture_id','" + prefix + "-'||n,"
              "'capture_key',gen_random_uuid()::text,'native_id','" + prefix + "'||n,'body',NULL,'purged_reason','retention_expired')")


def fill_attempts(db, count, *, state='uncertain'):
    """Add `count` attempts of the newest activation, one for each hour before 2026-01-01.

    The producer of such a row is the claim of `run_due`; these rows are made by this statement from the activation that the owner wrote."""
    with db.connect() as connection:
        connection.execute("INSERT INTO monitoring_poll_occurrences(id,activation_id,workspace_id,topic_key,window_end,topic_revision_id,state,acquisition,"
                           "initiated_by,actor_kind,recorded_at) SELECT gen_random_uuid(),a.id,a.workspace_id,a.topic_key,"
                           "timestamptz '2026-01-01T00:00:00Z'-make_interval(hours=>n),a.topic_revision_id,%s,'{}','worker','automation',a.activated_at "
                           "FROM (SELECT * FROM monitoring_poll_activations ORDER BY activated_at DESC LIMIT 1) a, generate_series(1,%s) n", (state, count))


def next_end(recent, hours=1):
    """Return the whole hour that is `hours` boundaries after the clock."""
    now = recent.clock()
    return (now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=hours)).isoformat()


UNREADABLE = {'state': 'unreadable', 'code': 'monitoring_value_unreadable'}
NEUTRAL = {'query': 'cushion', 'cadence_minutes': 60, 'window_minutes': 120, 'max_records': 50, 'retention_hours': 24, 'source_policy_id': 'offline-x'}


def shown_reasons(reasons):
    """Return the English text and the `data-value` that the M1 display function gives for each stored attempt reason."""
    process = subprocess.run([shutil.which('node') or 'node', 'tests/client/monitoring-reasons.mjs'], cwd=Path(__file__).parents[1], input=json.dumps(reasons),
                             capture_output=True, text=True, timeout=60)
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout)


class M1:
    """The M1 routes over real owners with one clock; `get` and `post` return `(status, body)`.

    The method versions are arguments here, so these tests do not depend on the version that
    the product compositions select.
    """

    def __init__(self, recent, *, volume=(1, 3, 3), controversy=(2, 2), version='live-page', operator=True, max_age=30, defaults=None):
        self.recent, self.db = recent, recent.db
        self.polling = polling(recent)
        volume_version, controversy_version = (VERSIONS if version == 'live-page' else VERSIONS_1)
        self.volume = QuantitativeAlerts(recent, threshold=VolumeThreshold(*volume) if volume else None, clock=recent.clock, method_version=volume_version)
        self.volume.migrate()
        self.controversy, self.costs, self.model = semantic(recent, controversy_version, threshold=ControversyThreshold(*controversy) if controversy else None)
        self.model.output = positions(2, 2)
        self.snapshots = MonitoringStore(recent.db)
        self.max_age, self.operator, self.defaults = max_age, operator, defaults
        self.engagement = None
        self.semantic_shift = None

    @property
    def reads(self):
        actor = OPERATOR if self.operator else READER
        return MonitoringReads(self.recent, self.polling, self.volume, self.controversy, self.snapshots, lambda: actor,
                               monitoring_operator=self.operator, topic_defaults=self.defaults, engagement=self.engagement,
                               semantic_shift=self.semantic_shift)

    def _send(self, method, path, raw=b''):
        router = ApiRouter(actor=OPERATOR, csrf='t', routes=self.reads.routes(), presentation=PresentationSettings(self.max_age, min(15, self.max_age)))
        response = router.handle(method, '/api/v1/monitoring' + path, body=raw, csrf_tokens=('t',))
        assert len(response.body) <= 1_048_576
        return response.status, json.loads(response.body)

    def get(self, path):
        """Return the envelope of one successful read."""
        status, body = self._send('GET', path)
        assert status == 200, body
        return body

    def data(self, path):
        return self.get(path)['data']

    def error(self, path):
        """Return `(status, reason)` of one refused read."""
        status, body = self._send('GET', path)
        return status, body['error']['reason']

    def post(self, path, payload, *, head=None, request_id=None, send_head=False):
        document = {'request_id': request_id or str(uuid.uuid4()), 'payload': payload}
        if head is not None or send_head:
            document['expected_head'] = head
        return self._send('POST', path, json.dumps(document).encode())

    def receipt(self, path, payload, **options):
        """Return the receipt of one accepted command."""
        status, body = self.post(path, payload, **options)
        assert status == 200, body
        assert body['data'] == body['receipt']
        return body['data']

    def refusal(self, path, payload, **options):
        """Return `(status, reason)` of one refused command and prove that it changed no row."""
        before = digest(self.db)
        status, body = self.post(path, payload, **options)
        assert digest(self.db) == before
        return status, body['error']['reason']

    def configure(self, key='cushion', *, head=None, request_id=None, **settings):
        return self.post(f'/topics/{key}/revisions', {**NEUTRAL, **settings}, head=head, request_id=request_id, send_head=True)

    def assess(self, detection, baseline=None, **options):
        return self.receipt('/assessments/volume', {'detection_window_id': detection, 'baseline_window_id': baseline}, **options)

    def judge(self, window, **options):
        return self.receipt('/assessments/controversy', {'window_id': window}, **options)

    def follow(self, path, name, **query):
        """Return the items of each page from the first page to a null cursor, and the size of each page."""
        items, sizes, cursor = [], [], None
        while True:
            parts = {**query, **({'cursor': cursor} if cursor else {})}
            data = self.data(path + '?' + urlencode(parts))
            items += data[name]
            sizes.append(len(data[name]))
            cursor = data['next_cursor']
            if cursor is None:
                return items, sizes
            assert len(sizes) < 200

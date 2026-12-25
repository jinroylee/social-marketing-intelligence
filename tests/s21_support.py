"""Shared builders of the S21 history tests: the fixture H1 through the real owners, and MR10 over them.

A row that a test changes with SQL has a comment that names its producer. Nothing here makes a
network, provider or model call.
"""

from datetime import datetime, timedelta
from unittest import mock
from urllib.parse import quote, urlencode

import pytest

from live_x_support import live_reply, posts_in, save_live_window, x_post
from s20_support import M1
from smi_monitoring.history import MonitoringHistory
from smi_monitoring.recent import RecentMonitoring
from smi_review.history_reads import HistoryReads
from support.clock import Clock
from test_recent_monitoring import OPERATOR, POLICY, RECORD, SETTINGS, fixture_route
from test_s19_live_windows import WORKER, simulate

DAY = '2026-10-28'
HOUR = {**SETTINGS, 'cadence_minutes': 60, 'window_minutes': 60}
DATA_KEYS = {'topic_key', 'metric', 'metrics', 'limit', 'from_time', 'to_time', 'latest_window_id', 'latest_window_end', 'loaded_from', 'loaded_to', 'intervals', 'next_cursor'}
ROW_KEYS = {'interval_key', 'interval_start', 'interval_end', 'interval_count', 'status', 'reason', 'window_id', 'topic_version', 'activation_id', 'sample_kind',
            'collection_saturated', 'metrics_retrieved_at', 'joins_previous', 'point'}
POINT_KEYS = {'value', 'unit', 'bound', 'numerator', 'denominator', 'support_ids', 'measurement_age_seconds', 'reason', 'assessment_id', 'method_version', 'comparison'}
NO_COMPARISON = {'state': 'not_assessed', 'outcome': None, 'assessment_id': None, 'baseline_window_id': None}
# The table of the contract for MR10 of H1, metric `posts`: start, end, status, reason, count, value, bound, joins_previous.
H1_TABLE = [
    ('12:00', '13:00', 'missing', 'due_not_attempted', 1, None, None, False),
    ('11:00', '12:00', 'partial', 'partial_collection', 1, 2, 'lower_bound', False),
    ('10:00', '11:00', 'not_scheduled', 'no_active_schedule', None, None, None, False),
    ('09:00', '10:00', 'missing', 'due_not_attempted', 1, None, None, False),
    ('08:00', '09:00', 'missing', 'attempt_uncertain', 1, None, None, False),
    ('07:00', '08:00', 'collected', None, 1, 10, 'lower_bound', True),
    ('06:00', '07:00', 'collected', None, 1, 0, 'exact', True),
    ('05:00', '06:00', 'collected', None, 1, 3, 'exact', False)]


def at(clock, day=DAY):
    """Return the UTC ISO text of `HH:MM` or `HH:MM:SS` on the day of H1."""
    return f'{day}T{clock}:00+00:00' if clock.count(':') == 1 else f'{day}T{clock}+00:00'


def moment_of(clock):
    return datetime.fromisoformat(at(clock))


class History(M1):
    """The M1 routes and MR10 over the same real owners and one clock."""

    def __init__(self, recent, **options):
        super().__init__(recent, **options)
        self.history = MonitoringHistory(recent, self.polling, self.volume, self.controversy)

    @property
    def reads(self):
        reads = super().reads
        routes = (*reads.routes(), *HistoryReads(self.history, reads.reviewer).routes())
        return mock.Mock(routes=lambda: routes)

    def page(self, topic='cushion', **query):
        """Return the envelope of one MR10 read; `from_` is the key `from`."""
        return self.get(self.path(topic, **query))

    @staticmethod
    def path(topic='cushion', **query):
        return f'/topics/{topic}/history' + ('?' + urlencode({key.rstrip('_'): value for key, value in query.items()}, quote_via=quote) if query else '')

    def rows(self, topic='cushion', **query):
        return self.page(topic, **query)['data']['intervals']

    def activate(self, first, request_id, *, key='cushion', version=1):
        """Activate through the owner, which refuses a first end more than one cadence ahead; an earlier clock moves to that time."""
        clock, settings = self.recent.clock, self.recent.read_topic(key, OPERATOR)['revisions'][-1]['document']
        clock.at = max(clock.at, datetime.fromisoformat(first) - timedelta(minutes=settings['cadence_minutes']))
        return self.polling.activate(key, OPERATOR, expected_topic_version=version, first_window_end=first, request_id=request_id)['activation_id']

    def run(self, reply):
        """Run the worker one time against one simulated HTTPS reply; no request leaves the process."""
        with pytest.MonkeyPatch.context() as patch:
            simulate(patch, [reply])
            return self.polling.run_due(WORKER)

    def live(self, end, count=1, *, first=1, **options):
        """Save one live-shaped window at `HH:MM` through the recent owner, 40 seconds after its end; the clock does not go back."""
        clock = self.recent.clock
        clock.at = max(clock.at, moment_of(end) + timedelta(seconds=40))
        records = options.pop('records', None)
        return save_live_window(self.recent, OPERATOR, at(end), posts_in(at(end), count, first=first) if records is None else records, **options)

    def offline(self, tmp_path, end, count, first, coverage='complete', records=None):
        """Import one offline window at `HH:MM` through `RecentMonitoring.poll`."""
        clock = self.recent.clock
        clock.at = max(clock.at, moment_of(end) + timedelta(seconds=40))
        published = moment_of(end) - timedelta(minutes=6)
        self.recent.route = fixture_route(tmp_path, records if records is not None else [
            {**RECORD, 'capture_id': f'offline-{i}', 'native_id': str(i), 'text': f'cushion offline {i}', 'published_at': published.isoformat(),
             'captured_at': (published + timedelta(minutes=5)).isoformat(), 'metric_measured_at': None, 'metrics': {}} for i in range(first, first + count)], coverage)
        return self.recent.poll('cushion', at(end), OPERATOR)['window_id']

    def sql(self, statement, *values):
        """Run one statement of the test; the test names the producer of the row that it changes."""
        with self.db.connect() as connection:
            return connection.execute(statement, values).rowcount


def topic(stack, tmp_path, clock='05:30', *, settings=None):
    """The topic `cushion` with cadence and window 60 minutes, as version 1, and a clock that the test moves."""
    recent = RecentMonitoring(stack[0], route=fixture_route(tmp_path), operators=frozenset({OPERATOR.actor_id}), clock=Clock(moment_of(clock)))
    recent.migrate()
    recent.set_policy(POLICY, OPERATOR, expected_version=0)
    recent.configure('cushion', {**HOUR, **(settings or {})}, OPERATOR, expected_version=0, request_id='topic-1')
    return recent


def build_h1(history, *, stop='10:00', restart='11:00'):
    """Make the fixture H1 through `activate`, `run_due` and `deactivate`; the clock ends at 13:30."""
    clock = history.recent.clock
    history.activate(at('06:00'), 'h1-a')
    replies = {'06:00': live_reply(posts_in(at('06:00'), 3, first=1)), '07:00': live_reply([]),
               '08:00': live_reply(posts_in(at('08:00'), 10, first=100), pagination_remaining=True), '09:00': (500, b'{}', {})}
    for end, reply in replies.items():
        clock.at = moment_of(end) + timedelta(seconds=40)
        assert history.run(reply)['status'] == ('uncertain' if end == '09:00' else 'collected'), end
    clock.at = moment_of(stop)
    history.polling.deactivate('cushion', OPERATOR)
    clock.at = moment_of(restart)
    history.activate(at('12:00'), 'h1-b')
    clock.at = moment_of('12:00:40')
    records = [*posts_in(at('12:00'), 2, first=200), x_post(299, None)]
    assert history.run(live_reply(records))['status'] == 'collected'
    clock.at = moment_of('13:30')
    return history


def h1(stack, tmp_path, **options):
    return build_h1(History(topic(stack, tmp_path)), **options)


def brief(row):
    """The columns of the H1 table of one interval row."""
    clock = {name: row[name] and row[name].removeprefix(DAY + 'T').removesuffix(':00+00:00') for name in ('interval_start', 'interval_end')}
    point = row['point'] or {'value': None, 'bound': None}
    return (clock['interval_start'], clock['interval_end'], row['status'], row['reason'], row['interval_count'], point['value'], point['bound'], row['joins_previous'])


def only_row(rows, key, value):
    """Return the one row whose `key` is `value`."""
    [row] = [row for row in rows if row[key] == value]
    return row


def stub_point(value=1, unit='percent', **changes):
    """One valid registered point of a stub series."""
    return {'value': value, 'unit': unit, 'bound': 'exact', 'numerator': 1, 'denominator': 4, 'support_ids': [], 'measurement_age_seconds': None, 'reason': None,
            'assessment_id': None, 'comparison': dict(NO_COMPARISON), **changes}

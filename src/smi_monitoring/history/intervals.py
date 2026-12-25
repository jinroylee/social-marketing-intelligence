"""The time line of one topic: windows, attempts, missed ends and gaps as rows, with no I/O.

The input is the source-free lineage of `RecentSnapshot.window_spans` and `RecentPolling.schedule`.
A stored time that Python cannot hold is not a `datetime` and gives no end. The number of rows
depends on the stored windows, attempts and activations only: a run of missed ends is
arithmetic and is never a list of its ends.
"""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Any

from . import codes

MAX_CADENCE = 1440
MAX_WINDOW = 10080
_ATTEMPT_REASONS = {'prepared': codes.ATTEMPT_WAITING, 'waiting': codes.ATTEMPT_WAITING, 'dispatched': codes.ATTEMPT_DISPATCHED,
                    'uncertain': codes.ATTEMPT_UNCERTAIN, 'discarded': codes.ATTEMPT_DISCARDED}


@dataclass(frozen=True)
class Interval:
    """One row of the time line. A window row has `window` (its span); `status` of that row comes from its documents."""

    key: str
    start: datetime | None
    end: datetime
    count: int | None
    status: str | None
    reason: str | None
    topic_version: int | None = None
    activation_id: str | None = None
    window: dict | None = None
    joins_previous: bool = False


@dataclass(frozen=True)
class _Run:
    """The due ends `first + n * step` with `n` from 0 to `last`, before the attempted ends are taken out."""

    activation: dict
    first: datetime
    step: timedelta
    last: int


def utc(value: Any) -> datetime | None:
    """The stored time in UTC, or None for a value that is not a time or that UTC cannot hold."""
    try:
        return value.astimezone(UTC) if isinstance(value, datetime) else None
    except OverflowError:
        return None


def _minutes(value: Any, highest: int) -> timedelta | None:
    return timedelta(minutes=value) if type(value) is int and 1 <= value <= highest else None


def _start(end: datetime, window_minutes: Any) -> datetime | None:
    length = _minutes(window_minutes, MAX_WINDOW)
    try:
        return None if length is None else end - length
    except OverflowError:
        return None


def _runs(activations: list[dict], ends: dict[str, list[datetime]], due_until: datetime) -> dict[str, _Run]:
    """The due ends of each activation. The ends of a stopped one stop before the first end of each later activation."""
    runs: dict[str, _Run] = {}
    later: list[datetime] = []
    for activation in reversed(activations):
        first, step = utc(activation['next_window_end']), _minutes(activation['cadence_minutes'], MAX_CADENCE)
        stop = utc(activation['disabled_at'])
        until = due_until if activation['enabled'] else stop and min(due_until, stop)
        if first is not None and step is not None and until is not None:
            last = (until - first) // step
            if not activation['enabled'] and later:
                last = min(last, -((first - min(later)) // step) - 1)
            if last >= 0:
                runs[activation['activation_id']] = _Run(activation, first, step, last)
        known = [*ends.get(activation['activation_id'], ()), *([first] if activation['activation_id'] in runs and first is not None else ())]
        later += [min(known)] if known else []
    return runs


def _missed(run: _Run, taken: list[datetime]) -> list[Interval]:
    """One row for each unbroken run of due ends between the ends that a window or an attempt holds."""
    held = [(end - run.first) // run.step for end in taken if end >= run.first and (end - run.first) % run.step == timedelta(0)]
    rows, low = [], 0
    for position in [*(n for n in held if n <= run.last), run.last + 1]:
        if position > low:
            first = run.first + low * run.step
            rows.append(Interval(f'missed:{run.activation["activation_id"]}:{first.isoformat()}', _start(first, run.activation['window_minutes']),
                                 run.first + (position - 1) * run.step, position - low, codes.MISSING, codes.DUE_NOT_ATTEMPTED,
                                 run.activation['topic_version'], run.activation['activation_id']))
        low = position + 1
    return rows


def _enabled_times(activations: list[dict], ends: dict[str, list[datetime]], runs: dict[str, _Run], now: datetime) -> list[tuple[datetime, datetime]]:
    result = []
    for activation in activations:
        known, run = sorted(ends.get(activation['activation_id'], ())), runs.get(activation['activation_id'])
        if run is not None:
            known = sorted([*known, run.first, run.first + run.last * run.step])
        start = utc(activation['activated_at']) or (known[0] if known else None)
        until = now if activation['enabled'] else utc(activation['disabled_at']) or (known[-1] if known else None)
        if start is not None and until is not None and start < until:
            result.append((start, until))
    return result


def _free_times(spans: list[tuple[datetime, datetime]]) -> list[tuple[datetime, datetime]]:
    """The times between the first and the last of `spans` that no span covers, oldest first."""
    free, reached = [], None
    for start, end in sorted(spans):
        if reached is not None and start > reached:
            free.append((reached, start))
        reached = end if reached is None else max(reached, end)
    return free


def _adjacent(newer: Interval, older: Interval) -> bool:
    """Whether two window rows of one topic version end exactly one usable cadence apart."""
    if newer.window is None or older.window is None or newer.topic_version != older.topic_version:
        return False
    cadence = _minutes(newer.window['cadence_minutes'], MAX_CADENCE)
    return cadence is not None and newer.end - older.end == cadence


def _joined(newer: Interval, older: Interval) -> bool:
    """Whether a line can join two rows: adjacent windows with one readable sample flag and one stored route."""
    if not _adjacent(newer, older) or newer.window is None or older.window is None:
        return False
    flags, routes = [[row.window[name] for row in (newer, older) if row.window] for name in ('synthetic', 'route')]
    return all(type(flag) is bool for flag in flags) and flags[0] == flags[1] and isinstance(routes[0], str) and routes[0] == routes[1]


def _gaps(rows: list[Interval], enabled: list[tuple[datetime, datetime]], unrecorded: list[datetime]) -> list[Interval]:
    """The rows for the times between two consecutive known rows that no known row and no enabled activation covers."""
    free = _free_times([*((row.end if row.start is None else min(row.start, row.end), row.end) for row in rows), *enabled])
    ends, gaps = [end for _, end in free], []
    for older, newer in zip(rows, rows[1:], strict=False):
        if newer.start is None or newer.start >= newer.end or _adjacent(newer, older):
            continue
        for index in range(bisect_left(ends, older.end), len(free)):
            start, end = max(free[index][0], older.end), min(free[index][1], newer.start)
            if start >= end:
                if free[index][0] >= newer.start:
                    break
                continue
            stopped = any(start <= time <= end for time in unrecorded)
            gaps.append(Interval(f'gap:{start.isoformat()}', start, end, None, codes.NOT_SCHEDULED,
                                 codes.STOP_TIME_NOT_RECORDED if stopped else codes.NO_ACTIVE_SCHEDULE))
    return gaps


def timeline(windows: list[dict], activations: list[dict], attempts: list[dict], now: datetime, indexing_delay: timedelta) -> list[Interval]:
    """Return every row of the topic, newest `end` first. No two rows have the same end.

    `now` is the one time of the read. An end is due when it is not later than `now` less
    `indexing_delay`. Only a window row has no `status`: its documents decide it.
    """
    ends: dict[str, list[datetime]] = {}
    rows = [Interval('window:' + window['window_id'], utc(window['window_start']), end, 1, None, None, window['topic_version'], window=window)
            for window in windows if (end := utc(window['window_end'])) is not None]
    held = {row.end for row in rows}
    for attempt in attempts:
        if (end := utc(attempt['window_end'])) is None:
            continue
        ends.setdefault(attempt['activation_id'], []).append(end)
        if end not in held:
            rows.append(Interval('attempt:' + attempt['occurrence_id'], _start(end, attempt['window_minutes']), end, 1, codes.MISSING,
                                 _ATTEMPT_REASONS.get(attempt['state'], codes.ATTEMPT_STATE_UNREADABLE), attempt['topic_version'], attempt['activation_id']))
    taken = sorted(row.end for row in rows)
    runs = _runs(activations, ends, now - indexing_delay)
    rows += [row for run in runs.values() for row in _missed(run, taken)]
    rows.sort(key=lambda row: row.end)
    unrecorded = [end for a in activations if not a['enabled'] and utc(a['disabled_at']) is None and (end := utc(a['next_window_end'])) is not None]
    rows = sorted([*rows, *_gaps(rows, _enabled_times(activations, ends, runs, now), unrecorded)], key=lambda row: row.end)
    return [replace(row, joins_previous=index > 0 and _joined(row, rows[index - 1])) for index, row in enumerate(rows)][::-1]


def overlaps(row: Interval, from_time: datetime | None, to_time: datetime | None) -> bool:
    """Whether the row overlaps the open range. A row with no start counts by its end alone: later than `from`, not later than `to`."""
    if from_time is not None and row.end <= from_time:
        return False
    if to_time is None:
        return True
    return row.end <= to_time if row.start is None else row.start < to_time

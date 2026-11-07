"""Relative fixture dates and scoped Python clocks, independent of PostgreSQL time."""

import os
from datetime import datetime, timedelta, timezone


SESSION_BASE = datetime.fromisoformat(os.environ['SMI_TEST_CLOCK_BASE']) if 'SMI_TEST_CLOCK_BASE' in os.environ else datetime.now(timezone.utc)
if SESSION_BASE.utcoffset() is None:
    raise ValueError('SMI_TEST_CLOCK_BASE requires a timezone')
SESSION_BASE = SESSION_BASE.astimezone(timezone.utc)
SHIFT_DAYS = int(os.environ.get('SMI_TEST_CLOCK_SHIFT_DAYS', '0'))
BASE = SESSION_BASE + timedelta(days=SHIFT_DAYS)


class Clock:
    """An independent aware clock for injected owners and relative source fixtures."""

    def __init__(self, at=BASE):
        self.at = datetime.fromisoformat(at) if isinstance(at, str) else at
        if self.at.utcoffset() is None:
            raise ValueError('test clock requires a timezone')

    def __call__(self):
        return self.at

    def days_ago(self, days):
        """Return a capture instant relative to this clock, without changing it."""
        return self.at - timedelta(days=days)

    def within_retention(self, hours):
        """Return an instant halfway through an explicitly supplied retention window."""
        return self.at - timedelta(hours=hours / 2)

    def advance(self, **offset):
        """Move Python eligibility time without changing monotonic or database time."""
        self.at += timedelta(**offset)

    def bind(self, monkeypatch, *modules):
        """Bind only the named modules' datetime input and preserve real value types."""
        clock = self

        class DateTimeType(type):
            def __instancecheck__(cls, value):
                return isinstance(value, datetime)

        class BoundDateTime(datetime, metaclass=DateTimeType):
            @classmethod
            def now(cls, tz=None):
                return clock().astimezone(tz) if tz is not None else clock().astimezone().replace(tzinfo=None)

        for module in modules:
            monkeypatch.setattr(module, 'datetime', BoundDateTime)

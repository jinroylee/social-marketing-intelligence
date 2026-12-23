"""The one definition of the source-policy and capacity rules of the recent owner.

Commands and reads call the same functions, so a read never offers an action that its
command refuses. The functions do no I/O: a caller gives each count as a callable, and the
function asks for a count only when an earlier rule did not decide.
"""

from collections.abc import Callable, Iterator
from datetime import datetime, timedelta
from typing import Any

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.stored_json import bounded
from smi_monitoring.recent import codes as recent_codes

from .route import instant

MAX_TOPICS = 50
MAX_WINDOWS = 1000
MAX_OBSERVATIONS = 20000
MAX_TOPIC_REVISIONS = 100
MAX_POLICIES = 50
WINDOW_AGE = timedelta(days=7)
_POLICY_FLAGS = ('can_process', 'can_display', 'can_retain', 'revoked')
_POLICY_KEYS = {'context_id', 'expires_at', *_POLICY_FLAGS}


class StateUnreadable(Exception):
    """A command needs a stored settings document that the owner cannot read; the command wrote nothing."""


class TopicVersionConflict(EvidenceError):
    """The expected topic version is not the current one; both versions travel with the installed code."""

    def __init__(self, code: str, expected: int, current: int):
        super().__init__(code)
        self.expected, self.current = expected, current


def policy_readable(document: Any, context_id: str) -> bool:
    """Whether a stored policy document is one that ``set_policy`` writes for ``context_id``."""
    if not bounded(document) or not isinstance(document, dict) or set(document) != _POLICY_KEYS:
        return False
    if document['context_id'] != context_id or not all(type(document[flag]) is bool for flag in _POLICY_FLAGS):
        return False
    try:
        return document['expires_at'] is None or instant(document['expires_at']) is not None
    except EvidenceError:
        return False


def policy_allows(document: Any, context_id: str, purpose: str, now: datetime) -> bool:
    """Whether the policy permits ``purpose`` at ``now``; a document that cannot be read permits nothing."""
    return (policy_readable(document, context_id) and not document['revoked'] and document['can_' + purpose]
            and (document['expires_at'] is None or instant(document['expires_at']) > now))


def capacity_refusals(settings: dict, end: datetime, now: datetime, *, latest: datetime, windows: Callable[[], int],
                      observations: Callable[[], int] | None = None, new_records: int = 0) -> Iterator[str]:
    """Yield each code that refuses a new window of the topic at ``end``, in the owner order.

    ``latest`` is the last permitted end. ``windows`` counts the windows of the topic and
    ``observations`` the captures of the workspace. The observation rule applies only for
    ``new_records`` above zero, with the smaller of ``max_records`` and ``new_records``.
    """
    if not (now - WINDOW_AGE <= end <= latest and int(end.timestamp()) % (settings['cadence_minutes'] * 60) == 0
            and end.microsecond == 0):
        yield recent_codes.INVALID_RECENT_X_WINDOW
    if windows() >= MAX_WINDOWS:
        yield recent_codes.RECENT_X_WINDOW_LIMIT
    if new_records and observations is not None and observations() + min(settings['max_records'], new_records) > MAX_OBSERVATIONS:
        yield recent_codes.RECENT_X_OBSERVATION_LIMIT

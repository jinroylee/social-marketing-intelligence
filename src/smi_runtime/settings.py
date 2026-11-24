"""Immutable runtime settings. The pilot configuration owner parses TOML into these values."""

from dataclasses import dataclass

from smi_ingestion.evidence import EvidenceError

from . import codes

TICK_LIMITS = {'max_tasks': (1, 100), 'max_polls': (1, 50), 'max_concurrency': (1, 8), 'max_seconds': (1, 3600)}
MAINTENANCE_LIMITS = {'cadence_seconds': (60, 86400), 'max_items': (1, 10000)}
BACKOFF_LIMITS = (60, 86400)


def _bounded(value, low, high):
    return type(value) is int and low <= value <= high


@dataclass(frozen=True)
class TickBounds:
    """Per-tick task, poll, concurrency and monotonic-time budgets."""

    max_tasks: int
    max_polls: int
    max_concurrency: int
    max_seconds: int

    def __post_init__(self):
        if not all(_bounded(getattr(self, name), *limits) for name, limits in TICK_LIMITS.items()):
            raise EvidenceError(codes.INVALID_TICK_BOUNDS)


@dataclass(frozen=True)
class MaintenanceBounds:
    """Maintenance cadence and the per-stage bound counted in items changed."""

    cadence_seconds: int
    max_items: int

    def __post_init__(self):
        if not all(_bounded(getattr(self, name), *limits) for name, limits in MAINTENANCE_LIMITS.items()):
            raise EvidenceError(codes.INVALID_TICK_BOUNDS)


@dataclass(frozen=True)
class RuntimeSettings:
    """The validated `[runtime]` table. Every value is explicit; nothing has a default."""

    automation_id: str
    components: tuple[str, ...]
    restart_policy: str
    max_backoff_seconds: int
    tick: TickBounds
    maintenance: MaintenanceBounds | None

    def __post_init__(self):
        if (not isinstance(self.components, tuple) or not self.components or len(set(self.components)) != len(self.components)
                or any(name not in codes.COMPONENTS for name in self.components)):
            raise EvidenceError(codes.INVALID_RUNTIME_COMPONENTS)
        if (codes.MAINTENANCE in self.components) != (self.maintenance is not None):
            raise EvidenceError(codes.INVALID_RUNTIME_COMPONENTS)
        if self.restart_policy not in codes.RESTART_POLICIES or not _bounded(self.max_backoff_seconds, *BACKOFF_LIMITS):
            raise EvidenceError(codes.INVALID_TICK_BOUNDS)

    def document(self) -> dict:
        """Return the source-free settings for digests and readiness."""
        return {'automation_id': self.automation_id, 'components': list(self.components), 'restart_policy': self.restart_policy,
                'max_backoff_seconds': self.max_backoff_seconds,
                'tick': {name: getattr(self.tick, name) for name in TICK_LIMITS},
                'maintenance': {name: getattr(self.maintenance, name) for name in MAINTENANCE_LIMITS} if self.maintenance else None}

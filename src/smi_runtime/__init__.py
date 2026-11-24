"""Bounded continuous local runtime composed from public task, schedule, monitoring and lifecycle owners."""

from .runtime import LocalRuntime
from .settings import MaintenanceBounds, RuntimeSettings, TickBounds
from .store import RuntimeStore


def migrate(db) -> None:
    """Install the runtime schema additively (called by `smi-ingest migrate`)."""
    RuntimeStore(db).migrate()


__all__ = ['LocalRuntime', 'MaintenanceBounds', 'RuntimeSettings', 'RuntimeStore', 'TickBounds', 'migrate']

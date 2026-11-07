from __future__ import annotations

import os
import uuid
from pathlib import Path

import psycopg
import pytest
from psycopg import sql

from smi_ingestion.adapters.registry import default_registry
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceStore
from smi_ingestion.runner import IngestionRunner
from support.clock import BASE, SESSION_BASE, SHIFT_DAYS, Clock


DSN = os.environ.get(
    "SMI_TEST_DATABASE_URL", "postgresql://smi:local_only_change_me@127.0.0.1:6543/smi"
)
EXAMPLES = Path(__file__).parents[1] / "examples" / "synthetic"


def pytest_report_header():
    return f'verification clock session_base={SESSION_BASE.isoformat()} shift_days={SHIFT_DAYS} effective_base={BASE.isoformat()}'


@pytest.fixture(autouse=True)
def verification_clock(monkeypatch, request):
    """Align explicitly listed Python inputs; explicit injected clocks still win."""
    from importlib import import_module

    clock = Clock()
    if request.node.get_closest_marker('unbound_clock') is None:
        names = (
            'smi_costs.admission',
            'smi_knowledge.queries.store',
            'smi_ingestion.evidence',
            'smi_ingestion.dependencies',
            'smi_campaigns.store',
            'smi_review.views',
            'smi_monitoring.context.store',
            'smi_ingestion.adapters.tiktok_keyword',
            'smi_ingestion.adapters.bright_data',
            'smi_ingestion.adapters.tiktok_oembed',
            'smi_ingestion.adapters.tiktok_web',
            'smi_tasks.worker',
            'smi_tasks.schedules',
            'smi_monitoring.recent.store',
            'smi_monitoring.alerts.store',
            'smi_monitoring.semantic.store',
        )
        clock.bind(monkeypatch, *(import_module(name) for name in names))
    return clock


@pytest.fixture
def stack(tmp_path):
    schema = "test_" + uuid.uuid4().hex
    with psycopg.connect(DSN) as connection:
        connection.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    db = Database(DSN, schema)
    db.migrate()
    evidence = EvidenceStore(db, tmp_path / "evidence")
    registry = default_registry()
    runner = IngestionRunner(evidence, CanonicalWriter(db), registry)
    try:
        yield db, evidence, runner, registry
    finally:
        with psycopg.connect(DSN) as connection:
            connection.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))

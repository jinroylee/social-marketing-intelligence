"""H3 stored-value rows on real PostgreSQL: registry codes and tampered values at their consumers.

Rows R53, R54, R55, R66 and R69. Hostile values are written with SQL (IMPLEM-015).
"""

from __future__ import annotations

import html
from pathlib import Path

import pytest
from psycopg.types.json import Jsonb

from smi_ingestion.codes import PROVIDER_OPERATION_AMBIGUOUS, PROVIDER_PENDING, WAIT_CODES
from smi_ingestion.contracts import RunLimits
from smi_ingestion.evidence_sets import ActorContext
from smi_ingestion.support import IngestedEvidence

ACTOR = ActorContext('local', 'h3-reader', 'human')


def _run(evidence, tmp_path: Path) -> str:
    return evidence.start_run(tmp_path / 'manifest.json', 'h3-digest', 'fixture-json', RunLimits())


@pytest.mark.parametrize('code', sorted(WAIT_CODES))
def test_each_wait_code_is_saved_and_shown_unchanged(stack, tmp_path, code):
    """R66: the save stores the registry code; the support reader shows it unchanged."""
    db, evidence, _, _ = stack
    run_id = _run(evidence, tmp_path)
    evidence.advance(run_id, {'step': 1}, complete=False, waiting=code, request_attempts=1)
    stored = evidence.run(run_id)['waiting']
    assert stored == {'code': code, 'resumable': code == PROVIDER_PENDING}
    lineage = IngestedEvidence(db, 'local').run_lineage(run_id, ACTOR)
    assert lineage['waiting'] == {'code': code, 'resumable': code == PROVIDER_PENDING}
    assert type(lineage['waiting']['code']) is str


@pytest.mark.parametrize('value', ['future_wait', 5, True, None, 'x' * 5000, '<script>', 10 ** 30, 1.5],
                         ids=['unknown', 'int', 'bool', 'null', 'long', 'markup', 'large-int', 'float'])
def test_tampered_stored_wait_code_gives_unclassified_wait(stack, tmp_path, value):
    """R53: an unknown or JSON-scalar code at the reader gives the documented fallback, no exception."""
    db, evidence, _, _ = stack
    run_id = _run(evidence, tmp_path)
    with db.connect() as connection:
        connection.execute('UPDATE ingestion_runs SET waiting=%s WHERE id=%s',
                           (Jsonb({'code': value, 'resumable': True}), run_id))
    lineage = IngestedEvidence(db, 'local').run_lineage(run_id, ACTOR)
    assert lineage['waiting'] == {'code': 'unclassified_wait', 'resumable': False}


def test_tampered_ambiguous_wait_is_never_resumable(stack, tmp_path):
    db, evidence, _, _ = stack
    run_id = _run(evidence, tmp_path)
    with db.connect() as connection:
        connection.execute('UPDATE ingestion_runs SET waiting=%s WHERE id=%s',
                           (Jsonb({'code': PROVIDER_OPERATION_AMBIGUOUS, 'resumable': True}), run_id))
    assert IngestedEvidence(db, 'local').run_lineage(run_id, ACTOR)['waiting'] == {
        'code': PROVIDER_OPERATION_AMBIGUOUS, 'resumable': False}


@pytest.mark.parametrize('value', ['future_code', 'y' * 5000, '<b>cost_scope_paused</b>'], ids=['unknown', 'long', 'markup'])
def test_tampered_admission_reason_is_shown_as_stored_text_escaped(stack, tmp_path, value):
    """R54, R69: a refusal stores its registry code; a tampered stored reason is shown unchanged and escaped."""
    from smi_costs import SyntheticOperationAdapter, SyntheticResult
    from smi_costs import codes
    from smi_review import cost_views
    from test_cost_admission import ceiling
    from test_costs import accounting
    from test_tasks import HUMAN, WORKER, setup_task

    tasks, _, _, _ = setup_task(stack, tmp_path)
    costs = accounting(tasks)
    ceiling(costs, '0')
    adapter = SyntheticOperationAdapter(costs, 'fixture-oct', max_units='1')
    refused = adapter.execute(WORKER, request_id='h3-refused', method='fake-v1', call=lambda bound: SyntheticResult('x', '1'))
    assert refused['status'] == 'refused' and refused['reason'] == codes.COST_ALLOWANCE_EXHAUSTED
    assert refused['reason'] in codes.REFUSAL_REASONS
    db = tasks.db
    with db.connect() as connection:
        changed = connection.execute('UPDATE cost_admissions SET reason=%s WHERE operation_id=%s',
                                     (value, refused['operation_id'])).rowcount
    assert changed == 1
    operation = costs.read(refused['operation_id'], HUMAN)
    assert operation['admission']['reason'] == value
    page = cost_views.detail(operation)
    assert html.escape(value, quote=True) in page or html.escape(value) in page
    assert '<b>cost_scope_paused</b>' not in page


def test_each_refusal_reason_of_a_paused_scope_and_a_repeat(stack, tmp_path):
    """R69: the paused and repeat refusals give their registry codes byte for byte."""
    from smi_costs import SyntheticOperationAdapter, SyntheticResult
    from smi_costs import codes
    from test_cost_admission import ceiling
    from test_costs import accounting
    from test_tasks import WORKER, setup_task

    tasks, _, _, _ = setup_task(stack, tmp_path)
    costs = accounting(tasks)
    ceiling(costs, '1')
    adapter = SyntheticOperationAdapter(costs, 'fixture-oct', max_units='1')
    first = adapter.execute(WORKER, request_id='h3-first', method='fake-v1', call=lambda bound: SyntheticResult('x', '1'))
    assert first['status'] == 'executed'
    repeat = adapter.execute(WORKER, request_id='h3-first', method='fake-v1', call=lambda bound: SyntheticResult('x', '1'))
    assert repeat['status'] == 'paused' and repeat['reason'] == codes.COST_OPERATION_ALREADY_EXECUTED
    assert repeat['reason'] in codes.PAUSED_REASONS

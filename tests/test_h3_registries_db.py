"""H3 stored-value rows on real PostgreSQL: registry codes and tampered values at their consumers.

Rows R53, R54, R55, R66 and R69. Hostile values are written with SQL (IMPLEM-015).
"""

from __future__ import annotations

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
    from smi_review.spending_reads import VALUE_UNREADABLE
    from s26_support import S1, render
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
    path = f"/spending/operations/{refused['operation_id']}"
    status, detail = S1(db).get(path)
    stored = len(value) <= 200
    assert status == 200 and detail['data']['admission']['reason'] == (value if stored else {'state': 'unreadable', 'code': VALUE_UNREADABLE})
    page = render('operation', refused['operation_id'], {path: detail})
    assert (value if stored else 'The stored value cannot be read') in page['text']
    assert not any('<b>' in tag for tag, _ in page['links'])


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


def _occurrence_reasons():
    from smi_monitoring.polling import codes
    return [('unknown', 'future_code'), ('long', 'q' * 5000), ('markup', '<script>live_x_unavailable</script>')] + [
        ('code-' + code, code) for code in sorted(codes.POLLING_CODES)]


def test_stored_polling_occurrence_reasons_read_back_escaped_and_operator_fallback(stack, tmp_path):
    """R55: occurrence reasons written by SQL are reopened by the polling read, rendered escaped
    by the topic page over HTTP and projected by the operator command path."""
    import argparse
    import uuid
    from datetime import timedelta
    from types import SimpleNamespace

    from smi_review import ReviewApp
    from smi_review.configuration.operator import OperatorCommands
    from test_h3_registry_golden import OPERATOR_REASONS
    from test_live_recent import setup_polling
    from test_recent_monitoring import NOW, READER
    from decisions_support import served

    recent, poller, _ = setup_polling(stack, tmp_path)
    db = stack[0]
    reasons = _occurrence_reasons()
    with db.connect() as connection:
        activation = connection.execute("SELECT id,topic_revision_id FROM monitoring_poll_activations WHERE topic_key='cushion'").fetchone()
        for index, (_, reason) in enumerate(reasons):
            connection.execute(
                'INSERT INTO monitoring_poll_occurrences(id,workspace_id,topic_key,window_end,topic_revision_id,state,acquisition,'
                'reason,operation_id,window_id,initiated_by,actor_kind,dispatched_by,recorded_at,activation_id) '
                "VALUES (%s,'local','cushion',%s,%s,'waiting',%s,%s,NULL,NULL,'h3-sql','automation',NULL,%s,%s)",
                (uuid.uuid4(), NOW - timedelta(days=30, hours=index), activation['topic_revision_id'], Jsonb({}), reason, NOW,
                 activation['id']))
    stored = {o['reason'] for o in poller.read('cushion', READER)['occurrences']}
    assert stored == {reason for _, reason in reasons}
    app = ReviewApp(db, monitoring_clock=lambda: NOW + timedelta(minutes=1))
    with served(app) as client:
        status, read = client.get('/monitoring/topics/cushion')
    assert status == 200
    attempts = read['data']['attempts']
    assert len(attempts) == len(reasons) and {attempt['reason'] for attempt in attempts} == {reason for _, reason in reasons}
    for occurrence in poller.read('cushion', READER)['occurrences']:
        result = {'status': occurrence['state'], 'reason': occurrence['reason']}
        composed = SimpleNamespace(app=SimpleNamespace(recent_polling=SimpleNamespace(run_due=lambda worker, r=result: r), worker=None))
        projected = OperatorCommands(composed).execute(argparse.Namespace(command='run-x-due'))
        # Baseline: a polling code outside operator REASONS (for example invalid_live_x_gate) also prints the fallback.
        expected = occurrence['reason'] if occurrence['reason'] in OPERATOR_REASONS else 'operator_command_failed'
        assert projected == {'status': 'waiting', 'reason': expected}

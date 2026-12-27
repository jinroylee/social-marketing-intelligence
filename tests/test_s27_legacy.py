"""S27 AC10 and AC18: tasks that the code before S27 recorded are read, continued and never changed in their old document."""

from datetime import datetime, timedelta
import hashlib
import json

import pytest

from s27_legacy import FIXTURES, restore, saved
from s27_support import PLAN_TABLES, POST, PROFILE, decisions, execute, plan_rows, query, result, step, work
from smi_tasks.contracts import execution_configuration_digest
from test_keyword_discovery import proposal
from test_supplementation import boundary, configured, target
from test_tasks import HUMAN, WORKER

BASE_SHA = '2f598bf80b807cba5cd3233719a988787ff4701a'
MANIFEST_SHA = 'be3d9a80a402ce6d8e581ec8a0ce7fcb01eae2f2a5cd5bf586fd47bc41e85f9f'
UNREADABLE = {'state': 'unreadable', 'code': 'task_value_unreadable'}


@pytest.fixture
def old(stack, tmp_path, monkeypatch, verification_clock):
    """Restore one scenario with scripted HTTP; return the owners, the task ID and the list of sent requests."""
    def load(name, *replies):
        tasks, evidence, task_id, document = restore(name, stack, tmp_path, verification_clock)
        assert plan_rows(tasks) == dict.fromkeys(PLAN_TABLES, [])
        return tasks, evidence, task_id, boundary(monkeypatch, list(replies)), document
    return load


def column(tasks):
    return [row['value'] for row in query(tasks, 'SELECT supplementation::text AS value FROM acquisition_tasks ORDER BY id')]


def test_the_recorded_files_are_the_files_of_the_base():
    manifest = dict(reversed(line.split('  ')) for line in (FIXTURES / 'MANIFEST.sha256').read_text().splitlines())
    assert hashlib.sha256((FIXTURES / 'MANIFEST.sha256').read_bytes()).hexdigest() == MANIFEST_SHA
    assert set(manifest) == {path.name for path in FIXTURES.glob('*.json')} and len(manifest) == 18
    for name, digest in manifest.items():
        assert hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest() == digest, name
        assert json.loads((FIXTURES / name).read_text())['base'] == BASE_SHA


@pytest.mark.parametrize(('name', 'reason', 'state', 'stop_class'), [
    ('terminal', 'field_observed', 'completed', None), ('terminal-stale', 'field_already_supported', 'stopped', 'low_marginal_value'),
    ('terminal-fresh', 'field_already_supported', 'stopped', 'sufficient_fresh')])
def test_e87_e88_a_terminal_document_reads_as_a_legacy_plan(old, name, reason, state, stop_class):
    tasks, _, task_id, _, _ = old(name)
    before = column(tasks)
    plan = tasks.read(task_id, HUMAN)['plan']
    assert (plan['state'], plan['method_version'], plan['decisions'], [s['number'] for s in plan['steps']]) == ('legacy', 'missing-nickname-v1', [], [2])
    assert result({'plan': plan}, 2) == (state, reason, stop_class)
    status = tasks.status(task_id, HUMAN)['plan']
    assert (status['state'], status['value_policy_version'], status['result_statement'], result({'plan': status}, 2)) == (
        'legacy', 'missing-nickname-v1', None, (state, reason, stop_class))
    assert column(tasks) == before and plan_rows(tasks) == dict.fromkeys(PLAN_TABLES, [])


def test_e89_a_terminal_task_without_a_document_is_not_recorded(old):
    tasks, _, task_id, _, _ = old('terminal-offline')
    for plan in (tasks.read(task_id, HUMAN)['plan'], tasks.status(task_id, HUMAN)['plan']):
        assert (plan['state'], plan['steps']) == ('not_recorded', [])


@pytest.mark.parametrize('name', ['queued', 'collecting', 'waiting', 'waiting-snapshot'])
def test_e90_e94_e188_an_open_task_gets_its_plan_at_its_next_run(old, name):
    ready = [(200, {'snapshot_id': 'sd_safe123', 'dataset_id': 'gd_lu702nij2f790tmv9h', 'status': 'ready'})] if name == 'waiting-snapshot' else []
    tasks, evidence, task_id, calls, document = old(name, *ready, POST, PROFILE)
    for plan in (tasks.read(task_id, HUMAN)['plan'], tasks.status(task_id, HUMAN)['plan']):
        assert (plan['state'], plan['steps']) == ('not_started', [])
    at = datetime.fromisoformat(document['clock']) + timedelta(seconds=20)
    if ready:
        # One execution makes one snapshot request; the next one downloads the snapshot.
        assert work(tasks, evidence, task_id, clock=lambda: at)['status'] == 'waiting'
    done = work(tasks, evidence, task_id, clock=lambda: at)
    assert done['plan']['state'] == 'recorded' and done['outcome'] == 'usable_update'
    assert [result(done, 1), result(done, 2)] == [('completed', 'broad_sample_collected', None), ('completed', 'field_observed', None)]
    assert decisions(tasks, task_id)[2] == (2, 'planned', None, None) and len(calls) == 2 + len(ready)


def test_e91_e187_a_selected_document_continues_with_the_installed_request(old):
    tasks, evidence, task_id, calls, document = old('selected', PROFILE)
    before = column(tasks)
    done = work(tasks, evidence, task_id)
    assert result(done, 2) == ('completed', 'field_observed', None) and len(calls) == 1
    assert decisions(tasks, task_id) == [
        (1, 'selected', 'approved_scope', None), (1, 'completed', 'broad_sample_collected', None), (2, 'selected', 'valuable_missing_field', None),
        (2, 'returned', 'awaiting_mapping', None), (2, 'completed', 'field_observed', None)]
    [recorded] = [d for d in done['plan']['decisions'] if (d['step_number'], d['state']) == (2, 'selected')]
    [task] = document['tables']['acquisition_tasks']
    assert recorded['recorded_at'] == task['supplementation']['decided_at']
    assert (recorded['estimate']['marginal'], recorded['bounds'], recorded['avoidance']) == (1, None, None)
    assert column(tasks) == before
    # The operation that the base prepared and could not dispatch gets the one dispatch.
    known = {operation['id'] for operation in document['tables']['cost_operations']}
    assert {str(row['id']) for row in query(tasks, 'SELECT id FROM cost_operations')} == known


def test_e92_a_dispatched_operation_is_never_sent_again(old):
    tasks, evidence, task_id, calls, _ = old('dispatched')
    done = work(tasks, evidence, task_id)
    assert result(done, 2) == ('stopped', 'cost_operation_in_flight_or_uncertain', 'response_unknown')
    assert calls == [] and done['coverage']['published_members'] == 1


@pytest.mark.parametrize('name', ['returned-pending', 'returned-applied'])
def test_e93_e187_a_returned_document_reads_the_saved_observation(old, name):
    tasks, evidence, task_id, calls, _ = old(name)
    done = work(tasks, evidence, task_id)
    assert result(done, 2) == ('completed', 'field_observed', None) and calls == []
    assert (step(done, 2)['estimate']['marginal'], step(done, 2)['bounds'], step(done, 2)['avoidance']) == (1, None, None)
    assert step(done, 2)['support_count'] == 1 and done['coverage']['published_members'] == 2


def test_e93_a_denied_saved_observation_stops_the_step(old):
    tasks, evidence, task_id, _, _ = old('returned-applied')
    execute(tasks, "UPDATE source_observations SET policy=policy||'{\"can_process\": false}' WHERE item_index=1")
    assert result(work(tasks, evidence, task_id), 2) == ('stopped', 'source_support_unavailable', 'policy_denied')


@pytest.mark.parametrize(('name', 'state'), [('publishing-document', 'legacy'), ('publishing', 'not_recorded')])
def test_e185_a_task_with_prepared_support_gets_no_plan(old, name, state):
    tasks, evidence, task_id, calls, _ = old(name)
    before = column(tasks)
    done = work(tasks, evidence, task_id)
    assert (done['outcome'], done['plan']['state'], calls) == ('usable_update', state, [])
    assert column(tasks) == before and plan_rows(tasks) == dict.fromkeys(PLAN_TABLES, [])


def test_e186_e150_a_waiting_scheduled_task_collects_its_broad_step(old):
    tasks, evidence, task_id, calls, _ = old('waiting-schedule', POST)
    done = work(tasks, evidence, task_id)
    assert decisions(tasks, task_id) == [
        (1, 'selected', 'approved_scope', None), (1, 'completed', 'broad_sample_collected', None),
        (2, 'stopped', 'profile_target_not_approved', 'policy_denied')]
    assert (done['outcome'], len(calls)) == ('usable_update', 1)


def test_e187_a_stopped_document_keeps_its_reason(old):
    tasks, evidence, task_id, calls, document = old('stopped-value')
    done = work(tasks, evidence, task_id)
    assert result(done, 2) == ('stopped', 'insufficient_information_value', 'low_marginal_value') and calls == []
    assert (step(done, 2)['estimate']['marginal'], step(done, 2)['bounds'], step(done, 2)['avoidance']) == (None, None, None)
    [task] = document['tables']['acquisition_tasks']
    assert step(done, 2)['decided_at'] == task['supplementation']['decided_at']


DAMAGE = ['"text"', '[]', '{}', '{"state": [], "reason": {}}', '{"state": "selected"}', '12']


@pytest.mark.parametrize('value', DAMAGE)
def test_e101_a_damaged_document_makes_no_profile_request(old, value):
    tasks, evidence, task_id, calls, _ = old('selected')
    execute(tasks, 'UPDATE acquisition_tasks SET supplementation=%s::jsonb', (value,))
    before = column(tasks)
    done = work(tasks, evidence, task_id)
    assert result(done, 2) == ('stopped', 'source_support_unavailable', 'policy_denied')
    assert (calls, column(tasks), done['coverage']['published_members']) == ([], before, 1)


@pytest.mark.parametrize('value', ['other', []], ids=str)
def test_e101_a_document_with_a_damaged_decision_makes_no_profile_request(old, value):
    tasks, evidence, task_id, calls, _ = old('selected')
    execute(tasks, "UPDATE acquisition_tasks SET supplementation=supplementation||%s::jsonb", (json.dumps({'decision': value}),))
    assert result(work(tasks, evidence, task_id), 2) == ('stopped', 'source_support_unavailable', 'policy_denied') and calls == []


@pytest.mark.parametrize('value', ['[]', '"text"', '12', '{"state": [], "reason": {}}'])
def test_e100_a_damaged_document_of_a_terminal_task_is_unreadable(old, value):
    tasks, _, task_id, _, _ = old('terminal')
    execute(tasks, 'UPDATE acquisition_tasks SET supplementation=%s::jsonb', (value,))
    for plan in (tasks.read(task_id, HUMAN)['plan'], tasks.status(task_id, HUMAN)['plan']):
        if value.startswith('{'):
            assert (plan['state'], step({'plan': plan}, 2)['state'], step({'plan': plan}, 2)['reason']) == ('legacy', UNREADABLE, UNREADABLE)
        else:
            assert plan == UNREADABLE


@pytest.mark.parametrize(('changes', 'expected'), [
    ({'reason': 'source_failure'}, ('source_failure', None, 'source_failed')),
    ({'reason': 'source_failure', 'source_outcome': 'new_outcome'}, ('source_failure', UNREADABLE, 'source_failed')),
    ({'reason': 'new_code'}, (UNREADABLE, None, UNREADABLE))], ids=['no outcome', 'new outcome', 'new reason'])
def test_e165_the_reader_gives_a_class_to_an_incomplete_document(old, changes, expected):
    tasks, _, task_id, _, _ = old('terminal')
    execute(tasks, "UPDATE acquisition_tasks SET supplementation=(supplementation-'source_outcome')||%s::jsonb", (json.dumps({'state': 'stopped', **changes}),))
    for plan in (tasks.read(task_id, HUMAN)['plan'], tasks.status(task_id, HUMAN)['plan']):
        found = step({'plan': plan}, 2)
        assert (found['reason'], found['source_outcome'], found['stop_class']) == expected


@pytest.mark.parametrize('saved_decision', ['retrieve', 'stop', None, 'other', []], ids=str)
@pytest.mark.parametrize(('state', 'reason', 'decision'), [
    ('selected', 'valuable_missing_field', 'retrieve'), ('returned', 'awaiting_mapping', 'retrieve'), ('completed', 'field_observed', 'retrieve'),
    ('stopped', 'source_failure', 'stop'), ('planned', 'source_failure', UNREADABLE), ('new_state', 'source_failure', UNREADABLE)])
def test_ac11_the_decision_of_a_legacy_step_comes_from_its_state(old, state, reason, decision, saved_decision):
    """S27-D6: the saved `decision` of the document is not read; a state that no old document can have has no decision."""
    tasks, _, task_id, _, _ = old('terminal')
    execute(tasks, 'UPDATE acquisition_tasks SET supplementation=supplementation||%s::jsonb',
            (json.dumps({'state': state, 'reason': reason, 'decision': saved_decision}),))
    for plan in (tasks.read(task_id, HUMAN)['plan'], tasks.status(task_id, HUMAN)['plan']):
        assert step({'plan': plan}, 2)['decision'] == decision


def test_e151_the_scope_and_the_digest_of_a_proposal_are_those_of_the_base(stack, tmp_path):
    recorded = saved('digests')
    tasks, _, _ = configured(stack, tmp_path)
    view = tasks.read_proposal(tasks.save_proposal(proposal(profile_supplement=target()), WORKER, request_id='digest')['proposal_id'], HUMAN)
    scope = {key: value for key, value in view['scope'].items() if key != 'execution_digest'}
    assert (scope, view['limits']) == (recorded['scope'], recorded['limits'])
    assert execution_configuration_digest(scope, view['limits'], '/fixed/manifest.json') == recorded['execution_digest']
